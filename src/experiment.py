"""Experiment readout (M4) for Zippto Night Owl free-delivery test.

Unit of analysis is the assigned customer (all 42,000 rows in experiment_assignment.csv),
left-joined to orders with zeros filled for non-ordering customers.
"""

import math
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy import stats

RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")
SEED = 42
N_BOOT = 2000


def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load all 42,000 assigned customers (with city/signup) and clean order economics."""
    con = duckdb.connect()
    try:
        customers = con.execute(
            f"""
            SELECT e.customer_id, e.experiment_group, e.assigned_at, c.city, c.signup_date
            FROM read_csv_auto('{(RAW_DIR / 'experiment_assignment.csv').as_posix()}') e
            LEFT JOIN read_csv_auto('{(RAW_DIR / 'customers.csv').as_posix()}') c
                ON e.customer_id = c.customer_id
            """
        ).fetchdf()
        orders = con.execute(
            f"""
            SELECT
                o.*,
                e.experiment_group
            FROM '{(CLEAN_DIR / 'order_economics.parquet').as_posix()}' o
            JOIN read_csv_auto('{(RAW_DIR / 'experiment_assignment.csv').as_posix()}') e
                ON o.customer_id = e.customer_id
            """
        ).fetchdf()
    finally:
        con.close()

    customers["signup_days"] = (
        pd.to_datetime(customers["signup_date"]) - pd.Timestamp("2026-01-01")
    ).dt.days.astype(float)
    assert len(customers) == 42_000, f"Expected 42,000 assigned users, got {len(customers)}"
    assert customers["customer_id"].is_unique, "Duplicate customer_id in experiment_assignment"
    assert customers["city"].notna().all(), "Missing customer metadata after join"
    return customers, orders


def build_customer_table(customers: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
    """Aggregate pre-launch and post-launch metrics to customer level, filling zeros."""
    pre = (
        orders[~orders["since_launch"]]
        .groupby("customer_id")
        .agg(pre_orders=("order_id", "count"), pre_gmv=("gmv", "sum"))
    )
    post_night = (
        orders[orders["since_launch"] & orders["is_night"]]
        .groupby("customer_id")
        .agg(
            night_orders=("order_id", "count"),
            night_gmv=("gmv", "sum"),
            night_cbs=("contribution_before_store", "sum"),
            night_cm=("contribution_margin", "sum"),
        )
    )
    post_day = (
        orders[orders["since_launch"] & ~orders["is_night"]]
        .groupby("customer_id")
        .agg(
            day_orders=("order_id", "count"),
            day_gmv=("gmv", "sum"),
            day_cbs=("contribution_before_store", "sum"),
            day_cm=("contribution_margin", "sum"),
        )
    )

    df = (
        customers.merge(pre, on="customer_id", how="left")
        .merge(post_night, on="customer_id", how="left")
        .merge(post_day, on="customer_id", how="left")
    )
    zero_cols = [
        "pre_orders", "pre_gmv",
        "night_orders", "night_gmv", "night_cbs", "night_cm",
        "day_orders", "day_gmv", "day_cbs", "day_cm",
    ]
    df[zero_cols] = df[zero_cols].fillna(0.0)
    df["night_converted"] = (df["night_orders"] >= 1).astype(float)
    df["total_cbs"] = df["night_cbs"] + df["day_cbs"]
    df["total_cm"] = df["night_cm"] + df["day_cm"]
    return df


def smd(treat: np.ndarray, ctrl: np.ndarray) -> float:
    """Standardised mean difference: (mean_t - mean_c) / pooled_sd."""
    var_t = np.var(treat, ddof=1)
    var_c = np.var(ctrl, ddof=1)
    pooled_sd = math.sqrt(0.5 * (var_t + var_c))
    return 0.0 if pooled_sd == 0 else float((np.mean(treat) - np.mean(ctrl)) / pooled_sd)


def check_randomisation(cust_df: pd.DataFrame) -> None:
    """SRM chi-square test plus city, signup_date, and pre-launch balance checks."""
    print("=== 1. RANDOMISATION & BALANCE CHECK ===")
    counts = cust_df["experiment_group"].value_counts()
    n_free = int(counts["free_delivery"])
    n_ctrl = int(counts["control"])
    assert n_free + n_ctrl == 42_000, f"Group sizes sum to {n_free + n_ctrl}, expected 42,000"

    srm_stat, srm_p = stats.chisquare([n_free, n_ctrl])
    print(f"Group sizes: free_delivery={n_free:,}, control={n_ctrl:,}, total={n_free + n_ctrl:,}")
    print(f"50/50 split chi-square: chi2={srm_stat:.4f}, p={srm_p:.4f}")

    ct = pd.crosstab(cust_df["city"], cust_df["experiment_group"])
    city_chi2, city_p, _, _ = stats.chi2_contingency(ct)
    print(f"\nCity balance chi-square: chi2={city_chi2:.4f}, p={city_p:.4f}")
    city_pct = (ct.div(ct.sum(axis=0), axis=1) * 100).round(2)
    print(city_pct.to_string())

    t_df = cust_df[cust_df["experiment_group"] == "free_delivery"]
    c_df = cust_df[cust_df["experiment_group"] == "control"]

    rows = []
    for label, col, buyer_only in [
        ("signup_days (since 2026-01-01)", "signup_days", False),
        ("pre_orders (all assigned)", "pre_orders", False),
        ("pre_gmv INR (all assigned)", "pre_gmv", False),
        ("pre_aov INR (pre-launch buyers only)", None, True),
    ]:
        if buyer_only:
            tb = t_df[t_df["pre_orders"] > 0]
            cb = c_df[c_df["pre_orders"] > 0]
            tv = (tb["pre_gmv"] / tb["pre_orders"]).to_numpy()
            cv = (cb["pre_gmv"] / cb["pre_orders"]).to_numpy()
        else:
            tv = t_df[col].to_numpy()
            cv = c_df[col].to_numpy()
        t_stat, p_val = stats.ttest_ind(tv, cv, equal_var=False)
        rows.append(
            {
                "metric": label,
                "free_mean": round(float(np.mean(tv)), 4),
                "control_mean": round(float(np.mean(cv)), 4),
                "smd": round(smd(tv, cv), 4),
                "p_value": round(float(p_val), 4),
            }
        )
    print("\nNumeric covariate balance (|SMD| < 0.05 indicates good balance):")
    print(pd.DataFrame(rows).to_string(index=False))


def check_treatment(orders: pd.DataFrame) -> None:
    """Show delivery_fee and promo_code by group, day/night, and pre/post launch."""
    print("\n=== 2. TREATMENT CHECK (DELIVERY FEE & PROMO CODE) ===")
    tmp = orders.copy()
    tmp["window"] = np.where(tmp["since_launch"], "post_launch", "pre_launch")
    tmp["period"] = np.where(tmp["is_night"], "night", "day")
    tmp["promo_label"] = tmp["promo_code"].fillna("NONE")

    fee_tbl = (
        tmp.groupby(["window", "period", "experiment_group", "delivery_fee"])
        .size()
        .reset_index(name="orders")
    )
    print("Delivery fee by window, period, and group:")
    print(fee_tbl.to_string(index=False))

    promo_tbl = (
        tmp.groupby(["window", "period", "experiment_group", "promo_label"])
        .size()
        .reset_index(name="orders")
    )
    promo_tbl["share_pct"] = (
        promo_tbl["orders"]
        / promo_tbl.groupby(["window", "period", "experiment_group"])["orders"].transform("sum")
        * 100
    ).round(2)
    print("\nPromo code share (%) by window, period, and group:")
    print(promo_tbl.to_string(index=False))

    post_day_fees = set(tmp.loc[(tmp["since_launch"]) & (~tmp["is_night"]), "delivery_fee"].unique())
    pre_day_fees = set(tmp.loc[(~tmp["since_launch"]) & (~tmp["is_night"]), "delivery_fee"].unique())
    night_ctrl_fees = set(
        tmp.loc[(tmp["since_launch"]) & (tmp["is_night"]) & (tmp["experiment_group"] == "control"), "delivery_fee"].unique()
    )
    night_free_fees = set(
        tmp.loc[(tmp["since_launch"]) & (tmp["is_night"]) & (tmp["experiment_group"] == "free_delivery"), "delivery_fee"].unique()
    )
    assert pre_day_fees == {15.0} and post_day_fees == {15.0}, "Day delivery fee unexpectedly changed"
    assert night_ctrl_fees == {25.0} and night_free_fees == {0.0}, "Night delivery fee split unexpected"
    print("\nConfirmed: ONLY night post-launch delivery_fee differs (control=INR 25.00, free_delivery=INR 0.00).")


def two_proportion_test(treat: np.ndarray, ctrl: np.ndarray) -> dict:
    """Two-proportion z-test with Wald 95% CI."""
    n_t, n_c = len(treat), len(ctrl)
    p_t, p_c = float(treat.mean()), float(ctrl.mean())
    diff = p_t - p_c
    se_wald = math.sqrt(p_t * (1 - p_t) / n_t + p_c * (1 - p_c) / n_c)
    p_pool = (treat.sum() + ctrl.sum()) / (n_t + n_c)
    se_pool = math.sqrt(p_pool * (1 - p_pool) * (1 / n_t + 1 / n_c))
    z = diff / se_pool
    p_val = math.erfc(abs(z) / math.sqrt(2))
    return {
        "free": p_t,
        "control": p_c,
        "diff": diff,
        "ci_low": diff - 1.96 * se_wald,
        "ci_high": diff + 1.96 * se_wald,
        "p_value": p_val,
    }


def bootstrap_diff(
    treat: np.ndarray, ctrl: np.ndarray, rng: np.random.Generator, n_boot: int = N_BOOT
) -> dict:
    """Customer-level bootstrap for difference in means (percentile 95% CI + null-centered p-value)."""
    n_t, n_c = len(treat), len(ctrl)
    mean_t, mean_c = float(treat.mean()), float(ctrl.mean())
    obs_diff = mean_t - mean_c

    pooled = (treat.sum() + ctrl.sum()) / (n_t + n_c)
    t_null = treat - mean_t + pooled
    c_null = ctrl - mean_c + pooled

    diffs = np.empty(n_boot)
    null_diffs = np.empty(n_boot)
    for b in range(n_boot):
        it = rng.integers(0, n_t, size=n_t)
        ic = rng.integers(0, n_c, size=n_c)
        diffs[b] = treat[it].mean() - ctrl[ic].mean()
        null_diffs[b] = t_null[it].mean() - c_null[ic].mean()

    p_val = (np.sum(np.abs(null_diffs) >= abs(obs_diff)) + 1) / (n_boot + 1)
    return {
        "free": mean_t,
        "control": mean_c,
        "diff": obs_diff,
        "ci_low": float(np.percentile(diffs, 2.5)),
        "ci_high": float(np.percentile(diffs, 97.5)),
        "p_value": float(p_val),
    }


def bootstrap_aov_ratio(
    t_gmv: np.ndarray,
    t_ord: np.ndarray,
    c_gmv: np.ndarray,
    c_ord: np.ndarray,
    rng: np.random.Generator,
    n_boot: int = N_BOOT,
) -> dict:
    """Customer-level cluster bootstrap for order-weighted AOV (buyers only)."""
    n_t, n_c = len(t_gmv), len(c_gmv)
    aov_t = float(t_gmv.sum() / t_ord.sum())
    aov_c = float(c_gmv.sum() / c_ord.sum())
    obs_diff = aov_t - aov_c

    pooled_aov = float((t_gmv.sum() + c_gmv.sum()) / (t_ord.sum() + c_ord.sum()))
    t_gmv_null = t_gmv - (aov_t - pooled_aov) * t_ord
    c_gmv_null = c_gmv - (aov_c - pooled_aov) * c_ord

    diffs = np.empty(n_boot)
    null_diffs = np.empty(n_boot)
    for b in range(n_boot):
        it = rng.integers(0, n_t, size=n_t)
        ic = rng.integers(0, n_c, size=n_c)
        diffs[b] = (t_gmv[it].sum() / t_ord[it].sum()) - (c_gmv[ic].sum() / c_ord[ic].sum())
        null_diffs[b] = (t_gmv_null[it].sum() / t_ord[it].sum()) - (
            c_gmv_null[ic].sum() / c_ord[ic].sum()
        )

    p_val = (np.sum(np.abs(null_diffs) >= abs(obs_diff)) + 1) / (n_boot + 1)
    return {
        "free": aov_t,
        "control": aov_c,
        "diff": obs_diff,
        "ci_low": float(np.percentile(diffs, 2.5)),
        "ci_high": float(np.percentile(diffs, 97.5)),
        "p_value": float(p_val),
    }


def analyze_effects(cust_df: pd.DataFrame, rng: np.random.Generator) -> dict[str, dict]:
    """Compute primary treatment effects, margin with/without store cost, and day cannibalisation."""
    t = cust_df[cust_df["experiment_group"] == "free_delivery"]
    c = cust_df[cust_df["experiment_group"] == "control"]

    tb = t[t["night_orders"] >= 1]
    cb = c[c["night_orders"] >= 1]

    metrics = {
        "night_conversion (proportion)": two_proportion_test(
            t["night_converted"].to_numpy(), c["night_converted"].to_numpy()
        ),
        "night_orders_per_user": bootstrap_diff(
            t["night_orders"].to_numpy(), c["night_orders"].to_numpy(), rng
        ),
        "night_aov_INR (buyers only*)": bootstrap_aov_ratio(
            tb["night_gmv"].to_numpy(),
            tb["night_orders"].to_numpy(),
            cb["night_gmv"].to_numpy(),
            cb["night_orders"].to_numpy(),
            rng,
        ),
        "night_margin_per_user_NO_store_INR": bootstrap_diff(
            t["night_cbs"].to_numpy(), c["night_cbs"].to_numpy(), rng
        ),
        "night_margin_per_user_WITH_alloc_store_INR": bootstrap_diff(
            t["night_cm"].to_numpy(), c["night_cm"].to_numpy(), rng
        ),
        "total_margin_per_user_NO_store_INR": bootstrap_diff(
            t["total_cbs"].to_numpy(), c["total_cbs"].to_numpy(), rng
        ),
        "total_margin_per_user_WITH_alloc_store_INR": bootstrap_diff(
            t["total_cm"].to_numpy(), c["total_cm"].to_numpy(), rng
        ),
        "day_orders_per_user (cannibalisation)": bootstrap_diff(
            t["day_orders"].to_numpy(), c["day_orders"].to_numpy(), rng
        ),
    }

    rows = []
    for name, res in metrics.items():
        lift_pct = (res["free"] / res["control"] - 1) * 100 if res["control"] != 0 else float("nan")
        rows.append(
            {
                "metric": name,
                "free": round(res["free"], 4),
                "control": round(res["control"], 4),
                "diff": round(res["diff"], 4),
                "ci_95_low": round(res["ci_low"], 4),
                "ci_95_high": round(res["ci_high"], 4),
                "lift_pct": round(lift_pct, 2),
                "p_value": round(res["p_value"], 4),
            }
        )

    print(f"\n=== 3-6. TREATMENT EFFECTS & CANNIBALISATION (SEED={SEED}, B={N_BOOT}) ===")
    print(pd.DataFrame(rows).to_string(index=False))
    print(
        "* Note: night_aov compares ONLY customers who placed >= 1 night order "
        f"(free={len(tb):,}, control={len(cb):,}), so it is NOT a clean randomised comparison."
    )
    print(
        "* Note: night stores are shared between groups; WITH_alloc_store allocates the fixed "
        "INR 2,300/store-night across orders for reference, whereas NO_store reflects incremental unit margin."
    )
    return metrics


def analyze_novelty(
    customers: pd.DataFrame, orders: pd.DataFrame, rng: np.random.Generator
) -> tuple[pd.DataFrame, stats._result_classes.LinregressResult]:
    """Compute weekly night order lift with bootstrap 95% CIs and test linear trend over weeks."""
    post_night = orders[orders["since_launch"] & orders["is_night"]].copy()
    weeks = sorted(orders.loc[orders["since_launch"], "week_start"].unique())
    week_days = (
        orders[orders["since_launch"]]
        .assign(dt=orders.loc[orders["since_launch"], "created_ist"].dt.date)
        .groupby("week_start")["dt"]
        .nunique()
        .to_dict()
    )

    cust_ids = customers[["customer_id", "experiment_group"]]
    free_mask = (cust_ids["experiment_group"] == "free_delivery").to_numpy()
    ctrl_mask = ~free_mask
    n_t, n_c = int(free_mask.sum()), int(ctrl_mask.sum())

    rows = []
    for idx, wk in enumerate(weeks, start=1):
        wk_counts = (
            post_night[post_night["week_start"] == wk]
            .groupby("customer_id")
            .size()
            .rename("n")
            .reset_index()
        )
        merged = cust_ids.merge(wk_counts, on="customer_id", how="left")
        arr = merged["n"].fillna(0.0).to_numpy()
        t_arr, c_arr = arr[free_mask], arr[ctrl_mask]
        mt, mc = float(t_arr.mean()), float(c_arr.mean())
        lift = 100.0 * (mt / mc - 1)

        boot_lifts = np.empty(N_BOOT)
        for b in range(N_BOOT):
            bm_t = t_arr[rng.integers(0, n_t, size=n_t)].mean()
            bm_c = c_arr[rng.integers(0, n_c, size=n_c)].mean()
            boot_lifts[b] = 100.0 * (bm_t / bm_c - 1)

        days = int(week_days.get(wk, 0))
        rows.append(
            {
                "week_num": idx,
                "week_start": pd.Timestamp(wk).strftime("%Y-%m-%d"),
                "days": days,
                "incomplete": days < 7,
                "free_rate": round(mt, 5),
                "ctrl_rate": round(mc, 5),
                "lift_pct": round(lift, 2),
                "ci_95_low_pct": round(float(np.percentile(boot_lifts, 2.5)), 2),
                "ci_95_high_pct": round(float(np.percentile(boot_lifts, 97.5)), 2),
            }
        )

    wk_df = pd.DataFrame(rows)
    complete = wk_df[~wk_df["incomplete"]]
    reg = stats.linregress(complete["week_num"], complete["lift_pct"])

    print("\n=== 7. NOVELTY CHECK: WEEKLY NIGHT ORDERS PER ASSIGNED USER LIFT ===")
    print(wk_df.to_string(index=False))
    print(
        f"Linear trend across {len(complete)} complete weeks: "
        f"slope={reg.slope:+.3f} pp/week, se={reg.stderr:.3f}, r2={reg.rvalue**2:.3f}, p={reg.pvalue:.4f}"
    )
    return wk_df, reg


def print_conclusions(metrics: dict[str, dict], reg) -> None:
    """Print plain-language conclusions grounded strictly in computed statistics."""
    ord_r = metrics["night_orders_per_user"]
    conv_r = metrics["night_conversion (proportion)"]
    n_cbs = metrics["night_margin_per_user_NO_store_INR"]
    n_cm = metrics["night_margin_per_user_WITH_alloc_store_INR"]
    tot_cbs = metrics["total_margin_per_user_NO_store_INR"]
    tot_cm = metrics["total_margin_per_user_WITH_alloc_store_INR"]
    day_r = metrics["day_orders_per_user (cannibalisation)"]

    def sig_note(res: dict) -> str:
        return "statistically distinguishable from 0" if res["p_value"] < 0.05 else "uncertain (95% CI spans 0; not proof of no effect)"

    print("\n=== PLAIN-LANGUAGE CONCLUSIONS & CAVEATS ===")
    print(
        f"1. Free night delivery raised night orders per assigned user by {ord_r['diff']:+.4f} "
        f"({(ord_r['free']/ord_r['control']-1)*100:+.2f}%, 95% CI [{ord_r['ci_low']:+.4f}, {ord_r['ci_high']:+.4f}], "
        f"p={ord_r['p_value']:.4f}; {sig_note(ord_r)}) and night conversion by "
        f"{conv_r['diff']*100:+.2f} pp (p={conv_r['p_value']:.4f})."
    )
    print(
        f"2. Profit check (incremental night margin per assigned user, NO store cost): "
        f"INR {n_cbs['diff']:+.2f} (95% CI [{n_cbs['ci_low']:+.2f}, {n_cbs['ci_high']:+.2f}], "
        f"p={n_cbs['p_value']:.4f}; {sig_note(n_cbs)}). "
        f"With allocated store cost: INR {n_cm['diff']:+.2f} (p={n_cm['p_value']:.4f}). "
        "Note: more orders do NOT mean more profit unless margin per assigned user rises."
    )
    print(
        f"3. Total margin per assigned user (night + day): NO store cost INR {tot_cbs['diff']:+.2f} "
        f"(95% CI [{tot_cbs['ci_low']:+.2f}, {tot_cbs['ci_high']:+.2f}], p={tot_cbs['p_value']:.4f}; {sig_note(tot_cbs)}); "
        f"WITH allocated store cost INR {tot_cm['diff']:+.2f} (p={tot_cm['p_value']:.4f})."
    )
    print(
        f"4. Day cannibalisation check: day orders per assigned user changed by {day_r['diff']:+.4f} "
        f"(95% CI [{day_r['ci_low']:+.4f}, {day_r['ci_high']:+.4f}], p={day_r['p_value']:.4f}; {sig_note(day_r)})."
    )
    print(
        f"5. Novelty trend: weekly lift slope = {reg.slope:+.3f} pp/week (p={reg.pvalue:.4f})."
    )
    print(
        "6. Key distinction: This experiment ONLY tests the incremental effect of waiving the INR 25 night delivery fee. "
        "It does NOT test whether night delivery as a whole makes money (because the INR 2,300/store-night fixed cost is shared across both groups)."
    )
    print("\nWays this result could be wrong:")
    print("  - Shared stores (SUTVA violation): free_delivery demand can affect store/rider capacity for control orders.")
    print("  - Conditional AOV bias: night AOV compares only customers who ordered, not the full randomised sample.")
    print("  - Cost-sheet assumptions: assumes fixed 22% gross margin, INR 7 packaging, and ignores refund losses in headline margin.")
    print("  - Delivered-only scope: cancelled orders (and any associated support/rider cost) are excluded.")
    print("  - Finite 8-week window: long-run habit formation or promo fatigue beyond week 16 is unobserved.")


def main() -> None:
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 220)

    rng = np.random.default_rng(SEED)
    customers, orders = load_data()
    cust_df = build_customer_table(customers, orders)

    check_randomisation(cust_df)
    check_treatment(orders)
    metrics = analyze_effects(cust_df, rng)
    _, reg = analyze_novelty(customers, orders, rng)
    print_conclusions(metrics, reg)


if __name__ == "__main__":
    main()
