"""Run sql/q01.sql..q12.sql in DuckDB, cross-check Q3/Q4/Q8/Q12 in pandas, and write docs/answers.md."""

from pathlib import Path

import duckdb
import pandas as pd

SQL_DIR = Path("sql")
DOCS_DIR = Path("docs")
RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")

METADATA = {
    "q01": {
        "question": "How many delivered orders are there after cleaning (all 16 weeks)?",
        "unit": "orders",
        "definition": "Numerator: count of clean delivered orders across all 16 weeks (excl. duplicates, test, cancelled, refunds). Denominator: N/A (count).",
    },
    "q02": {
        "question": "What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.",
        "unit": "INR",
        "definition": "Numerator: sum of (gmv - refund_amount) per city for delivered orders since launch (discounts NOT subtracted). Denominator: N/A (sum).",
    },
    "q03": {
        "question": "What share of orders since launch are night orders (%)?",
        "unit": "%",
        "definition": "Numerator: delivered night orders (00:00-03:59:59 IST) since launch. Denominator: all delivered orders since launch.",
    },
    "q04": {
        "question": "What is the average order value (GMV) of night orders and of day orders since launch?",
        "unit": "INR / order",
        "definition": "Numerator: sum of gross gmv in period since launch. Denominator: delivered orders in that period since launch.",
    },
    "q05": {
        "question": "What is the on-time % (delivered within the promised minutes) for night and for day orders since launch?",
        "unit": "%",
        "definition": "Numerator: delivered orders with delivered_minutes <= promised_minutes in period since launch. Denominator: all delivered orders in that period since launch.",
    },
    "q06": {
        "question": "What is the contribution margin per order for night and for day orders since launch?",
        "unit": "INR / order",
        "definition": "Numerator: sum of contribution_before_store minus total store-night cost (incl. empty store-nights) for night; 0 store cost for day. Denominator: delivered orders in that period since launch.",
    },
    "q07": {
        "question": "Which city has the most negative contribution margin per night order?",
        "unit": "INR / night order",
        "definition": "Numerator: city sum of night contribution_before_store minus city total night store cost (incl. empty store-nights) since launch. Denominator: city delivered night orders since launch.",
    },
    "q08": {
        "question": "What is the night repeat rate: of customers with at least one night order since launch, what % placed 2 or more?",
        "unit": "%",
        "definition": "Numerator: distinct customers with >= 2 delivered night orders since launch. Denominator: distinct customers with >= 1 delivered night order since launch.",
    },
    "q09": {
        "question": "What is the refund rate (refunded GMV as % of GMV) for night and for day orders since launch?",
        "unit": "%",
        "definition": "Numerator: sum of positive refund_amount linked to delivered orders in period since launch. Denominator: sum of gross gmv of those delivered orders in that period.",
    },
    "q10": {
        "question": "How many duplicate order rows did you remove?",
        "unit": "rows",
        "definition": "Numerator: raw rows minus distinct order_id count in data/raw/orders.csv. Denominator: N/A (count).",
    },
    "q11": {
        "question": "How many raw rows have timestamps stamped in UTC?",
        "unit": "rows",
        "definition": "Numerator: raw rows in data/raw/orders.csv whose created_at string ends in 'Z'. Denominator: N/A (count).",
    },
    "q12": {
        "question": "Experiment: how many night orders per assigned user did the free-delivery group and the control group place since launch, and what is the % lift?",
        "unit": "orders / assigned user; % lift",
        "definition": "Rate = delivered night orders since launch / all assigned users in that group (incl. zero-order users). Lift (%) = (free_delivery_rate / control_rate - 1) * 100.",
    },
}


