-- When did delivery performance deteriorate?
-- Tracks eligible deliveries by purchase month and reports coverage separately.
-- Do not interpret sparse months as sustained trends.
SELECT d.month_start,m.comparable,count(d.signed_delay_days) AS timed,
       round(100*avg((d.signed_delay_days<=0)::int),2) AS on_time_pct,
       round(avg(d.duration_days),2) AS mean_days
FROM warehouse.delivered d JOIN warehouse.monthly m USING (month_start)
GROUP BY d.month_start,m.comparable ORDER BY d.month_start;
