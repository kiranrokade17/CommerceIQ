-- A row per order. Each independent child relation reaches order grain before joining.
CREATE MATERIALIZED VIEW warehouse.order_metrics AS
WITH items AS (
    SELECT order_id, count(*) AS item_count, sum(price) AS merchandise,
           sum(freight) AS freight
    FROM warehouse.fact_order_items GROUP BY order_id
), payments AS (
    SELECT order_id, count(*) AS payment_count, sum(amount) AS paid
    FROM warehouse.fact_payments GROUP BY order_id
), reviews AS (
    SELECT order_id, count(*) AS review_count, avg(score) AS rating
    FROM warehouse.fact_reviews GROUP BY order_id
)
SELECT o.order_id, o.purchase_date, o.purchased_at, o.status, d.month_start, d.week_start,
       c.customer_unique_id, c.state AS customer_state, c.zip_prefix,
       coalesce(i.item_count,0) AS item_count, i.merchandise, i.freight,
       coalesce(p.payment_count,0) AS payment_count, p.paid,
       coalesce(r.review_count,0) AS review_count, r.rating,
       f.duration_days, f.signed_delay_days,
       CASE WHEN f.approved_at >= o.purchased_at
            THEN extract(epoch FROM (f.approved_at - o.purchased_at))/3600 END AS approval_hours,
       CASE WHEN f.carrier_at >= f.approved_at AND f.approved_at >= o.purchased_at
            THEN extract(epoch FROM (f.carrier_at - f.approved_at))/3600 END AS dispatch_hours
FROM warehouse.fact_orders o
JOIN warehouse.dim_date d ON d.calendar_date = o.purchase_date
JOIN warehouse.dim_customers c USING (customer_id)
JOIN warehouse.fact_delivery f USING (order_id)
LEFT JOIN items i USING (order_id)
LEFT JOIN payments p USING (order_id)
LEFT JOIN reviews r USING (order_id);

CREATE UNIQUE INDEX order_metrics_key ON warehouse.order_metrics(order_id);
CREATE INDEX metrics_period ON warehouse.order_metrics(purchase_date);
CREATE INDEX metrics_customer ON warehouse.order_metrics(customer_unique_id, purchased_at);
CREATE INDEX metrics_state ON warehouse.order_metrics(customer_state, purchase_date);
CREATE INDEX metrics_month ON warehouse.order_metrics(month_start, status);

CREATE VIEW warehouse.delivered AS
SELECT * FROM warehouse.order_metrics WHERE status = 'delivered';

CREATE VIEW warehouse.customer_value AS
WITH customers AS (
    SELECT customer_unique_id, min(purchase_date) AS first_purchase,
           max(purchase_date) AS last_purchase, min(month_start) AS cohort_month,
           count(*) AS frequency, sum(merchandise) AS monetary
    FROM warehouse.delivered GROUP BY customer_unique_id
), scores AS (
    SELECT *, max(last_purchase) OVER () + 1 AS reference_date,
           percent_rank() OVER (ORDER BY monetary) AS spend_percentile
    FROM customers
)
SELECT *, reference_date - last_purchase AS recency_days,
       CASE WHEN reference_date - last_purchase <= 90 AND frequency >= 3
                  AND spend_percentile >= 0.8 THEN 'Champions'
            WHEN reference_date - last_purchase <= 180 AND frequency >= 2 THEN 'Loyal'
            WHEN reference_date - last_purchase <= 30 THEN 'New'
            WHEN reference_date - last_purchase <= 90 THEN 'Potential loyalists'
            WHEN reference_date - last_purchase <= 180 OR frequency >= 2 THEN 'At risk'
            ELSE 'Hibernating' END AS segment
FROM scores;

CREATE VIEW warehouse.overview AS
WITH purchasing AS (
    SELECT sum(merchandise) AS gmv_brl, sum(paid) AS payment_brl, sum(freight) AS freight_brl,
           count(*) AS delivered_orders, count(merchandise) AS priced_orders,
           count(paid) AS paid_orders, avg(merchandise) AS aov_brl,
           count(signed_delay_days) AS timed_orders,
           100 * avg((signed_delay_days <= 0)::int) AS on_time_pct,
           count(rating) AS rated_orders, avg(rating) AS average_review
    FROM warehouse.delivered
), customers AS (
    SELECT count(*) AS unique_customers, 100 * avg((frequency >= 2)::int) AS repeat_pct
    FROM warehouse.customer_value
), overall AS (
    SELECT count(*) AS total_orders, 100 * avg((status='canceled')::int) AS cancellation_pct
    FROM warehouse.order_metrics
)
SELECT * FROM overall CROSS JOIN purchasing CROSS JOIN customers;

