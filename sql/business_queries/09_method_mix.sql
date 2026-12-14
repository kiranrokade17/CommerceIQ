-- Which methods accounted for the largest share of recorded payments?
-- Uses only payment events attached to delivered orders.
-- Orders with split tender appear in multiple method counts. Payment amounts are additive.
SELECT p.method, count(*) AS transactions, count(DISTINCT p.order_id) AS orders,
       sum(amount) AS paid_brl, round(100*sum(amount)/nullif(sum(sum(amount)) OVER (),0),2) AS paid_pct
FROM warehouse.fact_payments p INNER JOIN warehouse.delivered USING (order_id)
GROUP BY p.method ORDER BY paid_brl DESC;
