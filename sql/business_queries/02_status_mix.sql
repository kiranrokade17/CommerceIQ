-- How much of order volume reaches each status?
-- Counts every order once and divides by the full order count.
-- A non-delivered status is not necessarily a cancellation.
SELECT status, count(*) AS orders,
       round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS order_pct
FROM warehouse.order_metrics GROUP BY status ORDER BY orders DESC;
