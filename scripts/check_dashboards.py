"""Exercise the production API in-process against the latest read-only local snapshot."""

import csv
import io
import sys
from decimal import Decimal
from pathlib import Path
from time import perf_counter

from fastapi.testclient import TestClient

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), str(root / "backend")]

from app.database.connection import connect
from app.main import app

from pipelines.validate import write_report


def same(actual, expected, label):
    if actual == expected:
        return
    if (
        actual is None
        or expected is None
        or abs(Decimal(str(actual)) - Decimal(str(expected))) > Decimal("1e-8")
    ):
        raise ValueError(f"{label}: {actual} differs from {expected}")


def verify():
    with TestClient(app) as client, connect() as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        times = {}

        def request(path, params=None):
            t = perf_counter()
            response = client.get("/api/v1/" + path, params=params)
            response.raise_for_status()
            times.setdefault(path, []).append(round(1000 * (perf_counter() - t), 2))
            return response

        meta = request("filters").json()
        report = request("overview").json()
        expected = conn.execute("SELECT * FROM warehouse.overview")
        overview = dict(
            zip(
                [c.name for c in expected.description], expected.fetchone(), strict=True
            )
        )
        aliases = {
            "total_orders": "orders",
            "delivered_orders": "delivered",
            "gmv_brl": "gmv",
            "payment_brl": "payment",
            "freight_brl": "freight",
            "aov_brl": "aov",
            "unique_customers": "customers",
            "priced_orders": "priced",
            "timed_orders": "timed",
            "rated_orders": "rated",
            "average_review": "rating",
        }
        for key, value in overview.items():
            same(report["summary"][aliases.get(key, key)], value, key)

        selection = {
            "start": meta["default_start"],
            "end": meta["default_end"],
            "grain": "week",
        }
        data = request("overview", selection).json()
        summary = data["summary"]
        for path in [
            "sales/trends",
            "customers/segments",
            "products/performance",
            "sellers/performance",
            "geography/performance",
            "reviews/analysis",
            "delivery/performance",
        ]:
            payload = request(path, selection).json()
            if payload["snapshot"] != meta["snapshot"]:
                raise ValueError("Inconsistent snapshot")
            for key, value in summary.items():
                same(payload["summary"][key], value, path + " " + key)
            if path == "sales/trends":
                same(
                    sum(r["gmv"] * r["periods"] for r in payload["sections"]["season"]),
                    summary["gmv"],
                    "Complete month totals",
                )
        sellers = request(
            "tables/sellers", {**selection, "sort": "score", "size": 100}
        ).json()["rows"]
        for seller in sellers:
            eligible = (
                seller["orders"] >= 50
                and seller["timed"] >= 30
                and seller["rated"] >= 20
            )
            expected_score = None
            if eligible:
                expected_score = (
                    seller["on_time_pct"] * 0.4
                    + (seller["rating"] - 1) * 10
                    + (100 - seller["cancellation_pct"]) * 0.2
                )
            same(seller["score"], expected_score, "Seller score")
        missing = "0" * 32
        expected_empty = conn.execute(
            "SELECT count(*) FROM clean.items WHERE product_id=%s", (missing,)
        ).fetchone()[0]
        same(expected_empty, 0, "Absent product")
        empty = request("overview", {**selection, "product": missing}).json()
        same(empty["summary"]["orders"], 0, "Empty orders")
        same(empty["summary"]["gmv"], None, "Empty GMV")
        category = data["sections"]["categories"][0]["category_key"]
        state = data["sections"]["states"][0]["state"]
        method = conn.execute(
            """
            SELECT p.method FROM warehouse.fact_payments p JOIN warehouse.item_details i USING(order_id)
            WHERE i.category_key=%s AND i.customer_state=%s AND i.status='delivered'
              AND i.purchase_date BETWEEN %s AND %s
            GROUP BY p.method ORDER BY count(*) DESC LIMIT 1
        """,
            (category, state, selection["start"], selection["end"]),
        ).fetchone()[0]
        filtered = {
            **selection,
            "category": category,
            "state": state,
            "payment": method,
        }
        sliced = request("overview", filtered).json()
        # Rebuild item eligibility from clean relations without the dashboard SQL.
        row = conn.execute(
            """
           WITH hits AS (
             SELECT o.order_id,o.order_status,sum(i.price) AS items,sum(i.freight_value) AS shipping
             FROM clean.orders o JOIN clean.customers c USING(customer_id)
             JOIN clean.items i USING(order_id) JOIN clean.products p USING(product_id)
             WHERE o.order_purchase_timestamp::date BETWEEN %(start)s AND %(end)s
               AND c.customer_state=%(state)s
               AND coalesce('pt:'||p.product_category_name,'missing')=%(category)s
               AND o.order_id IN (SELECT order_id FROM clean.payments WHERE payment_type=%(payment)s)
             GROUP BY o.order_id,o.order_status
           )
           SELECT count(*),sum(items) FILTER(WHERE order_status='delivered'),
              sum(shipping) FILTER(WHERE order_status='delivered'),
              (SELECT sum(payment_value) FROM clean.payments
                 WHERE order_id IN (SELECT order_id FROM hits WHERE order_status='delivered'))
           FROM hits
        """,
            filtered,
        ).fetchone()
        for field, value in zip(
            ("orders", "gmv", "freight", "payment"), row, strict=True
        ):
            same(sliced["summary"][field], value, field)

        for params, expected_report in [(selection, data), (filtered, sliced)]:
            results = request("tables/orders", {**params, "format": "csv"})
            counts = 0
            amounts = {"gmv": Decimal(0), "shipping": Decimal(0), "paid": Decimal(0)}
            for order in csv.DictReader(
                io.StringIO(results.content.decode("utf-8-sig"))
            ):
                counts += 1
                for field in amounts:
                    amounts[field] += Decimal(order[field] or "0")
            same(counts, expected_report["summary"]["orders"], "CSV rows")
            for field, metric in (
                ("gmv", "gmv"),
                ("shipping", "freight"),
                ("paid", "payment"),
            ):
                same(amounts[field], expected_report["summary"][metric], "CSV " + field)
            same(
                sum(x["gmv"] or 0 for x in expected_report["trend"]),
                amounts["gmv"],
                "trend GMV",
            )
        return {
            "result": "passed",
            "snapshot": meta["snapshot"],
            "baseline_fields": len(overview),
            "seller_scores_checked": len(sellers),
            "empty_result_checked": True,
            "dashboard": selection,
            "filtered": filtered,
            "filtered_orders": row[0],
            "filtered_gmv": str(row[1]),
            "request_ms": times,
        }


if __name__ == "__main__":
    evidence = verify()
    write_report(evidence, root / "reports/dashboard_checks.json")
    print("Dashboard, CSV and database comparisons passed.")
