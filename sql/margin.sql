-- Unit economics model for Zippto Night Owl (DuckDB SQL).
-- Expects views/tables registered by src/economics.py:
--   orders (from data/clean/orders.parquet)
--   stores (from data/raw/stores.csv)
--   cost_rider_by_hour (from data/raw/cost_rider_by_hour.csv)
--   experiment_assignment (from data/raw/experiment_assignment.csv)
--   params (single-row table populated from data/raw/cost_sheet.json + launch_date)

CREATE OR REPLACE TABLE store_night_grid AS
WITH bounds AS (
    SELECT
        p.launch_date AS start_date,
        MAX(CAST(o.created_ist AS DATE)) AS end_date
    FROM orders o
    CROSS JOIN params p
    GROUP BY p.launch_date
),
night_dates AS (
    SELECT CAST(d AS DATE) AS order_date
    FROM bounds, generate_series(start_date, end_date, INTERVAL 1 DAY) AS t(d)
),
night_stores AS (
    SELECT store_id, city
    FROM stores
    WHERE night_enabled
)
SELECT
    s.store_id,
    s.city,
    d.order_date,
    p.night_store_cost AS store_cost
FROM night_stores s
CROSS JOIN night_dates d
CROSS JOIN params p;

CREATE OR REPLACE TABLE store_night_summary AS
WITH actual_night_orders AS (
    SELECT
        store_id,
        CAST(created_ist AS DATE) AS order_date,
        COUNT(*) AS orders_in_store_night
    FROM orders
    WHERE since_launch AND is_night
    GROUP BY store_id, CAST(created_ist AS DATE)
)
SELECT
    g.store_id,
    g.city,
    g.order_date,
    g.store_cost,
    COALESCE(a.orders_in_store_night, 0) AS orders_in_store_night
FROM store_night_grid g
LEFT JOIN actual_night_orders a
    ON g.store_id = a.store_id
   AND g.order_date = a.order_date;

CREATE OR REPLACE TABLE empty_store_nights AS
SELECT
    store_id,
    city,
    order_date,
    DATE_TRUNC('week', order_date)::TIMESTAMP AS week_start,
    store_cost
FROM store_night_summary
WHERE orders_in_store_night = 0
ORDER BY order_date, store_id;

CREATE OR REPLACE TABLE order_economics AS
SELECT
    o.order_id,
    o.customer_id,
    o.store_id,
    o.rider_id,
    o.city,
    o.created_ist,
    CAST(o.created_ist AS DATE) AS order_date,
    o.hour,
    o.is_night,
    o.since_launch,
    o.week_start,
    o.gmv,
    o.discount,
    o.delivery_fee,
    o.promo_code,
    o.promised_minutes,
    o.delivered_minutes,
    o.refund_amount,
    ea.experiment_group,
    p.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
    r.rider_cost_per_order AS rider_cost,
    p.packaging_cost_per_order AS packaging_cost,
    (p.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee)
        - r.rider_cost_per_order
        - p.packaging_cost_per_order AS contribution_before_store,
    CASE
        WHEN o.is_night AND o.since_launch
            THEN s.store_cost / s.orders_in_store_night
        ELSE 0.0
    END AS allocated_store_cost,
    (p.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee)
        - r.rider_cost_per_order
        - p.packaging_cost_per_order
        - CASE
            WHEN o.is_night AND o.since_launch
                THEN s.store_cost / s.orders_in_store_night
            ELSE 0.0
          END AS contribution_margin
FROM orders o
CROSS JOIN params p
JOIN cost_rider_by_hour r
    ON o.hour = r.hour
LEFT JOIN experiment_assignment ea
    ON o.customer_id = ea.customer_id
LEFT JOIN store_night_summary s
    ON o.store_id = s.store_id
   AND CAST(o.created_ist AS DATE) = s.order_date
   AND o.is_night
   AND o.since_launch;
