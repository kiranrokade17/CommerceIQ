-- How concentrated is delivered spend across customers?
-- Divides descending customer spend into ten similarly sized groups using NTILE.
-- Ties can cross group boundaries. The first bucket contains the highest observed spend.
WITH ranked AS (
    SELECT monetary, ntile(10) OVER (ORDER BY monetary DESC, customer_unique_id) AS decile
    FROM warehouse.customer_value
)
SELECT decile, count(*) AS buyers, sum(monetary) AS gmv_brl,
       round(100*sum(monetary)/nullif(sum(sum(monetary)) OVER (),0),2) AS gmv_pct
FROM ranked GROUP BY decile ORDER BY decile;
