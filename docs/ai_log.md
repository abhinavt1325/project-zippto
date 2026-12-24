# AI Log

Tracks what the AI assistant did, how it was verified, and anything it got wrong.

| Date | Step | What the AI did | How it was verified | Mistakes / Corrections |
| --- | --- | --- | --- | --- |
| 2026-12-24 | Step 0 | Confirmed project rules and restated night, day, since-launch, and INR definitions. | Reviewed restatement against Prompt 0 checklist. | None. |
| 2026-12-24 | Step 1 | Read `data/raw/README.md`, `questions.md`, and `cost_sheet.json`; created repo directories, initialized git, added `.gitignore`, `README.md`, `docs/assumptions.md`, `docs/ai_log.md`, `.venv`, pinned `requirements.txt`, and `src/load.py`. | Ran `src/load.py` (all shapes matched), `git status`, and `git check-ignore -v`. | None. |
| 2026-12-24 | Step 2 | Ran read-only investigation of raw data issues; wrote `src/clean.py` to standardize timestamps (UTC→IST) and city spellings, dedupe by `order_id`, remove test orders, split refunds into `refunds.parquet`, exclude cancelled orders, add derived IST columns, and save `orders.parquet` and `refunds.parquet` via DuckDB. | Ran `src/clean.py` (all 5 checks + validation invariants passed) and verified Parquet schemas in DuckDB. | Minor: used deprecated `dt.dayofweek` in pandas 3.1 (fixed to `dt.day_of_week`); PowerShell quote escaping failed on the follow-up one-liner schema check (re-ran cleanly). |
| 2026-12-24 | Step 3 | Installed `pytest` in `.venv`, updated `requirements.txt`, and wrote `tests/test_clean.py` (6 hand-made unit tests + 5 whole-data checks). | Ran `pytest -v` (11/11 passed); removed `tz_convert("Asia/Kolkata")` to confirm 3 tests failed (`test_utc_to_ist_midnight_is_night`, `test_utc_and_ist_duplicate_collapse`, `test_raw_row_reconciliation`); restored line and re-ran `pytest -v` (11/11 passed). | None. |
