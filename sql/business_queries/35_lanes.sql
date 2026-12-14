-- Which origin and destination state pairs have longer delivery tails?
-- Compares seller-order links with at least 100 valid durations per route.
-- State pairs approximate routes. A shared order can appear on multiple seller links.
SELECT seller_state,customer_state,count(duration_days) AS timed,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY duration_days) AS median_days,
       percentile_cont(0.9) WITHIN GROUP (ORDER BY duration_days) AS p90_days
FROM warehouse.seller_orders WHERE status='delivered'
GROUP BY seller_state,customer_state HAVING count(duration_days)>=100
ORDER BY p90_days DESC;
