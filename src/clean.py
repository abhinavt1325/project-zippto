"""Clean raw Zippto Night Owl orders and save Parquet tables."""

from pathlib import Path

import duckdb
import pandas as pd

RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")
LAUNCH_IST = pd.Timestamp("2026-09-28 00:00:00")

UTC_PATTERN = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"
IST_PATTERN = r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$"

CITY_MAP = {
    "Bengaluru": "Bengaluru",
    "bengaluru ": "Bengaluru",
    "Bangalore": "Bengaluru",
    "BLR": "Bengaluru",
    "Mumbai": "Mumbai",
    "mumbai": "Mumbai",
    "Bombay": "Mumbai",
    "Gurugram": "Gurugram",
    "gurugram": "Gurugram",
    "Gurgaon": "Gurugram",
    "Hyderabad": "Hyderabad",
    "hyderabad ": "Hyderabad",
    "Hyd": "Hyderabad",
}

COMPARE_COLS = [
    "customer_id",
    "store_id",
    "rider_id",
    "city",
    "created_ist",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test",
]


def add_log(log: list[dict], issue: str, rows_affected: int, fix: str, before: int, after: int) -> None:
    """Append one entry to the cleaning log."""
    log.append(
        {
            "issue": issue,
            "rows_affected": rows_affected,
            "fix": fix,
            "rows_before": before,
            "rows_after": after,
        }
    )


def parse_timestamps(df: pd.DataFrame, log: list[dict]) -> pd.DataFrame:
    """Parse UTC (ending in Z) and IST timestamps explicitly; convert all to IST."""
    out = df.copy()
    is_utc = out["created_at"].str.match(UTC_PATTERN, na=False)
    is_ist = out["created_at"].str.match(IST_PATTERN, na=False)

    unmatched = (~is_utc & ~is_ist).sum()
    if unmatched > 0:
        bad = out.loc[~is_utc & ~is_ist, "created_at"].head(5).tolist()
        raise ValueError(f"Found {unmatched} unparseable timestamps, e.g. {bad}")

    utc_count = int(is_utc.sum())
    ist_from_utc = (
        pd.to_datetime(out.loc[is_utc, "created_at"], format="%Y-%m-%dT%H:%M:%SZ", utc=True)
        .dt.tz_convert("Asia/Kolkata")
        .dt.tz_localize(None)
        .astype("datetime64[us]")
    )
    ist_native = pd.to_datetime(
        out.loc[is_ist, "created_at"], format="%Y-%m-%d %H:%M:%S"
    ).astype("datetime64[us]")

    out["created_ist"] = pd.Series(pd.NaT, index=out.index, dtype="datetime64[us]")
    out.loc[is_utc, "created_ist"] = ist_from_utc
    out.loc[is_ist, "created_ist"] = ist_native

    if out["created_ist"].isna().any():
        raise ValueError("Null values found in created_ist after parsing")

    out = out.drop(columns=["created_at"])
    add_log(
        log,
        "Mixed UTC/IST timestamps",
        utc_count,
        "Parsed UTC (Z) and IST explicitly; converted UTC to IST (+05:30)",
        len(df),
        len(out),
    )
    return out


def standardize_city(df: pd.DataFrame, log: list[dict]) -> pd.DataFrame:
    """Map raw city spellings to the 4 canonical city names; fail on unmapped values."""
    raw_cities = set(df["city"].dropna().unique())
    unmapped = raw_cities - set(CITY_MAP.keys())
    if unmapped or df["city"].isna().any():
        raise ValueError(f"Unmapped or null city values found: {sorted(unmapped)}")

    out = df.copy()
    mapped = out["city"].map(CITY_MAP)
    changed = int((out["city"] != mapped).sum())
    out["city"] = mapped

    add_log(
        log,
        "Inconsistent city spellings",
        changed,
        "Mapped 13 raw spellings (incl. trailing spaces) to 4 canonical cities",
        len(df),
        len(out),
    )
    return out