def run_all_queries(con: duckdb.DuckDBPyConnection) -> tuple[dict[str, pd.DataFrame], dict[str, str]]:
    """Execute sql/q01.sql through sql/q12.sql and return results plus SQL text."""
    results: dict[str, pd.DataFrame] = {}
    queries: dict[str, str] = {}
    for i in range(1, 13):
        key = f"q{i:02d}"
        sql = (SQL_DIR / f"{key}.sql").read_text(encoding="utf-8").strip()
        queries[key] = sql
        results[key] = con.execute(sql).fetchdf()
    return results, queries


def format_answer(key: str, df: pd.DataFrame) -> str:
    """Format a compact one-line answer string computed directly from query output."""
    if key == "q01":
        return f"{int(df.loc[0, 'delivered_orders']):,}"
    if key == "q02":
        parts = [
            f"#{int(r['city_rank'])} {r['city']}: INR {r['net_gmv_inr']:,.2f}"
            for _, r in df.iterrows()
        ]
        return "; ".join(parts)
    if key == "q03":
        return f"{df.loc[0, 'night_share_pct']:.2f}%"
    if key == "q04":
        by_p = df.set_index("period")["aov_inr"]
        return f"Night: INR {by_p['night']:,.2f}; Day: INR {by_p['day']:,.2f}"
    if key == "q05":
        by_p = df.set_index("period")["on_time_pct"]
        return f"Night: {by_p['night']:.2f}%; Day: {by_p['day']:.2f}%"
    if key == "q06":
        by_p = df.set_index("period")["contrib_margin_per_order_inr"]
        return f"Night: INR {by_p['night']:,.2f}; Day: INR {by_p['day']:,.2f}"
    if key == "q07":
        worst = df.iloc[0]
        return f"{worst['city']} (INR {worst['contrib_margin_per_order_inr']:,.2f} / night order)"
    if key == "q08":
        return f"{df.loc[0, 'night_repeat_rate_pct']:.2f}%"
    if key == "q09":
        by_p = df.set_index("period")["refund_rate_pct"]
        return f"Night: {by_p['night']:.2f}%; Day: {by_p['day']:.2f}%"
    if key == "q10":
        return f"{int(df.loc[0, 'duplicate_rows_removed']):,}"
    if key == "q11":
        return f"{int(df.loc[0, 'raw_utc_rows']):,}"
    if key == "q12":
        by_g = df.set_index("experiment_group")["night_orders_per_user"]
        lift = float(df.loc[0, "lift_pct_free_vs_control"])
        return (
            f"free_delivery: {by_g['free_delivery']:.4f}; "
            f"control: {by_g['control']:.4f}; lift: {lift:+.2f}%"
        )
    raise ValueError(f"Unknown key: {key}")


