# Zippto Night Owl — Data Analyst Project

Clean, tested order table and business analysis for the Zippto Night Owl dataset (v1.1), built with Python, `pandas`, and DuckDB SQL.

## Project Structure

- `data/raw/` — Immutable raw dataset (git-ignored; never edited)
- `data/clean/` — Cleaned tables produced by the pipeline
- `src/` — Python pipeline scripts (`load.py`, etc.)
- `sql/` — DuckDB SQL queries
- `tests/` — Automated data quality checks
- `docs/` — Project assumptions (`assumptions.md`) and AI usage log (`ai_log.md`)
- `app/` — Presentation / dashboard app (if added later)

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

## Run Step 1 (Raw Data Profiling)

```powershell
.venv\Scripts\python.exe src\load.py
```