def deduplicate_orders(df: pd.DataFrame, log: list[dict]) -> tuple[pd.DataFrame, int]:
    """Compare rows sharing order_id across cleaned columns; fail if any differ, else keep one."""
    dup_groups = df[df.duplicated(subset=["order_id"], keep=False)]
    if not dup_groups.empty:
        diff_mask = dup_groups.groupby("order_id")[COMPARE_COLS].nunique(dropna=False).gt(1).any(axis=1)
        if diff_mask.any():
            bad_ids = diff_mask[diff_mask].index[:5].tolist()
            sample = dup_groups[dup_groups["order_id"].isin(bad_ids)].sort_values("order_id")
            raise ValueError(f"Conflicting duplicate order_ids found:\n{sample}")

    out = df.drop_duplicates(subset=["order_id"], keep="first").reset_index(drop=True)
    removed = len(df) - len(out)
    add_log(
        log,
        "Duplicate order rows",
        removed,
        "Verified identical on cleaned columns; kept 1 row per order_id",
        len(df),
        len(out),
    )
    return out, removed


def remove_test_orders(df: pd.DataFrame, log: list[dict]) -> tuple[pd.DataFrame, int]:
    """Confirm is_test, order_id prefix 'T', and customer_id 'C_TEST_QA' agree, then remove."""
    flag = df["is_test"]
    oid_test = df["order_id"].str.startswith("T")
    cid_test = df["customer_id"] == "C_TEST_QA"

    if not ((flag == oid_test).all() and (flag == cid_test).all()):
        raise ValueError("Test order indicators (is_test, order_id prefix, customer_id) disagree")

    out = df[~flag].reset_index(drop=True)
    removed = len(df) - len(out)
    add_log(
        log,
        "Test orders",
        removed,
        "Confirmed is_test, T* order_id, and C_TEST_QA agree; removed rows",
        len(df),
        len(out),
    )
    return out, removed


