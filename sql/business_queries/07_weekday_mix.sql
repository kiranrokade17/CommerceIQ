-- How does typical delivered volume vary by weekday?
-- Averages daily purchase counts inside comparable months to control for the number of weekdays.
-- Monday is 1. Compare daily means alongside the number of observed days.
WITH daily AS (
    SELECT purchase_date, count(*) AS volume, sum(merchandise) AS gmv
    FROM warehouse.delivered JOIN warehouse.monthly USING (month_start)
    WHERE comparable GROUP BY purchase_date
)
SELECT extract(isodow FROM purchase_date) AS weekday, count(*) AS days,
       round(avg(volume),1) AS orders_per_day, round(avg(gmv),2) AS gmv_per_day_brl
FROM daily GROUP BY 1 ORDER BY 1;
