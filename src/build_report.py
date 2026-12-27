"""Assemble docs/report.md and export docs/cfo_memo.pdf & docs/report.pdf via Edge/Chrome headless."""

import html
import re
import subprocess
from pathlib import Path

DOCS_DIR = Path("docs")
REPO_URL = "https://github.com/abhinavt1325/project-zippto"
DASHBOARD_URL = "https://myzippto-night-owl.streamlit.app/"

CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]


def find_browser() -> Path:
    for p in CHROME_CANDIDATES:
        if p.exists():
            return p
    raise FileNotFoundError("Neither Chrome nor Edge found for headless PDF export.")


def strip_first_heading(md: str) -> str:
    """Drop the leading '# ...' title line when embedding a doc under a report section."""
    lines = md.strip().splitlines()
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    return "\n".join(lines).strip()


def build_report_md() -> str:
    cfo_memo = (DOCS_DIR / "cfo_memo.md").read_text(encoding="utf-8").strip()
    answers = strip_first_heading((DOCS_DIR / "answers.md").read_text(encoding="utf-8"))
    rec = strip_first_heading((DOCS_DIR / "recommendation.md").read_text(encoding="utf-8"))
    assoc = strip_first_heading((DOCS_DIR / "night_day_association.md").read_text(encoding="utf-8"))
    forecast = strip_first_heading((DOCS_DIR / "forecast.md").read_text(encoding="utf-8"))
    assumptions = strip_first_heading((DOCS_DIR / "assumptions.md").read_text(encoding="utf-8"))

    # Shift embedded heading levels by +1 so hierarchy stays clean under '## ...'
    def shift_headings(text: str, add: int = 1) -> str:
        out = []
        in_code = False
        for line in text.splitlines():
            if line.strip().startswith("```"):
                in_code = not in_code
            if not in_code and re.match(r"^#{1,5}\s", line):
                line = ("#" * add) + line
            out.append(line)
        return "\n".join(out)

    parts = [
        "# Zippto Night Owl — Full Analysis Report",
        "",
        f"**Repository:** [{REPO_URL}]({REPO_URL}) | **Live dashboard:** [{DASHBOARD_URL}]({DASHBOARD_URL}) | **Date:** 2026-12-27",
        "",
        "## Executive Summary (Half-Page)",
        "",
        "This report audits 16 weeks of Zippto order data (`340,249` raw rows cleaned to `316,981` delivered orders, `10,005` separate refunds), evaluates night delivery (`00:00–04:00 IST`) since launch (`2026-09-28`, 56 full nights), analyses the randomised free-night-delivery experiment (`42,000` assigned customers), and recommends a clear operating plan backed by a live Streamlit dashboard.",
        "",
        "- **Core problem:** Night orders currently lose **INR 21.52/order** (**INR -315,757 per 4 weeks**), driven by **INR 70.23/order** of fixed store cost (`INR 2,300/store-night` across 16 stores) against **INR 48.71/order** before store cost. Day orders earn **INR +97.17/order**.",
        "- **Experiment verdict:** Waiving the INR 25 night delivery fee raised night orders/user by **+14.85%** (`+0.0966`, 95% CI `[+0.0668, +0.1264]`, `p = 0.0005`), **yet cut night margin/user before store cost by INR -12.48** (95% CI `[-14.19, -10.77]`, `p = 0.0005`). Total margin/user fell **INR -7.47** (`p = 0.0160`; CUPED **-INR 6.26**). Weekly lift decayed from **+36.57%** (Week 1) to **-0.03%** (Week 8; `p = 0.0022`).",
        "- **Recommended decision:** **End free night delivery** (charge INR 25 to everyone), **stop nights in Gurugram and Hyderabad**, **keep Bengaluru**, and **keep Mumbai on a 4-week review**. Estimated 4-week night margin moves from **INR -315,757** to **INR +32,973 to +73,968** (zero day spillover assumed). Review rule: **`37.11` orders/store-night** break-even at INR 25 fee.",
        "- **Links:** Public repo: " + REPO_URL + " | Live dashboard: " + DASHBOARD_URL,
        "",
        '<div class="page-break"></div>',
        "",
        '<div class="cfo-memo-page">',
        "",
        cfo_memo,
        "",
        "</div>",
        "",
        '<div class="page-break"></div>',
        "",
        "## Data Quality & Cleaning Log (`src/clean.py`)",
        "",
        "| Issue | Rows Affected | Fix | Rows Before | Rows After |",
        "| --- | ---: | --- | ---: | ---: |",
        "| Mixed UTC/IST timestamps | 102,224 | Parsed UTC (`Z`) and IST explicitly; converted UTC to IST (`+05:30`) | 340,249 | 340,249 |",
        "| Inconsistent city spellings | 102,359 | Mapped 13 raw spellings (incl. trailing spaces) to 4 canonical cities | 340,249 | 340,249 |",
        "| Duplicate order rows | 3,702 | Verified identical on cleaned columns; kept 1 row per `order_id` | 340,249 | 336,547 |",
        "| Test orders | 900 | Confirmed `is_test`, `T*` `order_id`, and `C_TEST_QA` agree; removed | 336,547 | 335,647 |",
        "| Refund rows | 10,005 | Verified `-R` suffix, 1-to-1 match, and amount `<= gmv`; moved to `refunds.parquet` | 335,647 | 325,642 |",
        "| Cancelled orders | 8,661 | Excluded `CANCELLED` rows from delivered orders table | 325,642 | 316,981 |",
        "",
        "- **Row reconciliation:** `340,249 = 316,981 (delivered) + 10,005 (refunds) + 8,661 (cancelled) + 3,702 (duplicates) + 900 (test)`.",
        "- **Refund match:** `INR 3,374,553.45` in `orders.parquet` == `INR 3,374,553.45` in `refunds.parquet`.",
        "- **Tests (`tests/test_clean.py` + `tests/test_app.py`):** **17/17 passed**; removing UTC→IST conversion triggered 3 failures as expected, then restored.",
        "",
        "## Unit Economics (M2, `sql/margin.sql` & `src/economics.py`)",
        "",
        "Last delivered order date: `2026-11-22` (full day, hours `0–23`). Store-night grid: `16 × 56 = 896` store-nights (`0` empty store-nights; `INR 2,060,800.00` total store cost reconciled exactly).",
        "",
        "### Night vs Day (Since Launch, Headline Cost-Sheet Formula)",
        "",
        "| Period | Orders | Net Rev / Ord | Rider Cost | Pkg Cost | Before Store | Store Cost Total | Margin / Ord (INR) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        "| night | 29,343 | 113.71 | 58.00 | 7.00 | 48.71 | 2,060,800.00 | **-21.52** |",
        "| day | 144,383 | 138.99 | 34.81 | 7.00 | 97.17 | 0.00 | **97.17** |",
        "",
        "### By City (Night, Since Launch — Sums Reconciled to Totals)",
        "",
        "| City | Night Orders | Before Store (INR) | Store Cost (INR) | Store Cost / Ord | Margin / Ord (INR) |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
        "| Hyderabad | 5,061 | 251,303.83 | 515,200.00 | 101.80 | -52.14 |",
        "| Gurugram | 5,239 | 249,820.05 | 515,200.00 | 98.34 | -50.65 |",
        "| Mumbai | 8,973 | 430,778.42 | 515,200.00 | 57.42 | -9.41 |",
        "| Bengaluru | 10,070 | 497,384.28 | 515,200.00 | 51.16 | -1.77 |",
        "| **Total** | **29,343** | **1,429,286.57*** | **2,060,800.00** | **70.23** | **-21.52** |",
        "",
        "*City sums rounded to 2 decimals add to `1,429,286.58` (1-paisa rounding).*",
        "",
        "### Refund Sensitivity (Since Launch)",
        "",
        "| Period | Scenario | Orders | Total Refunds (INR) | Margin / Ord (INR) |",
        "| --- | --- | ---: | ---: | ---: |",
        "| night | Headline (no refund deduction) | 29,343 | 378,998.28 | **-21.52** |",
        "| night | (a) Refunds reduce revenue by 22% | 29,343 | 378,998.28 | **-24.36** |",
        "| night | (b) Refunds reduce revenue by 100% | 29,343 | 378,998.28 | **-34.44** |",
        "| day | Headline (no refund deduction) | 144,383 | 1,503,782.75 | **97.17** |",
        "| day | (a) Refunds reduce revenue by 22% | 144,383 | 1,503,782.75 | **94.88** |",
        "| day | (b) Refunds reduce revenue by 100% | 144,383 | 1,503,782.75 | **86.76** |",
        "",
        '<div class="page-break"></div>',
        "",
        "## The 12 Business Questions & SQL Queries (M3)",
        "",
        shift_headings(answers, 1),
        "",
        '<div class="page-break"></div>',
        "",
        "## Experiment Readout (M4, `src/experiment.py`, `SEED = 42, B = 2,000`)",
        "",
        "- **Randomisation & balance:** `free_delivery = 21,098`, `control = 20,902` (`42,000` total); 50/50 chi-square `p = 0.3389`; city chi-square `p = 0.4925`; `|SMD| < 0.05` across all numeric covariates (`pre_orders`: `-0.0021`, `pre_gmv`: `-0.0061`, `pre_aov`: `-0.0158`, `signup_days`: `+0.0255`).",
        "- **Treatment check:** Only post-launch **night** `delivery_fee` differs (`control = INR 25.00`, `free_delivery = INR 0.00`); day fee is `INR 15.00` in both groups; `SAVE15` / `NIGHT15` shares are ~18% in both groups.",
        "",
        "### Headline Effects, CUPED & Holm Correction",
        "",
        "| Metric | Free | Control | Diff | 95% CI | Raw p | Holm p | Role |",
        "| --- | ---: | ---: | ---: | --- | ---: | ---: | --- |",
        "| `total_margin_per_user_NO_store_INR` | 364.37 | 371.84 | **-7.47** | [-13.69, -1.39] | 0.0160 | 0.0160 | **PRIMARY** |",
        "| `night_orders_per_user` | 0.7467 | 0.6501 | **+0.0966** | [+0.0668, +0.1264] | 0.0005 | 0.0035 | Secondary |",
        "| `night_margin_per_user_NO_store_INR` | 27.82 | 40.30 | **-12.48** | [-14.19, -10.77] | 0.0005 | 0.0035 | Secondary |",
        "| `night_margin_per_user_WITH_alloc_store_INR` | -24.58 | -5.41 | **-19.17** | [-20.52, -17.85] | 0.0005 | 0.0035 | Secondary |",
        "| `total_margin_per_user_WITH_alloc_store_INR` | 311.97 | 326.13 | **-14.16** | [-20.41, -7.85] | 0.0005 | 0.0035 | Secondary |",
        "| `day_orders_per_user` (cannibalisation) | 3.4539 | 3.4213 | +0.0326 | [-0.0247, +0.0907] | 0.2789 | 0.8366 | Secondary |",
        "| `night_conversion` | 0.2153 | 0.2118 | +0.0035 | [-0.0043, +0.0114] | 0.3773 | 0.8366 | Secondary |",
        "| `night_aov_INR` (buyers only*) | 475.54 | 474.54 | +0.99 | [-4.13, +5.98] | 0.6992 | 0.8366 | Secondary |",
        "",
        "*Note: `night_aov` compares only customers with `>= 1` night order (`free = 4,542`, `control = 4,426`), so it is not a clean randomised comparison.*",
        "",
        "### CUPED & MDE (80% Power, α = 0.05)",
        "",
        "- `night_orders_per_user` (vs `pre_orders`, `r = 0.0082`): CUPED **`+0.0966`**, CI `[+0.0662, +0.1260]`, MDE `0.0423`.",
        "- `night_margin_per_user_NO_store_INR` (vs `pre_cbs`, `r = 0.0068`): CUPED **`-12.4733`**, CI `[-14.1524, -10.7413]`, MDE `INR 2.40`.",
        "- `total_margin_per_user_NO_store_INR` (vs `pre_cbs`, `r = 0.5354`, **28.67% variance reduction**): CUPED **`-6.2603`**, CI `[-11.5421, -1.0939]`, CI width `-15.05%`, MDE **`INR 7.61`** (down from `INR 9.02`).",
        "",
        "### Fee Waiver vs Extra-Order Decomposition (Night, NO Store Cost)",
        "",
        "| Component | INR / Assigned User |",
        "| --- | ---: |",
        "| 1. Waived fee on baseline (control-level) orders | -16.2532 |",
        "| 2. Margin gained from extra night orders (at INR 0 fee) | +3.5983 |",
        "| 3. Basket/discount mix diff on baseline orders | +0.1776 |",
        "| **Total (`free - control` night margin/user)** | **-12.4774** |",
        "",
        "### Novelty Check: Weekly Night Order Lift (All 8 Weeks Complete)",
        "",
        "| Week | Start | Free Rate | Control Rate | Lift % | 95% CI |",
        "| ---: | --- | ---: | ---: | ---: | --- |",
        "| 1 | 2026-09-28 | 0.10840 | 0.07937 | **+36.57%** | [+26.77%, +46.78%] |",
        "| 2 | 2026-10-05 | 0.10034 | 0.07889 | +27.19% | [+18.24%, +36.90%] |",
        "| 3 | 2026-10-12 | 0.09536 | 0.08511 | +12.05% | [+4.21%, +20.06%] |",
        "| 4 | 2026-10-19 | 0.09044 | 0.07904 | +14.42% | [+6.01%, +23.52%] |",
        "| 5 | 2026-10-26 | 0.08830 | 0.08014 | +10.19% | [+2.19%, +18.34%] |",
        "| 6 | 2026-11-02 | 0.09167 | 0.08148 | +12.51% | [+4.36%, +21.05%] |",
        "| 7 | 2026-11-09 | 0.08797 | 0.08186 | +7.47% | [-0.66%, +16.19%] |",
        "| 8 | 2026-11-16 | 0.08423 | 0.08425 | **-0.03%** | [-7.42%, +7.52%] |",
        "",
        "Linear trend: **`-4.258 pp/week`** (`SE = 0.830`, `R² = 0.814`, **`p = 0.0022`**). Key distinction: the experiment tests **waiving the INR 25 fee**, not whether night delivery as a whole makes money.",
        "",
        '<div class="page-break"></div>',
        "",
        "## Decision Scenarios (`src/recommend.py`)",
        "",
        shift_headings(rec, 1),
        "",
        '<div class="page-break"></div>',
        "",
        "## Bonus Analysis 1: Night vs Non-Night Day Orders (`src/night_day_association.py`)",
        "",
        shift_headings(assoc, 1),
        "",
        "## Bonus Analysis 2: 4-Week Night Demand Forecast (`src/forecast.py`)",
        "",
        shift_headings(forecast, 1),
        "",
        '<div class="page-break"></div>',
        "",
        "## Assumptions (`docs/assumptions.md`)",
        "",
        shift_headings(assumptions, 1),
        "",
        "## AI Judgment",
        "",
        "**Where AI helped:** AI accelerated boilerplate and structure across the full pipeline—drafting modular cleaning functions (`src/clean.py`), unit and `AppTest` suites (`tests/`), DuckDB SQL queries (`sql/margin.sql`, `sql/q01.sql`–`q12.sql`), bootstrap/CUPED/MDE/Holm experiment code (`src/experiment.py`), scenario modeling (`src/recommend.py`), the Streamlit dashboard (`app/streamlit_app.py`), and HTML-to-PDF export (`src/build_report.py`).",
        "",
        "**How each result was verified (never trusted on sight):**",
        "- **Cleaning (M1):** Read-only raw profiling first; exact row reconciliation (`340,249 = 316,981 + 10,005 + 8,661 + 3,702 + 900`); refund totals matched to the paisa (`INR 3,374,553.45`); **17/17 pytest tests** including a deliberate timezone mutation (removing `tz_convert(\"Asia/Kolkata\")` broke 3 tests, then restored).",
        "- **Unit economics (M2):** Full store-night grid check (`896 = 16 × 56`), allocated + empty-night reconciliation (`INR 2,060,800.00`), independent Bengaluru night margin query matching to 6 decimals (`-1.769188`), and 3 sample orders verified step-by-step on paper.",
        "- **12 Questions (M3):** Independent `pandas` re-implementation matched DuckDB SQL for Q3, Q4, Q8, and Q12; city net GMV summed exactly to overall net GMV (`INR 95,121,024.41`); Q10/Q11 matched raw counts.",
        "- **Experiment & Bonus (M4/Bonus):** Two consecutive runs with `SEED = 42` were byte-identical; treatment check confirmed only night fee differed (`INR 0` vs `INR 25`); waived-fee decomposition matched `-12.4774` exactly; CUPED shift on total margin (`-7.47 → -6.26`) was traced to random `pre_cbs` imbalance (`-2.17 × 0.5549 = +1.20`); forecast verified strict time split (`2026-11-08 < 2026-11-09`).",
        "- **Dashboard & Report (M5/M6):** Headless `AppTest` verified Q1, since-launch night KPIs, empty pre-launch night handling, and synthetic non-zero empty store-nights; `docs/cfo_memo.pdf` verified at **1 exact page** and visually inspected page-by-page alongside `docs/report.pdf`.",
        "",
        "**Real mistakes AI made and how they were caught:**",
        "1. **Hard-coded rough estimate instead of computing it (Step 9, `src/recommend.py`):** While drafting the flip-assumption note, AI wrote `~10–15%` daytime spillover as a rough guess. When `src/recommend.py` printed the actual `(b)+(d)` margin (`+INR 32,973 to +INR 73,968 / 4 weeks`), checking the arithmetic exposed that `10–15%` was roughly 3× too high (`3% × 14,672 × 97.17 ≈ INR 42.8k`). **Fix:** replaced the guess with a live formula (`flip_pct = 100 × bd_margin_4w / (base_orders_4w × day_avg_cbs)`), producing the true **`2.3%–5.2%`** threshold, and re-ran.",
        "2. **Misleading `% lift` sign on negative numbers (Step 6, `src/experiment.py`):** Applying `(free / control - 1) × 100` to `night_margin_per_user_WITH_alloc_store_INR` printed **`+354.64%`** because *both* numbers were negative (`-24.58` vs `-5.41`). Reading the row alongside `diff = -19.17` caught that it meant **~355% more negative**, not a positive lift. **Fix:** flagged explicitly in the readout and excluded from misleading headline framing.",
        "3. **Minor implementation/formatting bugs caught by execution and visual review:** (a) Deprecated `dt.dayofweek` in `src/clean.py` (warning under pandas 3.1 → fixed to `dt.day_of_week`). (b) `AppTest.from_file` path bug in `tests/test_app.py` (resolved against `tests/` instead of CWD → caught by `pytest` `FileNotFoundError`, fixed with `Path(__file__).resolve().parent.parent`). (c) Visual PDF defects in `docs/report.pdf` (stray backslash escapes, orphaned `AI Judgment` heading, and wrapped dates in the Assumptions table → caught by inspecting rendered PDF pages, fixed in `src/build_report.py`, and re-exported).",
        "",
        "Full step-by-step log: `docs/ai_log.md`.",
        "",
        "## Links",
        "",
        f"- **GitHub Repository:** [{REPO_URL}]({REPO_URL})",
        f"- **Live Streamlit Dashboard:** [{DASHBOARD_URL}]({DASHBOARD_URL})",
        "",
    ]
    return "\n".join(parts)


