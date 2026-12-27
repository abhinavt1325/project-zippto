"""Compute all CFO memo/report metrics from data/clean/ & data/raw/, build markdowns, and export PDFs."""

import html
import json
import re
import subprocess
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.experiment import build_customer_table, cuped_adjust, load_data as load_exp_data  # noqa: E402
from src.recommend import build_store_table, compute_scenarios, load_inputs as load_rec_inputs  # noqa: E402

DOCS_DIR = Path("docs")
RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")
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
    lines = md.strip().splitlines()
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    return "\n".join(lines).strip()


def compute_memo_stats() -> dict:
    """Compute every single number used in docs/cfo_memo.md directly from data/clean/ & data/raw/."""
    orders, empty_nights, exp, store_cost_unit = load_rec_inputs()
    night = orders[orders["is_night"]]
    day = orders[~orders["is_night"]]
    n_nights = int(orders["order_date"].nunique())
    ctrl_night = night[night["experiment_group"] == "control"]
    ctrl_avg_cbs = float(ctrl_night["contribution_before_store"].mean())
    store_df = build_store_table(night, n_nights, store_cost_unit, ctrl_avg_cbs)
    _, meta = compute_scenarios(orders, empty_nights, exp, store_cost_unit, store_df)

    # Experiment stats (reusing src/experiment.py logic directly, fixed SEED=42)
    cust_raw, exp_orders = load_exp_data()
    cust_df = build_customer_table(cust_raw, exp_orders)
    t = cust_df[cust_df["experiment_group"] == "free_delivery"]
    c = cust_df[cust_df["experiment_group"] == "control"]

    # Experiment stats: reuse src/experiment.py analyze_effects() directly so RNG order matches identically
    import io
    from contextlib import redirect_stdout
    from src.experiment import analyze_effects

    rng = np.random.default_rng(42)
    with redirect_stdout(io.StringIO()):
        exp_metrics = analyze_effects(cust_df, rng)
    ord_res = exp_metrics["night_orders_per_user"]
    ncbs_res = exp_metrics["night_margin_per_user_NO_store_INR"]
    tcbs_res = exp_metrics["total_margin_per_user_NO_store_INR"]

    # Fee waiver decomposition
    q_c = float(c["night_orders"].mean())
    q_t = float(t["night_orders"].mean())
    fee_t = float(t["night_fee"].sum() / t["night_orders"].sum())
    fee_c = float(c["night_fee"].sum() / c["night_orders"].sum())
    ex_t = float((t["night_cbs"] - t["night_fee"]).sum() / t["night_orders"].sum())
    ex_c = float((c["night_cbs"] - c["night_fee"]).sum() / c["night_orders"].sum())
    waived_base = q_c * (fee_t - fee_c)
    gain_extra = (q_t - q_c) * ex_t
    mix_base = q_c * (ex_t - ex_c)

    # CUPED total margin (matching src/experiment.py SEED+1)
    y_adj, _, _ = cuped_adjust(cust_df["total_cbs"].to_numpy(), cust_df["pre_cbs"].to_numpy())
    is_free = (cust_df["experiment_group"] == "free_delivery").to_numpy()
    cuped_tot_diff = float(y_adj[is_free].mean() - y_adj[~is_free].mean())

    # Weekly lift Wk 1 and Wk 8 + linear slope
    from scipy import stats

    post_n = exp_orders[exp_orders["since_launch"] & exp_orders["is_night"]]
    weeks = sorted(exp_orders.loc[exp_orders["since_launch"], "week_start"].unique())
    n_f, n_c = len(t), len(c)
    lifts = []
    for wk in weeks:
        w = post_n[post_n["week_start"] == wk]
        rf = (w["experiment_group"] == "free_delivery").sum() / n_f
        rc = (w["experiment_group"] == "control").sum() / n_c
        lifts.append(100.0 * (rf / rc - 1.0))
    reg = stats.linregress(np.arange(1, len(lifts) + 1), lifts)

    # City-level stats
    city_rows = {}
    for city_name, grp in night.groupby("city"):
        n_s = int(grp["store_id"].nunique())
        sum_cbs = float(grp["contribution_before_store"].sum())
        sc = float(grp["allocated_store_cost"].sum())
        city_rows[city_name] = {
            "ord_sn": len(grp) / (n_s * n_nights),
            "mpo": (sum_cbs - sc) / len(grp),
        }

    # Refund sensitivity
    with open(RAW_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
        cs = json.load(f)
    gm = float(cs["gross_margin_on_goods"])
    pkg = float(cs["packaging_cost_per_order"])
    n_orders = len(night)
    n_sum_cbs = float(night["contribution_before_store"].sum())
    n_sc = float(night["allocated_store_cost"].sum())
    n_ref = float(night["refund_amount"].sum())
    scale_4w = 28.0 / n_nights

    # Forecast Mumbai orders/store-night from docs/forecast.md? Compute via src/forecast directly!
    from src.forecast import load_daily_night_series, trend_weekday_ols_forecast

    daily_fc, city_sh, _, _, _ = load_daily_night_series()
    fc_4w, _ = trend_weekday_ols_forecast(daily_fc, 28)
    mum_sh = float(city_sh.loc[city_sh["city"] == "Mumbai", "order_share"].iloc[0])
    mum_ns = int(city_sh.loc[city_sh["city"] == "Mumbai", "n_stores"].iloc[0])
    mum_fc_sn = float(fc_4w["pred"].mean()) * mum_sh / mum_ns

    # Read matched day-order association from docs/night_day_association.md so memo matches report Section 8 identically
    assoc_text = (DOCS_DIR / "night_day_association.md").read_text(encoding="utf-8")
    m_row = re.search(
        r"\|\s*matched_1to1\s*\|\s*post_day_orders\s*\|\s*[\d.\-]+\s*\|\s*[\d.\-]+\s*\|\s*([\d.\-]+)\s*\|\s*[\d.\-]+\s*\|\s*[\d.\-]+\s*\|\s*([\d.\-]+)\s*\|",
        assoc_text,
    )
    assert m_row, "Could not locate matched_1to1 post_day_orders row in docs/night_day_association.md"
    assoc_diff = float(m_row.group(1))
    assoc_p = float(m_row.group(2))

    return {
        "meta": meta,
        "n_orders": n_orders,
        "n_users": len(cust_df),
        "n_grid": int(night["store_id"].nunique()) * n_nights,
        "n_empty": len(empty_nights),
        "n_nights": n_nights,
        "min_dt": str(orders["order_date"].min())[:10],
        "max_dt": str(orders["order_date"].max())[:10],
        "net_rev_night": float(night["net_revenue"].mean()),
        "rider_night": float(night["rider_cost"].mean()),
        "pkg_cost": pkg,
        "store_cost_per_ord": n_sc / n_orders,
        "night_mpo": (n_sum_cbs - n_sc) / n_orders,
        "night_aov": float(night["gmv"].mean()),
        "day_aov": float(day["gmv"].mean()),
        "ord_res": ord_res,
        "ord_lift_pct": 100.0 * (ord_res["free"] / ord_res["control"] - 1.0),
        "ncbs_res": ncbs_res,
        "tcbs_res": tcbs_res,
        "cuped_tot_diff": cuped_tot_diff,
        "waived_base": waived_base,
        "gain_extra": gain_extra,
        "mix_base": mix_base,
        "wk1_lift": lifts[0],
        "wk8_lift": lifts[-1],
        "wk_slope": float(reg.slope),
        "wk_p": float(reg.pvalue),
        "city_rows": city_rows,
        "ref22_mpo": (n_sum_cbs - n_sc - gm * n_ref) / n_orders,
        "ref22_4w": (n_sum_cbs - n_sc - gm * n_ref) * scale_4w,
        "ref100_mpo": (n_sum_cbs - n_sc - n_ref) / n_orders,
        "ref100_4w": (n_sum_cbs - n_sc - n_ref) * scale_4w,
        "mum_fc_sn": mum_fc_sn,
        "assoc_diff": assoc_diff,
        "assoc_p": assoc_p,
    }


def build_cfo_memo_md(s: dict) -> str:
    """Build strictly 1-page docs/cfo_memo.md using computed values only."""
    m = s["meta"]
    c = s["city_rows"]
    sb = m["sben01"]
    bl = m["be_loss"]
    return "\n".join(
        [
            "# CFO Memo — Zippto Night Delivery Decision",
            "",
            f"**To:** CFO, Zippto | **From:** Data Analytics | **Date:** 2026-12-27 | **Scope:** 8 weeks post-launch ({s['n_nights']} nights, {s['min_dt']} to {s['max_dt']}; all money in INR)",
            "",
            "## 1. Decision (Two Separate Calls)",
            "",
            f"- **Pricing decision (free delivery):** **End free night delivery** and charge the INR {m['ctrl_fee']:.0f} fee to all customers.",
            "- **Operations decision (night delivery):** **Change night delivery** — keep **Bengaluru** open, **stop** Gurugram and Hyderabad, and keep **Mumbai** open **only on a 4-week review**.",
            "- **Main reason:** Nights lose money on each order today. The fee waiver adds orders but lowers margin, and Gurugram and Hyderabad have too few orders per store to cover the store cost.",
            f"- **Estimated 4-week impact vs today:** moves night contribution margin from **INR {m['base_margin_4w']:,.0f}** to an **estimated INR +{m['bd_low_margin_4w']:,.0f} to +{m['bd_high_margin_4w']:,.0f} per 4 weeks** (**+INR {m['bd_low_margin_4w']-m['base_margin_4w']:,.0f} to +{m['bd_high_margin_4w']-m['base_margin_4w']:,.0f} improvement**), assuming zero daytime spillover. *Note: whether this beats stopping completely depends on the unknown day-shift rate for closed night orders (Section 4).*",
            "",
            "## 2. Three Pieces of Evidence",
            "",
            f"1. **Unit economics (since launch, {s['n_orders']:,} night orders):** Average night order earns **INR {s['net_rev_night']:.2f}** net revenue minus **INR {s['rider_night']:.2f}** rider cost and **INR {s['pkg_cost']:.2f}** packaging = **INR {m['blended_avg_cbs']:.2f}** before store cost. Subtracting fixed store cost (**INR {m['store_cost_unit']:,.0f}/store-night**, **INR {s['store_cost_per_ord']:.2f}/order**) yields **INR {s['night_mpo']:.2f}/order** (**INR {m['base_margin_4w']:,.0f} per 4 weeks**). Day orders earn **INR +{m['day_avg_cbs']:.2f}/order**.",
            f"2. **Free-delivery experiment ({s['n_users']:,} assigned users):** Waiving the INR {m['ctrl_fee']:.0f} fee raised night orders/user by **+{s['ord_res']['diff']:.4f}** (**+{s['ord_lift_pct']:.2f}%**, 95% CI `[{s['ord_res']['ci_low']:+.4f}, {s['ord_res']['ci_high']:+.4f}]`, `p = {s['ord_res']['p_value']:.4f}`), **yet cut night margin/user before store cost by INR {s['ncbs_res']['diff']:.2f}** (95% CI `[{s['ncbs_res']['ci_low']:+.2f}, {s['ncbs_res']['ci_high']:+.2f}]`, `p = {s['ncbs_res']['p_value']:.4f}`; waived fees **INR {s['waived_base']:.2f}** vs extra orders **INR +{s['gain_extra']:.2f}** + mix **INR +{s['mix_base']:.2f}**). Total night+day margin/user fell **INR {s['tcbs_res']['diff']:.2f}** (95% CI `[{s['tcbs_res']['ci_low']:+.2f}, {s['tcbs_res']['ci_high']:+.2f}]`, `p = {s['tcbs_res']['p_value']:.4f}`; CUPED **INR {s['cuped_tot_diff']:.2f}**). Weekly lift faded from **+{s['wk1_lift']:.2f}%** (Week 1) to **{s['wk8_lift']:+.2f}%** (Week 8; slope `{s['wk_slope']:.3f} pp/week`, `p = {s['wk_p']:.4f}`). No causal habit effect is supported; matched night vs non-night day orders show `{s['assoc_diff']:+.4f}` (`p = {s['assoc_p']:.4f}`).",
            f"3. **City & store break-even ({s['n_grid']} store-nights, {s['n_empty']} empty):** Under today's blended fee, network break-even is **{m['blended_be']:.2f} orders/store-night** (`{m['store_cost_unit']:,.0f} / {m['blended_avg_cbs']:.2f}`); only **`SBEN01`** clears **its own** store break-even of **{sb['own_be']:.2f}** (`{m['store_cost_unit']:,.0f} / {sb['avg_cbs']:.2f}`) at **{sb['orders_sn']:.2f}** orders/store-night (`INR +{sb['margin_4w']:,.0f}/4w`). Charging **INR {m['ctrl_fee']:.0f}** raises contribution before store cost to **INR {m['ctrl_avg_cbs']:.2f}/order**, cutting break-even to **{m['breakeven_25']:.2f} orders/store-night** (`{m['store_cost_unit']:,.0f} / {m['ctrl_avg_cbs']:.2f}`). Observed 8-week averages vs `{m['breakeven_25']:.2f}`: **Bengaluru `{c['Bengaluru']['ord_sn']:.2f}`** (`{c['Bengaluru']['mpo']:.2f}/ord` today → clears BE), **Mumbai `{c['Mumbai']['ord_sn']:.2f}`** (`{c['Mumbai']['mpo']:.2f}/ord` → thin buffer), **Gurugram `{c['Gurugram']['ord_sn']:.2f}`** (`{c['Gurugram']['mpo']:.2f}/ord` → fails), **Hyderabad `{c['Hyderabad']['ord_sn']:.2f}`** (`{c['Hyderabad']['mpo']:.2f}/ord` → fails).",
            "",
            "## 3. Estimated 4-Week Scenarios (vs Keep As Is)",
            "",
            "| Scenario | Night orders / 4w (est.) | Margin / 4w, INR (est.) | Δ vs Keep, INR (est.) | Key basis |",
            "| --- | --- | --- | --- | --- |",
            f"| Keep as is | {m['base_orders_4w']:,.0f} | {m['base_margin_4w']:,.0f} | 0 | Blended ₹0/₹{m['ctrl_fee']:.0f} fee, 16 stores (`INR {s['night_mpo']:.2f}/ord`) |",
            f"| Fee in all 4 cities | {m['b_low_orders_4w']:,.0f} to {m['b_high_orders_4w']:,.0f} | {m['b_low_margin_4w']:,.0f} to {m['b_high_margin_4w']:,.0f} | {m['b_low_margin_4w']-m['base_margin_4w']:+,.0f} to {m['b_high_margin_4w']-m['base_margin_4w']:+,.0f} | {m['retention_8w']*100:.1f}%–{m['retention_wk8']*100:.1f}% retention; 16 stores |",
            f"| **Fee + Bengaluru & Mumbai only** | **{m['bd_low_orders_4w']:,.0f} to {m['bd_high_orders_4w']:,.0f}** | **+{m['bd_low_margin_4w']:,.0f} to +{m['bd_high_margin_4w']:,.0f}** | **+{m['bd_low_margin_4w']-m['base_margin_4w']:,.0f} to +{m['bd_high_margin_4w']-m['base_margin_4w']:,.0f}** | {m['retention_8w']*100:.1f}%–{m['retention_wk8']*100:.1f}% retention; 0% day shift |",
            f"| Stop night delivery | 0 | 0 to +{m['e_high_margin_4w']:,.0f} | +{abs(m['base_margin_4w']):,.0f} to +{m['e_high_margin_4w']-m['base_margin_4w']:,.0f} | 0%–25% of night orders shift to day |",
            "",
            "## 4. Risks, Assumptions & Why Not Stop Completely",
            "",
            f"- **Key risks (estimates):** (1) Demand under an INR {m['ctrl_fee']:.0f} fee uses control-group rates (`{m['retention_8w']*100:.1f}%`–`{m['retention_wk8']*100:.1f}%` retention); break-even order loss at INR {m['ctrl_fee']:.0f} is **`{bl['Mumbai']['max_loss_pct']:.2f}%`** (Mumbai), **`{bl['Bengaluru']['max_loss_pct']:.2f}%`** (Bengaluru), and **`{bl['Bengaluru + Mumbai']['max_loss_pct']:.2f}%`** (combined). (2) Closed-city orders may be lost or shift to daytime — our table row assumes **0% spillover**. (3) **Mumbai is close to break-even** (`{c['Mumbai']['ord_sn']:.2f}` actual vs `{s['mum_fc_sn']:.2f}` OLS forecast vs `{m['breakeven_25']:.2f}` BE). (4) Only **8 weeks ({s['n_nights']} nights)** of night data exist, with early launch novelty. (5) **Refund sensitivity:** deducting `22%` of night refunds drops night margin to **INR {s['ref22_mpo']:.2f}/order** (`{s['ref22_4w']:,.0f}/4w`), and `100%` drops it to **INR {s['ref100_mpo']:.2f}/order** (`{s['ref100_4w']:,.0f}/4w`).",
            f"- **Why not stop completely (depends on unknown day-shift rate):** Stopping guarantees **INR 0** night loss at 0% shift, while Bengaluru + Mumbai at INR {m['ctrl_fee']:.0f} earn an estimated **INR +{m['bd_low_margin_4w']:,.0f} to +{m['bd_high_margin_4w']:,.0f} / 4w** at 0% shift. Applying the **same day-shift rate `s`** to every closed night order in both options, **Stop wins if `s > {m['flip_pct_low']:.2f}%–{m['flip_pct_high']:.2f}%`** (at average day margin `INR {m['day_avg_cbs']:.2f}/ord`). Shifted night orders may earn **less** than the average day order (night AOV `INR {s['night_aov']:.2f}` vs day `INR {s['day_aov']:.2f}`; at night-sized basket margin `INR {m['night_at_day_cbs']:.2f}/ord`, the flip range is **`{m['flip_night_basket_low']:.2f}%–{m['flip_night_basket_high']:.2f}%`**).",
            "",
            f"## 5. 4-Week Review Rule (INR {m['ctrl_fee']:.0f} Fee Case)",
            "",
            f"- **Break-even threshold:** **{m['breakeven_25']:.2f} orders/store-night** (`{m['store_cost_unit']:,.0f} / {m['ctrl_avg_cbs']:.2f}`, positive contribution before store cost).",
            f"- **Action rule:** Keep a store open only if it achieves **`>= {m['breakeven_25']:.2f}` orders/store-night** *and* non-negative 4-week contribution margin (including empty store-nights). **If Mumbai or Bengaluru falls below `{m['breakeven_25']:.2f}` orders/store-night for 2 consecutive weeks (or turns margin-negative), pause nights at those stores too.** Track guardrails: night refund rate `< 3%` and on-time `>= 75%`.",
        ]
    )


def split_forecast_appendix(forecast_md: str) -> tuple[str, str]:
    """Move the 28-row daily forecast table to Appendix A, keeping a short pointer in place."""
    m = re.search(r"(^##\s+3\.\s+Daily 4-Week Forecast Table.*?)(?=^##\s+4\.|\Z)", forecast_md, flags=re.S | re.M)
    if not m:
        return forecast_md, ""
    daily_section = m.group(1).strip()
    daily_table = "\n".join(line for line in daily_section.splitlines() if not line.startswith("## ")).strip()
    main_part = (
        forecast_md[: m.start()]
        + "## 3. Daily 4-Week Forecast Table\n\n*Full 28-row daily forecast table moved to **Appendix A** at the end of this report.*\n\n"
        + forecast_md[m.end() :]
    )
    return main_part.strip(), daily_table


def split_assumptions_appendix(assumptions_md: str) -> tuple[str, str]:
    """Extract the assumptions table for Appendix B."""
    lines = assumptions_md.splitlines()
    table_lines = [ln for ln in lines if ln.strip().startswith("|")]
    intro_lines = [ln for ln in lines if not ln.strip().startswith("|")]
    return "\n".join(intro_lines).strip(), "\n".join(table_lines).strip()


def build_report_md(s: dict, cfo_memo: str) -> str:
    m = s["meta"]
    answers = strip_first_heading((DOCS_DIR / "answers.md").read_text(encoding="utf-8"))
    rec = strip_first_heading((DOCS_DIR / "recommendation.md").read_text(encoding="utf-8"))
    assoc = strip_first_heading((DOCS_DIR / "night_day_association.md").read_text(encoding="utf-8"))
    forecast_raw = strip_first_heading((DOCS_DIR / "forecast.md").read_text(encoding="utf-8"))
    assumptions_raw = strip_first_heading((DOCS_DIR / "assumptions.md").read_text(encoding="utf-8"))

    forecast, forecast_daily_table = split_forecast_appendix(forecast_raw)
    assumptions_intro, assumptions_table = split_assumptions_appendix(assumptions_raw)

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
        "## Executive Summary",
        "",
        f"**Decision:** End free night delivery (charge **INR {m['ctrl_fee']:.0f}** to all customers), keep night delivery in **Bengaluru**, stop it in **Gurugram and Hyderabad**, and keep **Mumbai** on a **4-week review** (minimum **`{m['breakeven_25']:.2f}` orders/store-night**).",
        "",
        f"**Money (INR per 4 weeks, estimate):** Night contribution margin moves from **INR {m['base_margin_4w']:,.0f}** today to **INR +{m['bd_low_margin_4w']:,.0f} to +{m['bd_high_margin_4w']:,.0f}** (assuming 0% daytime spillover). **Stopping wins if the unknown day-shift rate exceeds `{m['flip_pct_low']:.2f}%–{m['flip_pct_high']:.2f}%`** (at avg day margin `INR {m['day_avg_cbs']:.2f}/ord`; or `{m['flip_night_basket_low']:.2f}%–{m['flip_night_basket_high']:.2f}%` at night-sized basket margin `INR {m['night_at_day_cbs']:.2f}/ord`).",
        "",
        "**Three reasons:**",
        f"1. **Unit economics lose money today:** Night orders earn **INR {m['blended_avg_cbs']:.2f}** before store cost minus **INR {s['store_cost_per_ord']:.2f}** fixed store cost = **INR {s['night_mpo']:.2f}/order** (vs day **INR +{m['day_avg_cbs']:.2f}/order**).",
        f"2. **The free-delivery waiver destroys margin and faded:** Waiving INR {m['ctrl_fee']:.0f} raised night orders/user by **+{s['ord_lift_pct']:.2f}%** (`p = {s['ord_res']['p_value']:.4f}`), yet cut night margin/user before store cost by **INR {s['ncbs_res']['diff']:.2f}** (`p = {s['ncbs_res']['p_value']:.4f}`) and total margin/user by **INR {s['tcbs_res']['diff']:.2f}** (`p = {s['tcbs_res']['p_value']:.4f}`; CUPED **INR {s['cuped_tot_diff']:.2f}**). Weekly lift decayed from **+{s['wk1_lift']:.2f}%** (Week 1) to **{s['wk8_lift']:+.2f}%** (Week 8; `p = {s['wk_p']:.4f}`).",
        f"3. **Weak cities cannot cover fixed store cost:** Under the INR {m['ctrl_fee']:.0f} fee (`{m['breakeven_25']:.2f}` BE), **Bengaluru** (`{s['city_rows']['Bengaluru']['ord_sn']:.2f}`/sn) and **Mumbai** (`{s['city_rows']['Mumbai']['ord_sn']:.2f}`/sn) clear break-even, while **Gurugram** (`{s['city_rows']['Gurugram']['ord_sn']:.2f}`/sn) and **Hyderabad** (`{s['city_rows']['Hyderabad']['ord_sn']:.2f}`/sn) fall far short.",
        "",
        f"*Scope:* 16 weeks cleaned (`340,249` raw → `316,981` delivered orders, `10,005` refunds); night analysis covers {s['n_nights']} full nights since `2026-09-28`. **Links:** [{REPO_URL}]({REPO_URL}) | [{DASHBOARD_URL}]({DASHBOARD_URL})",
        "",
        '<div class="cfo-memo-page">',
        "",
        cfo_memo,
        "",
        "</div>",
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
        "| **Total** | **29,343** | **1,429,286.57** | **2,060,800.00** | **70.23** | **-21.52** |",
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
        "## The 12 Business Questions & SQL Queries (M3)",
        "",
        shift_headings(answers, 1),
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
        "| `night_aov_INR` (buyers only) | 475.54 | 474.54 | +0.99 | [-4.13, +5.98] | 0.6992 | 0.8366 | Secondary |",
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
        "## Decision Scenarios (`src/recommend.py`)",
        "",
        shift_headings(rec, 1),
        "",
        "## Bonus Analysis 1: Night vs Non-Night Day Orders (`src/night_day_association.py`)",
        "",
        shift_headings(assoc, 1),
        "",
        "## Bonus Analysis 2: 4-Week Night Demand Forecast (`src/forecast.py`)",
        "",
        shift_headings(forecast, 1),
        "",
        "## Assumptions Summary (`docs/assumptions.md`)",
        "",
        assumptions_intro,
        "",
        "*Full assumptions table moved to **Appendix B** at the end of this report.*",
        "",
        "## AI Judgment",
        "",
        "**Where AI helped:** AI drafted the pipeline scripts (`src/clean.py`, `src/economics.py`, `src/questions.py`, `src/experiment.py`, `src/recommend.py`, `src/build_report.py`), DuckDB SQL (`sql/margin.sql`, `sql/q01.sql`–`q12.sql`), automated tests (`tests/`), and the Streamlit dashboard (`app/streamlit_app.py`).",
        "",
        "**How each result was verified (who ran each check):**",
        "- **Cleaning (M1):** Read-only raw profiling first (**AI**); exact row reconciliation `340,249 = 316,981 + 10,005 + 8,661 + 3,702 + 900` (**automated test**); refund totals matched `INR 3,374,553.45` (`diff = 0.00000001`, **automated test**); `17/17` pytest checks passed (**automated test**); **AI** temporarily removed `tz_convert(\"Asia/Kolkata\")`, confirmed 3 tests failed, restored `src/clean.py` (`git diff` empty), and re-ran `pytest` (`17 passed`).",
        "- **Unit economics (M2):** Store-night grid `896 = 16 × 56` and total store cost `INR 2,060,800.00` (**automated assertion / AI**); independent Bengaluru night margin query matched `-1.769188` to 6 decimals (**AI**); **AI** recomputed 3 delivered night orders since launch step by step (`O0165436`: `-0.9646`, `O0165437`: `36.4552`, `O0165438`: `0.5460` — all matched `data/clean/order_economics.parquet` with `diff = 0`).",
        "- **12 Questions (M3):** Independent `pandas` checks matched DuckDB SQL for Q3, Q4, Q8, and Q12, Q2 city net GMV summed to `INR 95,121,024.41`, and Q10 (`3,702`) / Q11 (`102,224`) matched raw counts (**automated script / AI**).",
        "- **Experiment & Bonus (M4/Bonus):** Two consecutive `src/experiment.py` runs (`SEED = 42`) produced byte-identical output (**AI**); treatment check confirmed only night fee differed (`INR 0` vs `INR 25`, **automated assertion**); waived-fee decomposition matched `-12.4774` exactly (**automated assertion**); CUPED shift (`-7.4650 → -6.2603`) matched random `pre_cbs` diff `-2.1710 × -0.5549 = +1.2047` (**AI**); forecast time split verified `2026-11-08 < 2026-11-09` (**automated assertion / AI**).",
        "- **Dashboard & Report (M5/M6):** 6 headless `AppTest` checks verified Q1, since-launch night KPIs, empty pre-launch night handling, and synthetic empty store-nights (**automated test**). `docs/cfo_memo.pdf` page count checked programmatically (`1 page`, **automated check**); rendered PDF pages visually inspected (**AI**). Live Streamlit dashboard deployed and link provided (**me**).",
        "",
        "**Real mistakes AI made and how they were caught:**",
        "1. **Hard-coded rough estimates instead of computing them (`src/recommend.py`):** While drafting the flip-assumption note, AI initially wrote `~10–15%` daytime spillover and later `>25–30%` order loss instead of computing exact thresholds. Checking the math replaced both with live formulas: same-rate day-shift flip **`3.83%–7.99%`** (at avg day margin) / **`4.94%–10.31%`** (at night-sized basket margin), and break-even order losses of **`7.29%`** (Mumbai), **`17.25%`** (Bengaluru), and **`12.55%`** (combined).",
        "2. **Comparing `SBEN01` against the wrong break-even (`docs/cfo_memo.md`):** An earlier memo line said `SBEN01` cleared the network break-even `47.22` at `46.21` orders/store-night. Re-checking showed `SBEN01` clears **its own** store break-even (`45.99`), not the network's `47.22`.",
        "3. **Misleading `% lift` sign on negative numbers (`src/experiment.py`):** Applying `(free / control - 1) × 100` to `night_margin_per_user_WITH_alloc_store_INR` printed **`+354.64%`** because *both* numbers were negative (`-24.58` vs `-5.41`). Reading the row alongside `diff = -19.17` caught that it meant **~355% more negative**, not a positive lift.",
        "4. **Minor implementation/formatting bugs caught by execution and visual review:** Deprecated `dt.dayofweek` in `src/clean.py` (fixed to `dt.day_of_week`), `AppTest.from_file` relative path bug in `tests/test_app.py`, and PDF layout issues (stray backslash escapes, orphaned heading, wrapped dates) caught visually and fixed.",
        "",
        "Full step-by-step log: `docs/ai_log.md`.",
        "",
        "## Links",
        "",
        f"- **GitHub Repository:** [{REPO_URL}]({REPO_URL})",
        f"- **Live Streamlit Dashboard:** [{DASHBOARD_URL}]({DASHBOARD_URL})",
        "",
        "## Appendix",
        "",
        "### Appendix A — Daily 4-Week Night Demand Forecast (28 Days)",
        "",
        forecast_daily_table,
        "",
        "### Appendix B — Complete Project Assumptions (`docs/assumptions.md`)",
        "",
        assumptions_table,
        "",
    ]
    return "\n".join(parts)


