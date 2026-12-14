-- How does low-rating prevalence differ between late and on-time deliveries?
-- Requires both a usable promise comparison and a rating, with one observation per delivered order.
-- Differences are unadjusted associations. Use the statistics notebook for effect sizes and limitations.
SELECT signed_delay_days>0 AS late,count(*) AS rated,
       count(*) FILTER (WHERE rating<=2) AS low_ratings,round(100*avg((rating<=2)::int),2) AS low_pct,
       round(avg(rating),3) AS mean_rating
FROM warehouse.delivered WHERE signed_delay_days IS NOT NULL AND rating IS NOT NULL
GROUP BY 1 ORDER BY 1;