def inline_md(text: str) -> str:
    """Convert basic inline Markdown (bold, italic, code, links) safely to HTML."""
    # Escape HTML first
    out = html.escape(text)
    # Code spans first (store placeholders so bold/italic don't touch code)
    codes: list[str] = []

    def save_code(m):
        codes.append(f"<code>{m.group(1)}</code>")
        return f"\x00CODE{len(codes)-1}\x00"

    out = re.sub(r"`([^`]+)`", save_code, out)
    # Links [label](url)
    out = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', out)
    # Bold & italic
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", out)
    # Restore code spans
    for i, c in enumerate(codes):
        out = out.replace(f"\x00CODE{i}\x00", c)
    return out


def md_to_html(md_text: str) -> str:
    """Minimal, reliable Markdown-to-HTML converter supporting tables, code blocks, lists, quotes."""
    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith('<div class="') or stripped == "</div>":
            out.append(stripped)
            i += 1
            continue

        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(html.escape(lines[i]))
                i += 1
            out.append(f'<pre class="lang-{lang}"><code>' + "\n".join(code_lines) + "</code></pre>")
            i += 1
            continue

        if not stripped:
            i += 1
            continue

        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{inline_md(m.group(2))}</h{lvl}>")
            i += 1
            continue

        # Table block
        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            aligns = []
            for sep in lines[i + 1].strip().strip("|").split("|"):
                s = sep.strip()
                if s.endswith(":"):
                    aligns.append("right")
                else:
                    aligns.append("left")
            tbl = ["<table><thead><tr>"]
            for j, h in enumerate(header_cells):
                al = aligns[j] if j < len(aligns) else "left"
                tbl.append(f'<th style="text-align:{al}">{inline_md(h)}</th>')
            tbl.append("</tr></thead><tbody>")
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                tbl.append("<tr>")
                for j, c in enumerate(cells):
                    al = aligns[j] if j < len(aligns) else "left"
                    tbl.append(f'<td style="text-align:{al}">{inline_md(c)}</td>')
                tbl.append("</tr>")
                i += 1
            tbl.append("</tbody></table>")
            out.append("".join(tbl))
            continue

        # Blockquote
        if stripped.startswith(">"):
            bq = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                bq.append(inline_md(lines[i].strip().lstrip(">").strip()))
                i += 1
            out.append("<blockquote>" + "<br>".join(bq) + "</blockquote>")
            continue

        # Unordered list
        if re.match(r"^-\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"^-\s+", lines[i].strip()):
                items.append("<li>" + inline_md(re.sub(r"^-\s+", "", lines[i].strip())) + "</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                items.append("<li>" + inline_md(re.sub(r"^\d+\.\s+", "", lines[i].strip())) + "</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue

        # Paragraph
        para = [inline_md(stripped)]
        i += 1
        while (
            i < len(lines)
            and lines[i].strip()
            and not lines[i].strip().startswith(("#", "|", ">", "```", "- ", '<div', "</div>"))
            and not re.match(r"^\d+\.\s+", lines[i].strip())
        ):
            para.append(inline_md(lines[i].strip()))
            i += 1
        out.append("<p>" + " ".join(para) + "</p>")

    return "\n".join(out)


def wrap_html(body: str, title: str, compact: bool = False) -> str:
    font_size = "8.8pt" if compact else "8.6pt"
    margin = "10mm 11mm" if compact else "11mm 11mm"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
  @page {{ size: A4; margin: {margin}; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
    font-size: {font_size};
    line-height: 1.38;
    color: #1f2937;
    margin: 0;
  }}
  h1 {{ font-size: 15pt; margin: 0 0 4pt 0; color: #0f172a; border-bottom: 1.5pt solid #0f172a; padding-bottom: 3pt; }}
  h2 {{ font-size: 10.6pt; margin: 9pt 0 3pt 0; color: #0f172a; border-bottom: 0.6pt solid #cbd5e1; padding-bottom: 1.5pt; page-break-after: avoid; break-after: avoid; }}
  h3 {{ font-size: 9.4pt; margin: 7pt 0 2pt 0; color: #1e293b; page-break-after: avoid; break-after: avoid; }}
  h4 {{ font-size: 8.8pt; margin: 5pt 0 2pt 0; color: #334155; page-break-after: avoid; break-after: avoid; }}
  p {{ margin: 3pt 0 4pt 0; }}
  ul, ol {{ margin: 2pt 0 4pt 0; padding-left: 15pt; }}
  li {{ margin-bottom: 2.2pt; }}
  blockquote {{
    margin: 4pt 0;
    padding: 4pt 8pt;
    border-left: 3pt solid #475569;
    background: #f1f5f9;
    font-size: 8.3pt;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 4pt 0 6pt 0;
    font-size: 7.4pt;
    table-layout: auto;
    page-break-inside: avoid;
  }}
  th, td {{
    border: 0.5pt solid #cbd5e1;
    padding: 2.5pt 4pt;
    vertical-align: top;
    word-wrap: break-word;
  }}
  td:first-child {{ white-space: nowrap; }}
  th {{ background: #e2e8f0; color: #0f172a; font-weight: 600; }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 7.5pt;
    background: #f1f5f9;
    padding: 0.5pt 2pt;
    border-radius: 2pt;
  }}
  pre {{
    background: #f8fafc;
    border: 0.6pt solid #cbd5e1;
    padding: 4pt 6pt;
    margin: 3pt 0 6pt 0;
    white-space: pre-wrap;
    word-break: break-word;
    page-break-inside: avoid;
  }}
  pre code {{ background: none; padding: 0; font-size: 6.9pt; line-height: 1.28; }}
  a {{ color: #1d4ed8; text-decoration: none; }}
  .page-break {{ page-break-before: always; }}
  .cfo-memo-page h1 {{ font-size: 13.5pt; }}
  .cfo-memo-page h2 {{ font-size: 9.8pt; margin: 7pt 0 2.5pt 0; }}
  .cfo-memo-page p, .cfo-memo-page li {{ font-size: 8.4pt; line-height: 1.32; }}
  .cfo-memo-page table {{ font-size: 7.6pt; }}
</style>
</head>
<body>
{body}
</body>
</html>"""


def export_pdf(browser: Path, html_path: Path, pdf_path: Path) -> int:
    url = html_path.resolve().as_uri()
    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path.resolve()}",
        url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr)
    pdf_bytes = pdf_path.read_bytes()
    pages = len(re.findall(rb"/Type\s*/Page(?!s)\b", pdf_bytes))
    return pages


def main() -> None:
    report_md = build_report_md()
    report_md_path = DOCS_DIR / "report.md"
    report_md_path.write_text(report_md, encoding="utf-8")

    browser = find_browser()
    print(f"Using browser for PDF export: {browser}")

    # 1. Standalone CFO memo PDF (strictly 1 page check!)
    memo_md = (DOCS_DIR / "cfo_memo.md").read_text(encoding="utf-8")
    memo_html = Path("scratch_cfo_memo.html")
    memo_pdf = DOCS_DIR / "cfo_memo.pdf"
    memo_html.write_text(wrap_html(md_to_html(memo_md), "Zippto CFO Memo", compact=True), encoding="utf-8")
    memo_pages = export_pdf(browser, memo_html, memo_pdf)
    memo_html.unlink(missing_ok=True)
    print(f"Exported {memo_pdf} ({memo_pages} page(s), {memo_pdf.stat().st_size / 1024:.1f} KB)")

    # 2. Full report PDF
    report_html = Path("scratch_report.html")
    report_pdf = DOCS_DIR / "report.pdf"
    report_html.write_text(wrap_html(md_to_html(report_md), "Zippto Night Owl Report", compact=False), encoding="utf-8")
    report_pages = export_pdf(browser, report_html, report_pdf)
    report_html.unlink(missing_ok=True)
    print(f"Exported {report_pdf} ({report_pages} page(s), {report_pdf.stat().st_size / 1024:.1f} KB)")

    assert memo_pages == 1, f"CFO memo MUST be exactly 1 page, got {memo_pages}!"
    print("CHECK PASSED: docs/cfo_memo.pdf is EXACTLY 1 page.")


if __name__ == "__main__":
    main()
