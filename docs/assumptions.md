# Assumptions

Every assumption made during the project is recorded here.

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
