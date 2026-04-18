"""
analytics/revenue.py
────────────────────────────────────────────────────────────────────────────────
Revenue trend analysis:
  • Monthly revenue totals with running totals
  • MoM and YoY growth rates
  • Linear regression revenue forecast
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def monthly_revenue_trend(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate total revenue for our company by period and compute:
      - mom_growth  (%)
      - cumulative_revenue
    Returns DataFrame sorted by period.
    """
    self_df = df[df["is_self"] == 1].copy() if "is_self" in df.columns else df.copy()

    trend = (
        self_df.groupby("period", as_index=False)["revenue"].sum()
        .sort_values("period")
        .reset_index(drop=True)
    )
    trend["period_dt"]          = pd.to_datetime(trend["period"] + "-01")
    trend["mom_growth"]         = trend["revenue"].pct_change(1) * 100
    trend["cumulative_revenue"] = trend["revenue"].cumsum()

    return trend


def yoy_growth_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute year-over-year revenue growth by building a year × month pivot
    then computing pct_change(axis=1).
    Returns a tidy DataFrame with columns: period, year, month, revenue, yoy_growth.
    """
    trend = monthly_revenue_trend(df)
    trend["year"]  = trend["period_dt"].dt.year
    trend["month"] = trend["period_dt"].dt.month

    pivot = trend.pivot(index="month", columns="year", values="revenue")
    years = sorted(pivot.columns)
    for i in range(1, len(years)):
        col = years[i]
        prev = years[i - 1]
        pivot[f"yoy_{col}"] = (pivot[col] - pivot[prev]) / pivot[prev] * 100

    # Melt back to tidy
    yoy_cols = [c for c in pivot.columns if str(c).startswith("yoy_")]
    melted_rows = []
    for col in yoy_cols:
        year = int(col.replace("yoy_", ""))
        for month, val in pivot[col].items():
            melted_rows.append({
                "year": year, "month": month,
                "yoy_growth": round(val, 2) if pd.notna(val) else None,
            })
    yoy_df = pd.DataFrame(melted_rows)

    # Merge back with actual revenues
    merged = trend.merge(yoy_df, on=["year", "month"], how="left")
    return merged.sort_values("period").reset_index(drop=True)


def revenue_forecast(df: pd.DataFrame, periods_ahead: int = 6) -> pd.DataFrame:
    """
    Fit a simple OLS linear trend on monthly total revenue and extrapolate
    `periods_ahead` months into the future.
    Returns a DataFrame with period, revenue (actual or None), forecast, lower_ci, upper_ci.
    """
    trend = monthly_revenue_trend(df).dropna(subset=["revenue"])
    x = np.arange(len(trend))
    y = trend["revenue"].values

    slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
    
    # If regression failed (e.g. constant value or single point), use simple copy
    if np.isnan(slope) or np.isnan(intercept):
        slope, intercept, std_err = 0, y[0] if len(y) > 0 else 0, 0

    # Actuals
    trend["forecast"]   = intercept + slope * x
    trend["is_forecast"] = False
    trend["residual_se"] = std_err

    # Future periods
    last_period_dt = trend["period_dt"].max()
    future_rows = []
    
    # Only forecast if we have a valid last date and at least 2 points
    if pd.notna(last_period_dt) and len(trend) >= 2:
        for i in range(1, periods_ahead + 1):
            idx  = len(x) + i - 1
            frev = intercept + slope * idx
            conf = std_err * 1.96 * np.sqrt(i)
            next_dt = last_period_dt + pd.DateOffset(months=i)
            future_rows.append({
                "period":     next_dt.strftime("%Y-%m"),
                "period_dt":  next_dt,
                "revenue":    None,
                "mom_growth": None,
                "cumulative_revenue": None,
                "forecast":   round(frev, 2),
                "lower_ci":   round(frev - conf, 2),
                "upper_ci":   round(frev + conf, 2),
                "is_forecast": True,
            })

    trend["lower_ci"] = trend["forecast"] - std_err * 1.96
    trend["upper_ci"] = trend["forecast"] + std_err * 1.96

    if future_rows:
        return pd.concat([trend, pd.DataFrame(future_rows)], ignore_index=True).sort_values("period_dt")
    return trend


def quarterly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Summarise revenue by quarter and compute QoQ growth.
    """
    trend = monthly_revenue_trend(df)
    trend["quarter"] = trend["period_dt"].dt.to_period("Q").astype(str)
    q_summary = (
        trend.groupby("quarter", as_index=False)["revenue"].sum()
        .sort_values("quarter")
    )
    q_summary["qoq_growth"] = q_summary["revenue"].pct_change(1) * 100
    return q_summary
