-- How often do buyers combine payment methods?
-- Constructs one sorted set of distinct payment methods per delivered order.
-- Compare order cohorts without summing an order repeatedly across its tenders.
WITH tender AS (
    SELECT order_id, string_agg(DISTINCT method, ' + ' ORDER BY method) AS methods
    FROM warehouse.fact_payments GROUP BY order_id
)
SELECT coalesce(methods,'Unrecorded') AS method_set, count(*) AS orders,
       sum(paid) AS paid_brl, round(avg(merchandise),2) AS aov_brl
FROM warehouse.delivered LEFT JOIN tender USING (order_id) GROUP BY 1 ORDER BY orders DESC;
