"""Server-defined SQL only. All dimension values are sent as bind parameters."""

from calendar import monthrange
from datetime import date, timedelta

from dateutil.relativedelta import relativedelta
from fastapi import HTTPException

from ..schemas.analytics import Filters, Window


def months(start, end):
    cursor = start.replace(day=1)
    while cursor <= end:
        yield cursor
        cursor += relativedelta(months=1)


def window(f: Filters, bounds: dict) -> Window:
    lo, hi = bounds["start"], bounds["end"]
    start, end = f.start or lo, f.end or hi
    if not lo <= start <= end <= hi:
        raise HTTPException(422, "Choose purchase dates within the historical range.")
    before = start - timedelta(days=1)
    if start.day == 1 and end.day == monthrange(end.year, end.month)[1]:
        prior = start - relativedelta(months=len(list(months(start, end))))
    else:
        prior = before - (end - start)
    complete = all(d in bounds["covered"] for d in months(start, end))
    compare = (
        complete and prior >= lo and all(d in bounds["covered"] for d in months(prior, before))
    )
    return Window(
        start=start,
        end=end,
        prior_start=prior if compare else None,
        prior_end=before if compare else None,
        complete=complete,
    )


def scope(f: Filters, start: date, end: date):
    params = {**f.model_dump(), "start": start, "end": end}
    where = ["m.purchase_date BETWEEN %(start)s AND %(end)s"]
    if f.state:
        where.append("m.customer_state=%(state)s")
    if f.status:
        where.append("m.status=%(status)s")
    if f.payment:
        where.append("""EXISTS (SELECT FROM warehouse.fact_payments t
            WHERE t.order_id=m.order_id AND t.method=%(payment)s)""")
    items = []
    for param, column in (
        ("seller", "i.seller_id"),
        ("category", "p.category_key"),
        ("product", "i.product_id"),
    ):
        if getattr(f, param):
            items.append(f"{column}=%({param})s")
    item_filter = " AND ".join(items) or "TRUE"
    selected = "m.merchandise AS gmv,m.freight AS shipping,m.item_count AS units"
    join = ""
    if items:
        selected = "a.gmv,a.shipping,a.units"
        join = """JOIN (SELECT order_id,sum(price) AS gmv,sum(freight) AS shipping,count(*) AS units
                       FROM matched GROUP BY order_id) a USING(order_id)"""
    query = f"""
        WITH matched AS (
            SELECT i.order_id,i.item_sequence,i.seller_id,i.product_id,i.price,i.freight,
                   p.category_key,p.weight_g,p.length_cm,p.width_cm,p.height_cm,
                   coalesce(c.category_en,c.category_pt,'Uncategorized') AS category
            FROM warehouse.fact_order_items i
            JOIN warehouse.dim_products p USING(product_id)
            JOIN warehouse.dim_product_category c USING(category_key)
            WHERE {item_filter}
        ), scoped AS (
            SELECT m.*, {selected}
            FROM warehouse.order_metrics m {join}
            WHERE {" AND ".join(where)}
        ), delivered AS (
            SELECT * FROM scoped WHERE status='delivered'
        ), lines AS (
            SELECT i.*, s.status,s.month_start,s.purchase_date,s.customer_state,s.rating,
                   s.duration_days,s.signed_delay_days,s.item_count
            FROM matched i JOIN scoped s USING(order_id)
        )
    """
    return query, params
