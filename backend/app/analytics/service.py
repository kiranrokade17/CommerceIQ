"""Serve bounded aggregates from one read-only PostgreSQL snapshot per request."""

import csv
import io
from collections import OrderedDict
from datetime import date, timedelta
from decimal import Decimal
from threading import Lock

from dateutil.relativedelta import relativedelta
from fastapi import HTTPException
from psycopg.rows import dict_row

from ..schemas.analytics import Filters, TableFilters
from .queries import CUSTOMERS, PAGES, SECTIONS, STATES, SUMMARY, TREND, performance
from .scope import months, scope, window

_cache = OrderedDict()
_lock = Lock()


def cached(key, create):
    with _lock:
        if key in _cache:
            _cache.move_to_end(key)
            return _cache[key]
    data = create()
    with _lock:
        _cache[key] = data
        while len(_cache) > 64:
            _cache.popitem(last=False)
    return data


def rows(conn, query, params=None):
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(query, params)
        return [
            {k: float(v) if isinstance(v, Decimal) else v for k, v in row.items()} for row in cur
        ]


def metadata(conn):
    marker = conn.execute("""
        SELECT run_id,refreshed_at FROM warehouse.refresh_history ORDER BY refreshed_at DESC LIMIT 1
    """).fetchone()
    if not marker:
        raise HTTPException(503, "Load a validated dataset to open the dashboards.")
    key = (str(marker[0]), str(marker[1]))

    def create():
        bounds = rows(
            conn,
            "SELECT min(purchase_date) AS start,max(purchase_date) AS end "
            "FROM warehouse.order_metrics",
        )[0]
        if not bounds["start"]:
            raise HTTPException(503, "No purchases in the warehouse.")
        covered = [
            r[0]
            for r in conn.execute(
                "SELECT month_start FROM warehouse.monthly WHERE comparable ORDER BY 1"
            )
        ]
        recent = []
        for month in reversed(covered):
            if recent and recent[-1] - relativedelta(months=1) != month:
                break
            recent.append(month)
            if len(recent) == 6:
                break
        return {
            **bounds,
            "snapshot": key[0],
            "refreshed_at": marker[1],
            "covered": covered,
            "default_start": recent[-1] if recent else bounds["start"],
            "default_end": recent[0] + relativedelta(months=1, days=-1)
            if recent
            else bounds["end"],
            "categories": rows(
                conn,
                """SELECT category_key AS key,
                       coalesce(category_en,category_pt,'Uncategorized') AS label
                          FROM warehouse.dim_product_category ORDER BY label""",
            ),
            "states": [
                r[0]
                for r in conn.execute(
                    "SELECT DISTINCT customer_state FROM warehouse.order_metrics "
                    "WHERE customer_state IS NOT NULL ORDER BY 1"
                )
            ],
            "statuses": [
                r[0]
                for r in conn.execute(
                    "SELECT DISTINCT status FROM warehouse.order_metrics ORDER BY 1"
                )
            ],
            "payments": [
                r[0]
                for r in conn.execute(
                    "SELECT DISTINCT method FROM warehouse.fact_payments ORDER BY 1"
                )
            ],
        }

    return cached(("metadata", key), create)


def periods(data, span, grain, covered):
    by_date = {date.fromisoformat(r["period"]): r for r in data}
    result = []
    cursor = span.start
    if grain == "month":
        cursor = cursor.replace(day=1)
    if grain == "week":
        cursor -= timedelta(days=cursor.weekday())
    step = {"month": relativedelta(months=1), "day": timedelta(days=1), "week": timedelta(days=7)}[
        grain
    ]
    running = 0
    while cursor <= span.end:
        last = cursor + step - timedelta(days=1)
        complete = (
            span.start <= cursor
            and last <= span.end
            and all(m in covered for m in months(cursor, last))
        )
        row = by_date.get(
            cursor, {"period": cursor.isoformat(), "orders": 0, "delivered": 0, "gmv": None}
        )
        running += row["gmv"] or 0
        row.update(complete=complete, cumulative=round(running, 2), growth_pct=None, yoy_pct=None)
        if complete and row["gmv"] is not None:
            for lag, field in ((1, "growth_pct"), (12, "yoy_pct")):
                if lag == 12 and grain != "month":
                    continue
                if len(result) >= lag:
                    base = result[-lag]
                    if base["complete"] and base["gmv"]:
                        row[field] = 100 * (row["gmv"] / base["gmv"] - 1)
        result.append(row)
        width = {"month": 3, "week": 4, "day": 7}[grain]
        trailing = result[-width:]
        row["rolling"] = (
            sum(x["gmv"] for x in trailing) / width
            if len(trailing) == width
            and all(x["complete"] and x["gmv"] is not None for x in trailing)
            else None
        )
        cursor += step
    return result


