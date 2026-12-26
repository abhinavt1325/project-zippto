"""Shared KPI, filtering, and drill-down formulas reused by app/streamlit_app.py."""

import numpy as np
import pandas as pd

HOUR_BANDS = ["00-04", "04-12", "12-18", "18-22", "22-24"]
NIGHT_BAND = "00-04"


def add_hour_band(df: pd.DataFrame) -> pd.DataFrame:
    """Assign each row's IST hour (0-23) to one of the 5 dashboard hour bands."""
    out = df.copy()
    hour = out["hour"]
    out["hour_band"] = np.select(
        [hour < 4, hour < 12, hour < 18, hour < 22],
        ["00-04", "04-12", "12-18", "18-22"],
        default="22-24",
    )
    return out


def filter_data(
    orders_df: pd.DataFrame,
    empty_df: pd.DataFrame,
    cities: list[str],
    hour_bands: list[str],
    weeks: list[str],
    experiment_group: str = "All",
    store_ids: list[str] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, bool]:
    """Filter orders and matching empty store-nights.

    Returns (filtered_orders, filtered_empty_nights, include_empty_store_cost).
    Empty store-nights apply ONLY when the night band (00-04) is selected AND
    no experiment_group filter is active (because stores are shared across groups).
    """
    o = orders_df[
        orders_df["city"].isin(cities)
        & orders_df["hour_band"].isin(hour_bands)
        & orders_df["week_label"].isin(weeks)
    ]
    if store_ids is not None:
        o = o[o["store_id"].isin(store_ids)]

    exp_filtered = experiment_group != "All"
    if exp_filtered:
        o = o[o["experiment_group"] == experiment_group]

    include_empty = (NIGHT_BAND in hour_bands) and (not exp_filtered)
    if include_empty and not empty_df.empty:
        e = empty_df[
            empty_df["city"].isin(cities)
            & empty_df["week_label"].isin(weeks)
        ]
        if store_ids is not None:
            e = e[e["store_id"].isin(store_ids)]
    else:
        e = empty_df.iloc[0:0].copy()

    return o, e, include_empty


def compute_kpis(
    orders_df: pd.DataFrame,
    empty_df: pd.DataFrame,
    include_empty_store_cost: bool,
) -> dict:
    """Compute core dashboard KPIs safely without dividing by zero."""
    n_orders = int(len(orders_df))
    empty_cost = float(empty_df["store_cost"].sum()) if include_empty_store_cost and not empty_df.empty else 0.0
    if n_orders == 0:
        return {
            "has_data": False,
            "orders": 0,
            "gmv": 0.0,
            "aov": None,
            "contrib_before_store": None,
            "alloc_store_cost": 0.0,
            "empty_store_cost": empty_cost,
            "total_store_cost": empty_cost,
            "contrib_margin_per_order": None,
            "repeat_rate_pct": None,
            "on_time_pct": None,
        }

    gmv = float(orders_df["gmv"].sum())
    aov = gmv / n_orders
    cbs_sum = float(orders_df["contribution_before_store"].sum())
    alloc_cost = float(orders_df["allocated_store_cost"].sum())
    total_store_cost = alloc_cost + empty_cost
    margin_per_order = (cbs_sum - total_store_cost) / n_orders

    cust_counts = orders_df.groupby("customer_id")["order_id"].count()
    repeat_rate_pct = 100.0 * float((cust_counts >= 2).sum()) / float(len(cust_counts))
    on_time_pct = (
        100.0 * float((orders_df["delivered_minutes"] <= orders_df["promised_minutes"]).sum()) / n_orders
    )

    return {
        "has_data": True,
        "orders": n_orders,
        "gmv": gmv,
        "aov": aov,
        "contrib_before_store": cbs_sum / n_orders,
        "alloc_store_cost": alloc_cost,
        "empty_store_cost": empty_cost,
        "total_store_cost": total_store_cost,
        "contrib_margin_per_order": margin_per_order,
        "repeat_rate_pct": repeat_rate_pct,
        "on_time_pct": on_time_pct,
    }


def drilldown_table(
    orders_df: pd.DataFrame,
    empty_df: pd.DataFrame,
    group_col: str,
    include_empty_store_cost: bool,
) -> pd.DataFrame:
    """Aggregate KPIs by city, store_id, or hour while keeping empty store-nights for city/store."""
    if orders_df.empty and (empty_df.empty or not include_empty_store_cost or group_col == "hour"):
        return pd.DataFrame()

    keys = sorted(orders_df[group_col].unique().tolist())
    if include_empty_store_cost and group_col in ("city", "store_id") and not empty_df.empty:
        keys = sorted(set(keys) | set(empty_df[group_col].unique().tolist()))

    rows = []
    for k in keys:
        o_sub = orders_df[orders_df[group_col] == k]
        e_sub = (
            empty_df[empty_df[group_col] == k]
            if include_empty_store_cost and group_col in ("city", "store_id") and not empty_df.empty
            else empty_df.iloc[0:0]
        )
        kpi = compute_kpis(o_sub, e_sub, include_empty_store_cost and group_col in ("city", "store_id"))
        rows.append(
            {
                group_col: k,
                "orders": kpi["orders"],
                "gmv_inr": round(kpi["gmv"], 2),
                "aov_inr": round(kpi["aov"], 2) if kpi["aov"] is not None else np.nan,
                "store_cost_inr": round(kpi["total_store_cost"], 2),
                "empty_store_cost_inr": round(kpi["empty_store_cost"], 2),
                "margin_per_order_inr": (
                    round(kpi["contrib_margin_per_order"], 2)
                    if kpi["contrib_margin_per_order"] is not None
                    else np.nan
                ),
                "repeat_rate_pct": (
                    round(kpi["repeat_rate_pct"], 2) if kpi["repeat_rate_pct"] is not None else np.nan
                ),
                "on_time_pct": round(kpi["on_time_pct"], 2) if kpi["on_time_pct"] is not None else np.nan,
            }
        )
    return pd.DataFrame(rows)
