-- How long do deliveries take and how far do late orders miss the estimate?
-- Uses elapsed days for duration and signed calendar days for promise comparisons.
-- Mean delay is conditional on being late and excludes on-time orders.
SELECT count(duration_days) AS durations, round(avg(duration_days),2) AS mean_days,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY duration_days) AS median_days,
       count(signed_delay_days) AS timed, count(*) FILTER (WHERE signed_delay_days>0) AS late,
       round(100*avg((signed_delay_days>0)::int),2) AS late_pct,
       round(avg(signed_delay_days) FILTER (WHERE signed_delay_days>0),2) AS mean_days_late
FROM warehouse.delivered;
