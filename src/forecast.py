"""4-week daily night demand forecast comparing seasonal naive vs trend+weekday OLS."""

import json
import math
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy import stats

RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")
DOCS_DIR = Path("docs")
HOLDOUT_DAYS = 14


def load_daily_night_series() -> tuple[pd.DataFrame, pd.DataFrame, float, float, float]:
    """Load daily night order counts, city shares, store cost, and break-even inputs."""
    con = duckdb.connect()
    try:
        daily = con.execute(
            f"""
            SELECT CAST(order_date AS DATE) AS dt, COUNT(*)::DOUBLE AS night_orders
            FROM '{(CLEAN_DIR / 'order_economics.parquet').as_posix()}'
            WHERE since_launch AND is_night
            GROUP BY 1
            ORDER BY 1
            """
        ).fetchdf()
        city_shares = con.execute(
            f"""
            SELECT
                city,
                COUNT(DISTINCT store_id) AS n_stores,
                COUNT(*)::DOUBLE / SUM(COUNT(*)) OVER () AS order_share
            FROM '{(CLEAN_DIR / 'order_economics.parquet').as_posix()}'
            WHERE since_launch AND is_night
            GROUP BY city
            ORDER BY order_share DESC
            """
        ).fetchdf()
        cbs_blended, cbs_ctrl = con.execute(
            f"""
            SELECT
                AVG(contribution_before_store) AS cbs_blended,
                AVG(CASE WHEN experiment_group = 'control' THEN contribution_before_store END) AS cbs_ctrl
            FROM '{(CLEAN_DIR / 'order_economics.parquet').as_posix()}'
            WHERE since_launch AND is_night
            """
        ).fetchone()
    finally:
        con.close()

    with open(RAW_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
        store_cost_unit = float(json.load(f)["night_store_cost_per_store_per_night_inr"])

    daily["dt"] = pd.to_datetime(daily["dt"])
    daily["t"] = np.arange(len(daily), dtype=float)
    daily["weekday"] = daily["dt"].dt.day_of_week
    daily["weekday_name"] = daily["dt"].dt.day_name()
    return daily, city_shares, store_cost_unit, float(cbs_blended), float(cbs_ctrl)


def seasonal_naive_forecast(train: pd.DataFrame, horizon_days: int) -> pd.DataFrame:
    """Repeat the last training week's same-weekday value; PIs use 1-week diff std * sqrt(h)."""
    last_date = train["dt"].max()
    last_week = train.tail(7).set_index("weekday")["night_orders"].to_dict()

    y = train["night_orders"].to_numpy()
    diffs = y[7:] - y[:-7]
    sigma = float(np.std(diffs, ddof=1))
    df_t = max(len(diffs) - 1, 1)
    t80 = float(stats.t.ppf(0.90, df_t))
    t95 = float(stats.t.ppf(0.975, df_t))

    rows = []
    for step in range(1, horizon_days + 1):
        dt = last_date + pd.Timedelta(days=step)
        wd = dt.day_of_week
        week_ahead = math.ceil(step / 7)
        yhat = float(last_week[wd])
        se = sigma * math.sqrt(week_ahead)
        rows.append(
            {
                "dt": dt,
                "weekday_name": dt.day_name(),
                "pred": yhat,
                "lo80": max(0.0, yhat - t80 * se),
                "hi80": yhat + t80 * se,
                "lo95": max(0.0, yhat - t95 * se),
                "hi95": yhat + t95 * se,
            }
        )
    return pd.DataFrame(rows)


def build_design_matrix(t: np.ndarray, weekdays: np.ndarray) -> np.ndarray:
    """Design matrix: [intercept, linear trend t, weekday dummies for Tue..Sun]."""
    cols = [np.ones(len(t)), t]
    for d in range(1, 7):
        cols.append((weekdays == d).astype(float))
    return np.column_stack(cols)


def trend_weekday_ols_forecast(train: pd.DataFrame, horizon_days: int) -> tuple[pd.DataFrame, float]:
    """Fit y_t = b0 + b1*t + weekday dummies by OLS and return forecast + slope/week."""
    X = build_design_matrix(train["t"].to_numpy(), train["weekday"].to_numpy())
    y = train["night_orders"].to_numpy()
    beta, _, _, _ = np.linalg.lstsq(X, y, rcond=None)

    resid = y - X @ beta
    n, p = X.shape
    df_t = n - p
    s = math.sqrt(float(np.sum(resid**2)) / df_t)
    xtx_inv = np.linalg.inv(X.T @ X)
    t80 = float(stats.t.ppf(0.90, df_t))
    t95 = float(stats.t.ppf(0.975, df_t))

    last_date = train["dt"].max()
    last_t = float(train["t"].max())
    future_dates = [last_date + pd.Timedelta(days=step) for step in range(1, horizon_days + 1)]
    future_t = np.array([last_t + step for step in range(1, horizon_days + 1)])
    future_wd = np.array([d.day_of_week for d in future_dates])
    X_new = build_design_matrix(future_t, future_wd)
    preds = X_new @ beta

    rows = []
    for i, dt in enumerate(future_dates):
        x0 = X_new[i]
        se_pred = s * math.sqrt(1.0 + float(x0 @ xtx_inv @ x0))
        yhat = float(preds[i])
        rows.append(
            {
                "dt": dt,
                "weekday_name": dt.day_name(),
                "pred": yhat,
                "lo80": max(0.0, yhat - t80 * se_pred),
                "hi80": yhat + t80 * se_pred,
                "lo95": max(0.0, yhat - t95 * se_pred),
                "hi95": yhat + t95 * se_pred,
            }
        )
    return pd.DataFrame(rows), float(beta[1] * 7.0)


def eval_holdout(actual: pd.DataFrame, fc: pd.DataFrame, model_name: str) -> dict:
    """Compute MAE, RMSE, MAPE %, and 80%/95% interval coverage on the holdout window."""
    y = actual["night_orders"].to_numpy()
    p = fc["pred"].to_numpy()
    err = y - p
    mae = float(np.mean(np.abs(err)))
    rmse = float(np.sqrt(np.mean(err**2)))
    mape = float(np.mean(np.abs(err) / y) * 100.0)
    cov80 = float(np.mean((y >= fc["lo80"].to_numpy()) & (y <= fc["hi80"].to_numpy())) * 100.0)
    cov95 = float(np.mean((y >= fc["lo95"].to_numpy()) & (y <= fc["hi95"].to_numpy())) * 100.0)
    return {
        "model": model_name,
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mape_pct": round(mape, 2),
        "cov_80_pct": round(cov80, 1),
        "cov_95_pct": round(cov95, 1),
    }


def breakeven_view(
    fc_4w: pd.DataFrame,
    city_shares: pd.DataFrame,
    be_blended: float,
    be_25: float,
) -> pd.DataFrame:
    """Translate 4-week daily forecast into orders/store-night vs break-even."""
    mean_pred = float(fc_4w["pred"].mean())
    mean_lo95 = float(fc_4w["lo95"].mean())
    mean_hi95 = float(fc_4w["hi95"].mean())
    total_stores = int(city_shares["n_stores"].sum())

    rows = [
        {
            "scope": f"All ({total_stores} stores)",
            "fc_orders_store_night": round(mean_pred / total_stores, 2),
            "ci95_low": round(mean_lo95 / total_stores, 2),
            "ci95_high": round(mean_hi95 / total_stores, 2),
            "be_at_25_fee": round(be_25, 2),
            "gap_vs_be_25": round(mean_pred / total_stores - be_25, 2),
            "be_blended": round(be_blended, 2),
        }
    ]
    for _, r in city_shares.iterrows():
        n_s = int(r["n_stores"])
        sh = float(r["order_share"])
        pt = mean_pred * sh / n_s
        rows.append(
            {
                "scope": f"{r['city']} ({n_s} stores)",
                "fc_orders_store_night": round(pt, 2),
                "ci95_low": round(mean_lo95 * sh / n_s, 2),
                "ci95_high": round(mean_hi95 * sh / n_s, 2),
                "be_at_25_fee": round(be_25, 2),
                "gap_vs_be_25": round(pt - be_25, 2),
                "be_blended": round(be_blended, 2),
            }
        )
    return pd.DataFrame(rows)


def df_to_md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
    for _, r in df.iterrows():
        vals = []
        for v in r:
            if isinstance(v, pd.Timestamp):
                vals.append(v.strftime("%Y-%m-%d"))
            elif isinstance(v, float):
                vals.append(f"{v:,.2f}")
            else:
                vals.append(str(v))
        lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)


