# Zippto Night Owl — Answers to the 12 Business Questions (M3)

All answers are computed directly by DuckDB SQL files in `sql/q01.sql`–`sql/q12.sql`.
Definitions: **night** = `[00:00:00, 04:00:00)` IST; **since launch** = `>= 2026-09-28 00:00:00` IST; **money** = INR.

## Summary Table

| # | Question | Answer | Unit | SQL |
| --- | --- | --- | --- | --- |
| Q1 | How many delivered orders are there after cleaning (all 16 weeks)? | 316,981 | orders | `sql/q01.sql` |
| Q2 | What is the net GMV (GMV minus refunds) by city since launch? Rank the cities. | #1 Bengaluru: INR 32,123,771.74; #2 Mumbai: INR 29,164,027.49; #3 Gurugram: INR 17,017,372.66; #4 Hyderabad: INR 16,815,852.52 | INR | `sql/q02.sql` |
| Q3 | What share of orders since launch are night orders (%)? | 16.89% | % | `sql/q03.sql` |
| Q4 | What is the average order value (GMV) of night orders and of day orders since launch? | Night: INR 475.08; Day: INR 575.30 | INR / order | `sql/q04.sql` |
| Q5 | What is the on-time % (delivered within the promised minutes) for night and for day orders since launch? | Night: 80.31%; Day: 66.58% | % | `sql/q05.sql` |
| Q6 | What is the contribution margin per order for night and for day orders since launch? | Night: INR -21.52; Day: INR 97.17 | INR / order | `sql/q06.sql` |
| Q7 | Which city has the most negative contribution margin per night order? | Hyderabad (INR -52.14 / night order) | INR / night order | `sql/q07.sql` |
| Q8 | What is the night repeat rate: of customers with at least one night order since launch, what % placed 2 or more? | 85.72% | % | `sql/q08.sql` |
| Q9 | What is the refund rate (refunded GMV as % of GMV) for night and for day orders since launch? | Night: 2.72%; Day: 1.81% | % | `sql/q09.sql` |
| Q10 | How many duplicate order rows did you remove? | 3,702 | rows | `sql/q10.sql` |
| Q11 | How many raw rows have timestamps stamped in UTC? | 102,224 | rows | `sql/q11.sql` |
| Q12 | Experiment: how many night orders per assigned user did the free-delivery group and the control group place since launch, and what is the % lift? | free_delivery: 0.7467; control: 0.6501; lift: +14.85% | orders / assigned user; % lift | `sql/q12.sql` |

## Detailed Answers & Queries

### Q1: How many delivered orders are there after cleaning (all 16 weeks)?

- **Answer:** 316,981
- **Unit:** orders
- **Definition:** Numerator: count of clean delivered orders across all 16 weeks (excl. duplicates, test, cancelled, refunds). Denominator: N/A (count).

| delivered_orders |
| --- |
| 316981 |

```sql
-- Q1: Total delivered orders after cleaning (all 16 weeks).
SELECT COUNT(*) AS delivered_orders
FROM 'data/clean/orders.parquet';
```

### Q2: What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.

- **Answer:** #1 Bengaluru: INR 32,123,771.74; #2 Mumbai: INR 29,164,027.49; #3 Gurugram: INR 17,017,372.66; #4 Hyderabad: INR 16,815,852.52
- **Unit:** INR
- **Definition:** Numerator: sum of (gmv - refund_amount) per city for delivered orders since launch (discounts NOT subtracted). Denominator: N/A (sum).

| city_rank | city | gross_gmv_inr | refunded_gmv_inr | net_gmv_inr |
| --- | --- | --- | --- | --- |
| 1 | Bengaluru | 32,768,928.70 | 645,156.96 | 32,123,771.74 |
| 2 | Mumbai | 29,750,190.00 | 586,162.51 | 29,164,027.49 |
| 3 | Gurugram | 17,351,666.92 | 334,294.26 | 17,017,372.66 |
| 4 | Hyderabad | 17,133,019.82 | 317,167.30 | 16,815,852.52 |

```sql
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
```

### Q3: What share of orders since launch are night orders (%)?

