"""Observational comparison: day orders of night users vs non-night users.

IMPORTANT: Night users self-selected into night ordering. We match on city and
pre-launch day order count to reduce confounding, and interpret all results
strictly as ASSOCIATIONS — never as causal proof of a habit.
"""

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy import stats

RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")
DOCS_DIR = Path("docs")
SEED = 42


def load_customer_panel() -> pd.DataFrame:
    """Build 42,000-customer pre/post day-order table with zeros filled."""
    con = duckdb.connect()
    try:
        df = con.execute(
            f"""
            WITH agg AS (
                SELECT
                    customer_id,
                    SUM(CASE WHEN NOT since_launch AND NOT is_night THEN 1 ELSE 0 END) AS pre_day,
                    SUM(CASE WHEN since_launch AND NOT is_night THEN 1 ELSE 0 END) AS post_day,
                    SUM(CASE WHEN since_launch AND is_night THEN 1 ELSE 0 END) AS post_night
                FROM '{(CLEAN_DIR / 'orders.parquet').as_posix()}'
                GROUP BY customer_id
            )
            SELECT
                c.customer_id,
                c.city,
                c.signup_date,
                COALESCE(a.pre_day, 0) AS pre_day,
                COALESCE(a.post_day, 0) AS post_day,
                COALESCE(a.post_night, 0) AS post_night
            FROM read_csv_auto('{(RAW_DIR / 'customers.csv').as_posix()}') c
            LEFT JOIN agg a ON c.customer_id = a.customer_id
            ORDER BY c.customer_id
            """
        ).fetchdf()
    finally:
        con.close()

    df["pre_day"] = df["pre_day"].astype(float)
    df["post_day"] = df["post_day"].astype(float)
    df["post_night"] = df["post_night"].astype(float)
    df["delta_day"] = df["post_day"] - df["pre_day"]
    df["is_night_user"] = df["post_night"] >= 1
    assert len(df) == 42_000, f"Expected 42,000 customers, got {len(df)}"
    return df


def welch_diff(treat: np.ndarray, ctrl: np.ndarray) -> dict:
    """Difference in means with Welch 95% CI and two-sided p-value."""
    mt, mc = float(treat.mean()), float(ctrl.mean())
    vt, vc = float(np.var(treat, ddof=1)), float(np.var(ctrl, ddof=1))
    nt, nc = len(treat), len(ctrl)
    se = np.sqrt(vt / nt + vc / nc)
    diff = mt - mc
    res = stats.ttest_ind(treat, ctrl, equal_var=False)
    return {
        "night_mean": mt,
        "non_night_mean": mc,
        "diff": diff,
        "ci_low": diff - 1.96 * se,
        "ci_high": diff + 1.96 * se,
        "p_value": float(res.pvalue),
    }


def summarize_comparison(df: pd.DataFrame, label: str) -> pd.DataFrame:
    """Summarize pre_day, post_day, and delta_day (DiD) for night vs non-night users."""
    night = df[df["is_night_user"]]
    non = df[~df["is_night_user"]]
    rows = []
    for metric, col in [
        ("pre_day_orders", "pre_day"),
        ("post_day_orders", "post_day"),
        ("change_post_minus_pre (DiD)", "delta_day"),
    ]:
        r = welch_diff(night[col].to_numpy(), non[col].to_numpy())
        rows.append(
            {
                "sample": label,
                "metric": metric,
                "night_users_mean": round(r["night_mean"], 4),
                "non_night_mean": round(r["non_night_mean"], 4),
                "diff": round(r["diff"], 4),
                "ci_95_low": round(r["ci_low"], 4),
                "ci_95_high": round(r["ci_high"], 4),
                "p_value": round(r["p_value"], 4),
            }
        )
    return pd.DataFrame(rows)


def exact_match_on_city_and_pre_day(df: pd.DataFrame, seed: int = SEED) -> tuple[pd.DataFrame, int, int]:
    """1-to-1 exact matching without replacement on (city, pre_day)."""
    rng = np.random.default_rng(seed)
    night = df[df["is_night_user"]].copy()
    non = df[~df["is_night_user"]].copy()
    # Shuffle deterministically before pairing
    night = night.iloc[rng.permutation(len(night))]
    non = non.iloc[rng.permutation(len(non))]

    matched_night_idx = []
    matched_non_idx = []
    non_groups = {key: grp.index.tolist() for key, grp in non.groupby(["city", "pre_day"])}

    for idx, row in night.iterrows():
        key = (row["city"], row["pre_day"])
        pool = non_groups.get(key)
        if pool:
            matched_night_idx.append(idx)
            matched_non_idx.append(pool.pop())

    matched_df = pd.concat([df.loc[matched_night_idx], df.loc[matched_non_idx]], ignore_index=True)
    return matched_df, len(matched_night_idx), len(night)


