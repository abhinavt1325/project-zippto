-- Q12: Experiment night orders per assigned user (incl. zero-order users) and % lift since launch.
WITH user_night_orders AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM 'data/clean/orders.parquet'
    WHERE since_launch AND is_night
    GROUP BY customer_id
),
group_stats AS (
    SELECT
        e.experiment_group,
        COUNT(*) AS assigned_users,
        SUM(COALESCE(u.night_orders, 0)) AS night_orders,
        1.0 * SUM(COALESCE(u.night_orders, 0)) / COUNT(*) AS orders_per_user
    FROM read_csv_auto('data/raw/experiment_assignment.csv') e
    LEFT JOIN user_night_orders u
        ON e.customer_id = u.customer_id
    GROUP BY e.experiment_group
)
SELECT
    g.experiment_group,
    g.assigned_users,
    g.night_orders,
    ROUND(g.orders_per_user, 6) AS night_orders_per_user,
    ROUND(
        100.0 * (
            MAX(CASE WHEN g.experiment_group = 'free_delivery' THEN g.orders_per_user END) OVER ()
            / MAX(CASE WHEN g.experiment_group = 'control' THEN g.orders_per_user END) OVER ()
            - 1
        ),
        2
    ) AS lift_pct_free_vs_control
FROM group_stats g
ORDER BY g.experiment_group DESC;
