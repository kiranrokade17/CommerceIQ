-- How long elapses between qualifying purchases?
-- LEAD selects the next delivered purchase for the same customer with order ID as a stable tiebreaker.
-- Intervals are weighted by purchase pairs. A same-day return can have zero days.
WITH pairs AS (
    SELECT lead(purchase_date) OVER (PARTITION BY customer_unique_id ORDER BY purchased_at,order_id)
              - purchase_date AS gap_days
    FROM warehouse.delivered
)
SELECT count(gap_days) AS intervals, percentile_cont(0.5) WITHIN GROUP (ORDER BY gap_days) AS median_days,
       percentile_cont(0.9) WITHIN GROUP (ORDER BY gap_days) AS p90_days FROM pairs;
