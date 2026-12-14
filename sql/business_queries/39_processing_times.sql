-- How do approval and dispatch times vary by delivery outcome?
-- Measures hours for ordered timestamp pairs among delivered purchases with known timing.
-- Missing and reversed timestamps lower the eligible samples for each interval.
SELECT signed_delay_days>0 AS late, count(approval_hours) AS approvals,
       round(avg(approval_hours),2) AS approval_hours, count(dispatch_hours) AS dispatches,
       round(avg(dispatch_hours),2) AS dispatch_hours
FROM warehouse.delivered WHERE signed_delay_days IS NOT NULL GROUP BY 1 ORDER BY 1;
