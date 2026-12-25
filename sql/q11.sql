-- Q11: Raw order rows with UTC timestamps (ending in 'Z'), counted before cleaning.
SELECT COUNT(*) AS raw_utc_rows
FROM read_csv_auto('data/raw/orders.csv', types={'created_at': 'VARCHAR'})
WHERE created_at LIKE '%Z';
