# Zippto Night Owl — Data Analyst Project

### The question
Should Zippto keep, change, or stop night delivery (`00:00–04:00 IST`), and should it keep waiving the INR 25 night delivery fee? We answer both using 16 weeks of cleaned order data, unit economics, and a 42,000-customer randomised experiment.

### Answer
**End free night delivery** (charge INR 25 to all customers), **keep Bengaluru**, **stop Gurugram and Hyderabad**, and **keep Mumbai on a 4-week review** (`37.11` orders/store-night minimum). This lifts estimated 4-week night margin from `INR -315,757` to `INR +32,973 to +73,968` at 0% daytime spillover — **but stopping nights wins if the unknown day-shift rate exceeds `3.83%–7.99%`** (at avg day margin `INR 97.17/ord`; `4.94%–10.31%` at night-sized basket margin `INR 75.32/ord`).

### Key numbers
| Metric | Value |
| --- | --- |
| Night margin / order (since launch) | `INR -21.52` |
| Day margin / order (since launch) | `INR +97.17` |
| Night margin / 4 weeks (since launch) | `INR -315,757` |
| Free-delivery lift in night orders/user | `+14.85%` (`+0.0966`, `p = 0.0005`) |
| Change in margin/user (free − control, no store cost) | `INR -12.48` night (`p = 0.0005`); `INR -7.47` total (`p = 0.0160`; CUPED `INR -6.26`) |
| Break-even orders / store-night | `37.11` at INR 25 fee (`47.22` at blended fee) |

### Data cleaning
`340,249` raw rows reconciled to **`316,981` delivered orders** after removing `10,005` refund rows (moved to `refunds.parquet`), `8,661` cancelled orders, `3,702` duplicate rows, and `900` test orders.

### Limitations
- Only **8 weeks (56 nights)** of night data exist, with early launch novelty (weekly lift faded from `+36.57%` in Week 1 to `-0.03%` in Week 8).
- The day-shift rate when nights close is unknown, demand under INR 25 uses control-group rates, and Mumbai is near break-even (`40.06` actual vs `36.68` OLS forecast vs `37.11` BE).
- Refunds are excluded from the headline cost-sheet formula; deducting `22%` / `100%` of night refunds drops night margin to `INR -24.36` / `INR -34.44` per order.

Clean, tested order table, unit economics, experiment readout, live dashboard, CFO memo, and full report for the Zippto Night Owl dataset (v1.1), built with Python, `pandas`, DuckDB SQL, and Streamlit.

## Live Links

- **Live dashboard (Streamlit):** https://myzippto-night-owl.streamlit.app/
- **Full report (PDF):** [docs/report.pdf](docs/report.pdf)
- **1-page CFO memo (PDF):** [docs/cfo_memo.pdf](docs/cfo_memo.pdf)

## Project Structure

- `data/raw/` — Immutable raw dataset (git-ignored; never edited or committed)
- `data/clean/` — Reproducible cleaned Parquet tables (`orders.parquet`, `refunds.parquet`, `order_economics.parquet`, `empty_store_nights.parquet`)
- `src/` — Python pipeline & analysis scripts (`load.py`, `clean.py`, `economics.py`, `metrics.py`, `questions.py`, `experiment.py`, `recommend.py`, `night_day_association.py`, `forecast.py`, `build_report.py`)
- `sql/` — DuckDB SQL (`margin.sql`, `q01.sql`–`q12.sql`)
- `tests/` — Automated `pytest` unit tests, whole-data checks, and Streamlit `AppTest` checks
- `docs/` — Memo, report, answers, recommendation, bonus analyses, `assumptions.md`, and `ai_log.md`
- `app/` — Streamlit dashboard (`app/streamlit_app.py`) reading strictly from `data/clean/`

## Key Definitions

- **Night:** order created from `00:00:00` up to, but not including, `04:00:00` IST (`[00:00:00, 04:00:00)` IST).
- **Day:** all other times (`[04:00:00, 24:00:00)` IST).
- **Since launch:** order created on or after `2026-09-28 00:00:00` IST.
- **Currency:** INR.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## How to Run (Full Pipeline)

Run from the repository root (requires the raw dataset placed in `data/raw/`):

```powershell
# 1. Profile raw data (read-only)
.venv\Scripts\python.exe src\load.py

# 2. Clean raw data -> data/clean/orders.parquet & refunds.parquet
.venv\Scripts\python.exe src\clean.py

# 3. Unit economics -> data/clean/order_economics.parquet & empty_store_nights.parquet
.venv\Scripts\python.exe src\economics.py

# 4. Run all tests (unit, whole-data, and Streamlit AppTest)
.venv\Scripts\python.exe -m pytest -v

# 5. Answer the 12 business questions -> docs/answers.md
.venv\Scripts\python.exe src\questions.py

# 6. Experiment readout (incl. CUPED, MDE, Holm, novelty)
.venv\Scripts\python.exe src\experiment.py

# 7. Decision scenarios & recommendation -> docs/recommendation.md
.venv\Scripts\python.exe src\recommend.py

# 8. Bonus analyses -> docs/night_day_association.md & docs/forecast.md
.venv\Scripts\python.exe src\night_day_association.py
.venv\Scripts\python.exe src\forecast.py

# 9. Rebuild full report & export PDFs -> docs/report.md, docs/report.pdf, docs/cfo_memo.pdf
.venv\Scripts\python.exe src\build_report.py
```

## Run the Dashboard Locally

The dashboard reads **only** from `data/clean/` (no `data/raw/` needed):

```powershell
.venv\Scripts\streamlit.exe run app\streamlit_app.py
```
