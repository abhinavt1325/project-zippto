-- Q9: Refund rate (refunded GMV as % of gross GMV) for night and day since launch.
SELECT
    CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv_inr,
    ROUND(SUM(gmv), 2) AS gross_gmv_inr,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 4) AS refund_rate_pct
FROM 'data/clean/orders.parquet'
WHERE since_launch
GROUP BY is_night
ORDER BY is_night DESC;
