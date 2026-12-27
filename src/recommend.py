"""Decision analysis and 4-week scenario model for Zippto Night Owl."""

import json
from pathlib import Path

import duckdb
import pandas as pd

RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")
DOCS_DIR = Path("docs")


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, float]:
    """Load clean order economics, empty store-nights, experiment assignments, and store cost."""
    con = duckdb.connect()
    try:
        orders = con.execute(
            f"SELECT * FROM '{(CLEAN_DIR / 'order_economics.parquet').as_posix()}' WHERE since_launch"
        ).fetchdf()
        empty_nights = con.execute(
            f"SELECT * FROM '{(CLEAN_DIR / 'empty_store_nights.parquet').as_posix()}'"
        ).fetchdf()
        exp = con.execute(
            f"SELECT * FROM read_csv_auto('{(RAW_DIR / 'experiment_assignment.csv').as_posix()}')"
        ).fetchdf()
    finally:
        con.close()

    with open(RAW_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
        cost_sheet = json.load(f)
    store_cost_unit = float(cost_sheet["night_store_cost_per_store_per_night_inr"])
    return orders, empty_nights, exp, store_cost_unit


def build_store_table(
    night: pd.DataFrame, n_nights: int, store_cost_unit: float, ctrl_avg_cbs: float
) -> pd.DataFrame:
    """Per-store night performance, orders/store-night, and break-even (current vs INR 25 fee)."""
    scale_4w = 28.0 / n_nights
    g = (
        night.groupby(["store_id", "city"], as_index=False)
        .agg(
            night_orders=("order_id", "count"),
            sum_cbs=("contribution_before_store", "sum"),
        )
    )
    g["orders_per_store_night"] = g["night_orders"] / n_nights
    g["avg_cbs_blended"] = g["sum_cbs"] / g["night_orders"]
    g["breakeven_blended"] = store_cost_unit / g["avg_cbs_blended"]
    g["breakeven_at_25_fee"] = store_cost_unit / ctrl_avg_cbs
    g["margin_per_4w_inr"] = (g["sum_cbs"] - n_nights * store_cost_unit) * scale_4w
    g["gap_vs_be_25"] = g["orders_per_store_night"] - g["breakeven_at_25_fee"]
    return g.sort_values("margin_per_4w_inr", ascending=True).reset_index(drop=True)


def build_hour_table(night: pd.DataFrame, n_nights: int) -> pd.DataFrame:
    """Contribution before store cost by night hour (0-3 IST), scaled to 4 weeks."""
    scale_4w = 28.0 / n_nights
    total_orders = len(night)
    h = (
        night.groupby("hour", as_index=False)
        .agg(orders=("order_id", "count"), sum_cbs=("contribution_before_store", "sum"))
    )
    h["order_share_pct"] = 100.0 * h["orders"] / total_orders
    h["avg_cbs_inr"] = h["sum_cbs"] / h["orders"]
    h["orders_per_4w"] = h["orders"] * scale_4w
    h["contrib_before_store_4w_inr"] = h["sum_cbs"] * scale_4w
    return h.sort_values("hour").reset_index(drop=True)


def compute_scenarios(
    orders: pd.DataFrame,
    empty_nights: pd.DataFrame,
    exp: pd.DataFrame,
    store_cost_unit: float,
    store_df: pd.DataFrame,
) -> tuple[pd.DataFrame, dict]:
    """Build scenarios (a)-(e) plus combined (b)+(d), scaled to INR per 4 weeks."""
    night = orders[orders["is_night"]]
    day = orders[~orders["is_night"]]
    n_nights = int(orders["order_date"].nunique())
    n_stores = int(night["store_id"].nunique())
    scale_4w = 28.0 / n_nights

    empty_cost_total = float(empty_nights["store_cost"].sum()) if not empty_nights.empty else 0.0
    total_store_cost_4w = (n_stores * n_nights * store_cost_unit) * scale_4w
    # Verify allocated + empty == grid total
    alloc_sum = float(night["allocated_store_cost"].sum())
    assert abs((alloc_sum + empty_cost_total) - (n_stores * n_nights * store_cost_unit)) < 1e-4

    # Experiment demand response: 8-week average and Week 8 (last complete week)
    grp_users = exp["experiment_group"].value_counts()
    n_ctrl_users = float(grp_users["control"])
    n_free_users = float(grp_users["free_delivery"])
    ctrl_night = night[night["experiment_group"] == "control"]
    free_night = night[night["experiment_group"] == "free_delivery"]

    ctrl_fee = float(ctrl_night["delivery_fee"].median())
    ctrl_avg_cbs = float(ctrl_night["contribution_before_store"].mean())
    free_avg_cbs = float(free_night["contribution_before_store"].mean())
    ctrl_rate = len(ctrl_night) / n_ctrl_users
    free_rate = len(free_night) / n_free_users
    retention_8w = ctrl_rate / free_rate

    last_week = orders["week_start"].max()
    wk8 = night[night["week_start"] == last_week]
    wk8_ctrl_rate = (wk8["experiment_group"] == "control").sum() / n_ctrl_users
    wk8_free_rate = (wk8["experiment_group"] == "free_delivery").sum() / n_free_users
    retention_wk8 = min(1.0, wk8_ctrl_rate / wk8_free_rate)

    day_avg_cbs = float(day["contribution_before_store"].mean())
    base_orders_4w = len(night) * scale_4w
    base_cbs_4w = float(night["contribution_before_store"].sum()) * scale_4w
    base_margin_4w = base_cbs_4w - total_store_cost_4w

    # Verify Scenario (a) matches Prompt 4 exactly
    prompt4_mpo = (float(night["contribution_before_store"].sum()) - (alloc_sum + empty_cost_total)) / len(night)
    scen_a_mpo = base_margin_4w / base_orders_4w
    assert abs(scen_a_mpo - prompt4_mpo) < 1e-9, f"Scenario (a) mismatch: {scen_a_mpo} vs {prompt4_mpo}"

    # (b) Charge INR 25 night fee to everyone
    b_low_orders_4w = (len(ctrl_night) + len(free_night) * retention_8w) * scale_4w
    b_low_margin_4w = b_low_orders_4w * ctrl_avg_cbs - total_store_cost_4w
    b_high_orders_4w = (len(ctrl_night) + len(free_night) * retention_wk8) * scale_4w
    b_high_margin_4w = b_high_orders_4w * ctrl_avg_cbs - total_store_cost_4w

    # (c) Shorter night hours: 00:00-02:00 only (close 02:00-04:00)
    h01 = night[night["hour"].isin([0, 1])]
    h23 = night[night["hour"].isin([2, 3])]
    h01_orders_4w = len(h01) * scale_4w
    h23_orders_4w = len(h23) * scale_4w
    h01_avg_cbs = float(h01["contribution_before_store"].mean())
    c_low_orders_4w = h01_orders_4w
    c_low_margin_4w = h01_orders_4w * h01_avg_cbs - total_store_cost_4w
    c_mid_margin_4w = h01_orders_4w * h01_avg_cbs - 0.5 * total_store_cost_4w
    c_high_orders_4w = h01_orders_4w + 0.25 * h23_orders_4w
    c_high_margin_4w = c_high_orders_4w * h01_avg_cbs - 0.5 * total_store_cost_4w

    # (d) Close 8 weakest night stores (Gurugram + Hyderabad; keep Bengaluru + Mumbai)
    weak_cities = store_df.groupby("city")["margin_per_4w_inr"].sum().nsmallest(2).index.tolist()
    keep_night = night[~night["city"].isin(weak_cities)]
    drop_night = night[night["city"].isin(weak_cities)]
    n_keep_stores = int(keep_night["store_id"].nunique())
    keep_store_cost_4w = (n_keep_stores * n_nights * store_cost_unit) * scale_4w

    d_orders_4w = len(keep_night) * scale_4w
    d_drop_orders_4w = len(drop_night) * scale_4w
    d_low_margin_4w = float(keep_night["contribution_before_store"].sum()) * scale_4w - keep_store_cost_4w
    d_high_margin_4w = d_low_margin_4w + 0.20 * d_drop_orders_4w * day_avg_cbs

    # (b)+(d) Combined: INR 25 fee + close 8 weakest stores (0% day-shift assumed = conservative)
    keep_ctrl = keep_night[keep_night["experiment_group"] == "control"]
    keep_free = keep_night[keep_night["experiment_group"] == "free_delivery"]
    keep_ctrl_cbs = float(keep_ctrl["contribution_before_store"].mean())
    bd_low_orders_4w = (len(keep_ctrl) + len(keep_free) * retention_8w) * scale_4w
    bd_low_margin_4w = bd_low_orders_4w * keep_ctrl_cbs - keep_store_cost_4w
    bd_high_orders_4w = (len(keep_ctrl) + len(keep_free) * retention_wk8) * scale_4w
    bd_high_margin_4w = bd_high_orders_4w * keep_ctrl_cbs - keep_store_cost_4w

    # (e) Stop night delivery (explicit range: 0% vs 25% of night orders shift to daytime)
    e_low_margin_4w = 0.0
    e_high_margin_4w = 0.25 * base_orders_4w * day_avg_cbs

    rows = [
        {
            "scenario": "(a) Keep as is",
            "orders_per_4w": f"{base_orders_4w:,.0f}",
            "margin_per_4w_inr": f"{base_margin_4w:,.0f}",
            "delta_vs_a_4w_inr": "0",
            "key_assumptions": (
                f"Current blended fee (~INR 0/25 split), all {n_stores} stores open 00-04 IST, "
                f"store cost INR {store_cost_unit:,.0f}/store-night. Matches Prompt 4 (INR {scen_a_mpo:.2f}/order)."
            ),
        },
        {
            "scenario": f"(b) Charge INR {ctrl_fee:.0f} fee to everyone",
            "orders_per_4w": f"{b_low_orders_4w:,.0f} to {b_high_orders_4w:,.0f}",
            "margin_per_4w_inr": f"{b_low_margin_4w:,.0f} to {b_high_margin_4w:,.0f}",
            "delta_vs_a_4w_inr": f"{b_low_margin_4w - base_margin_4w:+,.0f} to {b_high_margin_4w - base_margin_4w:+,.0f}",
            "key_assumptions": (
                f"Low: 8-wk avg exp retention ({retention_8w*100:.1f}% of free orders kept). "
                f"High: Wk 8 steady-state ({retention_wk8*100:.1f}% kept after novelty faded). "
                f"All {n_stores} stores open; 0% day-shift assumed. Unit margin = INR {ctrl_avg_cbs:.2f}/order."
            ),
        },
        {
            "scenario": "(c) Shorter hours (00:00-02:00)",
            "orders_per_4w": f"{c_low_orders_4w:,.0f} to {c_high_orders_4w:,.0f}",
            "margin_per_4w_inr": f"{c_low_margin_4w:,.0f} to {c_high_margin_4w:,.0f}",
            "delta_vs_a_4w_inr": f"{c_low_margin_4w - base_margin_4w:+,.0f} to {c_high_margin_4w - base_margin_4w:+,.0f}",
            "key_assumptions": (
                f"Low: 0% fixed-cost saving (full shift paid), 0% of 02-04 orders shift. "
                f"Mid (0% shift, 50% cost saving): INR {c_mid_margin_4w:,.0f}/4w. "
                f"High: 50% cost saving (INR {0.5*store_cost_unit:,.0f}/night) + 25% of 02-04 orders shift to 00-02."
            ),
        },
        {
            "scenario": f"(d) Close 8 weakest ({', '.join(weak_cities)})",
            "orders_per_4w": f"{d_orders_4w:,.0f} night",
            "margin_per_4w_inr": f"{d_low_margin_4w:,.0f} to {d_high_margin_4w:,.0f}",
            "delta_vs_a_4w_inr": f"{d_low_margin_4w - base_margin_4w:+,.0f} to {d_high_margin_4w - base_margin_4w:+,.0f}",
            "key_assumptions": (
                f"Keeps {n_keep_stores} stronger stores at current blended fee; saves 8 store-nights. "
                f"Low: 0% of closed-city night orders move to day. High: 20% move to day (INR {day_avg_cbs:.2f}/order)."
            ),
        },
        {
            "scenario": f"(b)+(d) Combined: INR {ctrl_fee:.0f} fee + close {', '.join(weak_cities)}",
            "orders_per_4w": f"{bd_low_orders_4w:,.0f} to {bd_high_orders_4w:,.0f}",
            "margin_per_4w_inr": f"{bd_low_margin_4w:,.0f} to {bd_high_margin_4w:,.0f}",
            "delta_vs_a_4w_inr": f"{bd_low_margin_4w - base_margin_4w:+,.0f} to {bd_high_margin_4w - base_margin_4w:+,.0f}",
            "key_assumptions": (
                f"INR {ctrl_fee:.0f} fee on {n_keep_stores} stronger stores; closes 8 weakest. "
                f"Low: 8-wk avg retention ({retention_8w*100:.1f}%); High: Wk 8 ({retention_wk8*100:.1f}%). "
                "Conservative: 0% day-shift assumed for lost/closed orders."
            ),
        },
        {
            "scenario": "(e) Stop night delivery",
            "orders_per_4w": "0 night",
            "margin_per_4w_inr": f"{e_low_margin_4w:,.0f} to {e_high_margin_4w:,.0f}",
            "delta_vs_a_4w_inr": f"{e_low_margin_4w - base_margin_4w:+,.0f} to {e_high_margin_4w - base_margin_4w:+,.0f}",
            "key_assumptions": (
                f"Saves 100% of night store cost. Does NOT assume 100% move to day: "
                f"Low = 0% shift to day (all lost); High = 25% shift to day (INR {day_avg_cbs:.2f}/order)."
            ),
        },
    ]

    # Exact break-even order loss % under INR 25 fee (using each group's control avg CBS)
    be_loss = {}
    for label, cities in [
        ("Mumbai", ["Mumbai"]),
        ("Bengaluru", ["Bengaluru"]),
        ("Bengaluru + Mumbai", ["Bengaluru", "Mumbai"]),
    ]:
        sub = night[night["city"].isin(cities)]
        sub_ctrl = sub[sub["experiment_group"] == "control"]
        n_s = int(sub["store_id"].nunique())
        actual_sn = len(sub) / (n_s * n_nights)
        cbs_25 = float(sub_ctrl["contribution_before_store"].mean())
        be_sn = store_cost_unit / cbs_25
        be_loss[label] = {
            "actual_sn": actual_sn,
            "cbs_25": cbs_25,
            "be_sn": be_sn,
            "max_loss_pct": 100.0 * (1.0 - be_sn / actual_sn),
        }

    # Same day-shift rate s applied to EVERY closed/lost night order in BOTH Stop (e) and (b)+(d)
    # Stop:  s * Q_all * day_cbs
    # (b)+(d): bd_0 + s * (Q_all - Q_keep) * day_cbs
    # Equal when s * Q_keep * day_cbs == bd_0
    flip_pct_low = 100.0 * bd_low_margin_4w / (bd_low_orders_4w * day_avg_cbs)
    flip_pct_high = 100.0 * bd_high_margin_4w / (bd_high_orders_4w * day_avg_cbs)

    # Sensitivity: shifted night orders keep their night-sized basket at day fee/rider/pkg
    day_avg_fee = float(day["delivery_fee"].mean())
    day_avg_rider = float(day["rider_cost"].mean())
    night_at_day_cbs = float(
        (0.22 * (night["gmv"] - night["discount"]) + day_avg_fee - day_avg_rider - 7.0).mean()
    )
    flip_night_basket_low = 100.0 * bd_low_margin_4w / (bd_low_orders_4w * night_at_day_cbs)
    flip_night_basket_high = 100.0 * bd_high_margin_4w / (bd_high_orders_4w * night_at_day_cbs)

    sben01 = store_df.loc[store_df["store_id"] == "SBEN01"].iloc[0]

    meta = {
        "n_nights": n_nights,
        "ctrl_fee": ctrl_fee,
        "ctrl_avg_cbs": ctrl_avg_cbs,
        "free_avg_cbs": free_avg_cbs,
        "blended_avg_cbs": float(night["contribution_before_store"].mean()),
        "blended_be": store_cost_unit / float(night["contribution_before_store"].mean()),
        "day_avg_cbs": day_avg_cbs,
        "night_at_day_cbs": night_at_day_cbs,
        "retention_8w": retention_8w,
        "retention_wk8": retention_wk8,
        "wk8_ctrl_rate": wk8_ctrl_rate,
        "wk8_free_rate": wk8_free_rate,
        "base_orders_4w": base_orders_4w,
        "scen_a_mpo": scen_a_mpo,
        "base_margin_4w": base_margin_4w,
        "b_low_orders_4w": b_low_orders_4w,
        "b_high_orders_4w": b_high_orders_4w,
        "b_low_margin_4w": b_low_margin_4w,
        "b_high_margin_4w": b_high_margin_4w,
        "bd_low_orders_4w": bd_low_orders_4w,
        "bd_high_orders_4w": bd_high_orders_4w,
        "bd_low_margin_4w": bd_low_margin_4w,
        "bd_high_margin_4w": bd_high_margin_4w,
        "e_high_margin_4w": e_high_margin_4w,
        "flip_pct_low": flip_pct_low,
        "flip_pct_high": flip_pct_high,
        "flip_night_basket_low": flip_night_basket_low,
        "flip_night_basket_high": flip_night_basket_high,
        "be_loss": be_loss,
        "sben01": {
            "orders_sn": float(sben01["orders_per_store_night"]),
            "own_be": float(sben01["breakeven_blended"]),
            "avg_cbs": float(sben01["avg_cbs_blended"]),
            "margin_4w": float(sben01["margin_per_4w_inr"]),
        },
        "weak_cities": weak_cities,
        "breakeven_25": store_cost_unit / ctrl_avg_cbs,
        "store_cost_unit": store_cost_unit,
    }
    return pd.DataFrame(rows), meta


def df_to_md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
    for _, r in df.iterrows():
        vals = [f"{v:,.2f}" if isinstance(v, float) else str(v) for v in r]
        lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)


