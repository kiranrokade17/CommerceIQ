-- How reliable are ZIP-based customer coordinates?
-- Classifies delivered orders by availability and state ambiguity of the matched ZIP prefix.
-- Avoid precise mapping of ambiguous prefixes. Coordinates represent medians.
SELECT CASE WHEN coalesce(g.observations,0)=0 THEN 'Unmapped'
            WHEN g.state_count>1 THEN 'Multiple states' ELSE 'Observed' END AS coverage,
       count(*) AS orders, sum(m.merchandise) AS gmv_brl
FROM warehouse.delivered m LEFT JOIN warehouse.dim_geography g USING (zip_prefix)
GROUP BY 1 ORDER BY orders DESC;
