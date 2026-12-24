"""Unit tests (hand-made rows) and whole-data quality checks for src/clean.py."""

import duckdb
import pandas as pd
import pytest

from src.clean import (
    CLEAN_DIR,
    RAW_DIR,
    add_derived_columns,
    deduplicate_orders,
    exclude_cancelled,
    join_refund_amounts,
    parse_timestamps,
    remove_test_orders,
    split_refunds,
    standardize_city,
)


def make_row(**overrides) -> dict:
    """Return a single valid raw-like order row with optional overrides."""
    base = {
        "order_id": "O000001",
        "customer_id": "C000001",
        "store_id": "SMUM00",
        "rider_id": "RMUM000",
        "city": "Mumbai",
        "created_at": "2026-10-02 01:00:00",
        "source_system": "app",
        "status": "DELIVERED",
        "gmv": 500.0,
        "discount": 0.0,
        "delivery_fee": 15.0,
        "promo_code": None,
        "promised_minutes": 10,
        "delivered_minutes": 8.0,
        "is_test": False,
    }
    base.update(overrides)
    return base


def read_parquet(path) -> pd.DataFrame:
    """Load a Parquet file into a pandas DataFrame via DuckDB."""
    con = duckdb.connect()
    try:
        return con.execute(f"SELECT * FROM '{path.as_posix()}'").fetchdf()
    finally:
        con.close()


# --- Unit tests on small hand-made rows ---


def test_utc_to_ist_midnight_is_night():
    df = pd.DataFrame([make_row(created_at="2026-10-01T18:30:00Z", source_system="legacy_pos")])
    out = add_derived_columns(parse_timestamps(df, []))
    assert out.loc[0, "created_ist"] == pd.Timestamp("2026-10-02 00:00:00")
    assert out.loc[0, "hour"] == 0
    assert bool(out.loc[0, "is_night"]) is True


def test_night_day_boundary():
    df = pd.DataFrame(
        [
            make_row(order_id="O1", created_at="2026-10-02 03:59:59"),
            make_row(order_id="O2", created_at="2026-10-02 04:00:00"),
        ]
    )
    out = add_derived_columns(parse_timestamps(df, []))
    assert bool(out.loc[0, "is_night"]) is True
    assert bool(out.loc[1, "is_night"]) is False


def test_launch_boundary():
    df = pd.DataFrame(
        [
            make_row(order_id="O1", created_at="2026-09-27 23:59:59"),
            make_row(order_id="O2", created_at="2026-09-28 00:00:00"),
        ]
    )
    out = add_derived_columns(parse_timestamps(df, []))
    assert bool(out.loc[0, "since_launch"]) is False
    assert bool(out.loc[1, "since_launch"]) is True


def test_utc_and_ist_duplicate_collapse():
    df = pd.DataFrame(
        [
            make_row(
                order_id="O000001",
                city="Bombay",
                created_at="2026-10-01T18:30:00Z",
                source_system="legacy_pos",
            ),
            make_row(
                order_id="O000001",
                city="Mumbai",
                created_at="2026-10-02 00:00:00",
                source_system="app",
            ),
        ]
    )
    log: list[dict] = []
    out = standardize_city(parse_timestamps(df, log), log)
    dedup, removed = deduplicate_orders(out, log)
    assert len(dedup) == 1
    assert removed == 1
    assert dedup.loc[0, "city"] == "Mumbai"
    assert dedup.loc[0, "created_ist"] == pd.Timestamp("2026-10-02 00:00:00")


def test_join_refunds_preserves_order_count():
    orders = pd.DataFrame(
        [
            make_row(order_id="O1", gmv=500.0),
            make_row(order_id="O2", gmv=300.0),
        ]
    )
    refunds = pd.DataFrame([{"original_order_id": "O1", "refund_amount": 125.0}])
    out = join_refund_amounts(orders, refunds)
    assert len(out) == len(orders)
    assert out.loc[out["order_id"] == "O1", "refund_amount"].iloc[0] == 125.0
    assert out.loc[out["order_id"] == "O2", "refund_amount"].iloc[0] == 0.0


def test_unmapped_city_raises():
    df = pd.DataFrame([make_row(city="Pune")])
    with pytest.raises(ValueError, match="Unmapped"):
        standardize_city(df, [])


# --- Whole-data checks on data/raw/ and data/clean/ ---


@pytest.fixture(scope="module")
def clean_orders() -> pd.DataFrame:
    return read_parquet(CLEAN_DIR / "orders.parquet")


@pytest.fixture(scope="module")
def clean_refunds() -> pd.DataFrame:
    return read_parquet(CLEAN_DIR / "refunds.parquet")


def test_clean_order_id_is_unique(clean_orders: pd.DataFrame):
    assert clean_orders["order_id"].is_unique


def test_refund_totals_match(clean_orders: pd.DataFrame, clean_refunds: pd.DataFrame):
    orders_total = float(clean_orders["refund_amount"].sum())
    refunds_total = float(clean_refunds["refund_amount"].sum())
    assert abs(orders_total - refunds_total) < 1e-6


def test_city_matches_store_and_rider(clean_orders: pd.DataFrame):
    stores = pd.read_csv(RAW_DIR / "stores.csv")
    riders = pd.read_csv(RAW_DIR / "riders.csv")
    joined = clean_orders.merge(
        stores[["store_id", "city"]], on="store_id", suffixes=("", "_store")
    ).merge(riders[["rider_id", "city"]], on="rider_id", suffixes=("", "_rider"))
    assert (joined["city"] == joined["city_store"]).all()
    assert (joined["city"] == joined["city_rider"]).all()


def test_no_invalid_night_orders(clean_orders: pd.DataFrame):
    stores = pd.read_csv(RAW_DIR / "stores.csv")
    joined = clean_orders.merge(stores[["store_id", "night_enabled"]], on="store_id")
    assert ((joined["is_night"]) & (~joined["since_launch"])).sum() == 0
    assert ((joined["is_night"]) & (~joined["night_enabled"])).sum() == 0


def test_raw_row_reconciliation(clean_orders: pd.DataFrame, clean_refunds: pd.DataFrame):
    raw = pd.read_csv(RAW_DIR / "orders.csv")
    log: list[dict] = []
    df = standardize_city(parse_timestamps(raw, log), log)
    df, dup_removed = deduplicate_orders(df, log)
    df, test_removed = remove_test_orders(df, log)
    df, refunds = split_refunds(df, log)
    delivered, cancelled_removed = exclude_cancelled(df, log)

    assert len(delivered) == len(clean_orders)
    assert len(refunds) == len(clean_refunds)
    assert len(raw) == (
        len(delivered) + len(refunds) + cancelled_removed + dup_removed + test_removed
    )
