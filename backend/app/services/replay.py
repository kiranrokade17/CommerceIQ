"""Advances are serialized and checkpointed in one transaction."""

from fastapi import HTTPException

from ..analytics.service import rows
from ..database.connection import connect


def command(conn, action, size=500, interval=10):
    conn.execute("SELECT pg_advisory_xact_lock_shared(1783286447)")
    conn.execute("SELECT pg_advisory_xact_lock(4780103)")
    current = rows(conn, "SELECT * FROM replay.sessions WHERE state<>'archived' FOR UPDATE")
    if action == "tick" and (not current or current[0]["state"] != "running"):
        return
    latest = conn.execute(
        "SELECT run_id FROM warehouse.refresh_history ORDER BY refreshed_at DESC LIMIT 1"
    ).fetchone()
    if not latest:
        raise HTTPException(409, "Load the warehouse first.")
    if action == "reset":
        conn.execute("UPDATE replay.sessions SET state='archived' WHERE state<>'archived'")
        current = []
    if not current:
        if action not in ("start", "reset"):
            raise HTTPException(409, "Start a replay first.")
        current = rows(
            conn,
            """INSERT INTO replay.sessions(snapshot,state,batch_size)
               VALUES (%s,'paused',%s) RETURNING *""",
            (latest[0], size),
        )
    run = current[0]
    sid = run["id"]
    if run["snapshot"] != latest[0]:
        if action == "tick":
            conn.execute("UPDATE replay.sessions SET state='paused' WHERE id=%s", (sid,))
            return
        raise HTTPException(409, "The warehouse changed. Begin a new replay session.")
    state = run["state"]
    if state == "complete":
        raise HTTPException(409, "Begin a new session to replay again.")
    alert = None
    released = 0
    cutoff, last = run["cutoff"], run["last_order"]
    if action == "tick":
        if not conn.execute(
            "SELECT next_tick<=clock_timestamp() FROM replay.sessions WHERE id=%s", (sid,)
        ).fetchone()[0]:
            return
        size = run["batch_size"]
        batch = conn.execute(
            """SELECT purchased_at,order_id FROM warehouse.fact_orders
            WHERE (purchased_at,order_id)>(coalesce(%s::timestamp,'-infinity'),coalesce(%s,''))
            ORDER BY purchased_at,order_id LIMIT %s""",
            (cutoff, last, size + 1),
        ).fetchall()
        if batch:
            actual = batch[:size]
            cutoff, last = actual[-1]
            released = len(actual)
            conn.execute(
                """INSERT INTO replay.purchases(session_id,order_id,purchased_at)
               SELECT %s,unnest(%s::text[]),unnest(%s::timestamp[])""",
                (sid, [b[1] for b in actual], [b[0] for b in actual]),
            )
            # Only finished days can trigger a volume alert. Include zero-volume calendar days.
            peaks = conn.execute(
                """WITH dates AS (
                SELECT generate_series(%s::date-28,%s::date-1,'1 day')::date AS day
            ), totals AS (
                SELECT day,count(p.order_id) AS n FROM dates LEFT JOIN replay.purchases p
                ON p.session_id=%s AND p.purchased_at::date=day GROUP BY day
            ), stats AS (
                SELECT day,n,avg(n) OVER prior AS mean,stddev_pop(n) OVER prior AS sd FROM totals
                WINDOW prior AS (ORDER BY day ROWS BETWEEN 28 PRECEDING AND 1 PRECEDING)
            ) SELECT day,n,round(mean,1) FROM stats WHERE day>=%s::date AND mean>=10
            AND n>mean+3*sd ORDER BY n-mean DESC LIMIT 1""",
                (run["cutoff"] or actual[0][0], cutoff, sid, run["cutoff"] or actual[0][0]),
            ).fetchone()
            if peaks:
                alert = (
                    f"Volume spike on {peaks[0]}: {peaks[1]} orders vs {peaks[2]} prior daily mean"
                )
        if len(batch) <= size:
            state = "complete"
            cutoff = conn.execute(
                """SELECT greatest(%s,max(delivered_at),max(approved_at),
                max(carrier_at),(SELECT max(answered_at) FROM warehouse.fact_reviews))
                FROM warehouse.fact_delivery""",
                (cutoff,),
            ).fetchone()[0]
    else:
        if action != "start":
            size = run["batch_size"]
        state = "running" if action in ("start", "resume") else "paused"
    conn.execute(
        """UPDATE replay.sessions SET state=%s,batch_size=%s,cutoff=%s,last_order=%s,
       next_tick=clock_timestamp()+make_interval(secs=>%s) WHERE id=%s""",
        (state, size, cutoff, last, interval if action == "tick" else 0, sid),
    )
    conn.execute(
        """INSERT INTO replay.events(session_id,action,released,cutoff,alert)
        VALUES (%s,%s,%s,%s,%s)""",
        (sid, action, released, cutoff, alert),
    )
    return {"state": state, "released": released, "session": sid}


def tick(interval):
    with connect() as conn:
        command(conn, "tick", interval=interval)


def status(conn):
    active = rows(
        conn,
        """SELECT id,state,batch_size,cutoff,
        snapshot<>(SELECT run_id FROM warehouse.refresh_history ORDER BY refreshed_at DESC LIMIT 1)
        AS stale FROM replay.sessions WHERE state<>'archived'""",
    )
    if not active:
        return {"state": "idle", "events": [], "totals": {}}
    run = active[0]
    totals = rows(
        conn,
        """SELECT count(*) AS orders,count(delivered_at) AS delivered,
        (SELECT count(*) FROM replay.items) AS items,
        (SELECT sum(amount) FROM replay.payments) AS approved_payments,
        (SELECT count(*) FROM replay.reviews) AS reviews,
        (SELECT avg(score) FROM replay.reviews) AS rating FROM replay.visible""",
    )[0]
    events = rows(
        conn,
        """SELECT recorded,action,released,cutoff,alert FROM replay.events
        WHERE session_id=%s ORDER BY id DESC LIMIT 30""",
        (run["id"],),
    )
    return {**run, "totals": totals, "events": events}
