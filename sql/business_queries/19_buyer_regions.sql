-- Where are repeat buyers concentrated?
-- Assigns each identity to its last delivered order’s state and compares repeat shares.
-- Last observed purchase location may differ from residence.
WITH latest AS (
    SELECT DISTINCT ON (customer_unique_id) customer_unique_id, customer_state
    FROM warehouse.delivered ORDER BY customer_unique_id, purchased_at DESC, order_id DESC
)
SELECT customer_state, count(*) AS buyers, round(100*avg((frequency>=2)::int),2) AS repeat_pct
FROM latest JOIN warehouse.customer_value USING (customer_unique_id)
GROUP BY customer_state ORDER BY buyers DESC;
