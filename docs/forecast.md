# Bonus: 4-Week Night Demand Forecast

> **History caveat:** Only **56 days (8 weeks)** of night history exist (`2026-09-28` to `2026-11-22`), including the early launch novelty spike in weeks 1–3. Treat long-horizon trend extrapolations cautiously.

## 1. Time-Ordered Holdout Comparison

- Train: **42 days** (`2026-09-28` to `2026-11-08` — weeks 1–6).
- Holdout: **14 days** (`2026-11-09` to `2026-11-22` — weeks 7–8). Verified zero future leakage.

| model | mae | rmse | mape_pct | cov_80_pct | cov_95_pct |
| --- | --- | --- | --- | --- | --- |
| Seasonal naive (same weekday) | 19.36 | 27.33 | 3.91 | 92.90 | 100.00 |
| Trend + weekday OLS | 23.60 | 26.70 | 4.61 | 92.90 | 100.00 |

**Selected model (lower holdout RMSE):** **Trend + weekday OLS**.

- Simple OLS trend on training weeks 1–6: **`-10.04` orders/day per week** (pulled down by weeks 1–3 launch novelty).

## 2. Forecast vs Orders-per-Store-Night Break-Even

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

## 3. Daily 4-Week Forecast Table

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

## 4. Limitations

- Only 8 weeks of data exist — no holiday/seasonality history.
- If Zippto ends the free night delivery waiver (Scenario (b)+(d)), forecasted volume should be adjusted downward using the experiment demand response range (`87.1%–100.0%` retention).
