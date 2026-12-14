-- How common are multi-seller baskets?
-- Aggregates linked sellers to one count per delivered order before comparing ratings and delivery.
-- Different product and region mixes can influence the differences.
WITH seller_count AS (
    SELECT order_id,count(DISTINCT seller_id) AS sellers FROM warehouse.fact_order_items GROUP BY order_id
)
SELECT sellers>1 AS multi_seller, count(*) AS orders, count(rating) AS rated,
       round(avg(rating),2) AS mean_rating, count(signed_delay_days) AS timed,
       round(100*avg((signed_delay_days>0)::int),2) AS late_pct
FROM warehouse.delivered JOIN seller_count USING (order_id)
GROUP BY 1 ORDER BY 1;
