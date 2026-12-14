-- How does delivery duration vary with recorded item weight?
-- Restricts to delivered single-item orders with usable durations and positive weight.
-- Weight bands describe product mix. Distance and handling can confound comparisons.
WITH singles AS (
    SELECT i.weight_g, m.duration_days FROM warehouse.item_details i
    JOIN warehouse.delivered m USING (order_id)
    WHERE m.item_count=1 AND i.weight_g>0 AND m.duration_days IS NOT NULL
)
SELECT CASE WHEN weight_g<500 THEN 'Under 0.5 kg' WHEN weight_g<2000 THEN '0.5 to under 2 kg'
            WHEN weight_g<10000 THEN '2 to under 10 kg' ELSE '10 kg or more' END AS weight_band,
       count(*) AS orders, percentile_cont(0.5) WITHIN GROUP (ORDER BY duration_days) AS median_days
FROM singles GROUP BY 1 ORDER BY min(weight_g);
