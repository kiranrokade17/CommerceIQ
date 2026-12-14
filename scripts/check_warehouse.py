"""Compare every executive measure against an independent pass over the local CSVs."""

import csv
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.config import ROOT, Settings
from backend.app.database.connection import connect
from pipelines.extract import SOURCES, digest
from pipelines.validate import write_report


def source_rows(conn, name):
    path = ROOT / Settings().raw_dir / SOURCES[name].filename
    run, expected = conn.execute(
        "SELECT run_id, sha256 FROM control.sources WHERE source=%s ORDER BY staged_at DESC LIMIT 1",
        (name,),
    ).fetchone()
    if digest(path) != expected:
        raise RuntimeError(f"{name} has changed. Run ingestion before comparing.")
    rejected = {
        row[0]
        for row in conn.execute(
            "SELECT record_no FROM control.rejections WHERE source=%s AND run_id=%s",
            (name, run),
        )
    }
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for number, row in enumerate(csv.DictReader(stream), 1):
            if number not in rejected:
                yield row


def ratio(numerator, denominator, factor=1):
    return Decimal(numerator) * factor / denominator if denominator else None


def raw_overview(conn):
    identities = {
        r["customer_id"]: r["customer_unique_id"]
        for r in source_rows(conn, "customers")
    }
    total = canceled = timed = on_time = 0
    buyers = Counter()
    delivered = set()
    for order in source_rows(conn, "orders"):
        total += 1
        canceled += order["order_status"] == "canceled"
        if order["order_status"] != "delivered":
            continue
        delivered.add(order["order_id"])
        buyers[identities[order["customer_id"]]] += 1
        if (
            order["order_delivered_customer_date"]
            and order["order_estimated_delivery_date"]
        ):
            purchase, actual, estimated = (
                datetime.fromisoformat(order[key])
                for key in (
                    "order_purchase_timestamp",
                    "order_delivered_customer_date",
                    "order_estimated_delivery_date",
                )
            )
            if min(actual, estimated) >= purchase:
                timed += 1
                on_time += actual.date() <= estimated.date()
    priced, paid = set(), set()
    gmv = freight = payments = Decimal(0)
    for item in source_rows(conn, "items"):
        if item["order_id"] in delivered:
            priced.add(item["order_id"])
            gmv += Decimal(item["price"])
            freight += Decimal(item["freight_value"])
    for p in source_rows(conn, "payments"):
        if p["order_id"] in delivered:
            paid.add(p["order_id"])
            payments += Decimal(p["payment_value"])
    scores = defaultdict(list)
    for review in source_rows(conn, "reviews"):
        if review["order_id"] in delivered:
            scores[review["order_id"]].append(int(review["review_score"]))
    return {
        "total_orders": total,
        "delivered_orders": len(delivered),
        "priced_orders": len(priced),
        "paid_orders": len(paid),
        "timed_orders": timed,
        "rated_orders": len(scores),
        "unique_customers": len(buyers),
        "gmv_brl": gmv if priced else None,
        "freight_brl": freight if priced else None,
        "payment_brl": payments if paid else None,
        "aov_brl": ratio(gmv, len(priced)),
        "cancellation_pct": ratio(canceled, total, 100),
        "on_time_pct": ratio(on_time, timed, 100),
        "repeat_pct": ratio(sum(n >= 2 for n in buyers.values()), len(buyers), 100),
        "average_review": ratio(
            sum(ratio(sum(v), len(v)) for v in scores.values()), len(scores)
        ),
    }


def verify(conn):
    failures = conn.execute(
        (ROOT / "sql/data_quality/warehouse.sql").read_text(encoding="utf-8")
    ).fetchall()
    if failures:
        raise ValueError(f"Warehouse invariant failures: {failures}")
    statement = conn.execute("SELECT * FROM warehouse.overview")
    sql = dict(
        zip(
            (col.name for col in statement.description),
            statement.fetchone(),
            strict=True,
        )
    )
    raw = raw_overview(conn)
    if sql.keys() != raw.keys():
        raise ValueError("Metric contract mismatch")
    results = {}
    for name, actual in sql.items():
        expected = raw[name]
        tolerance = (
            Decimal("1e-10")
            if name.endswith("_pct") or name in ("aov_brl", "average_review")
            else 0
        )
        if actual != expected and (
            actual is None or expected is None or abs(actual - expected) > tolerance
        ):
            raise ValueError(
                f"Reconciliation failed for {name}: {actual} vs {expected}"
            )
        results[name] = {"sql": str(actual), "python": str(expected)}
    run_id = conn.execute(
        "SELECT run_id FROM warehouse.refresh_history ORDER BY refreshed_at DESC LIMIT 1"
    ).fetchone()[0]
    return {
        "snapshot": str(run_id),
        "verified_at": datetime.now(UTC).isoformat(),
        "status": "passed",
        "metrics": results,
    }


if __name__ == "__main__":
    with connect() as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        report = verify(conn)
    write_report(report, ROOT / "reports/warehouse_checks.json")
    print("Warehouse checks passed", len(report["metrics"]), "measures")
