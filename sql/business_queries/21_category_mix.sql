-- Which categories contribute most to delivered GMV?
-- Adds only lines belonging to each category and ranks by merchandise value.
-- GMV shares are additive. An order can include multiple categories.
SELECT category_key, category, count(*) AS linked_orders, sum(merchandise) AS gmv_brl,
       round(100*sum(merchandise)/nullif(sum(sum(merchandise)) OVER (),0),2) AS gmv_pct,
       dense_rank() OVER (ORDER BY sum(merchandise) DESC) AS gmv_rank
FROM warehouse.category_orders WHERE status='delivered'
GROUP BY category_key, category ORDER BY gmv_rank, category_key;
