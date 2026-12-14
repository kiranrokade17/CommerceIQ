"""A deliberately many-to-many example confined to the temporary test database."""

from decimal import Decimal

from test_pipeline import modify

from backend.app.config import ROOT
from pipelines.orchestrator import ingest
from pipelines.validate import validate


def test_order_grain_and_coverage(isolated_database, sample):
    conn = isolated_database
    modify(
        sample,
        "items",
        {"order_item_id": "2", "price": "18.99", "freight_value": "0"},
        append=True,
    )
    modify(
        sample,
        "payments",
        {"payment_sequential": "2", "payment_value": "42.50"},
        append=True,
    )
    modify(sample, "reviews", {"review_id": "b" * 32, "review_score": "5"}, append=True)
    # A canceled order can have no child rows. A new delivered purchase shares the
    # original buyer, but has a different order-specific customer ID.
    modify(
        sample,
        "orders",
        {"order_id": "c" * 32, "order_status": "canceled"},
        append=True,
    )
    modify(sample, "customers", {"customer_id": "b" * 32}, append=True)
    modify(
        sample,
        "orders",
        {
            "order_id": "d" * 32,
            "customer_id": "b" * 32,
            "order_status": "delivered",
            "order_purchase_timestamp": "2018-05-01 01:00:00",
            "order_delivered_customer_date": "",
            "order_estimated_delivery_date": "",
        },
        append=True,
    )
    modify(
        sample,
        "items",
        {"order_id": "d" * 32, "order_item_id": "1", "price": "10"},
        append=True,
    )
    result = ingest(conn, validate(sample), sample, sample.parent, "full")
    assert result["status"] == "succeeded"
    assert conn.execute(
        """
        SELECT item_count,payment_count,review_count,merchandise,freight,paid,rating
        FROM warehouse.order_metrics WHERE order_id=%s
    """,
        ("a" * 32,),
    ).fetchone() == (2, 2, 2, Decimal("41.49"), Decimal("22.50"), 65, 3)
    assert conn.execute("""
        SELECT total_orders,delivered_orders,unique_customers,repeat_pct,round(cancellation_pct,2),
            gmv_brl,aov_brl,paid_orders,average_review,timed_orders,on_time_pct
        FROM warehouse.overview
    """).fetchone() == (
        3,
        2,
        1,
        100,
        Decimal("33.33"),
        Decimal("51.49"),
        Decimal("25.745"),
        1,
        3,
        1,
        100,
    )
    assert conn.execute("""
        SELECT total_orders,gmv_brl,comparable FROM warehouse.monthly
        WHERE month_start = DATE '2018-04-01'
    """).fetchone() == (0, None, False)
    assert (
        conn.execute("SELECT count(*) FROM warehouse.category_orders").fetchone()[0]
        == 2
    )
    assert (
        conn.execute("SELECT count(*) FROM warehouse.seller_orders").fetchone()[0] == 2
    )
    assert (
        conn.execute(
            "SELECT count(*) FROM warehouse.cohorts WHERE retention_pct IS NOT NULL"
        ).fetchone()[0]
        == 0
    )
    assert (
        conn.execute("SELECT count(*) FROM warehouse.refresh_history").fetchone()[0]
        == 1
    )
    assert (
        conn.execute("SELECT count(*) FROM warehouse.fact_order_items").fetchone()[0]
        == 3
    )
    checks = (ROOT / "sql/data_quality/warehouse.sql").read_text(encoding="utf-8")
    assert conn.execute(checks).fetchall() == []
    # Sparse inputs must also support the catalogue without divide-by-zero or join failures.
    queries = sorted((ROOT / "sql/business_queries").glob("*.sql"))
    assert len(queries) >= 40
    with conn.transaction():
        conn.execute("SET TRANSACTION READ ONLY")
        for query in queries:
            assert conn.execute(query.read_text(encoding="utf-8")).description, (
                query.name
            )