def split_refunds(df: pd.DataFrame, log: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Separate REFUNDED rows into a refunds table after verifying 1-to-1 match to delivered orders."""
    is_refund = df["status"] == "REFUNDED"
    refunds = df[is_refund].copy().reset_index(drop=True)
    remaining = df[~is_refund].copy().reset_index(drop=True)

    if not refunds["order_id"].str.endswith("-R").all():
        raise ValueError("Some REFUNDED rows do not end with '-R'")
    if remaining["order_id"].str.endswith("-R").any():
        raise ValueError("Some non-REFUNDED rows end with '-R'")
    if not (refunds["gmv"] < 0).all():
        raise ValueError("Some REFUNDED rows do not have negative gmv")

    refunds["original_order_id"] = refunds["order_id"].str.removesuffix("-R")
    refunds["refund_amount"] = -refunds["gmv"]

    if refunds["original_order_id"].duplicated().any():
        raise ValueError("Duplicate original_order_id found in refunds")

    delivered_gmv = remaining.loc[remaining["status"] == "DELIVERED", ["order_id", "gmv"]]
    merged = refunds[["original_order_id", "refund_amount"]].merge(
        delivered_gmv, left_on="original_order_id", right_on="order_id", how="left"
    )
    if merged["gmv"].isna().any():
        raise ValueError("Some refunds do not match a delivered order")
    if (merged["refund_amount"] > merged["gmv"] + 1e-9).any():
        raise ValueError("Some refunds exceed the original delivered order gmv")

    add_log(
        log,
        "Refund rows",
        len(refunds),
        "Verified -R suffix, match to delivered order, and amount <= gmv; moved to refunds table",
        len(df),
        len(remaining),
    )
    return remaining, refunds


def exclude_cancelled(df: pd.DataFrame, log: list[dict]) -> tuple[pd.DataFrame, int]:
    """Remove CANCELLED rows from the delivered orders table."""
    is_cancelled = df["status"] == "CANCELLED"
    out = df[~is_cancelled].reset_index(drop=True)
    removed = len(df) - len(out)
    add_log(
        log,
        "Cancelled orders",
        removed,
        "Excluded CANCELLED rows from delivered orders table",
        len(df),
        len(out),
    )
    return out, removed


def add_derived_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Add hour, is_night, since_launch, and Monday week_start (all in IST)."""
    out = df.copy()
    out["hour"] = out["created_ist"].dt.hour.astype("int64")
    out["is_night"] = (out["hour"] >= 0) & (out["hour"] < 4)
    out["since_launch"] = out["created_ist"] >= LAUNCH_IST
    out["week_start"] = (
        out["created_ist"].dt.normalize()
        - pd.to_timedelta(out["created_ist"].dt.day_of_week, unit="D")
    ).astype("datetime64[us]")
    return out


def join_refund_amounts(orders: pd.DataFrame, refunds: pd.DataFrame) -> pd.DataFrame:
    """Left-join positive refund_amount onto delivered orders (0.0 if none)."""
    ref_lookup = refunds[["original_order_id", "refund_amount"]].rename(
        columns={"original_order_id": "order_id"}
    )
    out = orders.merge(ref_lookup, on="order_id", how="left")
    out["refund_amount"] = out["refund_amount"].fillna(0.0)
    return out


def save_parquet(df: pd.DataFrame, path: Path) -> None:
    """Write a DataFrame to Parquet using DuckDB."""
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    try:
        con.register("df_to_save", df)
        con.execute(f"COPY df_to_save TO '{path.as_posix()}' (FORMAT PARQUET)")
    finally:
        con.close()


def run_checks(
    raw_count: int,
    orders: pd.DataFrame,
    refunds: pd.DataFrame,
    stores: pd.DataFrame,
    riders: pd.DataFrame,
    dup_removed: int,
    test_removed: int,
    cancelled_removed: int,
) -> None:
    """Assert all required data quality and reconciliation checks."""
    assert orders["order_id"].is_unique, "order_id is not unique in clean orders"

    order_refund_total = round(float(orders["refund_amount"].sum()), 6)
    table_refund_total = round(float(refunds["refund_amount"].sum()), 6)
    assert abs(order_refund_total - table_refund_total) < 1e-6, (
        f"Refund mismatch: orders={order_refund_total} vs refunds={table_refund_total}"
    )

    with_dims = orders.merge(
        stores[["store_id", "city", "night_enabled"]], on="store_id", suffixes=("", "_store")
    ).merge(riders[["rider_id", "city"]], on="rider_id", suffixes=("", "_rider"))
    assert (with_dims["city"] == with_dims["city_store"]).all(), "City != store city found"
    assert (with_dims["city"] == with_dims["city_rider"]).all(), "City != rider city found"

    night_pre_launch = int((with_dims["is_night"] & ~with_dims["since_launch"]).sum())
    night_bad_store = int((with_dims["is_night"] & ~with_dims["night_enabled"]).sum())
    assert night_pre_launch == 0, f"Found {night_pre_launch} night orders before launch"
    assert night_bad_store == 0, f"Found {night_bad_store} night orders at non-night stores"

    accounted = len(orders) + len(refunds) + cancelled_removed + dup_removed + test_removed
    assert raw_count == accounted, f"Row mismatch: raw={raw_count} vs accounted={accounted}"

    print("\nAll checks passed:")
    print(f"  - order_id unique in clean orders: {len(orders):,} rows")
    print(f"  - Total refund_amount match: INR {order_refund_total:,.2f} == INR {table_refund_total:,.2f}")
    print("  - Clean city matches store.city and rider.city for 100% of orders")
    print("  - Night orders before launch: 0; at night_enabled=False stores: 0")
    print(
        f"  - Row reconciliation: {raw_count:,} = {len(orders):,} (delivered) + "
        f"{len(refunds):,} (refunds) + {cancelled_removed:,} (cancelled) + "
        f"{dup_removed:,} (duplicates) + {test_removed:,} (test)"
    )


def main() -> None:
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 220)
    pd.set_option("display.max_colwidth", 80)

    raw_orders = pd.read_csv(RAW_DIR / "orders.csv")
    stores = pd.read_csv(RAW_DIR / "stores.csv")
    riders = pd.read_csv(RAW_DIR / "riders.csv")
    raw_count = len(raw_orders)

    log: list[dict] = []
    df = parse_timestamps(raw_orders, log)
    df = standardize_city(df, log)
    df, dup_removed = deduplicate_orders(df, log)
    df, test_removed = remove_test_orders(df, log)
    df, refunds = split_refunds(df, log)
    df, cancelled_removed = exclude_cancelled(df, log)

    orders = add_derived_columns(join_refund_amounts(df, refunds))
    refunds = add_derived_columns(refunds)

    save_parquet(orders, CLEAN_DIR / "orders.parquet")
    save_parquet(refunds, CLEAN_DIR / "refunds.parquet")

    print("CLEANING LOG:")
    print(pd.DataFrame(log).to_string(index=False))

    run_checks(
        raw_count, orders, refunds, stores, riders, dup_removed, test_removed, cancelled_removed
    )
    print(f"\nSaved: {CLEAN_DIR / 'orders.parquet'} ({orders.shape[0]:,} x {orders.shape[1]})")
    print(f"Saved: {CLEAN_DIR / 'refunds.parquet'} ({refunds.shape[0]:,} x {refunds.shape[1]})")


if __name__ == "__main__":
    main()