- **Answer:** 16.89%
- **Unit:** %
- **Definition:** Numerator: delivered night orders (00:00-03:59:59 IST) since launch. Denominator: all delivered orders since launch.

| night_orders | total_orders | night_share_pct |
| --- | --- | --- |
| 29,343.00 | 173,726.00 | 16.8904 |

```sql
-- Q3: Share of delivered orders since launch that are night orders (%).
SELECT
    SUM(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_share_pct
FROM 'data/clean/orders.parquet'
WHERE since_launch;
```

### Q4: What is the average order value (GMV) of night orders and of day orders since launch?

- **Answer:** Night: INR 475.08; Day: INR 575.30
- **Unit:** INR / order
- **Definition:** Numerator: sum of gross gmv in period since launch. Denominator: delivered orders in that period since launch.

| period | orders | total_gmv_inr | aov_inr |
| --- | --- | --- | --- |
| night | 29343 | 13,940,154.26 | 475.08 |
| day | 144383 | 83,063,651.18 | 575.30 |

```sql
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
```

### Q5: What is the on-time % (delivered within the promised minutes) for night and for day orders since launch?

- **Answer:** Night: 80.31%; Day: 66.58%
- **Unit:** %
- **Definition:** Numerator: delivered orders with delivered_minutes <= promised_minutes in period since launch. Denominator: all delivered orders in that period since launch.

| period | on_time_orders | total_orders | on_time_pct |
| --- | --- | --- | --- |
| night | 23,566.00 | 29343 | 80.3100 |
| day | 96,136.00 | 144383 | 66.5800 |

```sql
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
```

### Q6: What is the contribution margin per order for night and for day orders since launch?

- **Answer:** Night: INR -21.52; Day: INR 97.17
- **Unit:** INR / order
- **Definition:** Numerator: sum of contribution_before_store minus total store-night cost (incl. empty store-nights) for night; 0 store cost for day. Denominator: delivered orders in that period since launch.

| period | orders | contrib_before_store_inr | total_store_cost_inr | contrib_margin_per_order_inr |
| --- | --- | --- | --- | --- |
| night | 29343 | 1,429,286.57 | 2,060,800.00 | -21.52 |
| day | 144383 | 14,030,313.76 | 0.00 | 97.17 |

```sql
-- Q6: Contribution margin per order for night and day since launch (includes empty store-nights).
WITH empty_cost AS (
    SELECT COALESCE(SUM(store_cost), 0.0) AS cost
    FROM 'data/clean/empty_store_nights.parquet'
)
SELECT
    CASE WHEN o.is_night THEN 'night' ELSE 'day' END AS period,
    COUNT(*) AS orders,
    ROUND(SUM(o.contribution_before_store), 2) AS contrib_before_store_inr,
    ROUND(SUM(o.allocated_store_cost) + CASE WHEN o.is_night THEN MAX(e.cost) ELSE 0.0 END, 2)
        AS total_store_cost_inr,
    ROUND(
        (SUM(o.contribution_before_store)
         - (SUM(o.allocated_store_cost) + CASE WHEN o.is_night THEN MAX(e.cost) ELSE 0.0 END)
        ) / COUNT(*),
        2
    ) AS contrib_margin_per_order_inr
FROM 'data/clean/order_economics.parquet' o
CROSS JOIN empty_cost e
WHERE o.since_launch
GROUP BY o.is_night
ORDER BY o.is_night DESC;
```

### Q7: Which city has the most negative contribution margin per night order?

- **Answer:** Hyderabad (INR -52.14 / night order)
- **Unit:** INR / night order
- **Definition:** Numerator: city sum of night contribution_before_store minus city total night store cost (incl. empty store-nights) since launch. Denominator: city delivered night orders since launch.

| city | night_orders | contrib_before_store_inr | total_store_cost_inr | contrib_margin_per_order_inr |
| --- | --- | --- | --- | --- |
| Hyderabad | 5061 | 251,303.83 | 515,200.00 | -52.14 |
| Gurugram | 5239 | 249,820.05 | 515,200.00 | -50.65 |
| Mumbai | 8973 | 430,778.42 | 515,200.00 | -9.41 |
| Bengaluru | 10070 | 497,384.28 | 515,200.00 | -1.77 |

