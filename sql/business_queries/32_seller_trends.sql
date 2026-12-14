-- Which sellers experienced large month-to-month GMV changes?
-- Compares adjacent comparable months with at least 20 linked delivered orders on each side.
-- Gaps in observed seller activity suppress the comparison.
WITH monthly AS (
    SELECT s.seller_id,s.month_start,sum(s.merchandise) AS gmv_brl
    FROM warehouse.seller_orders s JOIN warehouse.monthly m USING (month_start)
    WHERE s.status='delivered' AND m.comparable
    GROUP BY s.seller_id,s.month_start HAVING count(*)>=20
)
SELECT a.seller_id,a.month_start,b.gmv_brl AS prior_brl,a.gmv_brl,
       a.gmv_brl-b.gmv_brl AS change_brl
FROM monthly a JOIN monthly b ON a.seller_id=b.seller_id
 AND a.month_start=b.month_start+interval '1 month'
ORDER BY abs(a.gmv_brl-b.gmv_brl) DESC LIMIT 30;