def soft_wrap_underscores(html_text: str) -> str:
    """Allow line breaks after underscores inside table headers/cells without changing text."""
    return html_text.replace("_", "_<wbr>")


def inline_md(text: str, allow_underscore_wrap: bool = False) -> str:
    out = html.escape(text)
    codes: list[str] = []

    def save_code(m):
        inner = soft_wrap_underscores(m.group(1)) if allow_underscore_wrap else m.group(1)
        codes.append(f"<code>{inner}</code>")
        return f"\x00CODE{len(codes)-1}\x00"

    out = re.sub(r"`([^`]+)`", save_code, out)
    out = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", out)
    if allow_underscore_wrap:
        # Insert <wbr> after underscores outside HTML tags
        parts = re.split(r"(<[^>]+>)", out)
        out = "".join(p if p.startswith("<") else soft_wrap_underscores(p) for p in parts)
    for i, c in enumerate(codes):
        out = out.replace(f"\x00CODE{i}\x00", c)
    return out


def md_to_html(md_text: str) -> str:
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

        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            aligns = ["right" if sep.strip().endswith(":") else "left" for sep in lines[i + 1].strip().strip("|").split("|")]
            body_rows: list[list[str]] = []
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                body_rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            cls = "short-table" if len(body_rows) <= 12 else "long-table"
            tbl = [f'<table class="{cls}"><thead><tr>']
            for j, h in enumerate(header_cells):
                tbl.append(
                    f'<th style="text-align:{aligns[j] if j < len(aligns) else "left"}">'
                    f'{inline_md(h, allow_underscore_wrap=True)}</th>'
                )
            tbl.append("</tr></thead><tbody>")
            for cells in body_rows:
                tbl.append("<tr>")
                for j, c in enumerate(cells):
                    tbl.append(
                        f'<td style="text-align:{aligns[j] if j < len(aligns) else "left"}">'
                        f'{inline_md(c, allow_underscore_wrap=True)}</td>'
                    )
                tbl.append("</tr>")
            tbl.append("</tbody></table>")
            out.append("".join(tbl))
            continue

        if stripped.startswith(">"):
            bq = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                bq.append(inline_md(lines[i].strip().lstrip(">").strip()))
                i += 1
            out.append("<blockquote>" + "<br>".join(bq) + "</blockquote>")
            continue

        if re.match(r"^-\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"^-\s+", lines[i].strip()):
                items.append("<li>" + inline_md(re.sub(r"^-\s+", "", lines[i].strip())) + "</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                items.append("<li>" + inline_md(re.sub(r"^\d+\.\s+", "", lines[i].strip())) + "</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue

        para = [inline_md(stripped)]
        i += 1
        while (
            i < len(lines)
            and lines[i].strip()
            and not lines[i].strip().startswith(("#", "|", ">", "```", "- ", "<div", "</div>"))
            and not re.match(r"^\d+\.\s+", lines[i].strip())
        ):
            para.append(inline_md(lines[i].strip()))
            i += 1
        out.append("<p>" + " ".join(para) + "</p>")

    return "\n".join(out)


def wrap_html(body: str, title: str, memo_mode: bool = False, memo_body_pt: float = 9.0) -> str:
    if memo_mode:
        page_css = "@page { size: A4; margin: 8.5mm 10mm; }"
        body_pt = memo_body_pt
        table_pt = max(8.0, round(memo_body_pt - 0.8, 2))
        code_pt = max(7.8, round(memo_body_pt - 1.0, 2))
    else:
        page_css = "@page { size: A4; margin: 13mm 12mm; }\n  @page memo { size: A4; margin: 8.5mm 10mm; }"
        body_pt = 11.0
        table_pt = 9.0
        code_pt = 8.5
    memo_table_pt = max(8.0, round(memo_body_pt - 0.8, 2))
    memo_code_pt = max(7.8, round(memo_body_pt - 1.0, 2))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
  {page_css}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
    font-size: {body_pt}pt;
    line-height: 1.38;
    color: #1f2937;
    margin: 0;
  }}
  h1 {{ font-size: 17pt; margin: 0 0 6pt 0; color: #0f172a; border-bottom: 1.6pt solid #0f172a; padding-bottom: 3pt; break-after: avoid; page-break-after: avoid; }}
  h2 {{ font-size: 13.5pt; margin: 13pt 0 5pt 0; color: #0f172a; border-bottom: 0.8pt solid #cbd5e1; padding-bottom: 2pt; break-after: avoid; page-break-after: avoid; }}
  h3 {{ font-size: 11.5pt; margin: 9pt 0 3.5pt 0; color: #1e293b; break-after: avoid; page-break-after: avoid; }}
  h4 {{ font-size: 11pt; margin: 7pt 0 2.5pt 0; color: #334155; break-after: avoid; page-break-after: avoid; }}
  p {{ margin: 3.5pt 0 5pt 0; orphans: 3; widows: 3; }}
  ul, ol {{ margin: 3pt 0 5pt 0; padding-left: 17pt; }}
  li {{ margin-bottom: 2.8pt; }}
  blockquote {{
    margin: 5pt 0 7pt 0;
    padding: 5pt 9pt;
    border-left: 3pt solid #475569;
    background: #f1f5f9;
    font-size: 10pt;
    break-inside: avoid;
    page-break-inside: avoid;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 5pt 0 8pt 0;
    font-size: {table_pt}pt;
    line-height: 1.28;
    table-layout: auto;
  }}
  thead {{ display: table-header-group; }}
  tr {{ break-inside: avoid; page-break-inside: avoid; }}
  table.short-table {{ break-inside: avoid; page-break-inside: avoid; }}
  th, td {{
    border: 0.5pt solid #cbd5e1;
    padding: 2.5pt 3.2pt;
    vertical-align: top;
    overflow-wrap: break-word;
    word-break: normal;
  }}
  th {{ background: #e2e8f0; color: #0f172a; font-weight: 600; }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: {code_pt}pt;
    background: #f1f5f9;
    padding: 0.4pt 1.6pt;
    border-radius: 2pt;
    overflow-wrap: break-word;
  }}
  pre {{
    background: #f8fafc;
    border: 0.6pt solid #cbd5e1;
    padding: 5pt 7pt;
    margin: 4pt 0 8pt 0;
    white-space: pre-wrap;
    word-break: break-word;
    overflow-wrap: anywhere;
    break-inside: avoid;
    page-break-inside: avoid;
  }}
  pre code {{ background: none; padding: 0; font-size: {code_pt}pt; line-height: 1.3; }}
  a {{ color: #1d4ed8; text-decoration: none; overflow-wrap: anywhere; }}
  .cfo-memo-page {{
    page: memo;
    break-before: page;
    break-after: page;
    page-break-before: always;
    page-break-after: always;
  }}
  .cfo-memo-page h1, .memo-solo h1 {{ font-size: 14pt; margin: 0 0 3.5pt 0; }}
  .cfo-memo-page h2, .memo-solo h2 {{ font-size: 10.4pt; margin: 6.5pt 0 2.5pt 0; padding-bottom: 1.5pt; }}
  .cfo-memo-page p, .cfo-memo-page li, .memo-solo p, .memo-solo li {{ font-size: {memo_body_pt}pt; line-height: 1.27; margin: 2pt 0 2.5pt 0; }}
  .cfo-memo-page ul, .cfo-memo-page ol, .memo-solo ul, .memo-solo ol {{ margin: 1.5pt 0 2.5pt 0; padding-left: 14pt; }}
  .cfo-memo-page li, .memo-solo li {{ margin-bottom: 1.8pt; }}
  .cfo-memo-page table, .memo-solo table {{ font-size: {memo_table_pt}pt; line-height: 1.22; margin: 3pt 0 4pt 0; }}
  .cfo-memo-page th, .cfo-memo-page td, .memo-solo th, .memo-solo td {{ padding: 2.2pt 3.5pt; }}
  .cfo-memo-page code, .memo-solo code {{ font-size: {memo_code_pt}pt; padding: 0.3pt 1.4pt; }}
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
    return len(re.findall(rb"/Type\s*/Page(?!s)\b", pdf_path.read_bytes()))


def main() -> None:
    stats_dict = compute_memo_stats()
    cfo_memo = build_cfo_memo_md(stats_dict)
    (DOCS_DIR / "cfo_memo.md").write_text(cfo_memo + "\n", encoding="utf-8")

    report_md = build_report_md(stats_dict, cfo_memo)
    (DOCS_DIR / "report.md").write_text(report_md, encoding="utf-8")

    browser = find_browser()
    print(f"Using browser for PDF export: {browser}")

    # Find the largest memo body font size <= 10.0 pt that fits cleanly on 1 exact A4 page
    memo_html = Path("scratch_cfo_memo.html")
    memo_pdf = DOCS_DIR / "cfo_memo.pdf"
    chosen_memo_pt = 8.0
    memo_pages = 2
    for candidate in (10.0, 9.75, 9.5, 9.25, 9.0, 8.75, 8.5, 8.25, 8.0):
        wrapped = wrap_html(
            f'<div class="memo-solo">{md_to_html(cfo_memo)}</div>',
            "Zippto CFO Memo",
            memo_mode=True,
            memo_body_pt=candidate,
        )
        memo_html.write_text(wrapped, encoding="utf-8")
        memo_pages = export_pdf(browser, memo_html, memo_pdf)
        print(f"  Memo fit test: body={candidate:.2f}pt -> {memo_pages} page(s)")
        if memo_pages == 1:
            chosen_memo_pt = candidate
            break
    memo_html.unlink(missing_ok=True)
    print(f"Exported {memo_pdf} ({memo_pages} page(s), body={chosen_memo_pt:.2f}pt, {memo_pdf.stat().st_size / 1024:.1f} KB)")

    report_html = Path("scratch_report.html")
    report_pdf = DOCS_DIR / "report.pdf"
    report_html.write_text(
        wrap_html(md_to_html(report_md), "Zippto Night Owl Report", memo_mode=False, memo_body_pt=chosen_memo_pt),
        encoding="utf-8",
    )
    report_pages = export_pdf(browser, report_html, report_pdf)
    report_html.unlink(missing_ok=True)
    print(f"Exported {report_pdf} ({report_pages} page(s), body=11.0pt, tables=9.0pt, code=8.5pt, {report_pdf.stat().st_size / 1024:.1f} KB)")

    assert memo_pages == 1, f"CFO memo MUST be exactly 1 page, got {memo_pages}!"
    print(f"CHECK PASSED: docs/cfo_memo.pdf is EXACTLY 1 page at {chosen_memo_pt:.2f}pt body text.")


if __name__ == "__main__":
    main()