```sql
-- Q7: Cities ranked by night contribution margin per order since launch (includes empty store-nights).
WITH empty_by_city AS (
    SELECT city, COALESCE(SUM(store_cost), 0.0) AS empty_cost
    FROM 'data/clean/empty_store_nights.parquet'
    GROUP BY city
)
SELECT
    o.city,
    COUNT(*) AS night_orders,
    ROUND(SUM(o.contribution_before_store), 2) AS contrib_before_store_inr,
    ROUND(SUM(o.allocated_store_cost) + COALESCE(MAX(e.empty_cost), 0.0), 2) AS total_store_cost_inr,
    ROUND(
        (SUM(o.contribution_before_store)
         - (SUM(o.allocated_store_cost) + COALESCE(MAX(e.empty_cost), 0.0))
        ) / COUNT(*),
        2
    ) AS contrib_margin_per_order_inr
FROM 'data/clean/order_economics.parquet' o
LEFT JOIN empty_by_city e ON o.city = e.city
WHERE o.since_launch AND o.is_night
GROUP BY o.city
ORDER BY contrib_margin_per_order_inr ASC;
```

### Q8: What is the night repeat rate: of customers with at least one night order since launch, what % placed 2 or more?

- **Answer:** 85.72%
- **Unit:** %
- **Definition:** Numerator: distinct customers with >= 2 delivered night orders since launch. Denominator: distinct customers with >= 1 delivered night order since launch.

| repeat_customers | night_customers | night_repeat_rate_pct |
| --- | --- | --- |
| 7,687.00 | 8,968.00 | 85.7200 |

```sql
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
```

### Q9: What is the refund rate (refunded GMV as % of GMV) for night and for day orders since launch?

- **Answer:** Night: 2.72%; Day: 1.81%
- **Unit:** %
- **Definition:** Numerator: sum of positive refund_amount linked to delivered orders in period since launch. Denominator: sum of gross gmv of those delivered orders in that period.

| period | refunded_gmv_inr | gross_gmv_inr | refund_rate_pct |
| --- | --- | --- | --- |
| night | 378,998.28 | 13,940,154.26 | 2.7188 |
| day | 1,503,782.75 | 83,063,651.18 | 1.8104 |

```sql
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
```

### Q10: How many duplicate order rows did you remove?

- **Answer:** 3,702
- **Unit:** rows
- **Definition:** Numerator: raw rows minus distinct order_id count in data/raw/orders.csv. Denominator: N/A (count).

| duplicate_rows_removed |
| --- |
| 3702 |

```sql
-- Q10: Duplicate order rows removed during cleaning (extra rows sharing an order_id).
SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_rows_removed
FROM read_csv_auto('data/raw/orders.csv');
```

### Q11: How many raw rows have timestamps stamped in UTC?

- **Answer:** 102,224
- **Unit:** rows
- **Definition:** Numerator: raw rows in data/raw/orders.csv whose created_at string ends in 'Z'. Denominator: N/A (count).

| raw_utc_rows |
| --- |
| 102224 |

```sql
-- Q11: Raw order rows with UTC timestamps (ending in 'Z'), counted before cleaning.
SELECT COUNT(*) AS raw_utc_rows
FROM read_csv_auto('data/raw/orders.csv', types={'created_at': 'VARCHAR'})
WHERE created_at LIKE '%Z';
```

### Q12: Experiment: how many night orders per assigned user did the free-delivery group and the control group place since launch, and what is the % lift?

- **Answer:** free_delivery: 0.7467; control: 0.6501; lift: +14.85%
- **Unit:** orders / assigned user; % lift
- **Definition:** Rate = delivered night orders since launch / all assigned users in that group (incl. zero-order users). Lift (%) = (free_delivery_rate / control_rate - 1) * 100.

| experiment_group | assigned_users | night_orders | night_orders_per_user | lift_pct_free_vs_control |
| --- | --- | --- | --- | --- |
| free_delivery | 21098 | 15,754.00 | 0.7467 | 14.85 |
| control | 20902 | 13,589.00 | 0.6501 | 14.85 |

```sql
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
```
