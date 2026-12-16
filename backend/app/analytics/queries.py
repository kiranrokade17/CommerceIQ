"""SQL fragments built over the same scoped order, delivered order and line relations."""

SUMMARY = """
SELECT (SELECT count(*) FROM scoped) AS orders,
       (SELECT 100*avg((status='canceled')::int) FROM scoped) AS cancellation_pct,
       count(*) AS delivered,count(gmv) AS priced,count(paid) AS paid_orders,
       count(DISTINCT customer_unique_id) AS customers,
       (SELECT 100*avg((orders>=2)::int) FROM (
           SELECT count(*) AS orders FROM delivered GROUP BY customer_unique_id
       ) buyers) AS repeat_pct,
       sum(gmv) AS gmv,sum(paid) AS payment,sum(shipping) AS freight,avg(gmv) AS aov,
       sum(units) AS units,count(rating) AS rated,avg(rating) AS rating,
       100*avg((rating<=2)::int) AS low_pct,100*count(rating)::numeric/nullif(count(*),0) AS
        coverage_pct,
       count(signed_delay_days) AS timed,count(*) FILTER(WHERE signed_delay_days>0) AS late,
       100*avg((signed_delay_days<=0)::int) AS on_time_pct,
       100*avg((signed_delay_days>0)::int) AS late_pct,
       avg(duration_days) AS days,percentile_cont(0.5) WITHIN GROUP (ORDER BY duration_days)
        AS median_days,
       avg(signed_delay_days) FILTER(WHERE signed_delay_days>0) AS delay_days,
       avg(approval_hours) AS approval_hours,avg(dispatch_hours) AS dispatch_hours,
       max(purchase_date)+1 AS reference_date
FROM delivered
"""

TREND = """
SELECT date_trunc(%(grain)s,purchase_date::timestamp)::date AS period,
       count(*) AS orders,count(*) FILTER(WHERE status='delivered') AS delivered,
       sum(gmv) FILTER(WHERE status='delivered') AS gmv,
       sum(paid) FILTER(WHERE status='delivered') AS payment,
       sum(shipping) FILTER(WHERE status='delivered') AS freight,
       count(DISTINCT customer_unique_id) FILTER(WHERE status='delivered') AS customers,
       avg(gmv) FILTER(WHERE status='delivered') AS aov,
       avg(rating) FILTER(WHERE status='delivered') AS rating,
       sum(units) FILTER(WHERE status='delivered') AS units,
       100*avg((rating<=2)::int) FILTER(WHERE status='delivered') AS low_pct,
       100*avg((signed_delay_days<=0)::int) AS on_time_pct,
       avg(duration_days) AS days, count(*) FILTER(WHERE signed_delay_days>0) AS late,
       100*avg((status='canceled')::int) AS cancellation_pct
FROM scoped GROUP BY 1 ORDER BY 1
"""

STATES = """
SELECT customer_state AS state,count(*) AS orders,count(*) FILTER(WHERE status='delivered')
        AS delivered,
       sum(gmv) FILTER(WHERE status='delivered') AS gmv,
       avg(gmv) FILTER(WHERE status='delivered') AS aov,
       count(DISTINCT customer_unique_id) FILTER(WHERE status='delivered') AS customers,
       avg(rating) FILTER(WHERE status='delivered') AS rating,
       count(signed_delay_days) AS timed,100*avg((signed_delay_days<=0)::int) AS on_time_pct,
       avg(duration_days) AS days,avg(signed_delay_days) FILTER(WHERE signed_delay_days>0) AS
        delay_days,
       count(*) FILTER(WHERE signed_delay_days>0) AS late
FROM scoped GROUP BY customer_state
"""


