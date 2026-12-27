# What Should Zippto Do? — Night Delivery Recommendation

Built from since-launch cleaned data (**56 nights = 8 full weeks**, scaled to **4 weeks** = `× 28 / 56`).
Every number is computed by `src/recommend.py` from `data/clean/` and `data/raw/cost_sheet.json`.

## 1. Scenario Table (INR per 4 weeks)

| scenario | orders_per_4w | margin_per_4w_inr | delta_vs_a_4w_inr | key_assumptions |
| --- | --- | --- | --- | --- |
| (a) Keep as is | 14,672 | -315,757 | 0 | Current blended fee (~INR 0/25 split), all 16 stores open 00-04 IST, store cost INR 2,300/store-night. Matches Prompt 4 (INR -21.52/order). |
| (b) Charge INR 25 fee to everyone | 13,653 to 14,672 | -184,133 to -120,983 | +131,624 to +194,774 | Low: 8-wk avg exp retention (87.1% of free orders kept). High: Wk 8 steady-state (100.0% kept after novelty faded). All 16 stores open; 0% day-shift assumed. Unit margin = INR 61.99/order. |
| (c) Shorter hours (00:00-02:00) | 10,538 to 11,572 | -518,455 to 46,939 | -202,698 to +362,696 | Low: 0% fixed-cost saving (full shift paid), 0% of 02-04 orders shift. Mid (0% shift, 50% cost saving): INR -3,255/4w. High: 50% cost saving (INR 1,150/night) + 25% of 02-04 orders shift to 00-02. |
| (d) Close 8 weakest (Gurugram, Hyderabad) | 9,522 night | -51,119 to 48,971 | +264,638 to +364,728 | Keeps 8 stronger stores at current blended fee; saves 8 store-nights. Low: 0% of closed-city night orders move to day. High: 20% move to day (INR 97.17/order). |
| (b)+(d) Combined: INR 25 fee + close Gurugram, Hyderabad | 8,859 to 9,522 | 32,973 to 73,968 | +348,729 to +389,725 | INR 25 fee on 8 stronger stores; closes 8 weakest. Low: 8-wk avg retention (87.1%); High: Wk 8 (100.0%). Conservative: 0% day-shift assumed for lost/closed orders. |
| (e) Stop night delivery | 0 night | 0 to 356,423 | +315,757 to +672,180 | Saves 100% of night store cost. Does NOT assume 100% move to day: Low = 0% shift to day (all lost); High = 25% shift to day (INR 97.17/order). |

## 2. Night Store Performance vs Break-Even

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

## 3. Night Hour Breakdown (00:00–04:00 IST)

| hour | orders | sum_cbs | order_share_pct | avg_cbs_inr | orders_per_4w | contrib_before_store_4w_inr |
| --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 12,281.00 | 599,957.61 | 41.85 | 48.85 | 6,140.50 | 299,978.80 |
| 1.00 | 8,796.00 | 423,932.93 | 29.98 | 48.20 | 4,398.00 | 211,966.46 |
| 2.00 | 5,303.00 | 259,490.41 | 18.07 | 48.93 | 2,651.50 | 129,745.20 |
| 3.00 | 2,963.00 | 145,905.62 | 10.10 | 49.24 | 1,481.50 | 72,952.81 |

## 4. Recommendation

**Do (b)+(d): end the free night delivery waiver (charge INR 25 to everyone) and pause night operations at the 8 weakest stores (Gurugram, Hyderabad), keeping Bengaluru and Mumbai open.**

- **Conditional on daytime spillover:** Under zero daytime spillover, **(b)+(d)** flips night delivery from **INR -315,757 / 4 weeks** to **INR 32,973 / 4 weeks** (`87.1%` retention) or **INR 73,968 / 4 weeks** (`100.0%` retention). However, **the recommendation depends on the unknown day-shift rate** for closed night orders (see Section 5).
- **Why (b) alone is not enough:** Charging INR 25 to everyone improves the total to **INR -184,133 to -120,983 / 4 weeks**, leaving Gurugram and Hyderabad well below the **37.11** orders/store-night break-even.
- **Why (c) shorter hours is riskier:** Unless fixed shift costs actually scale down proportionally with hours (02–04 closed), cutting hours destroys positive contribution before store cost without reducing the full nightly shift bill.
- **Why not (e) stop entirely?** Stopping guarantees `INR 0` night loss at 0% day shift, whereas **(b)+(d)** earns **INR 32,973 to 73,968 / 4 weeks** at 0% day shift. If the true day-shift rate exceeds the flip threshold below, **(e) Stop** wins instead.

## 5. Which Assumption Would Flip This Recommendation?

1. **Same day-shift rate `s` applied to every closed/lost night order in both options:** If `s` exceeds **3.83%–7.99%** (assuming shifted orders earn the average day margin of `INR 97.17`/order), **(e) Stop** beats **(b)+(d)**. Shifted night orders may earn **less** than the average day order because night baskets are smaller (at night-sized basket margin with day fee/rider/pkg = `INR 75.32`/order, the flip range is **4.94%–10.31%**). Because `s` is unknown, the recommendation depends on this rate.
2. **Break-even order loss under INR 25 fee:** Charging INR 25 stops breaking even if order loss exceeds **7.29%** in **Mumbai** (`40.06` → `37.14`/sn), **17.25%** in **Bengaluru** (`44.96` → `37.20`/sn), or **12.55%** for **Bengaluru + Mumbai combined** (`42.51` → `37.17`/sn).
3. **True fixed store cost / refund treatment:** If refunds reduce revenue by 100% (sensitivity (b) in M2) or hidden night overhead exceeds INR 2,300/store-night, the 8 kept stores need a higher break-even.

## 6. Measurable 4-Week Review Condition

Review **4 weeks after switching to INR 25 fee in Bengaluru & Mumbai** (pausing Gurugram & Hyderabad):
- **Keep open** any store achieving **`>= 37.1` orders/store-night** AND **non-negative 4-week contribution margin (including empty store-nights)**.
- **Pause / close** any store averaging **`< 37.1` orders/store-night** for 2 consecutive weeks (especially Mumbai stores sitting near break-even).
- **Track guardrail metrics:** refund rate (keep `< 3%` at night), on-time `%` (keep `>= 75%`), and day orders per active customer (watch for spillover if re-evaluating `(e)`).
- **Re-pilot Gurugram/Hyderabad** only if demand density or a lower-cost dark-store model brings expected volume above break-even.
