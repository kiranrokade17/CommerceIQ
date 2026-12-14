-- How many products had little or no delivered demand?
-- Left joins all products to delivered line counts to retain products with no qualifying items.
-- Low observed demand may reflect limited exposure. Stock information is unavailable.
WITH volume AS (
    SELECT product_id, count(*) AS units FROM warehouse.item_details
    WHERE status='delivered' GROUP BY product_id
)
SELECT CASE WHEN units IS NULL THEN 'None' WHEN units=1 THEN 'One' ELSE 'Multiple' END AS demand,
       count(*) AS products FROM warehouse.dim_products LEFT JOIN volume USING (product_id)
GROUP BY 1 ORDER BY products DESC;
