-- Q7: Cities ranked by night contribution margin per order since launch (includes empty store-nights).
WITH empty_by_city AS (
    SELECT city, COALESCE(SUM(store_cost), 0.0) AS empty_cost
    FROM 'data/clean/empty_store_nights.parquet'
    GROUP BY city
)
SELECT
    o.city,
    COUNT(*) AS night_orders,
    ROUND(SUM(o.contribution_before_store), 2) AS contrib_before_store_inr,
    ROUND(SUM(o.allocated_store_cost) + COALESCE(MAX(e.empty_cost), 0.0), 2) AS total_store_cost_inr,
    ROUND(
        (SUM(o.contribution_before_store)
         - (SUM(o.allocated_store_cost) + COALESCE(MAX(e.empty_cost), 0.0))
        ) / COUNT(*),
        2
    ) AS contrib_margin_per_order_inr
FROM 'data/clean/order_economics.parquet' o
LEFT JOIN empty_by_city e ON o.city = e.city
WHERE o.since_launch AND o.is_night
GROUP BY o.city
ORDER BY contrib_margin_per_order_inr ASC;
