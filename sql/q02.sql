-- Q2: Net GMV (gross GMV minus refunds; discounts NOT subtracted) by city since launch, ranked.
SELECT
    RANK() OVER (ORDER BY SUM(gmv - refund_amount) DESC) AS city_rank,
    city,
    ROUND(SUM(gmv), 2) AS gross_gmv_inr,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv_inr,
    ROUND(SUM(gmv - refund_amount), 2) AS net_gmv_inr
FROM 'data/clean/orders.parquet'
WHERE since_launch
GROUP BY city
ORDER BY net_gmv_inr DESC;
