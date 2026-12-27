# Zippto Night Owl — Data Analyst Project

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
