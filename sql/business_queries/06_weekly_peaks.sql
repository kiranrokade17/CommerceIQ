-- Which complete purchase weeks carried the most orders?
-- Ranks Monday-start weeks with all seven days represented among delivered orders.
-- High-volume weeks can guide investigation of fulfillment demand. They do not establish capacity.
WITH weeks AS (
    SELECT week_start, count(*) AS orders, sum(merchandise) AS gmv_brl
    FROM warehouse.delivered GROUP BY week_start HAVING count(DISTINCT purchase_date)=7
)
SELECT *, rank() OVER (ORDER BY orders DESC) AS volume_rank
FROM weeks ORDER BY volume_rank, week_start LIMIT 15;
