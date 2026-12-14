"""Independently reconcile raw files, committed SQL relations and local CSV snapshots."""

import csv
import json
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.config import ROOT, Settings
from backend.app.database.connection import connect
from pipelines.extract import SOURCES, digest
from pipelines.validate import write_report


def require(condition, message):
    if not condition:
        raise ValueError(message)


def csv_totals(path, fields=(), excluded=None):
    sums = [Decimal(0) for _ in fields]
    count = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        for number, row in enumerate(reader, 1):
            if excluded and number in excluded:
                continue
            count += 1
            for i, field in enumerate(fields):
                sums[i] += Decimal(row[field])
    return count, sums


def check(conn):
    conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
    last = conn.execute("""
        SELECT run_id FROM control.runs WHERE status='succeeded'
        ORDER BY finished_at DESC LIMIT 1
    """).fetchone()
    require(last, "No committed snapshot")
    snapshot = ROOT / "data/processed" / str(last[0])
    marker = json.loads((snapshot / "SUCCESS.json").read_text(encoding="utf-8"))
    require(marker["run_id"] == str(last[0]), "Snapshot marker mismatch")
    folder = ROOT / Settings().raw_dir
    checks = {}
    metrics = {"items": ("price", "freight_value"), "payments": ("payment_value",)}
    for name, source in SOURCES.items():
        run, sha, total, accepted, rejected, expected = conn.execute(
            """
            SELECT run_id,sha256,total,accepted,rejected,clean_rows FROM control.sources
            WHERE source=%s ORDER BY staged_at DESC LIMIT 1
        """,
            (name,),
        ).fetchone()
        path = folder / source.filename
        require(digest(path) == sha, f"{name}: source changed")
        staged = conn.execute(
            f"SELECT count(*) FROM staging.{name} WHERE run_id=%s", (run,)
        ).fetchone()[0]
        reject_path = ROOT / "data/rejected" / str(run) / f"{name}.csv"
        reject_rows = csv_totals(reject_path)[0]
        db_rejected = conn.execute(
            "SELECT count(*) FROM control.rejections WHERE run_id=%s AND source=%s",
            (run, name),
        ).fetchone()[0]
        require(
            staged == total == accepted + rejected, f"{name}: source count mismatch"
        )
        require(reject_rows == rejected == db_rejected, f"{name}: rejection mismatch")
        fields = metrics.get(name, ())
        size, sums = csv_totals(snapshot / f"{name}.csv", fields)
        count = conn.execute(f"SELECT count(*) FROM clean.{name}").fetchone()[0]
        require(expected == count == size, f"{name}: output mismatch")
        if fields:
            excluded = {
                row[0]
                for row in conn.execute(
                    "SELECT record_no FROM control.rejections WHERE run_id=%s AND source=%s",
                    (run, name),
                )
            }
            raw_count, original = csv_totals(path, fields, excluded)
            query = ", ".join(f"sum({col})" for col in fields)
            actual = conn.execute(f"SELECT {query} FROM clean.{name}").fetchone()
            require(
                raw_count == size and sums == list(actual) == original,
                f"{name}: BRL mismatch",
            )
        checks[name] = {
            "staged": staged,
            "rejected": rejected,
            "accepted": accepted,
            "output": size,
            "amount_fields_checked": list(fields),
        }

    cur = conn.execute(
        (ROOT / "sql/data_quality/phase2.sql").read_text(encoding="utf-8")
    )
    quality = {
        col.name: int(val)
        for col, val in zip(cur.description, cur.fetchone(), strict=True)
    }
    require(quality["orders"] == quality["frequency_orders"], "Customer fanout")
    require(
        quality["unique_points"] == checks["geolocation"]["accepted"], "Lost locations"
    )
    for name, expected in (
        ("delivery_features", quality["orders"]),
        ("product_details", checks["products"]["output"]),
        ("customer_frequency", quality["customer_identities"]),
    ):
        require(
            csv_totals(snapshot / f"{name}.csv")[0] == expected,
            f"{name} count mismatch",
        )
    return {
        "status": "passed",
        "snapshot": str(last[0]),
        "checks": checks,
        "quality": quality,
    }


if __name__ == "__main__":
    with connect() as conn:
        result = check(conn)
    write_report(result, ROOT / "reports/ingestion_checks.json")
    print(result["status"], result["quality"])