def report(conn, area: str, f: Filters):
    meta = metadata(conn)
    span = window(f, meta)

    def create():
        cte, params = scope(f, span.start, span.end)
        parts = {
            "summary": SUMMARY,
            "trend": TREND,
            **{name: SECTIONS[name] for name in PAGES[area]},
        }
        # One statement shares scoped order and item sets between all chart aggregates.
        fields = ", ".join(
            f"'{key}',(SELECT coalesce(json_agg(x),'[]'::json) FROM ({sql}) x)"
            for key, sql in parts.items()
        )
        datasets = conn.execute(
            cte + " SELECT json_build_object(" + fields + ")", params
        ).fetchone()[0]
        previous = None
        if span.prior_start:
            prior, values = scope(f, span.prior_start, span.prior_end)
            previous = rows(conn, prior + SUMMARY, values)[0]
            if not previous["orders"]:
                previous = None
        trend = periods(datasets.pop("trend"), span, f.grain, meta["covered"])
        if "cohorts" in datasets:
            datasets["cohorts"] = cohorts(datasets["cohorts"], span, meta["covered"])
        return {
            "snapshot": meta["snapshot"],
            "window": span,
            "summary": datasets.pop("summary")[0],
            "previous": previous,
            "trend": trend,
            "sections": datasets,
        }

    return cached(("report", meta["refreshed_at"], area, f), create)


def cohorts(data, span, covered):
    observed = {(row["cohort"], row["month_start"]): row["active"] for row in data}
    complete = [
        m
        for m in months(span.start, span.end)
        if m in covered and m >= span.start and m + relativedelta(months=1, days=-1) <= span.end
    ]
    output = []
    for first in complete:
        cohort = first.isoformat()
        size = observed.get((cohort, cohort))
        if not size:
            continue
        for current in complete:
            if current < first:
                continue
            active = observed.get((cohort, current.isoformat()), 0)
            output.append(
                {
                    "cohort": cohort,
                    "age": (current.year - first.year) * 12 + current.month - first.month,
                    "active": active,
                    "members": size,
                    "retention_pct": 100 * active / size,
                }
            )
    return output


TABLES = {
    "customers": (CUSTOMERS, "buyer_id", "monetary", "buyer_id segment state"),
    "products": (performance("products"), "product_id", "gmv", "product_id category abc"),
    "sellers": (performance("sellers"), "seller_id", "gmv", "seller_id origin"),
    "categories": (performance("categories"), "category_key", "gmv", "category"),
    "states": (STATES, "state", "gmv", "state"),
    "orders": (
        """SELECT order_id,purchase_date,status,customer_state,
                CASE WHEN status='delivered' THEN units END AS units,
                CASE WHEN status='delivered' THEN gmv END AS gmv,
                CASE WHEN status='delivered' THEN shipping END AS shipping,
                CASE WHEN status='delivered' THEN paid END AS paid,
                duration_days,signed_delay_days,
                CASE WHEN status='delivered' THEN rating END AS rating FROM scoped""",
        "order_id",
        "purchase_date",
        "order_id status customer_state",
    ),
    "reviews": (
        """SELECT order_id,purchase_date,customer_state,signed_delay_days,rating,review_count
                FROM delivered WHERE rating IS NOT NULL""",
        "order_id",
        "purchase_date",
        "order_id customer_state",
    ),
}


def table_query(conn, name: str, f: TableFilters):
    meta = metadata(conn)
    span = window(f, meta)
    cte, params = scope(f, span.start, span.end)
    sql, key, default, search = TABLES[name]
    base = cte + f" SELECT * FROM ({sql}) report_rows"
    if f.search.strip():
        params["term"] = f.search.strip()
        base += (
            " WHERE strpos(lower(concat_ws(' ', "
            + ",".join(search.split())
            + ")),lower(%(term)s))>0"
        )
    fields = [col.name for col in conn.execute(base + " LIMIT 0", params).description]
    column = f.sort or default
    if column not in fields:
        raise HTTPException(422, "Unsupported sort column for this report.")
    order = f" ORDER BY {column} {f.direction} NULLS LAST, {key} ASC"
    return meta, base, params, fields, order


def table(conn, name, f):
    meta, base, params, fields, order = table_query(conn, name, f)
    if f.format == "csv":
        return download(conn, base + order, params, fields)

    def create():
        sql = "SELECT *,count(*) OVER () AS result_count FROM (" + base + ") listed" + order
        params.update(limit=f.size, offset=(f.page - 1) * f.size)
        items = rows(conn, sql + " LIMIT %(limit)s OFFSET %(offset)s", params)
        total = items[0]["result_count"] if items else 0
        if not items and f.page > 1:
            total = conn.execute("SELECT count(*) FROM (" + base + ") q", params).fetchone()[0]
        for item in items:
            item.pop("result_count")
        return {
            "snapshot": meta["snapshot"],
            "total": total,
            "page": f.page,
            "size": f.size,
            "rows": items,
        }

    return cached(("table", meta["refreshed_at"], name, f), create)


def safe_cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def download(conn, query, params, fields):
    # Cap local export memory even if the source grows beyond the Olist snapshot.
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(fields)
    with conn.cursor(name="analytics_export") as cur:
        cur.itersize = 1000
        cur.execute(query + " LIMIT 100001", params)
        for index, row in enumerate(cur):
            if index >= 100000 or stream.tell() > 32_000_000:
                raise HTTPException(413, "Choose a smaller date range to export.")
            writer.writerow([safe_cell(v) for v in row])
    return stream.getvalue().encode("utf-8-sig")
