-- How does daily GMV compare with its trailing week?
-- Builds a complete calendar and requires seven observed sales days per moving average.
-- The running total includes known sales only. Gaps stay visible in daily GMV.
WITH days AS (
    SELECT d.calendar_date, sum(m.merchandise) AS gmv_brl
    FROM warehouse.dim_date d LEFT JOIN warehouse.delivered m ON m.purchase_date=d.calendar_date
    GROUP BY d.calendar_date
)
SELECT calendar_date, gmv_brl,
       sum(gmv_brl) OVER (ORDER BY calendar_date ROWS UNBOUNDED PRECEDING) AS running_brl,
       CASE WHEN count(gmv_brl) OVER w=7 THEN round(avg(gmv_brl) OVER w,2) END AS trailing_7d_brl
FROM days WINDOW w AS (ORDER BY calendar_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)
ORDER BY calendar_date;
