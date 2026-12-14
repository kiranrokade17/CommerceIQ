-- How do historical customer segments differ?
-- Summarizes rule-based recency, frequency and monetary features at the historical reference date.
-- Segment labels are descriptive. They do not estimate future churn.
SELECT reference_date, segment, count(*) AS buyers, round(avg(recency_days),1) AS avg_recency_days,
       round(avg(frequency),2) AS avg_frequency, sum(monetary) AS gmv_brl,
       round(avg(monetary),2) AS mean_spend_brl
FROM warehouse.customer_value GROUP BY reference_date, segment ORDER BY buyers DESC;
