-- Which categories have the highest observed cancellation rates?
-- Counts each category once within a linked order and requires at least 100 orders.
-- Orders without item lines cannot be assigned to a category.
SELECT category_key,category,count(*) AS linked_orders,
       count(*) FILTER (WHERE status='canceled') AS canceled,
       round(100*avg((status='canceled')::int),3) AS cancellation_pct
FROM warehouse.category_orders GROUP BY category_key,category
HAVING count(*)>=100 ORDER BY cancellation_pct DESC, linked_orders DESC;