def cross_check_pandas(con: duckdb.DuckDBPyConnection, results: dict[str, pd.DataFrame]) -> None:
    """Recompute Q3, Q4, Q8, and Q12 independently in pandas and assert agreement with SQL."""
    orders = con.execute(f"SELECT * FROM '{(CLEAN_DIR / 'orders.parquet').as_posix()}'").fetchdf()
    exp = pd.read_csv(RAW_DIR / "experiment_assignment.csv")
    since = orders[orders["since_launch"]]

    # Q3: night share %
    pd_q3 = 100.0 * since["is_night"].sum() / len(since)
    sql_q3_row = results["q03"].iloc[0]
    sql_q3 = 100.0 * sql_q3_row["night_orders"] / sql_q3_row["total_orders"]
    assert abs(pd_q3 - sql_q3) < 1e-9, f"Q3 mismatch: pandas={pd_q3} vs sql={sql_q3}"

    # Q4: AOV (night and day)
    pd_q4 = since.groupby("is_night")["gmv"].mean()
    sql_q4_df = results["q04"].set_index("period")
    for is_night, label in [(True, "night"), (False, "day")]:
        sql_val = float(sql_q4_df.loc[label, "total_gmv_inr"]) / float(sql_q4_df.loc[label, "orders"])
        assert abs(float(pd_q4.loc[is_night]) - sql_val) < 1e-2, (
            f"Q4 {label} mismatch: pandas={pd_q4.loc[is_night]} vs sql={sql_val}"
        )

    # Q8: night repeat rate %
    night_counts = since[since["is_night"]].groupby("customer_id").size()
    pd_q8 = 100.0 * (night_counts >= 2).sum() / len(night_counts)
    sql_q8_row = results["q08"].iloc[0]
    sql_q8 = 100.0 * sql_q8_row["repeat_customers"] / sql_q8_row["night_customers"]
    assert abs(pd_q8 - sql_q8) < 1e-9, f"Q8 mismatch: pandas={pd_q8} vs sql={sql_q8}"

    # Q12: experiment night orders per assigned user & % lift
    user_nights = night_counts.rename("night_orders").reset_index()
    merged = exp.merge(user_nights, on="customer_id", how="left")
    merged["night_orders"] = merged["night_orders"].fillna(0)
    pd_rates = merged.groupby("experiment_group")["night_orders"].mean()
    pd_lift = 100.0 * (pd_rates["free_delivery"] / pd_rates["control"] - 1)
    sql_q12_df = results["q12"].set_index("experiment_group")
    for grp in ("free_delivery", "control"):
        sql_rate = float(sql_q12_df.loc[grp, "night_orders"]) / float(sql_q12_df.loc[grp, "assigned_users"])
        assert abs(float(pd_rates[grp]) - sql_rate) < 1e-9, f"Q12 {grp} mismatch"
    sql_lift = 100.0 * (
        (sql_q12_df.loc["free_delivery", "night_orders"] / sql_q12_df.loc["free_delivery", "assigned_users"])
        / (sql_q12_df.loc["control", "night_orders"] / sql_q12_df.loc["control", "assigned_users"])
        - 1
    )
    assert abs(pd_lift - sql_lift) < 1e-9, f"Q12 lift mismatch: pandas={pd_lift} vs sql={sql_lift}"

    print("\nPandas cross-checks (SQL vs pandas):")
    print(f"  - Q3 night share:   SQL {sql_q3:.6f}%  == pandas {pd_q3:.6f}%")
    print(
        f"  - Q4 AOV night/day: SQL INR {sql_q4_df.loc['night', 'aov_inr']:.2f} / "
        f"{sql_q4_df.loc['day', 'aov_inr']:.2f} == pandas INR {pd_q4[True]:.2f} / {pd_q4[False]:.2f}"
    )
    print(f"  - Q8 repeat rate:   SQL {sql_q8:.6f}%  == pandas {pd_q8:.6f}%")
    print(
        f"  - Q12 rates & lift: SQL free={sql_q12_df.loc['free_delivery', 'night_orders_per_user']:.6f}, "
        f"ctrl={sql_q12_df.loc['control', 'night_orders_per_user']:.6f}, lift={sql_lift:+.4f}% "
        f"== pandas free={pd_rates['free_delivery']:.6f}, ctrl={pd_rates['control']:.6f}, lift={pd_lift:+.4f}%"
    )


