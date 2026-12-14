-- Are orders early, on the estimated day or overdue?
-- Uses mutually exclusive calendar-day bands with a separate group for unusable comparisons.
-- A delivery on the promised day is on time regardless of hour.
SELECT CASE WHEN signed_delay_days IS NULL THEN 'Unknown'
            WHEN signed_delay_days<0 THEN 'Early' WHEN signed_delay_days=0 THEN 'On date'
            WHEN signed_delay_days<=3 THEN '1-3 days late' ELSE '4+ days late' END AS timing,
       count(*) AS orders,count(rating) AS rated,round(avg(rating),3) AS mean_rating
FROM warehouse.delivered GROUP BY 1 ORDER BY orders DESC;