def performance(entity: str) -> str:
    group = {
        "products": "product_id,category",
        "categories": "category_key,category",
        "sellers": "seller_id",
    }[entity]
    base = f"""
    WITH links AS (
        SELECT {group},order_id,status,customer_state,rating,signed_delay_days,duration_days,
               sum(price) AS amount,sum(freight) AS charges,count(*) AS quantity
        FROM lines GROUP BY {group},order_id,status,customer_state,rating,
                            signed_delay_days,duration_days
    ), totals AS (
        SELECT {group},count(*) AS orders,count(*) FILTER(WHERE status='delivered') AS delivered,
               sum(quantity) FILTER(WHERE status='delivered') AS units,
               sum(amount) FILTER(WHERE status='delivered') AS gmv,
               100*sum(charges) FILTER(WHERE status='delivered')/
                 nullif(sum(amount) FILTER(WHERE status='delivered'),0) AS freight_pct,
               count(DISTINCT customer_state) FILTER(WHERE status='delivered') AS states,
               100*avg((status='canceled')::int) AS cancellation_pct,
               count(rating) FILTER(WHERE status='delivered') AS rated,
               avg(rating) FILTER(WHERE status='delivered') AS rating,
               100*avg((rating<=2)::int) FILTER(WHERE status='delivered') AS low_pct,
               count(signed_delay_days) AS timed,avg(duration_days) AS days,
               100*avg((signed_delay_days<=0)::int) AS on_time_pct,
               count(*) FILTER(WHERE signed_delay_days>0) AS late,
               avg(signed_delay_days) FILTER(WHERE signed_delay_days>0) AS delay_days
        FROM links GROUP BY {group}
    )
    """
    if entity == "sellers":
        return (
            base
            + """
        SELECT t.*,s.state AS origin,100*gmv/nullif(sum(gmv) OVER (),0) AS share_pct,
          CASE WHEN orders>=50 AND timed>=30 AND rated>=20 THEN
            (%(service_weight)s * on_time_pct + %(rating_weight)s * (rating-1)*25
             + %(completion_weight)s*(100-cancellation_pct))/100 END AS score
        FROM totals t JOIN warehouse.dim_sellers s USING(seller_id)
        """
        )
    key = "product_id" if entity == "products" else "category_key"
    return (
        base
        + f"""
        , ranked AS (
            SELECT *,100*gmv/nullif(sum(gmv) OVER (),0) AS share_pct,
                   100*sum(gmv) OVER (ORDER BY gmv DESC NULLS LAST,{key})/
                      nullif(sum(gmv) OVER (),0) AS cumulative_pct
            FROM totals
        )
        SELECT *,CASE WHEN gmv IS NULL THEN NULL WHEN cumulative_pct-share_pct<80 THEN 'A'
                      WHEN cumulative_pct-share_pct<95 THEN 'B' ELSE 'C' END AS abc
        FROM ranked
    """
    )


CUSTOMERS = """
WITH buyers AS (
    SELECT customer_unique_id AS buyer_id,max(purchase_date) AS last_purchase,
           count(*) AS frequency,sum(gmv) AS monetary,
           (array_agg(customer_state ORDER BY purchased_at DESC, order_id DESC))[1] AS state
    FROM delivered GROUP BY customer_unique_id
), scored AS (
    SELECT *,max(last_purchase) OVER ()+1-last_purchase AS recency,
           percent_rank() OVER (ORDER BY monetary) AS percentile
    FROM buyers
)
SELECT buyer_id,last_purchase,frequency,monetary,state,recency,
    CASE WHEN recency<=90 AND frequency>=3 AND percentile>=0.8 THEN 'Champions'
         WHEN recency<=180 AND frequency>=2 THEN 'Loyal'
         WHEN recency<=30 THEN 'New'
         WHEN recency<=90 THEN 'Potential loyalists'
         WHEN recency<=180 OR frequency>=2 THEN 'At risk'
         ELSE 'Hibernating' END AS segment
FROM scored
"""

COHORT = """
WITH activity AS (
    SELECT DISTINCT customer_unique_id,month_start,
        min(month_start) OVER (PARTITION BY customer_unique_id) AS cohort
    FROM delivered
)
SELECT cohort,month_start,count(*) AS active
FROM activity GROUP BY cohort,month_start ORDER BY 1,2
"""

PAYMENTS = """
SELECT method,count(*) AS transactions,count(DISTINCT order_id) AS orders,sum(amount) AS amount
FROM warehouse.fact_payments JOIN delivered USING(order_id) GROUP BY method ORDER BY amount DESC
"""

