"""Compute unit economics via DuckDB SQL (sql/margin.sql) and run M2 checks."""

import json
from pathlib import Path

import duckdb
import pandas as pd

RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")
SQL_FILE = Path("sql/margin.sql")
LAUNCH_DATE = "2026-09-28"


def load_cost_sheet(raw_dir: Path = RAW_DIR) -> dict:
    """Read cost constants from data/raw/cost_sheet.json."""
    with open(raw_dir / "cost_sheet.json", "r", encoding="utf-8") as f:
        return json.load(f)


def build_connection(cost_sheet: dict) -> duckdb.DuckDBPyConnection:
    """Register clean orders, dimensions, and cost params, then execute sql/margin.sql."""
    con = duckdb.connect()
    con.execute(
        f"CREATE VIEW orders AS SELECT * FROM '{(CLEAN_DIR / 'orders.parquet').as_posix()}'"
    )
    con.execute(
        f"CREATE VIEW stores AS SELECT * FROM read_csv_auto('{(RAW_DIR / 'stores.csv').as_posix()}')"
    )
    con.execute(
        "CREATE VIEW cost_rider_by_hour AS "
        f"SELECT * FROM read_csv_auto('{(RAW_DIR / 'cost_rider_by_hour.csv').as_posix()}')"
    )
    con.execute(
        "CREATE VIEW experiment_assignment AS "
        f"SELECT * FROM read_csv_auto('{(RAW_DIR / 'experiment_assignment.csv').as_posix()}')"
    )
    con.execute(
        """
        CREATE TABLE params AS
        SELECT
            CAST(? AS DOUBLE) AS gross_margin_on_goods,
            CAST(? AS DOUBLE) AS packaging_cost_per_order,
            CAST(? AS DOUBLE) AS night_store_cost,
            CAST(? AS DATE)   AS launch_date
        """,
        [
            float(cost_sheet["gross_margin_on_goods"]),
            float(cost_sheet["packaging_cost_per_order"]),
            float(cost_sheet["night_store_cost_per_store_per_night_inr"]),
            LAUNCH_DATE,
        ],
    )
    con.execute(SQL_FILE.read_text(encoding="utf-8"))
    return con


def check_last_day_is_full(con: duckdb.DuckDBPyConnection) -> None:
    """Verify the latest delivered order date covers hours 0 through 23."""
    row = con.execute(
        """
        SELECT
            CAST(MAX(created_ist) AS DATE) AS last_date,
            MAX(created_ist) AS max_ts,
            MIN(hour) AS min_hr,
            MAX(hour) AS max_hr,
            COUNT(*) AS orders
        FROM orders
        WHERE CAST(created_ist AS DATE) = (SELECT MAX(CAST(created_ist AS DATE)) FROM orders)
        """
    ).fetchone()
    last_date, max_ts, min_hr, max_hr, count = row
    print(f"Last delivered date: {last_date} (max_ts={max_ts}, orders={count:,}, hours={min_hr}-{max_hr})")
    assert min_hr == 0 and max_hr == 23, f"Last day {last_date} is not a full day (hours {min_hr}-{max_hr})"


