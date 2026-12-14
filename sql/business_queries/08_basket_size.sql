-- Do larger baskets carry higher freight relative to item prices?
-- Groups delivered orders by item line count and divides group freight by group GMV.
-- The ratio is a charge share. It does not measure shipping cost.
SELECT CASE WHEN item_count>=4 THEN '4+' ELSE item_count::text END AS basket,
       count(*) AS orders, round(avg(merchandise),2) AS aov_brl,
       round(100*sum(freight)/nullif(sum(merchandise),0),2) AS freight_pct
FROM warehouse.delivered WHERE item_count>0 GROUP BY 1 ORDER BY 1;
