-- Q5: On-time % (delivered_minutes <= promised_minutes) for night and day since launch.
SELECT
    CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
    SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) AS on_time_orders,
    COUNT(*) AS total_orders,
    ROUND(
        100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) / COUNT(*),
        2
    ) AS on_time_pct
FROM 'data/clean/orders.parquet'
WHERE since_launch
GROUP BY is_night
ORDER BY is_night DESC;
