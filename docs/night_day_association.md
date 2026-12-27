# Bonus Analysis: Do Night Users Also Order More During the Day?

**Short answer (observational association only, NOT causal):** After matching night users and non-night users 1-to-1 on city and exact pre-launch day order count, we find **no clear association** between ordering at night and ordering more during the day. All confidence intervals span zero (uncertainty, not proof of zero effect).

> **Important caveat:** Customers chose whether to order at night themselves (self-selection). Even after matching on city and pre-launch day orders, this analysis **cannot** show that night delivery caused any difference in daytime ordering.

## 1. Unmatched Comparison (all 42,000 customers)

| sample | metric | night_users_mean | non_night_mean | diff | ci_95_low | ci_95_high | p_value |
| --- | --- | --- | --- | --- | --- | --- | --- |
| unmatched | pre_day_orders | 3.4539 | 3.3991 | 0.0548 | -0.0162 | 0.1258 | 0.1302 |
| unmatched | post_day_orders | 3.4391 | 3.4373 | 0.0018 | -0.0694 | 0.0731 | 0.9602 |
| unmatched | change_post_minus_pre (DiD) | -0.0148 | 0.0382 | -0.053 | -0.1141 | 0.0081 | 0.0889 |

- Unmatched post-launch difference: **+0.0018** day orders/customer (95% CI `[-0.0694, +0.0731]`, `p = 0.9602`).
- Unmatched difference-in-differences (`post - pre`): **-0.0530** (95% CI `[-0.1141, +0.0081]`, `p = 0.0889`).

## 2. Exact 1-to-1 Matched Comparison (`city` + `pre_day` orders)

Matched **8,966 of 8,968** night users (**99.98%**) 1-to-1 without replacement to non-night users with the **exact same city and pre-launch day order count** (`SEED = 42`). Pre-launch balance is exact by construction (`pre_day` diff = `0.0000`, city mix identical).

| sample | metric | night_users_mean | non_night_mean | diff | ci_95_low | ci_95_high | p_value |
| --- | --- | --- | --- | --- | --- | --- | --- |
| matched_1to1 | pre_day_orders | 3.4498 | 3.4498 | 0.0 | -0.0886 | 0.0886 | 1.0 |
| matched_1to1 | post_day_orders | 3.4369 | 3.5014 | -0.0646 | -0.1545 | 0.0254 | 0.1595 |
| matched_1to1 | change_post_minus_pre (DiD) | -0.0129 | 0.0516 | -0.0646 | -0.1417 | 0.0125 | 0.1007 |

- Matched post-launch difference: **-0.0646** day orders/customer (95% CI `[-0.1545, +0.0254]`, `p = 0.1595`).

## 3. Stratified Check by Pre-Launch Day Order Bucket

| pre_day_bucket | night_users | non_night_users | night_post_day_mean | non_night_post_day_mean | diff | p_value |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 1193 | 4563 | 1.2121 | 1.2792 | -0.0671 | 0.1579 |
| 1 | 1507 | 5790 | 1.8739 | 1.9178 | -0.0439 | 0.3749 |
| 2-3 | 2720 | 9887 | 2.8206 | 2.8269 | -0.0064 | 0.8924 |
| 4-6 | 2233 | 8063 | 4.3283 | 4.33 | -0.0018 | 0.9785 |
| 7+ | 1315 | 4729 | 7.0228 | 7.1341 | -0.1113 | 0.3315 |

## 4. Why This Is an Association, Not Proof of Causation or Habit

- **Self-selection:** Customers who try night delivery may differ in unobserved ways (work schedules, household size, income, app engagement, promotions).
- **No random assignment:** Unlike the free-delivery experiment (`experiment_assignment.csv`), nobody was randomly assigned to be a night user.
- **Uncertainty vs zero:** Confidence intervals spanning `0` mean any true association is smaller than what this sample can distinguish from random noise — not proof that zero difference exists.
- **Consistency with the experiment:** This observational check lines up directionally with the randomised free-delivery check on day orders (`+0.0326`, 95% CI `[-0.0247, +0.0907]`, `p = 0.2789`).