def main() -> None:
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 220)

    daily, city_shares, store_cost_unit, cbs_blended, cbs_ctrl = load_daily_night_series()
    train = daily.iloc[:-HOLDOUT_DAYS].copy()
    holdout = daily.iloc[-HOLDOUT_DAYS:].copy()

    # Strict no-future-leakage check
    assert train["dt"].max() < holdout["dt"].min(), "Future data leaked into training set!"
    assert len(train) + len(holdout) == len(daily)

    fc_naive_ho = seasonal_naive_forecast(train, HOLDOUT_DAYS)
    fc_ols_ho, slope_train = trend_weekday_ols_forecast(train, HOLDOUT_DAYS)

    eval_df = pd.DataFrame(
        [
            eval_holdout(holdout, fc_naive_ho, "Seasonal naive (same weekday)"),
            eval_holdout(holdout, fc_ols_ho, "Trend + weekday OLS"),
        ]
    )

    winner_idx = int(eval_df["rmse"].idxmin())
    winner_name = str(eval_df.loc[winner_idx, "model"])

    # Refit winning model on all 56 days for next 4 weeks (28 days)
    if winner_name.startswith("Seasonal naive"):
        fc_4w = seasonal_naive_forecast(daily, 28)
        slope_full = None
    else:
        fc_4w, slope_full = trend_weekday_ols_forecast(daily, 28)

    be_blended = store_cost_unit / cbs_blended
    be_25 = store_cost_unit / cbs_ctrl
    be_df = breakeven_view(fc_4w, city_shares, be_blended, be_25)

    print(
        f"Data: {len(daily)} days ({daily['dt'].min().date()} to {daily['dt'].max().date()}) "
        f"| Train: {len(train)} days | Holdout: {len(holdout)} days "
        f"(strict time split verified: {train['dt'].max().date()} < {holdout['dt'].min().date()})"
    )
    print("\n=== HOLDOUT ACCURACY (WEEKS 7-8, 14 DAYS) ===")
    print(eval_df.to_string(index=False))
    print(f"\nWinner (lower holdout RMSE): {winner_name}")
    print(f"OLS linear trend on train (weeks 1-6): {slope_train:+.2f} orders/day per week")
    if slope_full is not None:
        print(f"OLS linear trend on full 8 weeks: {slope_full:+.2f} orders/day per week")

    print("\n=== 4-WEEK FORECAST SUMMARY (2026-11-23 TO 2026-12-20, 28 DAYS) ===")
    print(
        f"Total 4-week night orders: {fc_4w['pred'].sum():,.0f} "
        f"(95% CI sum of daily bounds: {fc_4w['lo95'].sum():,.0f} to {fc_4w['hi95'].sum():,.0f}; "
        f"daily avg: {fc_4w['pred'].mean():.1f})"
    )

    print("\n=== FORECAST VS ORDERS-PER-STORE-NIGHT BREAK-EVEN ===")
    print(be_df.to_string(index=False))

    fc_disp = fc_4w.copy()
    fc_disp["dt"] = fc_disp["dt"].dt.strftime("%Y-%m-%d")
    for col in ("pred", "lo80", "hi80", "lo95", "hi95"):
        fc_disp[col] = fc_disp[col].round(1)

    md_lines = [
        "# Bonus: 4-Week Night Demand Forecast",
        "",
        f"> **History caveat:** Only **{len(daily)} days (8 weeks)** of night history exist (`{daily['dt'].min().date()}` to `{daily['dt'].max().date()}`), including the early launch novelty spike in weeks 1–3. Treat long-horizon trend extrapolations cautiously.",
        "",
        "## 1. Time-Ordered Holdout Comparison",
        "",
        f"- Train: **{len(train)} days** (`{train['dt'].min().date()}` to `{train['dt'].max().date()}` — weeks 1–6).",
        f"- Holdout: **{len(holdout)} days** (`{holdout['dt'].min().date()}` to `{holdout['dt'].max().date()}` — weeks 7–8). Verified zero future leakage.",
        "",
        df_to_md(eval_df),
        "",
        f"**Selected model (lower holdout RMSE):** **{winner_name}**.",
        "",
        f"- Simple OLS trend on training weeks 1–6: **`{slope_train:+.2f}` orders/day per week** (pulled down by weeks 1–3 launch novelty).",
        "",
        "## 2. Forecast vs Orders-per-Store-Night Break-Even",
        "",
        f"- Total forecasted night orders (next 4 weeks: `2026-11-23` to `2026-12-20`): **`{fc_4w['pred'].sum():,.0f}`** (`{fc_4w['pred'].mean():.1f}` orders/day).",
        f"- Break-even at **INR 25 fee for everyone** (`INR {cbs_ctrl:.2f}` before store): **`{be_25:.2f}` orders/store-night**.",
        f"- Break-even at **current blended fee** (`INR {cbs_blended:.2f}` before store): **`{be_blended:.2f}` orders/store-night**.",
        "",
        df_to_md(be_df),
        "",
        "## 3. Daily 4-Week Forecast Table",
        "",
        df_to_md(fc_disp),
        "",
        "## 4. Limitations",
        "",
        "- Only 8 weeks of data exist — no holiday/seasonality history.",
        "- If Zippto ends the free night delivery waiver (Scenario (b)+(d)), forecasted volume should be adjusted downward using the experiment demand response range (`87.1%–100.0%` retention).",
        "",
    ]
    out_path = DOCS_DIR / "forecast.md"
    out_path.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"\nSaved: {out_path}")


if __name__ == "__main__":
    main()
