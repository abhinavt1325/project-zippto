-- Q10: Duplicate order rows removed during cleaning (extra rows sharing an order_id).
SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_rows_removed
FROM read_csv_auto('data/raw/orders.csv');
