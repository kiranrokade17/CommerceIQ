-- Which months support sales comparisons?
-- Joins a calendar spine to monthly purchases and counts active delivered days.
-- A missing sales day suppresses comparison. Coverage does not prove that the source is complete.
SELECT month_start, active_days, total_orders, delivered_orders, gmv_brl, comparable
FROM warehouse.monthly ORDER BY month_start;
