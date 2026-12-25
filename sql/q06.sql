-- Q6: Contribution margin per order for night and day since launch (includes empty store-nights).
WITH empty_cost AS (
    SELECT COALESCE(SUM(store_cost), 0.0) AS cost
    FROM 'data/clean/empty_store_nights.parquet'
)
SELECT
    CASE WHEN o.is_night THEN 'night' ELSE 'day' END AS period,
    COUNT(*) AS orders,
    ROUND(SUM(o.contribution_before_store), 2) AS contrib_before_store_inr,
    ROUND(SUM(o.allocated_store_cost) + CASE WHEN o.is_night THEN MAX(e.cost) ELSE 0.0 END, 2)
        AS total_store_cost_inr,
    ROUND(
        (SUM(o.contribution_before_store)
         - (SUM(o.allocated_store_cost) + CASE WHEN o.is_night THEN MAX(e.cost) ELSE 0.0 END)
        ) / COUNT(*),
        2
    ) AS contrib_margin_per_order_inr
FROM 'data/clean/order_economics.parquet' o
CROSS JOIN empty_cost e
WHERE o.since_launch
GROUP BY o.is_night
ORDER BY o.is_night DESC;
