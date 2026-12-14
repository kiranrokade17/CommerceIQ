-- How many active buyers were first observed each month?
-- Deduplicates month and identity pairs before separating first from subsequent months.
-- First observed may be later than the buyer’s actual first purchase.
WITH activity AS (
    SELECT DISTINCT month_start, customer_unique_id FROM warehouse.delivered
)
SELECT month_start, count(*) AS active,
       count(*) FILTER (WHERE month_start=cohort_month) AS first_observed,
       count(*) FILTER (WHERE month_start>cohort_month) AS returning
FROM activity JOIN warehouse.customer_value USING (customer_unique_id)
GROUP BY month_start ORDER BY month_start;
