-- Which sufficiently observed sellers have lower on-time rates?
-- Uses seller-order links with at least 50 valid delivery comparisons and reports rating sample sizes.
-- Shared delivery and review outcomes cannot isolate seller responsibility.
SELECT seller_id,count(signed_delay_days) AS timed, count(rating) AS rated,
       round(100*avg((signed_delay_days<=0)::int),2) AS on_time_pct,
       round(avg(duration_days),2) AS mean_days, round(avg(rating),2) AS mean_rating
FROM warehouse.seller_orders WHERE status='delivered'
GROUP BY seller_id HAVING count(signed_delay_days)>=50
ORDER BY on_time_pct, timed DESC;
