-- Where do freight charges represent the largest share of merchandise?
-- Divides summed freight by summed item prices for categories with 100 or more delivered orders.
-- Use this for pricing investigation. Freight charges cannot measure carrier expenses.
SELECT category_key,category,count(*) AS orders,sum(freight) AS freight_brl,
       round(100*sum(freight)/nullif(sum(merchandise),0),2) AS freight_pct
FROM warehouse.category_orders WHERE status='delivered'
GROUP BY category_key,category HAVING count(*)>=100 ORDER BY freight_pct DESC;
