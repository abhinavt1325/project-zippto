"""Tests for shared metrics (src/metrics.py) and dashboard UI (app/streamlit_app.py)."""

from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src.metrics import HOUR_BANDS, add_hour_band, compute_kpis, drilldown_table, filter_data

APP_PATH = Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py"


def make_synthetic_orders() -> pd.DataFrame:
    df = pd.DataFrame(
        [
            {
                "order_id": "O1",
                "customer_id": "C1",
                "store_id": "SBEN00",
                "city": "Bengaluru",
                "hour": 1,
                "week_label": "2026-09-28",
                "experiment_group": "control",
                "gmv": 500.0,
                "contribution_before_store": 50.0,
                "allocated_store_cost": 1150.0,
                "promised_minutes": 10,
                "delivered_minutes": 9.0,
            },
            {
                "order_id": "O2",
                "customer_id": "C1",
                "store_id": "SBEN00",
                "city": "Bengaluru",
                "hour": 2,
                "week_label": "2026-09-28",
                "experiment_group": "control",
                "gmv": 300.0,
                "contribution_before_store": 30.0,
                "allocated_store_cost": 1150.0,
                "promised_minutes": 10,
                "delivered_minutes": 12.0,
            },
        ]
    )
    return add_hour_band(df)


def make_synthetic_empty() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"store_id": "SBEN01", "city": "Bengaluru", "week_label": "2026-09-28", "store_cost": 2300.0},
            {"store_id": "SMUM00", "city": "Mumbai", "week_label": "2026-09-28", "store_cost": 2300.0},
        ]
    )


def test_empty_store_nights_included_for_city_week_and_excluded_for_group():
    orders = make_synthetic_orders()
    empty = make_synthetic_empty()

    # All groups, night band, Bengaluru -> includes SBEN01 empty store-night (2300), excludes SMUM00.
    fo, fe, inc = filter_data(orders, empty, ["Bengaluru"], ["00-04"], ["2026-09-28"], "All")
    kpis = compute_kpis(fo, fe, inc)
    assert inc is True
    assert kpis["empty_store_cost"] == 2300.0
    assert kpis["total_store_cost"] == 4600.0
    assert kpis["contrib_margin_per_order"] == pytest.approx((80.0 - 4600.0) / 2)
    assert kpis["repeat_rate_pct"] == 100.0
    assert kpis["on_time_pct"] == 50.0

    # City drill-down must keep Mumbai empty store-night when both cities are selected.
    fo_all, fe_all, inc_all = filter_data(
        orders, empty, ["Bengaluru", "Mumbai"], ["00-04"], ["2026-09-28"], "All"
    )
    city_tbl = drilldown_table(fo_all, fe_all, "city", inc_all)
    assert float(city_tbl["empty_store_cost_inr"].sum()) == 4600.0
    assert "Mumbai" in city_tbl["city"].tolist()

    # Filtering by experiment_group excludes empty store-nights and keeps allocated cost only.
    fo_g, fe_g, inc_g = filter_data(orders, empty, ["Bengaluru"], ["00-04"], ["2026-09-28"], "control")
    kpis_g = compute_kpis(fo_g, fe_g, inc_g)
    assert inc_g is False
    assert kpis_g["empty_store_cost"] == 0.0
    assert kpis_g["total_store_cost"] == 2300.0

    # Day-only hour band excludes empty store-nights.
    fo_d, fe_d, inc_d = filter_data(orders, empty, ["Bengaluru"], ["04-12"], ["2026-09-28"], "All")
    kpis_d = compute_kpis(fo_d, fe_d, inc_d)
    assert inc_d is False
    assert kpis_d["has_data"] is False
    assert kpis_d["aov"] is None
    assert kpis_d["empty_store_cost"] == 0.0


def test_app_never_reads_data_raw():
    source = APP_PATH.read_text(encoding="utf-8")
    assert "data/raw" not in source
    assert "data\\raw" not in source


def test_app_no_filters_matches_q1():
    at = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
    assert not at.exception
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Orders"] == "316,981"


def test_app_since_launch_night_matches_answers_md():
    at = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
    at.segmented_control(key="filter_window").set_value("Since launch")
    at.multiselect(key="filter_hour_bands").set_value(["00-04"])
    at.run()
    assert not at.exception
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Orders"] == "29,343"
    assert metrics["AOV"] == "INR 475.08"
    assert metrics["Contribution margin / order"] == "INR -21.52"
    assert metrics["Repeat rate"] == "85.72%"
    assert metrics["On-time %"] == "80.31%"


def test_app_empty_prelaunch_night_no_crash():
    at = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
    at.segmented_control(key="filter_window").set_value("Pre-launch")
    at.multiselect(key="filter_hour_bands").set_value(["00-04"])
    at.run()
    assert not at.exception
    assert any("No data for the selected filters" in w.value for w in at.warning)


def test_app_experiment_group_labels_allocated_only():
    at = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
    at.segmented_control(key="filter_window").set_value("Since launch")
    at.multiselect(key="filter_hour_bands").set_value(["00-04"])
    at.segmented_control(key="filter_exp_group").set_value("free_delivery")
    at.run()
    assert not at.exception
    assert any("allocated store cost only" in info.value.lower() for info in at.info)
    assert HOUR_BANDS[0] == "00-04"
