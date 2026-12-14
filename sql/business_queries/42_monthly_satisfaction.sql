-- How did customer satisfaction and review coverage change?
-- Uses one average score per delivered order and counts unrated orders in the coverage denominator.
-- Low-score share includes order averages at or below two. Response selection can influence the trend.
SELECT d.month_start,m.comparable,count(rating) AS rated,
       round(100.0*count(rating)/count(*),2) AS coverage_pct,round(avg(rating),3) AS rating,
       round(100*avg((rating<=2)::int),2) AS low_pct
FROM warehouse.delivered d JOIN warehouse.monthly m USING (month_start)
GROUP BY d.month_start,m.comparable ORDER BY d.month_start;