-- Dates include months without purchases. Coverage is a conservative comparison rule.
CREATE VIEW warehouse.monthly AS
WITH days AS (
    SELECT DISTINCT month_start FROM warehouse.dim_date
), summary AS (
    SELECT month_start, count(*) AS total_orders, count(*) FILTER (WHERE status='delivered') AS delivered_orders,
           count(DISTINCT purchase_date) FILTER (WHERE status='delivered') AS active_days,
           sum(merchandise) FILTER (WHERE status='delivered') AS gmv_brl,
           sum(paid) FILTER (WHERE status='delivered') AS payment_brl,
           avg(merchandise) FILTER (WHERE status='delivered') AS aov_brl
    FROM warehouse.order_metrics GROUP BY month_start
)
SELECT d.month_start, coalesce(s.total_orders,0) AS total_orders,
       coalesce(s.delivered_orders,0) AS delivered_orders,
       coalesce(s.active_days,0) AS active_days, s.gmv_brl, s.payment_brl, s.aov_brl,
       coalesce(s.active_days = (d.month_start + interval '1 month')::date - d.month_start, false)
           AS comparable
FROM days d LEFT JOIN summary s USING (month_start);

CREATE VIEW warehouse.item_details AS
SELECT i.*, m.status, m.purchase_date, m.month_start, m.customer_state,
       m.rating, m.duration_days, m.signed_delay_days, s.state AS seller_state,
       p.category_key, coalesce(c.category_en, c.category_pt, 'Uncategorized') AS category,
       p.weight_g, p.length_cm, p.height_cm, p.width_cm
FROM warehouse.fact_order_items i
JOIN warehouse.order_metrics m USING (order_id)
JOIN warehouse.dim_products p USING (product_id)
JOIN warehouse.dim_product_category c USING (category_key)
JOIN warehouse.dim_sellers s USING (seller_id);

-- Shared orders count once within a seller or category. Item amounts stay allocated.
CREATE VIEW warehouse.seller_orders AS
SELECT seller_id, order_id, status, month_start, customer_state, seller_state, rating,
       signed_delay_days, duration_days, sum(price) AS merchandise, sum(freight) AS freight
FROM warehouse.item_details
GROUP BY seller_id, order_id, status, month_start, customer_state, seller_state, rating,
         signed_delay_days, duration_days;

CREATE VIEW warehouse.category_orders AS
SELECT category_key, category, order_id, status, month_start, rating, signed_delay_days,
       sum(price) AS merchandise, sum(freight) AS freight
FROM warehouse.item_details
GROUP BY category_key, category, order_id, status, month_start, rating, signed_delay_days;

CREATE VIEW warehouse.cohorts AS
WITH activity AS (
    SELECT DISTINCT customer_unique_id, month_start,
           min(month_start) OVER (PARTITION BY customer_unique_id) AS cohort_month
    FROM warehouse.delivered
), sizes AS (
    SELECT cohort_month, count(*) AS members FROM activity
    WHERE month_start=cohort_month GROUP BY cohort_month
), retained AS (
    SELECT cohort_month, month_start, count(*) AS active FROM activity
    GROUP BY cohort_month, month_start
)
SELECT s.cohort_month, m.month_start,
       (extract(year FROM m.month_start)-extract(year FROM s.cohort_month))::int*12
        + extract(month FROM m.month_start)::int - extract(month FROM s.cohort_month)::int AS age_months,
       s.members, coalesce(r.active,0) AS active, m.comparable AND first.comparable AS comparable,
       CASE WHEN m.comparable AND first.comparable
            THEN 100.0 * coalesce(r.active,0) / s.members END AS retention_pct
FROM sizes s JOIN warehouse.monthly m ON m.month_start >= s.cohort_month
JOIN warehouse.monthly first ON first.month_start=s.cohort_month
LEFT JOIN retained r ON r.cohort_month=s.cohort_month AND r.month_start=m.month_start;
