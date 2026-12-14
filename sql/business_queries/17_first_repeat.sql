-- What proportion returned within 90 days of first purchase?
-- ROW_NUMBER identifies first and second delivered orders. Buyers need a full 90-day follow-up inside the comparable period.
-- Only buyers first observed in a comparable month qualify. Earlier unseen history remains possible.
WITH coverage AS MATERIALIZED (SELECT * FROM warehouse.monthly), ordered AS (
    SELECT customer_unique_id, purchase_date,
           row_number() OVER (PARTITION BY customer_unique_id ORDER BY purchased_at,order_id) AS n
    FROM warehouse.delivered
), dates AS (
    SELECT customer_unique_id, min(purchase_date) AS first_day,
           max(purchase_date) FILTER (WHERE n=2) AS second_day
    FROM ordered GROUP BY customer_unique_id
)
SELECT m.month_start, count(*) AS buyers,
       round(100.0*count(*) FILTER (WHERE second_day<=first_day+90)/count(*),3) AS repeat_90d_pct
FROM dates JOIN coverage m ON m.month_start=date_trunc('month',first_day)::date
WHERE m.comparable AND NOT EXISTS (
    SELECT 1 FROM generate_series(date_trunc('month',first_day::timestamp),
           date_trunc('month',(first_day+90)::timestamp), interval '1 month') AS months(dt)
    LEFT JOIN coverage x ON x.month_start=months.dt::date WHERE x.comparable IS NOT TRUE
)
GROUP BY m.month_start ORDER BY m.month_start;
