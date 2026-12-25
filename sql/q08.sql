-- Q8: Night repeat rate (% of customers with >= 1 night order since launch who placed >= 2).
WITH customer_nights AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM 'data/clean/orders.parquet'
    WHERE since_launch AND is_night
    GROUP BY customer_id
)
SELECT
    SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
    COUNT(*) AS night_customers,
    ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct
FROM customer_nights;
