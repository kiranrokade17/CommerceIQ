-- How often do payment records differ from item prices plus freight?
-- Classifies delivered orders by exact recorded amount agreement and missing child data.
-- Differences warrant data review. They are not verified losses or profit.
WITH comparison AS (
    SELECT CASE WHEN paid IS NULL THEN 'Missing payment'
                WHEN merchandise IS NULL THEN 'Missing items'
                WHEN paid=merchandise+freight THEN 'Equal'
                WHEN paid>merchandise+freight THEN 'Payment higher'
                ELSE 'Payment lower' END AS result,
           paid-merchandise-freight AS difference
    FROM warehouse.delivered
)
SELECT result, count(*) AS orders, sum(difference) AS signed_gap_brl
FROM comparison GROUP BY result ORDER BY orders DESC;
