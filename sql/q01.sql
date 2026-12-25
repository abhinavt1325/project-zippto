-- Q1: Total delivered orders after cleaning (all 16 weeks).
SELECT COUNT(*) AS delivered_orders
FROM 'data/clean/orders.parquet';
