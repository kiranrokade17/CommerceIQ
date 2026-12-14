-- What fraction of submitted reviews gave each score?
-- Counts review events for delivered orders and measures the share containing written comments.
-- This distribution weights each event, while the executive average weights each rated order.
SELECT score,count(*) AS reviews,round(100.0*count(*)/sum(count(*)) OVER (),2) AS review_pct,
       round(100*avg(has_comment::int),2) AS comment_pct
FROM warehouse.fact_reviews JOIN warehouse.delivered USING (order_id)
GROUP BY score ORDER BY score;
