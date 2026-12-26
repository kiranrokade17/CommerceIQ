"""Publish a new, reconciled set of BI extracts in its own directory."""

import csv
import json
import sys
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from backend.app.database.connection import connect


def export():
    folder = (
        root / "reports" / "powerbi" / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    )
    folder.mkdir(parents=True)
    with connect() as c:
        c.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        counts = {}
        for name in ("calendar", "orders", "items", "buyers", "sellers", "payments"):
            path = folder / (name + ".csv")
            with (
                c.cursor() as cur,
                path.open("wb") as out,
                cur.copy(
                    f"COPY (SELECT * FROM bi.{name}) TO STDOUT CSV HEADER"
                ) as data,
            ):
                for block in data:
                    out.write(block)
            with path.open(encoding="utf-8", newline="") as file:
                rows = csv.DictReader(file)
                counts[name] = sum(1 for _ in rows)
            expected = c.execute(f"SELECT count(*) FROM bi.{name}").fetchone()[0]
            if expected != counts[name] or not expected:
                raise ValueError(name)
        with (folder / "orders.csv").open(encoding="utf-8", newline="") as file:
            gmv = sum(
                Decimal(r["merchandise"] or 0)
                for r in csv.DictReader(file)
                if r["status"] == "delivered"
            )
        if gmv != c.execute("SELECT gmv_brl FROM warehouse.overview").fetchone()[0]:
            raise ValueError("GMV")
        (folder / "SUCCESS.json").write_text(
            json.dumps({"counts": counts, "gmv": str(gmv)}, indent=2)
        )
        print(folder, counts, gmv)


if __name__ == "__main__":
    export()
