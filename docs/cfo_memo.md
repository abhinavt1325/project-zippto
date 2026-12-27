# CFO Memo — Zippto Night Delivery Decision

**To:** CFO, Zippto | **From:** Data Analytics | **Date:** 2026-12-27 | **Scope:** 8 weeks post-launch (56 nights, 2026-09-28 to 2026-11-22; all money in INR)

## 1. Decision (Two Separate Calls)

- **Pricing decision (free delivery):** **End free night delivery** and charge the INR 25 fee to all customers.
- **Operations decision (night delivery):** **Change night delivery** — keep **Bengaluru** open, **stop** Gurugram and Hyderabad, and keep **Mumbai** open **only on a 4-week review**.
- **Main reason:** Nights lose money on each order today. The fee waiver adds orders but lowers margin, and Gurugram and Hyderabad have too few orders per store to cover the store cost.
- **Estimated 4-week impact vs today:** moves night contribution margin from **INR -315,757** to an **estimated INR +32,973 to +73,968 per 4 weeks** (**+INR 348,729 to +389,725 improvement**), assuming zero daytime spillover. *Evidence check: the data supports this decision, though Mumbai sits close to break-even (flagged below).*

## 2. Three Pieces of Evidence

1. **Unit economics (since launch, 29,343 night orders):** Average night order earns **INR 113.71** net revenue minus **INR 58.00** rider cost and **INR 7.00** packaging = **INR 48.71** before store cost. Subtracting fixed store cost (**INR 2,300/store-night**, **INR 70.23/order**) yields **INR -21.52/order** (**INR -315,757 per 4 weeks**). Day orders earn **INR +97.17/order**.
2. **Free-delivery experiment (42,000 assigned users):** Waiving the INR 25 fee raised night orders/user by **+0.0966** (**+14.85%**, 95% CI `[+0.0668, +0.1264]`, `p = 0.0005`), **yet cut night margin/user before store cost by INR -12.48** (95% CI `[-14.19, -10.77]`, `p = 0.0005`; waived fees **-INR 16.25** vs extra orders **+INR 3.60** + mix **+INR 0.18**). Total night+day margin/user fell **INR -7.47** (95% CI `[-13.69, -1.39]`, `p = 0.0160`; CUPED **-INR 6.26**). Weekly lift faded from **+36.57%** (Week 1) to **-0.03%** (Week 8; slope `-4.258 pp/week`, `p = 0.0022`). No causal habit effect is supported; matched night vs non-night day orders show `-0.0248` (`p = 0.5879`).
3. **City & store break-even (896 store-nights, 0 empty):** Under today's blended fee, break-even is **47.22 orders/store-night** (`2,300 / 48.71`; only `SBEN01` clears it at `46.21`, `INR +318/4w`). Charging **INR 25** raises contribution before store cost to **INR 61.99/order**, cutting break-even to **37.11 orders/store-night** (`2,300 / 61.99`). Observed 8-week averages vs `37.11`: **Bengaluru `44.96`** (`-1.77/ord` today → clears BE), **Mumbai `40.06`** (`-9.41/ord` → thin buffer), **Gurugram `23.39`** (`-50.65/ord` → fails), **Hyderabad `22.59`** (`-52.14/ord` → fails).

## 3. Estimated 4-Week Scenarios (vs Keep As Is)

| Scenario | Night orders / 4w (est.) | Margin / 4w, INR (est.) | Δ vs Keep, INR (est.) | Key basis |
| --- | --- | --- | --- | --- |
| Keep as is | 14,672 | -315,757 | 0 | Blended ₹0/₹25 fee, 16 stores (`INR -21.52/ord`) |
| Fee in all 4 cities | 13,653 to 14,672 | -184,133 to -120,983 | +131,624 to +194,774 | 87.1%–100.0% retention; 16 stores |
| **Fee + Bengaluru & Mumbai only** | **8,859 to 9,522** | **+32,973 to +73,968** | **+348,729 to +389,725** | 87.1%–100.0% retention; 0% day shift |
| Stop night delivery | 0 | 0 to +356,423 | +315,757 to +672,180 | 0%–25% of night orders shift to day |

## 4. Risks, Assumptions & Why Not Stop Completely

- **Key risks (estimates):** (1) Demand under an INR 25 fee uses control-group rates (`87.1%` 8-week retention to `100.0%` Week 8 steady state); real elasticity could be harsher. (2) Closed-city orders may be lost or shift to daytime — our recommended row assumes **0% spillover**. (3) **Mumbai is close to break-even** (`40.06` actual vs `36.68` 4-week OLS forecast vs `37.11` BE). (4) Only **8 weeks (56 nights)** of night data exist, with early launch novelty. (5) **Refund sensitivity:** headline omits refund losses; deducting `22%` of night refunds drops night margin to **INR -24.36/order** (`-357,447/4w`), and deducting `100%` drops it to **INR -34.44/order** (`-505,256/4w`).
- **Why not stop completely?** Stopping guarantees **INR 0** night loss, whereas Bengaluru + Mumbai at INR 25 earn an estimated **+INR 32,973 to +73,968 / 4 weeks** with zero daytime spillover. *What flips this:* if **more than 2.3%–5.2%** of all night orders move to daytime (`INR 97.17/order`) when nights stop, **Stop** wins on total profit.

## 5. 4-Week Review Rule (INR 25 Fee Case)

- **Break-even threshold:** **37.11 orders/store-night** (`2,300 / 61.99`, positive contribution before store cost).
- **Action rule:** Keep a store open only if it achieves **`>= 37.11` orders/store-night** *and* non-negative 4-week contribution margin (including empty store-nights). **If Mumbai or Bengaluru falls below `37.11` orders/store-night for 2 consecutive weeks (or turns margin-negative), pause nights at those stores too.** Track guardrails: night refund rate `< 3%` and on-time `>= 75%`.
