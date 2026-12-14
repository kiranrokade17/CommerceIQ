-- What share of delivered GMV comes from repeat buyers?
-- Aggregates delivered buyer totals by frequency bucket.
-- Repeat means at least two observed delivered orders. The observation window limits this classification.
SELECT CASE WHEN frequency=1 THEN 'Once' WHEN frequency=2 THEN 'Twice' ELSE '3+' END AS purchases,
       count(*) AS buyers, sum(frequency) AS orders, sum(monetary) AS gmv_brl,
       round(100*sum(monetary)/nullif(sum(sum(monetary)) OVER (),0),2) AS gmv_pct
FROM warehouse.customer_value GROUP BY 1 ORDER BY buyers DESC;