def run_guard_rails(con: duckdb.DuckDBPyConnection, results: dict[str, pd.DataFrame]) -> None:
    """Assert range, additivity, and raw-count guard rails."""
    night_share = float(results["q03"].loc[0, "night_share_pct"])
    assert 0.0 < night_share < 100.0, f"Night share out of bounds: {night_share}"

    city_net_sum = float(results["q02"]["net_gmv_inr"].sum())
    overall_net = float(
        con.execute(
            "SELECT SUM(gmv - refund_amount) FROM 'data/clean/orders.parquet' WHERE since_launch"
        ).fetchone()[0]
    )
    assert abs(city_net_sum - overall_net) < 0.05, (
        f"Q2 city net GMV sum {city_net_sum} != overall {overall_net}"
    )

    q6_night = results["q06"].set_index("period").loc["night"]
    q7_orders_sum = int(results["q07"]["night_orders"].sum())
    q7_store_sum = float(results["q07"]["total_store_cost_inr"].sum())
    assert q7_orders_sum == int(q6_night["orders"]), "Q7 city night orders != Q6 night orders"
    assert abs(q7_store_sum - float(q6_night["total_store_cost_inr"])) < 0.05, (
        "Q7 city store cost sum != Q6 night store cost"
    )

    raw_orders = pd.read_csv(RAW_DIR / "orders.csv", usecols=["created_at"])
    raw_utc = int(raw_orders["created_at"].str.endswith("Z").sum())
    assert int(results["q11"].loc[0, "raw_utc_rows"]) == raw_utc, "Q11 UTC count mismatch"

    print("\nGuard-rail checks passed:")
    print(f"  - Night share in (0, 100): {night_share:.4f}%")
    print(f"  - Q2 city net GMV sum == overall since launch: INR {city_net_sum:,.2f} (diff {abs(city_net_sum - overall_net):.4f})")
    print(f"  - Q7 city night orders & store cost sum == Q6 night totals: {q7_orders_sum:,} orders, INR {q7_store_sum:,.2f}")
    print(f"  - Q11 raw UTC rows match pandas raw check: {raw_utc:,}")


def df_to_markdown(df: pd.DataFrame) -> str:
    """Render a DataFrame as a clean GitHub-flavored Markdown table."""
    cols = list(df.columns)
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join("---" for _ in cols) + " |"
    rows = []
    for _, row in df.iterrows():
        cells = []
        for col in cols:
            val = row[col]
            if isinstance(val, float):
                cells.append(f"{val:,.4f}" if col.endswith("_pct") or col.endswith("_user") else f"{val:,.2f}")
            else:
                cells.append(str(val))
        rows.append("| " + " | ".join(cells) + " |")
    return "\n".join([header, sep, *rows])


def write_answers_md(results: dict[str, pd.DataFrame], queries: dict[str, str]) -> None:
    """Generate docs/answers.md with summary table, queries, and definitions."""
    lines = [
        "# Zippto Night Owl — Answers to the 12 Business Questions (M3)",
        "",
        "All answers are computed directly by DuckDB SQL files in `sql/q01.sql`–`sql/q12.sql`.",
        "Definitions: **night** = `[00:00:00, 04:00:00)` IST; **since launch** = `>= 2026-09-28 00:00:00` IST; **money** = INR.",
        "",
        "## Summary Table",
        "",
        "| # | Question | Answer | Unit | SQL |",
        "| --- | --- | --- | --- | --- |",
    ]
    for i in range(1, 13):
        key = f"q{i:02d}"
        meta = METADATA[key]
        ans = format_answer(key, results[key])
        lines.append(f"| Q{i} | {meta['question']} | {ans} | {meta['unit']} | `sql/{key}.sql` |")

    lines.extend(["", "## Detailed Answers & Queries", ""])
    for i in range(1, 13):
        key = f"q{i:02d}"
        meta = METADATA[key]
        ans = format_answer(key, results[key])
        lines.extend(
            [
                f"### Q{i}: {meta['question']}",
                "",
                f"- **Answer:** {ans}",
                f"- **Unit:** {meta['unit']}",
                f"- **Definition:** {meta['definition']}",
                "",
                df_to_markdown(results[key]),
                "",
                "```sql",
                queries[key],
                "```",
                "",
            ]
        )

    out_path = DOCS_DIR / "answers.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nSaved: {out_path}")


def main() -> None:
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 220)

    con = duckdb.connect()
    try:
        results, queries = run_all_queries(con)
        for i in range(1, 13):
            key = f"q{i:02d}"
            print(f"\n=== {key.upper()}: {METADATA[key]['question']} ===")
            print(results[key].to_string(index=False))

        cross_check_pandas(con, results)
        run_guard_rails(con, results)
        write_answers_md(results, queries)
    finally:
        con.close()


if __name__ == "__main__":
    main()