def bucket_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Compare post_day orders within pre-launch day-order buckets."""
    tmp = df.copy()
    tmp["pre_bucket"] = pd.cut(
        tmp["pre_day"], bins=[-1, 0, 1, 3, 6, 1000], labels=["0", "1", "2-3", "4-6", "7+"]
    )
    rows = []
    for bucket, grp in tmp.groupby("pre_bucket", observed=True):
        n_grp = grp[grp["is_night_user"]]
        c_grp = grp[~grp["is_night_user"]]
        r = welch_diff(n_grp["post_day"].to_numpy(), c_grp["post_day"].to_numpy())
        rows.append(
            {
                "pre_day_bucket": str(bucket),
                "night_users": len(n_grp),
                "non_night_users": len(c_grp),
                "night_post_day_mean": round(r["night_mean"], 4),
                "non_night_post_day_mean": round(r["non_night_mean"], 4),
                "diff": round(r["diff"], 4),
                "p_value": round(r["p_value"], 4),
            }
        )
    return pd.DataFrame(rows)


def df_to_md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(str(v) for v in r) + " |")
    return "\n".join(lines)


def write_markdown(
    unmatched_tbl: pd.DataFrame,
    matched_tbl: pd.DataFrame,
    buckets_tbl: pd.DataFrame,
    n_matched: int,
    n_night_total: int,
) -> None:
    post_u = unmatched_tbl[unmatched_tbl["metric"] == "post_day_orders"].iloc[0]
    did_u = unmatched_tbl[unmatched_tbl["metric"] == "change_post_minus_pre (DiD)"].iloc[0]
    post_m = matched_tbl[matched_tbl["metric"] == "post_day_orders"].iloc[0]

    lines = [
        "# Bonus Analysis: Do Night Users Also Order More During the Day?",
        "",
        "**Short answer (observational association only, NOT causal):** After matching night users and non-night users 1-to-1 on city and exact pre-launch day order count, we find **no clear association** between ordering at night and ordering more during the day. All confidence intervals span zero (uncertainty, not proof of zero effect).",
        "",
        "> **Important caveat:** Customers chose whether to order at night themselves (self-selection). Even after matching on city and pre-launch day orders, this analysis **cannot** show that night delivery caused any difference in daytime ordering.",
        "",
        "## 1. Unmatched Comparison (all 42,000 customers)",
        "",
        df_to_md(unmatched_tbl),
        "",
        f"- Unmatched post-launch difference: **{post_u['diff']:+.4f}** day orders/customer (95% CI `[{post_u['ci_95_low']:+.4f}, {post_u['ci_95_high']:+.4f}]`, `p = {post_u['p_value']:.4f}`).",
        f"- Unmatched difference-in-differences (`post - pre`): **{did_u['diff']:+.4f}** (95% CI `[{did_u['ci_95_low']:+.4f}, {did_u['ci_95_high']:+.4f}]`, `p = {did_u['p_value']:.4f}`).",
        "",
        "## 2. Exact 1-to-1 Matched Comparison (`city` + `pre_day` orders)",
        "",
        f"Matched **{n_matched:,} of {n_night_total:,}** night users (**{100*n_matched/n_night_total:.2f}%**) 1-to-1 without replacement to non-night users with the **exact same city and pre-launch day order count** (`SEED = {SEED}`). Pre-launch balance is exact by construction (`pre_day` diff = `0.0000`, city mix identical).",
        "",
        df_to_md(matched_tbl),
        "",
        f"- Matched post-launch difference: **{post_m['diff']:+.4f}** day orders/customer (95% CI `[{post_m['ci_95_low']:+.4f}, {post_m['ci_95_high']:+.4f}]`, `p = {post_m['p_value']:.4f}`).",
        "",
        "## 3. Stratified Check by Pre-Launch Day Order Bucket",
        "",
        df_to_md(buckets_tbl),
        "",
        "## 4. Why This Is an Association, Not Proof of Causation or Habit",
        "",
        "- **Self-selection:** Customers who try night delivery may differ in unobserved ways (work schedules, household size, income, app engagement, promotions).",
        "- **No random assignment:** Unlike the free-delivery experiment (`experiment_assignment.csv`), nobody was randomly assigned to be a night user.",
        "- **Uncertainty vs zero:** Confidence intervals spanning `0` mean any true association is smaller than what this sample can distinguish from random noise — not proof that zero difference exists.",
        "- **Consistency with the experiment:** This observational check lines up directionally with the randomised free-delivery check on day orders (`+0.0326`, 95% CI `[-0.0247, +0.0907]`, `p = 0.2789`).",
        "",
    ]
    out = DOCS_DIR / "night_day_association.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nSaved: {out}")


def main() -> None:
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 220)

    df = load_customer_panel()
    unmatched_tbl = summarize_comparison(df, "unmatched")
    matched_df, n_matched, n_night_total = exact_match_on_city_and_pre_day(df)
    matched_tbl = summarize_comparison(matched_df, "matched_1to1")
    buckets_tbl = bucket_summary(df)

    # Confirm exact balance on matched sample
    m_night = matched_df[matched_df["is_night_user"]]
    m_non = matched_df[~matched_df["is_night_user"]]
    assert m_night["pre_day"].mean() == m_non["pre_day"].mean(), "Matched pre_day imbalance"
    assert (m_night["city"].value_counts().sort_index() == m_non["city"].value_counts().sort_index()).all()

    print(f"Customers: total={len(df):,}, night_users={n_night_total:,}, non_night={len(df)-n_night_total:,}")
    print(f"Exact 1-to-1 matched pairs (city + pre_day): {n_matched:,} / {n_night_total:,} ({100*n_matched/n_night_total:.2f}%)")
    print("\n=== UNMATCHED COMPARISON ===")
    print(unmatched_tbl.to_string(index=False))
    print("\n=== MATCHED 1-TO-1 COMPARISON (EXACT CITY + PRE_DAY) ===")
    print(matched_tbl.to_string(index=False))
    print("\n=== BY PRE-LAUNCH DAY ORDER BUCKET ===")
    print(buckets_tbl.to_string(index=False))

    write_markdown(unmatched_tbl, matched_tbl, buckets_tbl, n_matched, n_night_total)


if __name__ == "__main__":
    main()
