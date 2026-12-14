-- Which product categories have frequent low ratings?
-- Requires at least 100 rated delivered orders and reports the fraction averaging two or less.
-- An order-level rating may reflect other items or delivery.
SELECT category_key,category,count(rating) AS rated,round(avg(rating),3) AS mean_rating,
       round(100*avg((rating<=2)::int),2) AS low_pct
FROM warehouse.category_orders WHERE status='delivered'
GROUP BY category_key,category HAVING count(rating)>=100 ORDER BY low_pct DESC;
