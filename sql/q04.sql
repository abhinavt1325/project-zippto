-- Q4: Average order value (gross GMV) of night and day delivered orders since launch.
SELECT
    CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
    COUNT(*) AS orders,
    ROUND(SUM(gmv), 2) AS total_gmv_inr,
    ROUND(AVG(gmv), 2) AS aov_inr
FROM 'data/clean/orders.parquet'
WHERE since_launch
GROUP BY is_night
ORDER BY is_night DESC;
