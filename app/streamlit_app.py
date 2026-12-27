"""Interactive Streamlit dashboard for Zippto Night Owl (M5).

Reads ONLY Parquet files inside data/clean/ using relative paths and reuses
all shared KPI/filter/drill-down formulas from src/metrics.py.
"""

import sys
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.metrics import (  # noqa: E402
    HOUR_BANDS,
    NIGHT_BAND,
    add_hour_band,
    compute_kpis,
    drilldown_table,
    filter_data,
)

CLEAN_ORDERS_PATH = Path("data/clean/order_economics.parquet")
CLEAN_EMPTY_PATH = Path("data/clean/empty_store_nights.parquet")


@st.cache_data
def load_clean_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load clean order economics and empty store-nights via DuckDB using relative paths."""
    con = duckdb.connect()
    try:
        orders = con.execute(f"SELECT * FROM '{CLEAN_ORDERS_PATH.as_posix()}'").fetchdf()
        empty_nights = con.execute(f"SELECT * FROM '{CLEAN_EMPTY_PATH.as_posix()}'").fetchdf()
    finally:
        con.close()

    orders = add_hour_band(orders)
    orders["week_label"] = pd.to_datetime(orders["week_start"]).dt.strftime("%Y-%m-%d")
    if empty_nights.empty:
        empty_nights["week_label"] = pd.Series(dtype="str")
    else:
        empty_nights["week_label"] = pd.to_datetime(empty_nights["week_start"]).dt.strftime("%Y-%m-%d")
    return orders, empty_nights


def fmt_inr(val: float | None, decimals: int = 2) -> str:
    if val is None:
        return "No data"
    return f"INR {val:,.{decimals}f}"


def fmt_pct(val: float | None) -> str:
    if val is None:
        return "No data"
    return f"{val:.2f}%"


def render_margin_bar(df: pd.DataFrame, x_col: str, title_alt: str) -> None:
    """Render a clean Apache ECharts bar chart of contribution margin per order."""
    chart_df = df[[x_col, "margin_per_order_inr"]].dropna().copy()
    chart_df[x_col] = chart_df[x_col].astype(str)
    if chart_df.empty:
        st.caption("No margin chart data for this selection.")
        return
    st.echarts_chart(
        {
            "tooltip": {"trigger": "axis", "valueFormatter": "%,.2f"},
            "dataset": {"source": chart_df},
            "xAxis": {"type": "category"},
            "yAxis": {"type": "value", "name": "INR / order"},
            "series": [{"type": "bar", "name": "Margin / order (INR)"}],
        },
        height=260,
        alt=title_alt,
    )


st.set_page_config(page_title="Zippto Night Owl dashboard", layout="wide")
st.title("Zippto Night Owl dashboard", icon=":material/dark_mode:", anchor=False)
st.caption(
    "Data source: `data/clean/` only (delivered orders, IST timestamps). "
    "Night = `00-04` IST; since launch = on or after `2026-09-28`."
)

orders_raw, empty_raw = load_clean_data()

# Live-computed CFO summary (since launch, all cities, unaffected by sidebar filters)
cfo_night = orders_raw[orders_raw["since_launch"] & orders_raw["is_night"]]
cfo_day = orders_raw[orders_raw["since_launch"] & ~orders_raw["is_night"]]
cfo_night_kpis = compute_kpis(cfo_night, empty_raw, include_empty_store_cost=True)
cfo_day_kpis = compute_kpis(cfo_day, empty_raw.iloc[0:0], include_empty_store_cost=False)
cfo_n_nights = int(cfo_night["order_date"].nunique())
cfo_n_stores = int(cfo_night["store_id"].nunique())
cfo_night_margin_4w = (
    float(cfo_night["contribution_before_store"].sum()) - cfo_night_kpis["total_store_cost"]
) * (28.0 / cfo_n_nights)
cfo_store_cost_unit = cfo_night_kpis["total_store_cost"] / (cfo_n_stores * cfo_n_nights)
cfo_ctrl_cbs = float(
    cfo_night.loc[cfo_night["experiment_group"] == "control", "contribution_before_store"].mean()
)
cfo_ctrl_fee = float(
    cfo_night.loc[cfo_night["experiment_group"] == "control", "delivery_fee"].median()
)
cfo_be_25 = cfo_store_cost_unit / cfo_ctrl_cbs

with st.card(
    "CFO summary",
    icon=":material/summarize:",
    caption="Since launch, all cities, not affected by filters",
):
    with st.grid(4, gap="small"):
        st.metric(
            "Night margin / order (all)",
            fmt_inr(cfo_night_kpis["contrib_margin_per_order"]),
            border=True,
            height="stretch",
        )
        st.metric(
            "Day margin / order (all)",
            fmt_inr(cfo_day_kpis["contrib_margin_per_order"]),
            border=True,
            height="stretch",
        )
        st.metric(
            "Night margin / 4 weeks (all)",
            fmt_inr(cfo_night_margin_4w, decimals=0),
            border=True,
            height="stretch",
        )
        st.metric(
            f"Break-even at INR {cfo_ctrl_fee:.0f} fee",
            f"{cfo_be_25:.2f} ord / store-night",
            border=True,
            height="stretch",
        )
    st.markdown(
        f"**One-line decision:** End free night delivery (charge INR {cfo_ctrl_fee:.0f}), "
        "keep **Bengaluru**, stop **Gurugram** and **Hyderabad**, and keep **Mumbai** on a 4-week review."
    )

all_cities = sorted(orders_raw["city"].unique().tolist())
all_weeks = sorted(orders_raw["week_label"].unique().tolist())
post_weeks = sorted(orders_raw.loc[orders_raw["since_launch"], "week_label"].unique().tolist())
pre_weeks = sorted(orders_raw.loc[~orders_raw["since_launch"], "week_label"].unique().tolist())

with st.sidebar:
    st.header("Filters")
    cities = st.multiselect("City", options=all_cities, default=all_cities, key="filter_cities")
    hour_bands = st.multiselect(
        "Hour band (IST)", options=HOUR_BANDS, default=HOUR_BANDS, key="filter_hour_bands"
    )
    window = st.segmented_control(
        "Period",
        options=["All", "Since launch", "Pre-launch"],
        default="All",
        required=True,
        key="filter_window",
    )
    if window == "Since launch":
        week_options = post_weeks
    elif window == "Pre-launch":
        week_options = pre_weeks
    else:
        week_options = all_weeks

    weeks = st.multiselect(
        "Week start (Monday IST)",
        options=week_options,
        default=week_options,
        key="filter_weeks",
    )
    exp_group = st.segmented_control(
        "Experiment group",
        options=["All", "free_delivery", "control"],
        default="All",
        required=True,
        key="filter_exp_group",
    )

filtered_orders, filtered_empty, include_empty = filter_data(
    orders_raw,
    empty_raw,
    cities=cities,
    hour_bands=hour_bands,
    weeks=weeks,
    experiment_group=exp_group,
)
kpis = compute_kpis(filtered_orders, filtered_empty, include_empty)

if exp_group != "All":
    st.info(
        f"Filtering to experiment group `{exp_group}`: showing **allocated store cost only** "
        f"({fmt_inr(kpis['alloc_store_cost'])}). Empty store-nights are excluded because stores "
        "are shared across both groups.",
        icon=":material/science:",
        title="Allocated store cost only",
    )
elif NIGHT_BAND in hour_bands:
    st.info(
        f"Including matching empty store-nights: **{len(filtered_empty):,}** rows "
        f"({fmt_inr(kpis['empty_store_cost'])}). "
        f"Total night store cost in scope: **{fmt_inr(kpis['total_store_cost'])}** "
        f"(allocated {fmt_inr(kpis['alloc_store_cost'])} + empty {fmt_inr(kpis['empty_store_cost'])}).",
        icon=":material/storefront:",
        title="Includes empty store-nights",
    )
else:
    st.info(
        "Night hour band (`00-04`) is not selected, so night store cost is INR 0.00.",
        icon=":material/wb_sunny:",
        title="Day hours only",
    )

if not kpis["has_data"]:
    st.warning(
        "No data for the selected filters. Adjust city, hour band, period, week, or experiment group.",
        title="No matching orders",
    )
    if kpis["empty_store_cost"] > 0:
        st.metric(
            "Empty store-night cost in scope",
            fmt_inr(kpis["empty_store_cost"]),
            border=True,
        )
    st.stop()

st.subheader("Key metrics")
st.caption(
    "Repeat rate = % of ordering customers with 2 or more orders in the filtered data."
)

with st.grid(3, gap="medium"):
    st.metric("Orders", f"{kpis['orders']:,}", border=True, height="stretch")
    st.metric("GMV", fmt_inr(kpis["gmv"]), border=True, height="stretch")
    st.metric("AOV", fmt_inr(kpis["aov"]), border=True, height="stretch")
    st.metric(
        "Contribution margin / order",
        fmt_inr(kpis["contrib_margin_per_order"]),
        help="Net revenue minus rider cost, packaging cost, and applicable night store cost, divided by orders.",
        border=True,
        height="stretch",
    )
    st.metric(
        "Repeat rate",
        fmt_pct(kpis["repeat_rate_pct"]),
        help="% of ordering customers with 2 or more orders in the filtered data.",
        border=True,
        height="stretch",
    )
    st.metric(
        "On-time %",
        fmt_pct(kpis["on_time_pct"]),
        help="% of delivered orders with delivered_minutes <= promised_minutes.",
        border=True,
        height="stretch",
    )

st.divider()
st.subheader("Drill-down: city → store → hour")

city_df = drilldown_table(filtered_orders, filtered_empty, "city", include_empty)
with st.card("1. By city", icon=":material/location_city:", caption="Includes matching empty store-nights unless filtered by experiment group"):
    render_margin_bar(city_df, "city", "Contribution margin per order by city")
    st.dataframe(city_df, hide_index=True, alt="KPI table by city")

city_choices = sorted(filtered_orders["city"].unique().tolist())
selected_city = st.selectbox("Select city to drill into stores", options=city_choices, key="drill_city")

store_orders = filtered_orders[filtered_orders["city"] == selected_city]
store_empty = (
    filtered_empty[filtered_empty["city"] == selected_city]
    if include_empty and not filtered_empty.empty
    else filtered_empty.iloc[0:0]
)
store_df = drilldown_table(store_orders, store_empty, "store_id", include_empty)
with st.card(f"2. Stores in {selected_city}", icon=":material/store:", caption="Empty store-nights included when night band is active and no group filter is set"):
    render_margin_bar(store_df, "store_id", f"Contribution margin per order by store in {selected_city}")
    st.dataframe(store_df, hide_index=True, alt=f"KPI table by store in {selected_city}")

store_choices = sorted(store_orders["store_id"].unique().tolist())
selected_store = st.selectbox("Select store to drill into hours", options=store_choices, key="drill_store")

hour_orders = store_orders[store_orders["store_id"] == selected_store]
hour_df = drilldown_table(hour_orders, filtered_empty.iloc[0:0], "hour", False)
with st.card(
    f"3. Hours for {selected_store}",
    icon=":material/schedule:",
    caption="Hourly night margin uses per-order allocated store cost; empty store-nights apply at store/city/total level.",
):
    render_margin_bar(hour_df, "hour", f"Contribution margin per order by hour for {selected_store}")
    st.dataframe(hour_df, hide_index=True, alt=f"KPI table by hour for {selected_store}")
