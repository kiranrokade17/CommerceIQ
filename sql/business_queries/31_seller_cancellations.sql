-- Which seller-linked portfolios show high cancellations?
-- Uses all statuses with at least 100 linked orders per seller.
-- Cancellations cannot be attributed to one seller without supporting evidence.
SELECT seller_id, count(*) AS orders, count(*) FILTER (WHERE status='canceled') AS canceled,
       round(100*avg((status='canceled')::int),2) AS cancellation_pct
FROM warehouse.seller_orders GROUP BY seller_id HAVING count(*)>=100
ORDER BY cancellation_pct DESC, orders DESC;