SECTIONS = {
    "states": STATES + " ORDER BY gmv DESC NULLS LAST,state",
    "categories": performance("categories") + " ORDER BY gmv DESC NULLS LAST,category_key",
    "leaders": performance("sellers") + " ORDER BY gmv DESC NULLS LAST,seller_id LIMIT 8",
    "statuses": """SELECT status,count(*) AS orders FROM scoped GROUP BY status
                   ORDER BY orders DESC,status""",
    "payments": PAYMENTS,
    "installments": """SELECT installments,count(*) AS transactions,sum(amount) AS amount
        FROM warehouse.fact_payments JOIN delivered USING(order_id)
        WHERE method='credit_card' GROUP BY installments ORDER BY installments""",
    "weekday": """SELECT extract(isodow FROM purchase_date) AS weekday,count(*) AS orders,
             sum(gmv) AS gmv,avg(gmv) AS aov FROM delivered GROUP BY 1 ORDER BY 1""",
    "season": """WITH periods AS (
        SELECT m.month_start, sum(d.gmv) AS amount
        FROM warehouse.monthly m JOIN delivered d USING(month_start)
        WHERE m.comparable AND m.month_start >= %(start)s
          AND m.month_start + interval '1 month - 1 day' <= %(end)s
        GROUP BY m.month_start
    )
    SELECT extract(month FROM month_start) AS month, count(*) AS periods,avg(amount) AS gmv
    FROM periods GROUP BY 1 ORDER BY 1""",
    "segments": f"""SELECT segment,count(*) AS customers,sum(monetary) AS gmv,
         avg(recency) AS recency,avg(frequency) AS frequency
         FROM ({CUSTOMERS}) c GROUP BY segment ORDER BY customers DESC""",
    "cohorts": COHORT,
    "gaps": """SELECT count(gap) AS intervals,avg(gap) AS days,
             percentile_cont(0.5) WITHIN GROUP (ORDER BY gap) AS median_days FROM (
             SELECT purchase_date-lag(purchase_date) OVER (
               PARTITION BY customer_unique_id ORDER BY purchased_at,order_id) AS gap FROM delivered
             ) pairs""",
    "abc": f"""SELECT abc,count(*) AS products,sum(gmv) AS gmv,sum(share_pct) AS share_pct
           FROM ({performance("products")}) p WHERE abc IS NOT NULL GROUP BY abc ORDER BY abc""",
    "prices": """SELECT CASE WHEN price<25 THEN 'Under 25' WHEN price<50 THEN '25–49'
        WHEN price<100 THEN '50–99' WHEN price<200 THEN '100–199' WHEN price<500 THEN '200–499'
        ELSE '500+' END AS band,count(*) AS units FROM lines WHERE status='delivered'
        GROUP BY 1 ORDER BY min(price)""",
    "volume": """SELECT CASE WHEN length_cm::bigint*width_cm*height_cm<1000 THEN 'Under 1 L'
        WHEN length_cm::bigint*width_cm*height_cm<5000 THEN '1 to <5 L'
        WHEN length_cm::bigint*width_cm*height_cm<20000 THEN '5 to <20 L'
        ELSE '20+ L' END AS band,count(*) AS orders,avg(duration_days) AS days
        FROM lines WHERE item_count=1 AND duration_days IS NOT NULL AND
        length_cm>0 AND height_cm>0 AND width_cm>0 GROUP BY 1
        ORDER BY min(length_cm::bigint*width_cm*height_cm)""",
    "origin": """SELECT s.state,count(DISTINCT l.seller_id) AS sellers,sum(l.price) AS gmv
        FROM lines l JOIN warehouse.dim_sellers s USING(seller_id)
        WHERE status='delivered' GROUP BY s.state ORDER BY gmv DESC""",
    "freight": """SELECT CASE WHEN shipping<10 THEN 'Under 10' WHEN shipping<20 THEN '10–19'
           WHEN shipping<30 THEN '20–29' WHEN shipping<50 THEN '30–49' ELSE '50+' END AS band,
           count(*) AS orders FROM delivered WHERE shipping IS NOT NULL GROUP BY 1 ORDER BY
        min(shipping)""",
    "timing": """SELECT CASE WHEN signed_delay_days<0 THEN 'Early' WHEN signed_delay_days=0
        THEN 'On date'
        WHEN signed_delay_days<=3 THEN '1–3 days late' ELSE '4+ days late' END AS timing,
        count(*) AS orders,count(rating) AS rated,avg(rating) AS rating,
        100*avg((rating<=2)::int) AS low_pct FROM delivered WHERE signed_delay_days IS NOT NULL
        GROUP BY 1 ORDER BY min(signed_delay_days)""",
    "scores": """SELECT score,count(*) AS reviews,100*avg(has_comment::int) AS comment_pct
        FROM warehouse.fact_reviews JOIN delivered USING(order_id) GROUP BY score ORDER BY
        score DESC""",
    "seller_quality": f"""SELECT count(*) AS sellers,count(score) AS eligible,avg(score) AS score,
          count(*) FILTER(WHERE score>=90) AS strong FROM ({performance("sellers")}) s""",
}

PAGES = {
    "overview": ["states", "categories", "leaders", "statuses"],
    "sales": ["categories", "states", "payments", "installments", "weekday", "season"],
    "customers": ["segments", "cohorts", "states", "gaps"],
    "products": ["categories", "abc", "prices", "volume"],
    "sellers": ["leaders", "origin", "seller_quality"],
    "delivery": ["states", "categories", "freight", "timing"],
    "geography": ["states", "origin"],
    "reviews": ["scores", "timing", "categories"],
}
