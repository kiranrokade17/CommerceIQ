from ..analytics.service import rows


def pipeline(conn):
    return rows(
        conn,
        """SELECT r.run_id,r.mode,r.status,r.started_at,r.finished_at,
        round(r.duration_seconds::numeric,3) AS seconds,count(s.source) AS sources,
        sum(s.total) AS input_rows,sum(s.rejected) AS rejected
        FROM control.runs r LEFT JOIN control.sources s USING(run_id)
        GROUP BY r.run_id ORDER BY started_at DESC LIMIT 50""",
    )


def quality(conn):
    files = rows(
        conn,
        """SELECT DISTINCT ON(source) source,total,accepted,rejected,clean_rows,
         round(100.0*accepted/nullif(total,0),3) AS accepted_pct,staged_at
         FROM control.sources ORDER BY source,staged_at DESC""",
    )
    checks = rows(
        conn,
        """SELECT count(*) AS orders,
       count(*)-count(distinct order_id) AS duplicate_orders,
       count(*) FILTER(WHERE status='delivered' AND paid IS NULL) AS delivered_missing_payment,
       count(*) FILTER(WHERE status='delivered' AND signed_delay_days IS NULL) AS missing_timing,
       count(*) FILTER(WHERE status='delivered' AND rating IS NULL) AS missing_rating,
       (SELECT count(*) FROM clean.orders)-count(*) AS order_gap,
       (SELECT count(*) FROM warehouse.fact_order_items i LEFT JOIN warehouse.fact_orders o
       USING(order_id) WHERE o.order_id IS NULL) AS orphan_items
       FROM warehouse.order_metrics""",
    )[0]
    return {"files": files, "checks": checks}
