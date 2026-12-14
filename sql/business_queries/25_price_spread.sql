-- Where are product price ranges widest?
-- Calculates delivered line price percentiles within categories with at least 100 items.
-- A wide interquartile range can reflect differences in product mix.
WITH spread AS (
SELECT category_key, category, count(*) AS items,
       percentile_disc(0.25) WITHIN GROUP (ORDER BY price) AS p25_brl,
       percentile_disc(0.50) WITHIN GROUP (ORDER BY price) AS median_brl,
       percentile_disc(0.75) WITHIN GROUP (ORDER BY price) AS p75_brl
FROM warehouse.item_details WHERE status='delivered'
GROUP BY category_key, category HAVING count(*)>=100
)
SELECT * FROM spread ORDER BY p75_brl-p25_brl DESC;
