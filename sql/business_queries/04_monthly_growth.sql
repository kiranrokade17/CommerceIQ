-- Where did delivered GMV accelerate or decline?
-- Uses LAG across the unfiltered month spine for adjacent and year-earlier values.
-- Read null growth as an unavailable comparison. A zero baseline also yields null.
WITH periods AS (
    SELECT month_start, comparable, gmv_brl,
           lag(gmv_brl) OVER w AS prior, lag(comparable) OVER w AS prior_ok,
           lag(gmv_brl,12) OVER w AS year_ago, lag(comparable,12) OVER w AS year_ok
    FROM warehouse.monthly WINDOW w AS (ORDER BY month_start)
)
SELECT month_start, gmv_brl,
       CASE WHEN comparable AND prior_ok THEN round(100*(gmv_brl-prior)/nullif(prior,0),2) END AS mom_pct,
       CASE WHEN comparable AND year_ok THEN round(100*(gmv_brl-year_ago)/nullif(year_ago,0),2) END AS yoy_pct
FROM periods ORDER BY month_start;
