-- Which products lead each category by units sold?
-- Ranks delivered product line counts inside each category with DENSE_RANK.
-- Ties share a rank, so the top three ranks can include more than three products.
WITH leaders AS (
    SELECT category_key, category, product_id, count(*) AS units, sum(price) AS gmv_brl,
           dense_rank() OVER (PARTITION BY category_key ORDER BY count(*) DESC) AS position
    FROM warehouse.item_details WHERE status='delivered' GROUP BY category_key,category,product_id
)
SELECT * FROM leaders WHERE position<=3 ORDER BY category_key, position, product_id;
