-- Return one row per failed invariant. Any result prevents verification.
WITH summary AS (
    SELECT count(*) AS n, sum(merchandise) AS gmv, sum(paid) AS payments,
           sum(freight) AS shipping, sum(review_count) AS reviews
    FROM warehouse.order_metrics
), checks AS (
    SELECT 'one row per order' AS test, n = (SELECT count(*) FROM clean.orders) AS ok FROM summary
    UNION ALL SELECT 'item rows', (SELECT count(*) FROM warehouse.fact_order_items) = (SELECT count(*) FROM clean.items)
    UNION ALL SELECT 'payment rows', (SELECT count(*) FROM warehouse.fact_payments) = (SELECT count(*) FROM clean.payments)
    UNION ALL SELECT 'review rows', reviews = (SELECT count(*) FROM clean.reviews) FROM summary
    UNION ALL SELECT 'delivery rows', n = (SELECT count(*) FROM warehouse.fact_delivery) FROM summary
    UNION ALL SELECT 'delivery eligibility', NOT EXISTS (
        SELECT FROM warehouse.order_metrics WHERE status <> 'delivered' AND signed_delay_days IS NOT NULL
    )
    UNION ALL SELECT 'customer dimension', (SELECT count(*) FROM warehouse.dim_customers) = (SELECT count(*) FROM clean.customers)
    UNION ALL SELECT 'product dimension', (SELECT count(*) FROM warehouse.dim_products) = (SELECT count(*) FROM clean.products)
    UNION ALL SELECT 'seller dimension', (SELECT count(*) FROM warehouse.dim_sellers) = (SELECT count(*) FROM clean.sellers)
    UNION ALL SELECT 'ZIP observations', (SELECT sum(observations) FROM warehouse.dim_geography) =
        (SELECT sum(observations) FROM clean.geolocation)
    UNION ALL SELECT 'calendar continuity', count(*) = max(calendar_date) - min(calendar_date) + 1 FROM warehouse.dim_date
    UNION ALL SELECT 'item prices', gmv = (SELECT sum(price) FROM clean.items) FROM summary
    UNION ALL SELECT 'freight charges', shipping = (SELECT sum(freight_value) FROM clean.items) FROM summary
    UNION ALL SELECT 'tender amounts', payments = (SELECT sum(payment_value) FROM clean.payments) FROM summary
    UNION ALL SELECT 'seller allocation', (SELECT sum(merchandise) FROM warehouse.seller_orders) = gmv FROM summary
    UNION ALL SELECT 'category allocation', (SELECT sum(merchandise) FROM warehouse.category_orders) = gmv FROM summary
    UNION ALL SELECT 'unique customer aggregation', (SELECT sum(frequency) FROM warehouse.customer_value) =
        (SELECT count(*) FROM warehouse.delivered)
    UNION ALL SELECT 'cohort bounds', NOT EXISTS (
        SELECT FROM warehouse.cohorts WHERE active > members OR age_months<0
        OR (age_months=0 AND active<>members) OR (NOT comparable AND retention_pct IS NOT NULL)
    )
    UNION ALL SELECT 'latest committed load', (SELECT run_id FROM warehouse.refresh_history ORDER BY refreshed_at DESC LIMIT 1)
        = (SELECT run_id FROM control.runs WHERE status='succeeded' ORDER BY finished_at DESC LIMIT 1)
)
SELECT test FROM checks WHERE ok IS NOT TRUE;