def summarize_night_vs_day(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Overall contribution margin per order (night vs day, since launch)."""
    return con.execute(
        """
        WITH empty_cost AS (
            SELECT COALESCE(SUM(store_cost), 0.0) AS cost FROM empty_store_nights
        )
        SELECT
            CASE WHEN o.is_night THEN 'night' ELSE 'day' END AS period,
            COUNT(*) AS orders,
            ROUND(AVG(o.net_revenue), 2) AS net_rev_per_order,
            ROUND(AVG(o.rider_cost), 2) AS rider_cost_per_order,
            ROUND(AVG(o.packaging_cost), 2) AS pkg_cost_per_order,
            ROUND(AVG(o.contribution_before_store), 2) AS contrib_before_store,
            ROUND(SUM(o.allocated_store_cost) + CASE WHEN o.is_night THEN MAX(e.cost) ELSE 0.0 END, 2)
                AS total_store_cost,
            ROUND(
                (SUM(o.contribution_before_store)
                 - (SUM(o.allocated_store_cost) + CASE WHEN o.is_night THEN MAX(e.cost) ELSE 0.0 END)
                ) / COUNT(*),
                2
            ) AS contrib_margin_per_order
        FROM order_economics o
        CROSS JOIN empty_cost e
        WHERE o.since_launch
        GROUP BY o.is_night
        ORDER BY o.is_night DESC
        """
    ).fetchdf()


def summarize_by_city(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Contribution margin per order by city and night/day since launch (adds back empty nights)."""
    return con.execute(
        """
        WITH empty_by_city AS (
            SELECT city, COALESCE(SUM(store_cost), 0.0) AS empty_cost
            FROM empty_store_nights
            GROUP BY city
        )
        SELECT
            o.city,
            CASE WHEN o.is_night THEN 'night' ELSE 'day' END AS period,
            COUNT(*) AS orders,
            ROUND(AVG(o.net_revenue), 2) AS net_rev_per_order,
            ROUND(AVG(o.contribution_before_store), 2) AS contrib_before_store,
            ROUND(
                (SUM(o.allocated_store_cost)
                 + CASE WHEN o.is_night THEN COALESCE(MAX(e.empty_cost), 0.0) ELSE 0.0 END
                ) / COUNT(*),
                2
            ) AS store_cost_per_order,
            ROUND(
                (SUM(o.contribution_before_store)
                 - (SUM(o.allocated_store_cost)
                    + CASE WHEN o.is_night THEN COALESCE(MAX(e.empty_cost), 0.0) ELSE 0.0 END)
                ) / COUNT(*),
                2
            ) AS contrib_margin_per_order
        FROM order_economics o
        LEFT JOIN empty_by_city e ON o.city = e.city
        WHERE o.since_launch
        GROUP BY o.city, o.is_night
        ORDER BY o.is_night DESC, contrib_margin_per_order ASC
        """
    ).fetchdf()


def summarize_by_hour(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Contribution margin per order by IST hour since launch (drill-down allocated store cost)."""
    return con.execute(
        """
        SELECT
            hour,
            CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
            COUNT(*) AS orders,
            ROUND(AVG(net_revenue), 2) AS net_rev_per_order,
            ROUND(AVG(rider_cost), 2) AS rider_cost_per_order,
            ROUND(AVG(contribution_before_store), 2) AS contrib_before_store,
            ROUND(AVG(allocated_store_cost), 2) AS alloc_store_cost_per_order,
            ROUND(AVG(contribution_margin), 2) AS contrib_margin_per_order
        FROM order_economics
        WHERE since_launch
        GROUP BY hour, is_night
        ORDER BY hour
        """
    ).fetchdf()


def refund_sensitivity(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Compare headline cost-sheet margin against 22% and 100% refund revenue deductions."""
    return con.execute(
        """
        WITH empty_cost AS (
            SELECT COALESCE(SUM(store_cost), 0.0) AS cost FROM empty_store_nights
        ),
        base AS (
            SELECT
                o.is_night,
                COUNT(*) AS orders,
                SUM(o.contribution_before_store) AS total_before_store,
                SUM(o.allocated_store_cost)
                    + CASE WHEN o.is_night THEN MAX(e.cost) ELSE 0.0 END AS total_store_cost,
                SUM(o.refund_amount) AS total_refunds,
                MAX(p.gross_margin_on_goods) AS gm_rate
            FROM order_economics o
            CROSS JOIN empty_cost e
            CROSS JOIN params p
            WHERE o.since_launch
            GROUP BY o.is_night
        )
        SELECT
            CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
            'Headline (cost sheet: no refund deduction)' AS scenario,
            orders,
            ROUND(total_refunds, 2) AS total_refunds,
            ROUND((total_before_store - total_store_cost) / orders, 2) AS margin_per_order
        FROM base
        UNION ALL
        SELECT
            CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
            '(a) Refunds reduce revenue by 22% of refund' AS scenario,
            orders,
            ROUND(total_refunds, 2) AS total_refunds,
            ROUND((total_before_store - total_store_cost - gm_rate * total_refunds) / orders, 2)
                AS margin_per_order
        FROM base
        UNION ALL
        SELECT
            CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
            '(b) Refunds reduce revenue by 100% of refund' AS scenario,
            orders,
            ROUND(total_refunds, 2) AS total_refunds,
            ROUND((total_before_store - total_store_cost - total_refunds) / orders, 2)
                AS margin_per_order
        FROM base
        ORDER BY period DESC, scenario
        """
    ).fetchdf()


def run_checks(con: duckdb.DuckDBPyConnection, cost_sheet: dict) -> None:
    """Verify grid completeness, store cost reconciliation, one city by hand, and 3 orders."""
    gm_rate = float(cost_sheet["gross_margin_on_goods"])
    pkg_cost = float(cost_sheet["packaging_cost_per_order"])
    store_cost_unit = float(cost_sheet["night_store_cost_per_store_per_night_inr"])

    n_stores = con.execute("SELECT COUNT(*) FROM stores WHERE night_enabled").fetchone()[0]
    n_nights = con.execute("SELECT COUNT(DISTINCT order_date) FROM store_night_grid").fetchone()[0]
    grid_rows = con.execute("SELECT COUNT(*) FROM store_night_grid").fetchone()[0]
    assert grid_rows == n_stores * n_nights, f"Grid mismatch: {grid_rows} != {n_stores} * {n_nights}"

    alloc_total = float(
        con.execute("SELECT COALESCE(SUM(allocated_store_cost), 0.0) FROM order_economics").fetchone()[0]
    )
    empty_total = float(
        con.execute("SELECT COALESCE(SUM(store_cost), 0.0) FROM empty_store_nights").fetchone()[0]
    )
    expected_total = grid_rows * store_cost_unit
    assert abs((alloc_total + empty_total) - expected_total) < 1e-4, (
        f"Store cost mismatch: {alloc_total} + {empty_total} != {expected_total}"
    )

    # Independent hand recomputation for Bengaluru night orders since launch.
    city = "Bengaluru"
    hand = con.execute(
        """
        WITH city_orders AS (
            SELECT o.*, r.rider_cost_per_order
            FROM orders o
            JOIN cost_rider_by_hour r ON o.hour = r.hour
            WHERE o.city = ? AND o.since_launch AND o.is_night
        ),
        city_store_nights AS (
            SELECT COUNT(*) AS n_store_nights
            FROM (
                SELECT store_id FROM stores WHERE city = ? AND night_enabled
            ) s
            CROSS JOIN (
                SELECT DISTINCT order_date FROM store_night_grid
            ) d
        )
        SELECT
            COUNT(*) AS orders,
            SUM(? * (gmv - discount) + delivery_fee - rider_cost_per_order - ?) AS contrib_before_store,
            MAX(city_store_nights.n_store_nights) * ? AS total_store_cost
        FROM city_orders, city_store_nights
        """,
        [city, city, gm_rate, pkg_cost, store_cost_unit],
    ).fetchone()
    hand_margin = (hand[1] - hand[2]) / hand[0]

    model_margin = con.execute(
        """
        WITH empty_c AS (
            SELECT COALESCE(SUM(store_cost), 0.0) AS cost FROM empty_store_nights WHERE city = ?
        )
        SELECT
            (SUM(o.contribution_before_store) - (SUM(o.allocated_store_cost) + MAX(e.cost))) / COUNT(*)
        FROM order_economics o CROSS JOIN empty_c e
        WHERE o.city = ? AND o.since_launch AND o.is_night
        """,
        [city, city],
    ).fetchone()[0]
    assert abs(hand_margin - model_margin) < 1e-9, (
        f"{city} night margin mismatch: hand={hand_margin} vs model={model_margin}"
    )

    print("\nAll M2 checks passed:")
    print(f"  - Grid rows: {grid_rows} = {n_stores} night-enabled stores x {n_nights} nights")
    print(
        f"  - Store cost reconciliation: allocated INR {alloc_total:,.2f} + empty-night "
        f"INR {empty_total:,.2f} == expected INR {expected_total:,.2f}"
    )
    print(
        f"  - Independent {city} night margin check: "
        f"(INR {hand[1]:,.2f} - INR {hand[2]:,.2f}) / {hand[0]:,} = INR {hand_margin:.6f} "
        f"(model: INR {model_margin:.6f})"
    )

    # Pick 3 distinct orders for paper verification (1 night, 1 day w/ discount, 1 w/ refund).
    samples = con.execute(
        """
        (SELECT * FROM order_economics WHERE since_launch AND is_night AND discount = 0 AND refund_amount = 0 LIMIT 1)
        UNION ALL
        (SELECT * FROM order_economics WHERE since_launch AND NOT is_night AND discount > 0 AND refund_amount = 0 LIMIT 1)
        UNION ALL
        (SELECT * FROM order_economics WHERE since_launch AND refund_amount > 0 LIMIT 1)
        """
    ).fetchdf()
    print("\n3 Sample Orders (for paper verification):")
    for _, row in samples.iterrows():
        rev = gm_rate * (row["gmv"] - row["discount"]) + row["delivery_fee"]
        cbs = rev - row["rider_cost"] - pkg_cost
        cm = cbs - row["allocated_store_cost"]
        print(
            f"  - {row['order_id']} ({row['city']}, {row['created_ist']}, "
            f"night={bool(row['is_night'])}, refund={row['refund_amount']:.2f}): "
            f"net_rev = {gm_rate}*({row['gmv']:.2f} - {row['discount']:.2f}) + {row['delivery_fee']:.2f} = {rev:.4f} | "
            f"before_store = {rev:.4f} - {row['rider_cost']:.2f} - {pkg_cost:.2f} = {cbs:.4f} | "
            f"alloc_store = {row['allocated_store_cost']:.4f} | "
            f"margin = {cm:.4f} (sql={row['contribution_margin']:.4f})"
        )
        assert abs(cm - row["contribution_margin"]) < 1e-6


def main() -> None:
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 220)
    pd.set_option("display.max_colwidth", 60)

    cost_sheet = load_cost_sheet()
    con = build_connection(cost_sheet)
    try:
        check_last_day_is_full(con)

        empty_df = con.execute("SELECT * FROM empty_store_nights").fetchdf()
        print(f"\nEmpty store-nights: {len(empty_df)} rows (total INR {empty_df['store_cost'].sum():,.2f})")

        print("\n=== NIGHT VS DAY (SINCE LAUNCH, HEADLINE) ===")
        print(summarize_night_vs_day(con).to_string(index=False))

        print("\n=== BY CITY: NIGHT VS DAY (SINCE LAUNCH, HEADLINE) ===")
        print(summarize_by_city(con).to_string(index=False))

        print("\n=== BY HOUR (SINCE LAUNCH, HEADLINE; ALLOCATED STORE COST) ===")
        print(summarize_by_hour(con).to_string(index=False))

        print("\n=== REFUND SENSITIVITY (SINCE LAUNCH) ===")
        print(refund_sensitivity(con).to_string(index=False))

        run_checks(con, cost_sheet)

        con.execute(
            f"COPY order_economics TO '{(CLEAN_DIR / 'order_economics.parquet').as_posix()}' (FORMAT PARQUET)"
        )
        con.execute(
            f"COPY empty_store_nights TO '{(CLEAN_DIR / 'empty_store_nights.parquet').as_posix()}' (FORMAT PARQUET)"
        )
        print(f"\nSaved: {CLEAN_DIR / 'order_economics.parquet'}")
        print(f"Saved: {CLEAN_DIR / 'empty_store_nights.parquet'}")
    finally:
        con.close()


if __name__ == "__main__":
    main()
