-- Which sellers contribute most to delivered GMV?
-- Groups allocated item prices by seller and counts distinct customer states served.
-- Order counts overlap for multi-seller baskets.
SELECT seller_id, count(*) AS delivered_orders, count(DISTINCT customer_state) AS states_served,
       sum(merchandise) AS gmv_brl, rank() OVER (ORDER BY sum(merchandise) DESC) AS position
FROM warehouse.seller_orders WHERE status='delivered'
GROUP BY seller_id ORDER BY position,seller_id LIMIT 20;
