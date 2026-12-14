-- Which customer states combine high GMV and service gaps?
-- Compares delivered orders using the recorded customer state and eligible delivery sample.
-- Regional differences need context about distance and seller mix.
SELECT customer_state, count(*) AS orders, sum(merchandise) AS gmv_brl,
       round(avg(merchandise),2) AS aov_brl, count(signed_delay_days) AS timed,
       round(100*avg((signed_delay_days<=0)::int),2) AS on_time_pct
FROM warehouse.delivered GROUP BY customer_state ORDER BY gmv_brl DESC;
