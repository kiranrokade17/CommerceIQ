-- How often is the review creation date earlier than recorded delivery?
-- Compares calendar dates for review events linked to delivered orders with a recorded delivery.
-- Creation dates describe review records. They do not prove when the customer formed an opinion.
SELECT count(*) AS comparable_reviews,
       count(*) FILTER (WHERE r.created_at::date<f.delivered_at::date) AS created_before_delivery,
       count(*) FILTER (WHERE r.answered_at<f.delivered_at) AS answered_before_delivery
FROM warehouse.fact_reviews r JOIN warehouse.fact_delivery f USING (order_id)
JOIN warehouse.delivered d USING (order_id)
WHERE r.created_at IS NOT NULL AND f.delivered_at IS NOT NULL;
