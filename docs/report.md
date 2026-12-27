# Zippto Night Owl — Full Analysis Report

**Repository:** [https://github.com/abhinavt1325/project-zippto](https://github.com/abhinavt1325/project-zippto) | **Live dashboard:** [https://myzippto-night-owl.streamlit.app/](https://myzippto-night-owl.streamlit.app/) | **Date:** 2026-12-27

## Executive Summary

**Decision:** End free night delivery (charge **INR 25** to all customers), keep night delivery in **Bengaluru**, stop it in **Gurugram and Hyderabad**, and keep **Mumbai** on a **4-week review** (minimum **`37.11` orders/store-night**).

**Money (INR per 4 weeks, estimate):** Night contribution margin moves from **INR -315,757** today to **INR +32,973 to +73,968** (assuming 0% daytime spillover). **Stopping wins if the unknown day-shift rate exceeds `3.83%–7.99%`** (at avg day margin `INR 97.17/ord`; or `4.94%–10.31%` at night-sized basket margin `INR 75.32/ord`).

**Three reasons:**
1. **Unit economics lose money today:** Night orders earn **INR 48.71** before store cost minus **INR 70.23** fixed store cost = **INR -21.52/order** (vs day **INR +97.17/order**).
2. **The free-delivery waiver destroys margin and faded:** Waiving INR 25 raised night orders/user by **+14.85%** (`p = 0.0005`), yet cut night margin/user before store cost by **INR -12.48** (`p = 0.0005`) and total margin/user by **INR -7.47** (`p = 0.0160`; CUPED **INR -6.26**). Weekly lift decayed from **+36.57%** (Week 1) to **-0.03%** (Week 8; `p = 0.0022`).
3. **Weak cities cannot cover fixed store cost:** Under the INR 25 fee (`37.11` BE), **Bengaluru** (`44.96`/sn) and **Mumbai** (`40.06`/sn) clear break-even, while **Gurugram** (`23.39`/sn) and **Hyderabad** (`22.59`/sn) fall far short.

*Scope:* 16 weeks cleaned (`340,249` raw → `316,981` delivered orders, `10,005` refunds); night analysis covers 56 full nights since `2026-09-28`. **Links:** [https://github.com/abhinavt1325/project-zippto](https://github.com/abhinavt1325/project-zippto) | [https://myzippto-night-owl.streamlit.app/](https://myzippto-night-owl.streamlit.app/)

<div class="cfo-memo-page">

# CFO Memo — Zippto Night Delivery Decision

**To:** CFO, Zippto | **From:** Data Analytics | **Date:** 2026-12-27 | **Scope:** 8 weeks post-launch (56 nights, 2026-09-28 to 2026-11-22; all money in INR)

## 1. Decision (Two Separate Calls)

- **Pricing decision (free delivery):** **End free night delivery** and charge the INR 25 fee to all customers.
- **Operations decision (night delivery):** **Change night delivery** — keep **Bengaluru** open, **stop** Gurugram and Hyderabad, and keep **Mumbai** open **only on a 4-week review**.
- **Main reason:** Nights lose money on each order today. The fee waiver adds orders but lowers margin, and Gurugram and Hyderabad have too few orders per store to cover the store cost.
- **Estimated 4-week impact vs today:** moves night contribution margin from **INR -315,757** to an **estimated INR +32,973 to +73,968 per 4 weeks** (**+INR 348,729 to +389,725 improvement**), assuming zero daytime spillover. *Note: whether this beats stopping completely depends on the unknown day-shift rate for closed night orders (Section 4).*

## 2. Three Pieces of Evidence

1. **Unit economics (since launch, 29,343 night orders):** Average night order earns **INR 113.71** net revenue minus **INR 58.00** rider cost and **INR 7.00** packaging = **INR 48.71** before store cost. Subtracting fixed store cost (**INR 2,300/store-night**, **INR 70.23/order**) yields **INR -21.52/order** (**INR -315,757 per 4 weeks**). Day orders earn **INR +97.17/order**.
2. **Free-delivery experiment (42,000 assigned users):** Waiving the INR 25 fee raised night orders/user by **+0.0966** (**+14.85%**, 95% CI `[+0.0668, +0.1264]`, `p = 0.0005`), **yet cut night margin/user before store cost by INR -12.48** (95% CI `[-14.19, -10.77]`, `p = 0.0005`; waived fees **INR -16.25** vs extra orders **INR +3.60** + mix **INR +0.18**). Total night+day margin/user fell **INR -7.47** (95% CI `[-13.69, -1.39]`, `p = 0.0160`; CUPED **INR -6.26**). Weekly lift faded from **+36.57%** (Week 1) to **-0.03%** (Week 8; slope `-4.258 pp/week`, `p = 0.0022`). No causal habit effect is supported; matched night vs non-night day orders show `-0.0646` (`p = 0.1595`).
3. **City & store break-even (896 store-nights, 0 empty):** Under today's blended fee, network break-even is **47.22 orders/store-night** (`2,300 / 48.71`); only **`SBEN01`** clears **its own** store break-even of **45.99** (`2,300 / 50.01`) at **46.21** orders/store-night (`INR +318/4w`). Charging **INR 25** raises contribution before store cost to **INR 61.99/order**, cutting break-even to **37.11 orders/store-night** (`2,300 / 61.99`). Observed 8-week averages vs `37.11`: **Bengaluru `44.96`** (`-1.77/ord` today → clears BE), **Mumbai `40.06`** (`-9.41/ord` → thin buffer), **Gurugram `23.39`** (`-50.65/ord` → fails), **Hyderabad `22.59`** (`-52.14/ord` → fails).

## 3. Estimated 4-Week Scenarios (vs Keep As Is)

| Scenario | Night orders / 4w (est.) | Margin / 4w, INR (est.) | Δ vs Keep, INR (est.) | Key basis |
| --- | --- | --- | --- | --- |
| Keep as is | 14,672 | -315,757 | 0 | Blended ₹0/₹25 fee, 16 stores (`INR -21.52/ord`) |
| Fee in all 4 cities | 13,653 to 14,672 | -184,133 to -120,983 | +131,624 to +194,774 | 87.1%–100.0% retention; 16 stores |
| **Fee + Bengaluru & Mumbai only** | **8,859 to 9,522** | **+32,973 to +73,968** | **+348,729 to +389,725** | 87.1%–100.0% retention; 0% day shift |
| Stop night delivery | 0 | 0 to +356,423 | +315,757 to +672,180 | 0%–25% of night orders shift to day |

## 4. Risks, Assumptions & Why Not Stop Completely

- **Key risks (estimates):** (1) Demand under an INR 25 fee uses control-group rates (`87.1%`–`100.0%` retention); break-even order loss at INR 25 is **`7.29%`** (Mumbai), **`17.25%`** (Bengaluru), and **`12.55%`** (combined). (2) Closed-city orders may be lost or shift to daytime — our table row assumes **0% spillover**. (3) **Mumbai is close to break-even** (`40.06` actual vs `36.68` OLS forecast vs `37.11` BE). (4) Only **8 weeks (56 nights)** of night data exist, with early launch novelty. (5) **Refund sensitivity:** deducting `22%` of night refunds drops night margin to **INR -24.36/order** (`-357,447/4w`), and `100%` drops it to **INR -34.44/order** (`-505,256/4w`).
- **Why not stop completely (depends on unknown day-shift rate):** Stopping guarantees **INR 0** night loss at 0% shift, while Bengaluru + Mumbai at INR 25 earn an estimated **INR +32,973 to +73,968 / 4w** at 0% shift. Applying the **same day-shift rate `s`** to every closed night order in both options, **Stop wins if `s > 3.83%–7.99%`** (at average day margin `INR 97.17/ord`). Shifted night orders may earn **less** than the average day order (night AOV `INR 475.08` vs day `INR 575.30`; at night-sized basket margin `INR 75.32/ord`, the flip range is **`4.94%–10.31%`**).

## 5. 4-Week Review Rule (INR 25 Fee Case)

- **Break-even threshold:** **37.11 orders/store-night** (`2,300 / 61.99`, positive contribution before store cost).
- **Action rule:** Keep a store open only if it achieves **`>= 37.11` orders/store-night** *and* non-negative 4-week contribution margin (including empty store-nights). **If Mumbai or Bengaluru falls below `37.11` orders/store-night for 2 consecutive weeks (or turns margin-negative), pause nights at those stores too.** Track guardrails: night refund rate `< 3%` and on-time `>= 75%`.

</div>

## Data Quality & Cleaning Log (`src/clean.py`)

| Issue | Rows Affected | Fix | Rows Before | Rows After |
| --- | ---: | --- | ---: | ---: |
| Mixed UTC/IST timestamps | 102,224 | Parsed UTC (`Z`) and IST explicitly; converted UTC to IST (`+05:30`) | 340,249 | 340,249 |
| Inconsistent city spellings | 102,359 | Mapped 13 raw spellings (incl. trailing spaces) to 4 canonical cities | 340,249 | 340,249 |
| Duplicate order rows | 3,702 | Verified identical on cleaned columns; kept 1 row per `order_id` | 340,249 | 336,547 |
| Test orders | 900 | Confirmed `is_test`, `T*` `order_id`, and `C_TEST_QA` agree; removed | 336,547 | 335,647 |
| Refund rows | 10,005 | Verified `-R` suffix, 1-to-1 match, and amount `<= gmv`; moved to `refunds.parquet` | 335,647 | 325,642 |
| Cancelled orders | 8,661 | Excluded `CANCELLED` rows from delivered orders table | 325,642 | 316,981 |

- **Row reconciliation:** `340,249 = 316,981 (delivered) + 10,005 (refunds) + 8,661 (cancelled) + 3,702 (duplicates) + 900 (test)`.
- **Refund match:** `INR 3,374,553.45` in `orders.parquet` == `INR 3,374,553.45` in `refunds.parquet`.
- **Tests (`tests/test_clean.py` + `tests/test_app.py`):** **17/17 passed**; removing UTC→IST conversion triggered 3 failures as expected, then restored.

## Unit Economics (M2, `sql/margin.sql` & `src/economics.py`)

Last delivered order date: `2026-11-22` (full day, hours `0–23`). Store-night grid: `16 × 56 = 896` store-nights (`0` empty store-nights; `INR 2,060,800.00` total store cost reconciled exactly).

### Night vs Day (Since Launch, Headline Cost-Sheet Formula)

| Period | Orders | Net Rev / Ord | Rider Cost | Pkg Cost | Before Store | Store Cost Total | Margin / Ord (INR) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| night | 29,343 | 113.71 | 58.00 | 7.00 | 48.71 | 2,060,800.00 | **-21.52** |
| day | 144,383 | 138.99 | 34.81 | 7.00 | 97.17 | 0.00 | **97.17** |

### By City (Night, Since Launch — Sums Reconciled to Totals)

| City | Night Orders | Before Store (INR) | Store Cost (INR) | Store Cost / Ord | Margin / Ord (INR) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hyderabad | 5,061 | 251,303.83 | 515,200.00 | 101.80 | -52.14 |
| Gurugram | 5,239 | 249,820.05 | 515,200.00 | 98.34 | -50.65 |
| Mumbai | 8,973 | 430,778.42 | 515,200.00 | 57.42 | -9.41 |
| Bengaluru | 10,070 | 497,384.28 | 515,200.00 | 51.16 | -1.77 |
| **Total** | **29,343** | **1,429,286.57** | **2,060,800.00** | **70.23** | **-21.52** |

*City sums rounded to 2 decimals add to `1,429,286.58` (1-paisa rounding).*

### Refund Sensitivity (Since Launch)

| Period | Scenario | Orders | Total Refunds (INR) | Margin / Ord (INR) |
| --- | --- | ---: | ---: | ---: |
| night | Headline (no refund deduction) | 29,343 | 378,998.28 | **-21.52** |
| night | (a) Refunds reduce revenue by 22% | 29,343 | 378,998.28 | **-24.36** |
| night | (b) Refunds reduce revenue by 100% | 29,343 | 378,998.28 | **-34.44** |
| day | Headline (no refund deduction) | 144,383 | 1,503,782.75 | **97.17** |
| day | (a) Refunds reduce revenue by 22% | 144,383 | 1,503,782.75 | **94.88** |
| day | (b) Refunds reduce revenue by 100% | 144,383 | 1,503,782.75 | **86.76** |

## The 12 Business Questions & SQL Queries (M3)

All answers are computed directly by DuckDB SQL files in `sql/q01.sql`–`sql/q12.sql`.
Definitions: **night** = `[00:00:00, 04:00:00)` IST; **since launch** = `>= 2026-09-28 00:00:00` IST; **money** = INR.

### Summary Table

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

### Detailed Answers & Queries

#### Q1: How many delivered orders are there after cleaning (all 16 weeks)?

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

#### Q2: What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.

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

#### Q3: What share of orders since launch are night orders (%)?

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

#### Q4: What is the average order value (GMV) of night orders and of day orders since launch?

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

#### Q5: What is the on-time % (delivered within the promised minutes) for night and for day orders since launch?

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

#### Q6: What is the contribution margin per order for night and for day orders since launch?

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

#### Q7: Which city has the most negative contribution margin per night order?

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

#### Q8: What is the night repeat rate: of customers with at least one night order since launch, what % placed 2 or more?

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

#### Q9: What is the refund rate (refunded GMV as % of GMV) for night and for day orders since launch?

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

#### Q10: How many duplicate order rows did you remove?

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

#### Q11: How many raw rows have timestamps stamped in UTC?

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

#### Q12: Experiment: how many night orders per assigned user did the free-delivery group and the control group place since launch, and what is the % lift?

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

## Experiment Readout (M4, `src/experiment.py`, `SEED = 42, B = 2,000`)

- **Randomisation & balance:** `free_delivery = 21,098`, `control = 20,902` (`42,000` total); 50/50 chi-square `p = 0.3389`; city chi-square `p = 0.4925`; `|SMD| < 0.05` across all numeric covariates (`pre_orders`: `-0.0021`, `pre_gmv`: `-0.0061`, `pre_aov`: `-0.0158`, `signup_days`: `+0.0255`).
- **Treatment check:** Only post-launch **night** `delivery_fee` differs (`control = INR 25.00`, `free_delivery = INR 0.00`); day fee is `INR 15.00` in both groups; `SAVE15` / `NIGHT15` shares are ~18% in both groups.

### Headline Effects, CUPED & Holm Correction

| Metric | Free | Control | Diff | 95% CI | Raw p | Holm p | Role |
| --- | ---: | ---: | ---: | --- | ---: | ---: | --- |
| `total_margin_per_user_NO_store_INR` | 364.37 | 371.84 | **-7.47** | [-13.69, -1.39] | 0.0160 | 0.0160 | **PRIMARY** |
| `night_orders_per_user` | 0.7467 | 0.6501 | **+0.0966** | [+0.0668, +0.1264] | 0.0005 | 0.0035 | Secondary |
| `night_margin_per_user_NO_store_INR` | 27.82 | 40.30 | **-12.48** | [-14.19, -10.77] | 0.0005 | 0.0035 | Secondary |
| `night_margin_per_user_WITH_alloc_store_INR` | -24.58 | -5.41 | **-19.17** | [-20.52, -17.85] | 0.0005 | 0.0035 | Secondary |
| `total_margin_per_user_WITH_alloc_store_INR` | 311.97 | 326.13 | **-14.16** | [-20.41, -7.85] | 0.0005 | 0.0035 | Secondary |
| `day_orders_per_user` (cannibalisation) | 3.4539 | 3.4213 | +0.0326 | [-0.0247, +0.0907] | 0.2789 | 0.8366 | Secondary |
| `night_conversion` | 0.2153 | 0.2118 | +0.0035 | [-0.0043, +0.0114] | 0.3773 | 0.8366 | Secondary |
| `night_aov_INR` (buyers only) | 475.54 | 474.54 | +0.99 | [-4.13, +5.98] | 0.6992 | 0.8366 | Secondary |

*Note: `night_aov` compares only customers with `>= 1` night order (`free = 4,542`, `control = 4,426`), so it is not a clean randomised comparison.*

### CUPED & MDE (80% Power, α = 0.05)

- `night_orders_per_user` (vs `pre_orders`, `r = 0.0082`): CUPED **`+0.0966`**, CI `[+0.0662, +0.1260]`, MDE `0.0423`.
- `night_margin_per_user_NO_store_INR` (vs `pre_cbs`, `r = 0.0068`): CUPED **`-12.4733`**, CI `[-14.1524, -10.7413]`, MDE `INR 2.40`.
- `total_margin_per_user_NO_store_INR` (vs `pre_cbs`, `r = 0.5354`, **28.67% variance reduction**): CUPED **`-6.2603`**, CI `[-11.5421, -1.0939]`, CI width `-15.05%`, MDE **`INR 7.61`** (down from `INR 9.02`).

### Fee Waiver vs Extra-Order Decomposition (Night, NO Store Cost)

| Component | INR / Assigned User |
| --- | ---: |
| 1. Waived fee on baseline (control-level) orders | -16.2532 |
| 2. Margin gained from extra night orders (at INR 0 fee) | +3.5983 |
| 3. Basket/discount mix diff on baseline orders | +0.1776 |
| **Total (`free - control` night margin/user)** | **-12.4774** |

### Novelty Check: Weekly Night Order Lift (All 8 Weeks Complete)

| Week | Start | Free Rate | Control Rate | Lift % | 95% CI |
| ---: | --- | ---: | ---: | ---: | --- |
| 1 | 2026-09-28 | 0.10840 | 0.07937 | **+36.57%** | [+26.77%, +46.78%] |
| 2 | 2026-10-05 | 0.10034 | 0.07889 | +27.19% | [+18.24%, +36.90%] |
| 3 | 2026-10-12 | 0.09536 | 0.08511 | +12.05% | [+4.21%, +20.06%] |
| 4 | 2026-10-19 | 0.09044 | 0.07904 | +14.42% | [+6.01%, +23.52%] |
| 5 | 2026-10-26 | 0.08830 | 0.08014 | +10.19% | [+2.19%, +18.34%] |
| 6 | 2026-11-02 | 0.09167 | 0.08148 | +12.51% | [+4.36%, +21.05%] |
| 7 | 2026-11-09 | 0.08797 | 0.08186 | +7.47% | [-0.66%, +16.19%] |
| 8 | 2026-11-16 | 0.08423 | 0.08425 | **-0.03%** | [-7.42%, +7.52%] |

Linear trend: **`-4.258 pp/week`** (`SE = 0.830`, `R² = 0.814`, **`p = 0.0022`**). Key distinction: the experiment tests **waiving the INR 25 fee**, not whether night delivery as a whole makes money.

## Decision Scenarios (`src/recommend.py`)

Built from since-launch cleaned data (**56 nights = 8 full weeks**, scaled to **4 weeks** = `× 28 / 56`).
Every number is computed by `src/recommend.py` from `data/clean/` and `data/raw/cost_sheet.json`.

### 1. Scenario Table (INR per 4 weeks)

| scenario | orders_per_4w | margin_per_4w_inr | delta_vs_a_4w_inr | key_assumptions |
| --- | --- | --- | --- | --- |
| (a) Keep as is | 14,672 | -315,757 | 0 | Current blended fee (~INR 0/25 split), all 16 stores open 00-04 IST, store cost INR 2,300/store-night. Matches Prompt 4 (INR -21.52/order). |
| (b) Charge INR 25 fee to everyone | 13,653 to 14,672 | -184,133 to -120,983 | +131,624 to +194,774 | Low: 8-wk avg exp retention (87.1% of free orders kept). High: Wk 8 steady-state (100.0% kept after novelty faded). All 16 stores open; 0% day-shift assumed. Unit margin = INR 61.99/order. |
| (c) Shorter hours (00:00-02:00) | 10,538 to 11,572 | -518,455 to 46,939 | -202,698 to +362,696 | Low: 0% fixed-cost saving (full shift paid), 0% of 02-04 orders shift. Mid (0% shift, 50% cost saving): INR -3,255/4w. High: 50% cost saving (INR 1,150/night) + 25% of 02-04 orders shift to 00-02. |
| (d) Close 8 weakest (Gurugram, Hyderabad) | 9,522 night | -51,119 to 48,971 | +264,638 to +364,728 | Keeps 8 stronger stores at current blended fee; saves 8 store-nights. Low: 0% of closed-city night orders move to day. High: 20% move to day (INR 97.17/order). |
| (b)+(d) Combined: INR 25 fee + close Gurugram, Hyderabad | 8,859 to 9,522 | 32,973 to 73,968 | +348,729 to +389,725 | INR 25 fee on 8 stronger stores; closes 8 weakest. Low: 8-wk avg retention (87.1%); High: Wk 8 (100.0%). Conservative: 0% day-shift assumed for lost/closed orders. |
| (e) Stop night delivery | 0 night | 0 to 356,423 | +315,757 to +672,180 | Saves 100% of night store cost. Does NOT assume 100% move to day: Low = 0% shift to day (all lost); High = 25% shift to day (INR 97.17/order). |

### 2. Night Store Performance vs Break-Even

- Current blended fee network break-even: **47.22 orders/store-night** (only `SBEN01` clears **its own** store break-even of **45.99** at **46.21** orders/store-night, `INR +318/4w`, because its avg contribution before store is `INR 50.01`).
- At **INR 25 fee for everyone** (`INR 61.99` before store), network break-even drops to **37.11 orders/store-night**.

| store_id | city | night_orders | sum_cbs | orders_per_store_night | avg_cbs_blended | breakeven_blended | breakeven_at_25_fee | margin_per_4w_inr | gap_vs_be_25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SHYD00 | Hyderabad | 1260 | 60,986.51 | 22.50 | 48.40 | 47.52 | 37.11 | -33,906.75 | -14.61 |
| SGUR01 | Gurugram | 1340 | 61,363.18 | 23.93 | 45.79 | 50.23 | 37.11 | -33,718.41 | -13.18 |
| SGUR00 | Gurugram | 1269 | 61,383.37 | 22.66 | 48.37 | 47.55 | 37.11 | -33,708.32 | -14.44 |
| SHYD02 | Hyderabad | 1240 | 61,779.42 | 22.14 | 49.82 | 46.16 | 37.11 | -33,510.29 | -14.96 |
| SGUR03 | Gurugram | 1322 | 62,508.34 | 23.61 | 47.28 | 48.64 | 37.11 | -33,145.83 | -13.50 |
| SHYD01 | Hyderabad | 1263 | 62,729.85 | 22.55 | 49.67 | 46.31 | 37.11 | -33,035.08 | -14.55 |
| SGUR02 | Gurugram | 1308 | 64,565.16 | 23.36 | 49.36 | 46.59 | 37.11 | -32,117.42 | -13.75 |
| SHYD03 | Hyderabad | 1298 | 65,808.05 | 23.18 | 50.70 | 45.37 | 37.11 | -31,495.98 | -13.93 |
| SMUM03 | Mumbai | 2245 | 102,739.10 | 40.09 | 45.76 | 50.26 | 37.11 | -13,030.45 | 2.98 |
| SMUM01 | Mumbai | 2248 | 106,810.26 | 40.14 | 47.51 | 48.41 | 37.11 | -10,994.87 | 3.04 |
| SMUM00 | Mumbai | 2169 | 106,967.30 | 38.73 | 49.32 | 46.64 | 37.11 | -10,916.35 | 1.63 |
| SMUM02 | Mumbai | 2311 | 114,261.75 | 41.27 | 49.44 | 46.52 | 37.11 | -7,269.12 | 4.16 |
| SBEN02 | Bengaluru | 2494 | 121,944.40 | 44.54 | 48.90 | 47.04 | 37.11 | -3,427.80 | 7.43 |
| SBEN00 | Bengaluru | 2517 | 122,847.38 | 44.95 | 48.81 | 47.12 | 37.11 | -2,976.31 | 7.84 |
| SBEN03 | Bengaluru | 2471 | 123,155.88 | 44.12 | 49.84 | 46.15 | 37.11 | -2,822.06 | 7.02 |
| SBEN01 | Bengaluru | 2588 | 129,436.62 | 46.21 | 50.01 | 45.99 | 37.11 | 318.31 | 9.11 |

### 3. Night Hour Breakdown (00:00–04:00 IST)

| hour | orders | sum_cbs | order_share_pct | avg_cbs_inr | orders_per_4w | contrib_before_store_4w_inr |
| --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 12,281.00 | 599,957.61 | 41.85 | 48.85 | 6,140.50 | 299,978.80 |
| 1.00 | 8,796.00 | 423,932.93 | 29.98 | 48.20 | 4,398.00 | 211,966.46 |
| 2.00 | 5,303.00 | 259,490.41 | 18.07 | 48.93 | 2,651.50 | 129,745.20 |
| 3.00 | 2,963.00 | 145,905.62 | 10.10 | 49.24 | 1,481.50 | 72,952.81 |

### 4. Recommendation

**Do (b)+(d): end the free night delivery waiver (charge INR 25 to everyone) and pause night operations at the 8 weakest stores (Gurugram, Hyderabad), keeping Bengaluru and Mumbai open.**

- **Conditional on daytime spillover:** Under zero daytime spillover, **(b)+(d)** flips night delivery from **INR -315,757 / 4 weeks** to **INR 32,973 / 4 weeks** (`87.1%` retention) or **INR 73,968 / 4 weeks** (`100.0%` retention). However, **the recommendation depends on the unknown day-shift rate** for closed night orders (see Section 5).
- **Why (b) alone is not enough:** Charging INR 25 to everyone improves the total to **INR -184,133 to -120,983 / 4 weeks**, leaving Gurugram and Hyderabad well below the **37.11** orders/store-night break-even.
- **Why (c) shorter hours is riskier:** Unless fixed shift costs actually scale down proportionally with hours (02–04 closed), cutting hours destroys positive contribution before store cost without reducing the full nightly shift bill.
- **Why not (e) stop entirely?** Stopping guarantees `INR 0` night loss at 0% day shift, whereas **(b)+(d)** earns **INR 32,973 to 73,968 / 4 weeks** at 0% day shift. If the true day-shift rate exceeds the flip threshold below, **(e) Stop** wins instead.

### 5. Which Assumption Would Flip This Recommendation?

1. **Same day-shift rate `s` applied to every closed/lost night order in both options:** If `s` exceeds **3.83%–7.99%** (assuming shifted orders earn the average day margin of `INR 97.17`/order), **(e) Stop** beats **(b)+(d)**. Shifted night orders may earn **less** than the average day order because night baskets are smaller (at night-sized basket margin with day fee/rider/pkg = `INR 75.32`/order, the flip range is **4.94%–10.31%**). Because `s` is unknown, the recommendation depends on this rate.
2. **Break-even order loss under INR 25 fee:** Charging INR 25 stops breaking even if order loss exceeds **7.29%** in **Mumbai** (`40.06` → `37.14`/sn), **17.25%** in **Bengaluru** (`44.96` → `37.20`/sn), or **12.55%** for **Bengaluru + Mumbai combined** (`42.51` → `37.17`/sn).
3. **True fixed store cost / refund treatment:** If refunds reduce revenue by 100% (sensitivity (b) in M2) or hidden night overhead exceeds INR 2,300/store-night, the 8 kept stores need a higher break-even.

### 6. Measurable 4-Week Review Condition

Review **4 weeks after switching to INR 25 fee in Bengaluru & Mumbai** (pausing Gurugram & Hyderabad):
- **Keep open** any store achieving **`>= 37.1` orders/store-night** AND **non-negative 4-week contribution margin (including empty store-nights)**.
- **Pause / close** any store averaging **`< 37.1` orders/store-night** for 2 consecutive weeks (especially Mumbai stores sitting near break-even).
- **Track guardrail metrics:** refund rate (keep `< 3%` at night), on-time `%` (keep `>= 75%`), and day orders per active customer (watch for spillover if re-evaluating `(e)`).
- **Re-pilot Gurugram/Hyderabad** only if demand density or a lower-cost dark-store model brings expected volume above break-even.

## Bonus Analysis 1: Night vs Non-Night Day Orders (`src/night_day_association.py`)

**Short answer (observational association only, NOT causal):** After matching night users and non-night users 1-to-1 on city and exact pre-launch day order count, we find **no clear association** between ordering at night and ordering more during the day. All confidence intervals span zero (uncertainty, not proof of zero effect).

> **Important caveat:** Customers chose whether to order at night themselves (self-selection). Even after matching on city and pre-launch day orders, this analysis **cannot** show that night delivery caused any difference in daytime ordering.

### 1. Unmatched Comparison (all 42,000 customers)

| sample | metric | night_users_mean | non_night_mean | diff | ci_95_low | ci_95_high | p_value |
| --- | --- | --- | --- | --- | --- | --- | --- |
| unmatched | pre_day_orders | 3.4539 | 3.3991 | 0.0548 | -0.0162 | 0.1258 | 0.1302 |
| unmatched | post_day_orders | 3.4391 | 3.4373 | 0.0018 | -0.0694 | 0.0731 | 0.9602 |
| unmatched | change_post_minus_pre (DiD) | -0.0148 | 0.0382 | -0.053 | -0.1141 | 0.0081 | 0.0889 |

- Unmatched post-launch difference: **+0.0018** day orders/customer (95% CI `[-0.0694, +0.0731]`, `p = 0.9602`).
- Unmatched difference-in-differences (`post - pre`): **-0.0530** (95% CI `[-0.1141, +0.0081]`, `p = 0.0889`).

### 2. Exact 1-to-1 Matched Comparison (`city` + `pre_day` orders)

Matched **8,966 of 8,968** night users (**99.98%**) 1-to-1 without replacement to non-night users with the **exact same city and pre-launch day order count** (`SEED = 42`). Pre-launch balance is exact by construction (`pre_day` diff = `0.0000`, city mix identical).

| sample | metric | night_users_mean | non_night_mean | diff | ci_95_low | ci_95_high | p_value |
| --- | --- | --- | --- | --- | --- | --- | --- |
| matched_1to1 | pre_day_orders | 3.4498 | 3.4498 | 0.0 | -0.0886 | 0.0886 | 1.0 |
| matched_1to1 | post_day_orders | 3.4369 | 3.5014 | -0.0646 | -0.1545 | 0.0254 | 0.1595 |
| matched_1to1 | change_post_minus_pre (DiD) | -0.0129 | 0.0516 | -0.0646 | -0.1417 | 0.0125 | 0.1007 |

- Matched post-launch difference: **-0.0646** day orders/customer (95% CI `[-0.1545, +0.0254]`, `p = 0.1595`).

### 3. Stratified Check by Pre-Launch Day Order Bucket

| pre_day_bucket | night_users | non_night_users | night_post_day_mean | non_night_post_day_mean | diff | p_value |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 1193 | 4563 | 1.2121 | 1.2792 | -0.0671 | 0.1579 |
| 1 | 1507 | 5790 | 1.8739 | 1.9178 | -0.0439 | 0.3749 |
| 2-3 | 2720 | 9887 | 2.8206 | 2.8269 | -0.0064 | 0.8924 |
| 4-6 | 2233 | 8063 | 4.3283 | 4.33 | -0.0018 | 0.9785 |
| 7+ | 1315 | 4729 | 7.0228 | 7.1341 | -0.1113 | 0.3315 |

### 4. Why This Is an Association, Not Proof of Causation or Habit

- **Self-selection:** Customers who try night delivery may differ in unobserved ways (work schedules, household size, income, app engagement, promotions).
- **No random assignment:** Unlike the free-delivery experiment (`experiment_assignment.csv`), nobody was randomly assigned to be a night user.
- **Uncertainty vs zero:** Confidence intervals spanning `0` mean any true association is smaller than what this sample can distinguish from random noise — not proof that zero difference exists.
- **Consistency with the experiment:** This observational check lines up directionally with the randomised free-delivery check on day orders (`+0.0326`, 95% CI `[-0.0247, +0.0907]`, `p = 0.2789`).

## Bonus Analysis 2: 4-Week Night Demand Forecast (`src/forecast.py`)

> **History caveat:** Only **56 days (8 weeks)** of night history exist (`2026-09-28` to `2026-11-22`), including the early launch novelty spike in weeks 1–3. Treat long-horizon trend extrapolations cautiously.

### 1. Time-Ordered Holdout Comparison

- Train: **42 days** (`2026-09-28` to `2026-11-08` — weeks 1–6).
- Holdout: **14 days** (`2026-11-09` to `2026-11-22` — weeks 7–8). Verified zero future leakage.

| model | mae | rmse | mape_pct | cov_80_pct | cov_95_pct |
| --- | --- | --- | --- | --- | --- |
| Seasonal naive (same weekday) | 19.36 | 27.33 | 3.91 | 92.90 | 100.00 |
| Trend + weekday OLS | 23.60 | 26.70 | 4.61 | 92.90 | 100.00 |

**Selected model (lower holdout RMSE):** **Trend + weekday OLS**.

- Simple OLS trend on training weeks 1–6: **`-10.04` orders/day per week** (pulled down by weeks 1–3 launch novelty).

### 2. Forecast vs Orders-per-Store-Night Break-Even

- Total forecasted night orders (next 4 weeks: `2026-11-23` to `2026-12-20`): **`13,433`** (`479.7` orders/day).
- Break-even at **INR 25 fee for everyone** (`INR 61.99` before store): **`37.11` orders/store-night**.
- Break-even at **current blended fee** (`INR 48.71` before store): **`47.22` orders/store-night**.

| scope | fc_orders_store_night | ci95_low | ci95_high | be_at_25_fee | gap_vs_be_25 | be_blended |
| --- | --- | --- | --- | --- | --- | --- |
| All (16 stores) | 29.98 | 26.40 | 33.57 | 37.11 | -7.12 | 47.22 |
| Bengaluru (4 stores) | 41.16 | 36.24 | 46.08 | 37.11 | 4.05 | 47.22 |
| Mumbai (4 stores) | 36.68 | 32.29 | 41.06 | 37.11 | -0.43 | 47.22 |
| Gurugram (4 stores) | 21.41 | 18.85 | 23.97 | 37.11 | -15.69 | 47.22 |
| Hyderabad (4 stores) | 20.69 | 18.21 | 23.16 | 37.11 | -16.42 | 47.22 |

### 3. Daily 4-Week Forecast Table

*Full 28-row daily forecast table moved to **Appendix A** at the end of this report.*

### 4. Limitations

- Only 8 weeks of data exist — no holiday/seasonality history.
- If Zippto ends the free night delivery waiver (Scenario (b)+(d)), forecasted volume should be adjusted downward using the experiment demand response range (`87.1%–100.0%` retention).

## Assumptions Summary (`docs/assumptions.md`)

Every assumption made during the project is recorded here.

*Full assumptions table moved to **Appendix B** at the end of this report.*

## AI Judgment

**Where AI helped:** AI drafted the pipeline scripts (`src/clean.py`, `src/economics.py`, `src/questions.py`, `src/experiment.py`, `src/recommend.py`, `src/build_report.py`), DuckDB SQL (`sql/margin.sql`, `sql/q01.sql`–`q12.sql`), automated tests (`tests/`), and the Streamlit dashboard (`app/streamlit_app.py`).

**How each result was verified (who ran each check):**
- **Cleaning (M1):** Read-only raw profiling first (**AI**); exact row reconciliation `340,249 = 316,981 + 10,005 + 8,661 + 3,702 + 900` (**automated test**); refund totals matched `INR 3,374,553.45` (`diff = 0.00000001`, **automated test**); `17/17` pytest checks passed (**automated test**); **AI** temporarily removed `tz_convert("Asia/Kolkata")`, confirmed 3 tests failed, restored `src/clean.py` (`git diff` empty), and re-ran `pytest` (`17 passed`).
- **Unit economics (M2):** Store-night grid `896 = 16 × 56` and total store cost `INR 2,060,800.00` (**automated assertion / AI**); independent Bengaluru night margin query matched `-1.769188` to 6 decimals (**AI**); **AI** recomputed 3 delivered night orders since launch step by step (`O0165436`: `-0.9646`, `O0165437`: `36.4552`, `O0165438`: `0.5460` — all matched `data/clean/order_economics.parquet` with `diff = 0`).
- **12 Questions (M3):** Independent `pandas` checks matched DuckDB SQL for Q3, Q4, Q8, and Q12, Q2 city net GMV summed to `INR 95,121,024.41`, and Q10 (`3,702`) / Q11 (`102,224`) matched raw counts (**automated script / AI**).
- **Experiment & Bonus (M4/Bonus):** Two consecutive `src/experiment.py` runs (`SEED = 42`) produced byte-identical output (**AI**); treatment check confirmed only night fee differed (`INR 0` vs `INR 25`, **automated assertion**); waived-fee decomposition matched `-12.4774` exactly (**automated assertion**); CUPED shift (`-7.4650 → -6.2603`) matched random `pre_cbs` diff `-2.1710 × -0.5549 = +1.2047` (**AI**); forecast time split verified `2026-11-08 < 2026-11-09` (**automated assertion / AI**).
- **Dashboard & Report (M5/M6):** 6 headless `AppTest` checks verified Q1, since-launch night KPIs, empty pre-launch night handling, and synthetic empty store-nights (**automated test**). `docs/cfo_memo.pdf` page count checked programmatically (`1 page`, **automated check**); rendered PDF pages visually inspected (**AI**). Live Streamlit dashboard deployed and link provided (**me**).

**Real mistakes AI made and how they were caught:**
1. **Hard-coded rough estimates instead of computing them (`src/recommend.py`):** While drafting the flip-assumption note, AI initially wrote `~10–15%` daytime spillover and later `>25–30%` order loss instead of computing exact thresholds. Checking the math replaced both with live formulas: same-rate day-shift flip **`3.83%–7.99%`** (at avg day margin) / **`4.94%–10.31%`** (at night-sized basket margin), and break-even order losses of **`7.29%`** (Mumbai), **`17.25%`** (Bengaluru), and **`12.55%`** (combined).
2. **Comparing `SBEN01` against the wrong break-even (`docs/cfo_memo.md`):** An earlier memo line said `SBEN01` cleared the network break-even `47.22` at `46.21` orders/store-night. Re-checking showed `SBEN01` clears **its own** store break-even (`45.99`), not the network's `47.22`.
3. **Misleading `% lift` sign on negative numbers (`src/experiment.py`):** Applying `(free / control - 1) × 100` to `night_margin_per_user_WITH_alloc_store_INR` printed **`+354.64%`** because *both* numbers were negative (`-24.58` vs `-5.41`). Reading the row alongside `diff = -19.17` caught that it meant **~355% more negative**, not a positive lift.
4. **Minor implementation/formatting bugs caught by execution and visual review:** Deprecated `dt.dayofweek` in `src/clean.py` (fixed to `dt.day_of_week`), `AppTest.from_file` relative path bug in `tests/test_app.py`, and PDF layout issues (stray backslash escapes, orphaned heading, wrapped dates) caught visually and fixed.

Full step-by-step log: `docs/ai_log.md`.

## Links

- **GitHub Repository:** [https://github.com/abhinavt1325/project-zippto](https://github.com/abhinavt1325/project-zippto)
- **Live Streamlit Dashboard:** [https://myzippto-night-owl.streamlit.app/](https://myzippto-night-owl.streamlit.app/)

## Appendix

### Appendix A — Daily 4-Week Night Demand Forecast (28 Days)

| dt | weekday_name | pred | lo80 | hi80 | lo95 | hi95 |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-11-23 | Monday | 483.60 | 447.40 | 519.80 | 427.60 | 539.60 |
| 2026-11-24 | Tuesday | 496.80 | 460.60 | 533.00 | 440.80 | 552.80 |
| 2026-11-25 | Wednesday | 505.30 | 469.10 | 541.50 | 449.30 | 561.30 |
| 2026-11-26 | Thursday | 476.30 | 440.10 | 512.50 | 420.30 | 532.30 |
| 2026-11-27 | Friday | 493.10 | 456.90 | 529.30 | 437.10 | 549.10 |
| 2026-11-28 | Saturday | 487.60 | 451.40 | 523.80 | 431.60 | 543.60 |
| 2026-11-29 | Sunday | 492.90 | 456.80 | 529.10 | 436.90 | 548.90 |
| 2026-11-30 | Monday | 476.20 | 439.50 | 512.90 | 419.40 | 533.00 |
| 2026-12-01 | Tuesday | 489.50 | 452.70 | 526.20 | 432.70 | 546.20 |
| 2026-12-02 | Wednesday | 498.00 | 461.20 | 534.70 | 441.20 | 554.70 |
| 2026-12-03 | Thursday | 469.00 | 432.20 | 505.70 | 412.20 | 525.70 |
| 2026-12-04 | Friday | 485.70 | 449.00 | 522.40 | 428.90 | 542.50 |
| 2026-12-05 | Saturday | 480.20 | 443.50 | 516.90 | 423.40 | 537.00 |
| 2026-12-06 | Sunday | 485.60 | 448.90 | 522.30 | 428.80 | 542.40 |
| 2026-12-07 | Monday | 468.80 | 431.50 | 506.10 | 411.10 | 526.60 |
| 2026-12-08 | Tuesday | 482.10 | 444.80 | 519.40 | 424.40 | 539.80 |
| 2026-12-09 | Wednesday | 490.60 | 453.30 | 527.90 | 432.90 | 548.30 |
| 2026-12-10 | Thursday | 461.60 | 424.30 | 498.90 | 403.90 | 519.30 |
| 2026-12-11 | Friday | 478.30 | 441.00 | 515.60 | 420.60 | 536.10 |
| 2026-12-12 | Saturday | 472.80 | 435.50 | 510.10 | 415.10 | 530.60 |
| 2026-12-13 | Sunday | 478.20 | 440.90 | 515.50 | 420.50 | 535.90 |
| 2026-12-14 | Monday | 461.50 | 423.50 | 499.50 | 402.70 | 520.30 |
| 2026-12-15 | Tuesday | 474.70 | 436.70 | 512.70 | 415.90 | 533.50 |
| 2026-12-16 | Wednesday | 483.20 | 445.20 | 521.20 | 424.40 | 542.00 |
| 2026-12-17 | Thursday | 454.20 | 416.20 | 492.20 | 395.40 | 513.00 |
| 2026-12-18 | Friday | 471.00 | 433.00 | 509.00 | 412.20 | 529.80 |
| 2026-12-19 | Saturday | 465.50 | 427.50 | 503.50 | 406.70 | 524.30 |
| 2026-12-20 | Sunday | 470.80 | 432.80 | 508.80 | 412.00 | 529.60 |

### Appendix B — Complete Project Assumptions (`docs/assumptions.md`)

| Date | Step | Assumption | Notes |
| --- | --- | --- | --- |
| 2026-12-24 | Definitions (Prompt 0) | Night is `[00:00:00, 04:00:00)` IST; day is all else. | Matches `data/raw/questions.md`. |
| 2026-12-24 | Definitions (Prompt 0) | Since launch is `>= 2026-09-28 00:00:00` IST. | Matches `data/raw/questions.md` (week 9 launch). |
| 2026-12-24 | Definitions (Prompt 0) | All monetary values are in INR. | Matches `cost_sheet.json` notes and `questions.md`. |
| 2026-12-24 | Step 1 (Repo & loading) | Local dependencies use Python `venv` (`.venv`) + `pip` + pinned `requirements.txt`. | Avoids global installs and matches standard Python reproducibility. |
| 2026-12-24 | Step 1 (Repo & loading) | Initialized a local git repository in `d:\zippto project` (subsequently pushed to `origin/main` on GitHub). | Required to verify `.gitignore` excludes `data/raw/` via `git status`. |
| 2026-12-24 | Step 1 (Repo & loading) | Low-cardinality profiling threshold is `<= 20` distinct values (including nulls). | Easy to inspect categorical fields without dumping ID columns. |
| 2026-12-24 | Step 2 (M1 Cleaning) | When duplicate `order_id` rows are identical on all cleaned/business columns, keep the first row (`keep="first"`). | `source_system` can differ across identical copies (`app` vs `legacy_pos`), while all business fields match. |
| 2026-12-24 | Step 2 (M1 Cleaning) | `week_start` is Monday `00:00:00` IST of the order's week. | Matches dataset README (16 weeks starting Monday `2026-08-03`). |
| 2026-12-24 | Step 2 (M1 Cleaning) | Parquet files are written using DuckDB (`COPY ... TO ... (FORMAT PARQUET)`). | Uses the project's existing DuckDB dependency without adding `pyarrow`. |
| 2026-12-24 | Step 2 (M1 Cleaning) | Raw `created_at` string is dropped in `data/clean/orders.parquet` and replaced by standardized naive IST `created_ist`. | Prevents accidental use of mixed UTC/IST raw strings downstream. |
| 2026-12-24 | Step 3 (Tests) | Added `pytest` to `.venv` and pinned it in `requirements.txt`. | Needed to run unit and whole-data assertions in `tests/test_clean.py`. |
| 2026-12-25 | Step 4 (M2 Economics) | Headline unit economics follow `cost_sheet.json` literally (`net_revenue = 0.22*(gmv - discount) + delivery_fee`, no refund deduction); refund deductions of 22% and 100% are reported in a sensitivity table. | Matches `cost_sheet.json` notes and prompt instructions. |
| 2026-12-25 | Step 4 (M2 Economics) | By-hour night margin uses per-order `allocated_store_cost` (`2300 / orders_in_store_night`) because fixed store-night cost applies to the whole `00:00-04:00` window, not a single hour. | Reported alongside `contrib_before_store` so both views are transparent. |
| 2026-12-25 | Step 4 (M2 Economics) | Kept `empty_store_nights.parquet` as a separate table added back to every total even though it has 0 rows in this dataset. | Guarantees empty store-nights can never be silently dropped if the data changes. |
| 2026-12-25 | Step 6 (M4 Experiment) | Added `scipy` to `.venv` and pinned it in `requirements.txt`. | Used for standard chi-square, contingency, Welch t-test, and OLS trend tests in `src/experiment.py`. |
| 2026-12-25 | Step 6 (M4 Experiment) | Customer-level bootstrap uses fixed `SEED = 42` and `B = 2,000` resamples; p-values use mean-centered null bootstrap with `+1/(B+1)` finite-sample correction. | Guarantees deterministic, reproducible outputs and avoids literal zero p-values. |
| 2026-12-25 | Step 6 (M4 Experiment) | Reported night/total contribution margin per assigned user both without store cost (incremental waiver view) and with allocated store cost (reference view). | Fixed INR 2,300/store-night is shared across both experiment groups. |
| 2026-12-26 | Step 7 (Prompt 6b) | Declared `total_margin_per_user_NO_store_INR` as the single primary metric; applied Holm–Bonferroni correction across the remaining 7 secondary metrics. | Captures total incremental wallet effect across night and day without shared-store distortion. |
| 2026-12-26 | Step 7 (Prompt 6b) | CUPED uses a separate RNG stream (`SEED + 1`) so original headline unadjusted bootstrap results remain completely unchanged. | Ensures reproducibility and keeps simple results as the headline. |
| 2026-12-26 | Step 8 (M5 Dashboard) | Enriched `data/clean/order_economics.parquet` with `promised_minutes`, `delivered_minutes`, and `experiment_group` (and added `week_start` to `empty_store_nights.parquet`) during offline build in `src/economics.py`. | Lets `app/streamlit_app.py` read strictly from `data/clean/` with relative paths. |
| 2026-12-26 | Step 8 (M5 Dashboard) | Added `streamlit` to `.venv` and pinned it (with dependencies) in `requirements.txt`. | Needed for `app/streamlit_app.py` and `AppTest` verification. |
| 2026-12-26 | Step 8 (M5 Dashboard) | Empty store-nights are included when `00-04` is selected and `experiment_group == "All"`; excluded (with explicit on-page label) when filtering to a single experiment group or day-only hours. | Avoids charging shared store fixed costs to a single experiment arm or to daytime hours. |
| 2026-12-26 | Step 9 (Recommendation) | Scenario (b) uses two demand-response points from the experiment: 8-week average (`control/free` rate) as low end, and Week 8 steady-state (capped at 100% retention) as high end. | Accounts for the statistically significant novelty decay (-4.26 pp/week, p=0.0022). |
| 2026-12-26 | Step 9 (Recommendation) | Lost/closed night orders never assume 100% daytime spillover; ranges show 0%–25% (stop/shorter hours) and 0%–20% (store closures), and (b)+(d) conservatively assumes 0% spillover. | Prevents overstating upside from unobserved customer substitution. |
| 2026-12-26 | Bonus (Forecast) | Time-ordered holdout splits 56 days into 42 train (weeks 1–6) and 14 holdout (weeks 7–8); seasonal naive PI uses 1-week-diff residual std scaled by `sqrt(week_ahead)`. | Zero future leakage; note only 8 weeks of night history exist. |
