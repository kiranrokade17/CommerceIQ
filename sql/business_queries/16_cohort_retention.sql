-- Which acquisition cohorts returned over subsequent months?
-- Counts distinct active identities at each observed month offset against the initial cohort size.
-- Month zero is the acquisition month. Null retention signals limited coverage.
SELECT cohort_month, age_months, members, active, comparable, round(retention_pct,3) AS retention_pct
FROM warehouse.cohorts ORDER BY cohort_month, age_months;