def write_recommendation_md(
    scenarios_df: pd.DataFrame, store_df: pd.DataFrame, hour_df: pd.DataFrame, meta: dict
) -> None:
    lines = [
        "# What Should Zippto Do? — Night Delivery Recommendation",
        "",
        f"Built from since-launch cleaned data (**{meta['n_nights']} nights = 8 full weeks**, scaled to **4 weeks** = `× 28 / {meta['n_nights']}`).",
        f"Every number is computed by `src/recommend.py` from `data/clean/` and `data/raw/cost_sheet.json`.",
        "",
        "## 1. Scenario Table (INR per 4 weeks)",
        "",
        df_to_md(scenarios_df),
        "",
        "## 2. Night Store Performance vs Break-Even",
        "",
        f"- Current blended fee network break-even: **{meta['blended_be']:.2f} orders/store-night** (only `SBEN01` clears **its own** store break-even of **{meta['sben01']['own_be']:.2f}** at **{meta['sben01']['orders_sn']:.2f}** orders/store-night, `INR {meta['sben01']['margin_4w']:+,.0f}/4w`, because its avg contribution before store is `INR {meta['sben01']['avg_cbs']:.2f}`).",
        f"- At **INR {meta['ctrl_fee']:.0f} fee for everyone** (`INR {meta['ctrl_avg_cbs']:.2f}` before store), network break-even drops to **{meta['breakeven_25']:.2f} orders/store-night**.",
        "",
        df_to_md(store_df),
        "",
        "## 3. Night Hour Breakdown (00:00–04:00 IST)",
        "",
        df_to_md(hour_df),
        "",
        "## 4. Recommendation",
        "",
        f"**Do (b)+(d): end the free night delivery waiver (charge INR {meta['ctrl_fee']:.0f} to everyone) and pause night operations at the 8 weakest stores ({', '.join(meta['weak_cities'])}), keeping Bengaluru and Mumbai open.**",
        "",
        f"- **Conditional on daytime spillover:** Under zero daytime spillover, **(b)+(d)** flips night delivery from **INR {meta['base_margin_4w']:,.0f} / 4 weeks** to **INR {meta['bd_low_margin_4w']:,.0f} / 4 weeks** (`{meta['retention_8w']*100:.1f}%` retention) or **INR {meta['bd_high_margin_4w']:,.0f} / 4 weeks** (`{meta['retention_wk8']*100:.1f}%` retention). However, **the recommendation depends on the unknown day-shift rate** for closed night orders (see Section 5).",
        f"- **Why (b) alone is not enough:** Charging INR {meta['ctrl_fee']:.0f} to everyone improves the total to **INR {meta['b_low_margin_4w']:,.0f} to {meta['b_high_margin_4w']:,.0f} / 4 weeks**, leaving Gurugram and Hyderabad well below the **{meta['breakeven_25']:.2f}** orders/store-night break-even.",
        "- **Why (c) shorter hours is riskier:** Unless fixed shift costs actually scale down proportionally with hours (02–04 closed), cutting hours destroys positive contribution before store cost without reducing the full nightly shift bill.",
        f"- **Why not (e) stop entirely?** Stopping guarantees `INR 0` night loss at 0% day shift, whereas **(b)+(d)** earns **INR {meta['bd_low_margin_4w']:,.0f} to {meta['bd_high_margin_4w']:,.0f} / 4 weeks** at 0% day shift. If the true day-shift rate exceeds the flip threshold below, **(e) Stop** wins instead.",
        "",
        "## 5. Which Assumption Would Flip This Recommendation?",
        "",
        f"1. **Same day-shift rate `s` applied to every closed/lost night order in both options:** If `s` exceeds **{meta['flip_pct_low']:.2f}%–{meta['flip_pct_high']:.2f}%** (assuming shifted orders earn the average day margin of `INR {meta['day_avg_cbs']:.2f}`/order), **(e) Stop** beats **(b)+(d)**. Shifted night orders may earn **less** than the average day order because night baskets are smaller (at night-sized basket margin with day fee/rider/pkg = `INR {meta['night_at_day_cbs']:.2f}`/order, the flip range is **{meta['flip_night_basket_low']:.2f}%–{meta['flip_night_basket_high']:.2f}%**). Because `s` is unknown, the recommendation depends on this rate.",
        f"2. **Break-even order loss under INR {meta['ctrl_fee']:.0f} fee:** Charging INR {meta['ctrl_fee']:.0f} stops breaking even if order loss exceeds **{meta['be_loss']['Mumbai']['max_loss_pct']:.2f}%** in **Mumbai** (`{meta['be_loss']['Mumbai']['actual_sn']:.2f}` → `{meta['be_loss']['Mumbai']['be_sn']:.2f}`/sn), **{meta['be_loss']['Bengaluru']['max_loss_pct']:.2f}%** in **Bengaluru** (`{meta['be_loss']['Bengaluru']['actual_sn']:.2f}` → `{meta['be_loss']['Bengaluru']['be_sn']:.2f}`/sn), or **{meta['be_loss']['Bengaluru + Mumbai']['max_loss_pct']:.2f}%** for **Bengaluru + Mumbai combined** (`{meta['be_loss']['Bengaluru + Mumbai']['actual_sn']:.2f}` → `{meta['be_loss']['Bengaluru + Mumbai']['be_sn']:.2f}`/sn).",
        f"3. **True fixed store cost / refund treatment:** If refunds reduce revenue by 100% (sensitivity (b) in M2) or hidden night overhead exceeds INR {meta['store_cost_unit']:,.0f}/store-night, the 8 kept stores need a higher break-even.",
        "",
        "## 6. Measurable 4-Week Review Condition",
        "",
        f"Review **4 weeks after switching to INR {meta['ctrl_fee']:.0f} fee in Bengaluru & Mumbai** (pausing Gurugram & Hyderabad):",
        f"- **Keep open** any store achieving **`>= {meta['breakeven_25']:.1f}` orders/store-night** AND **non-negative 4-week contribution margin (including empty store-nights)**.",
        f"- **Pause / close** any store averaging **`< {meta['breakeven_25']:.1f}` orders/store-night** for 2 consecutive weeks (especially Mumbai stores sitting near break-even).",
        "- **Track guardrail metrics:** refund rate (keep `< 3%` at night), on-time `%` (keep `>= 75%`), and day orders per active customer (watch for spillover if re-evaluating `(e)`).",
        "- **Re-pilot Gurugram/Hyderabad** only if demand density or a lower-cost dark-store model brings expected volume above break-even.",
        "",
    ]
    out_path = DOCS_DIR / "recommendation.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nSaved: {out_path}")


