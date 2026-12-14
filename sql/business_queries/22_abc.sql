-- How many products account for the first 80% and next 15% of GMV?
-- Assigns ABC bands using cumulative GMV before each product, ordered by value then product ID.
-- Boundary-crossing products stay in the earlier band. This measures contribution, not inventory turnover.
WITH product AS (
    SELECT product_id, sum(price) AS value FROM warehouse.item_details
    WHERE status='delivered' GROUP BY product_id
), ranked AS (
    SELECT value, (sum(value) OVER (ORDER BY value DESC,product_id) - value)
                    /nullif(sum(value) OVER (),0) AS prior_share FROM product
)
SELECT CASE WHEN prior_share<0.80 THEN 'A' WHEN prior_share<0.95 THEN 'B' ELSE 'C' END AS band,
       count(*) AS products, sum(value) AS gmv_brl,
       round(100*sum(value)/nullif(sum(sum(value)) OVER (),0),2) AS gmv_pct
FROM ranked GROUP BY 1 ORDER BY 1;