def main() -> None:
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 260)
    pd.set_option("display.max_colwidth", 90)

    orders, empty_nights, exp, store_cost_unit = load_inputs()
    night = orders[orders["is_night"]]
    n_nights = int(orders["order_date"].nunique())
    ctrl_avg_cbs = float(night.loc[night["experiment_group"] == "control", "contribution_before_store"].mean())

    store_df = build_store_table(night, n_nights, store_cost_unit, ctrl_avg_cbs)
    hour_df = build_hour_table(night, n_nights)
    scenarios_df, meta = compute_scenarios(orders, empty_nights, exp, store_cost_unit, store_df)

    print("=== SCENARIO TABLE (INR PER 4 WEEKS) ===")
    print(scenarios_df.to_string(index=False))

    print("\n=== BY STORE (NIGHT, SINCE LAUNCH) ===")
    print(store_df.round(2).to_string(index=False))

    print("\n=== BY NIGHT HOUR (SINCE LAUNCH) ===")
    print(hour_df.round(2).to_string(index=False))

    print(
        f"\nCheck passed: Scenario (a) = INR {meta['scen_a_mpo']:.2f}/order "
        f"(INR {meta['base_margin_4w']:,.2f} / 4 weeks) matches Prompt 4 exactly."
    )
    print(
        f"Experiment demand response: 8-wk avg retention = {meta['retention_8w']*100:.2f}%; "
        f"Week 8 (ctrl={meta['wk8_ctrl_rate']:.5f}, free={meta['wk8_free_rate']:.5f}) retention = {meta['retention_wk8']*100:.2f}%."
    )
    print(
        f"\nSBEN01 check: {meta['sben01']['orders_sn']:.2f} ord/sn vs OWN break-even "
        f"{meta['sben01']['own_be']:.2f} (network blended BE = {meta['blended_be']:.2f})."
    )
    print("Break-even order loss % at INR 25 fee:")
    for lbl, info in meta["be_loss"].items():
        print(
            f"  - {lbl}: actual {info['actual_sn']:.2f}/sn -> BE {info['be_sn']:.2f}/sn "
            f"(max loss = {info['max_loss_pct']:.2f}%)"
        )
    print(
        f"Same day-shift rate flip range (Stop vs (b)+(d)): "
        f"{meta['flip_pct_low']:.2f}%-{meta['flip_pct_high']:.2f}% (avg day INR {meta['day_avg_cbs']:.2f}/ord) | "
        f"{meta['flip_night_basket_low']:.2f}%-{meta['flip_night_basket_high']:.2f}% "
        f"(night-sized basket INR {meta['night_at_day_cbs']:.2f}/ord)."
    )
    write_recommendation_md(scenarios_df, store_df, hour_df, meta)


if __name__ == "__main__":
    main()
