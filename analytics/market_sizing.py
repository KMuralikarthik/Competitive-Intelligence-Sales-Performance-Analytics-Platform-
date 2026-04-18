"""
analytics/market_sizing.py
────────────────────────────────────────────────────────────────────────────────
Market sizing and growth opportunity analytics:
  • TAM / SAM / SOM breakdown (latest + trend)
  • Addressable growth opportunity by region
  • Penetration rate (SOM / SAM) over time
  • Market growth forecast
"""

from __future__ import annotations

import pandas as pd
import numpy as np
from scipy import stats


def tam_sam_som_snapshot(df_market: pd.DataFrame,
                          period: str | None = None) -> pd.DataFrame:
    """
    Return average TAM / SAM / SOM across all regions for the given period.
    If period is None, uses the latest available period.
    """
    df = df_market.copy()
    if period is None:
        period = df["period"].max()
    snap = df[df["period"] == period]
    summary = snap[["region", "tam", "sam", "som", "growth_rate"]].copy()
    summary["sam_pct_of_tam"] = (summary["sam"] / summary["tam"] * 100).round(2)
    summary["som_pct_of_sam"] = (summary["som"] / summary["sam"] * 100).round(2)
    summary["som_pct_of_tam"] = (summary["som"] / summary["tam"] * 100).round(2)
    return summary.reset_index(drop=True)


def market_growth_trend(df_market: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate total TAM, SAM, SOM across all regions by period.
    Returns a tidy DataFrame suitable for area chart visualisation.
    """
    trend = (
        df_market.groupby("period", as_index=False)
        .agg(total_tam=("tam","sum"),
             total_sam=("sam","sum"),
             total_som=("som","sum"),
             avg_growth=("growth_rate","mean"))
        .sort_values("period")
        .reset_index(drop=True)
    )
    trend["period_dt"] = pd.to_datetime(trend["period"] + "-01")
    trend["mom_tam_growth"] = trend["total_tam"].pct_change(1) * 100
    return trend


def penetration_rate_trend(df_market: pd.DataFrame,
                            df_sales:  pd.DataFrame) -> pd.DataFrame:
    """
    Compute our market penetration rate = our_revenue / (SAM in dollars).
    Returns period, our_revenue, total_sam_$, penetration_pct.
    """
    self_df = df_sales[df_sales["is_self"] == 1] if "is_self" in df_sales.columns \
              else df_sales.copy()
    our_rev = (
        self_df.groupby("period", as_index=False)["revenue"].sum()
        .rename(columns={"revenue": "our_revenue"})
    )
    sam_agg = (
        df_market.groupby("period", as_index=False)["sam"].sum()
        .rename(columns={"sam": "total_sam_M"})
    )
    merged = our_rev.merge(sam_agg, on="period", how="inner")
    merged["total_sam_dollars"] = merged["total_sam_M"] * 1_000_000
    merged["penetration_pct"]   = (
        merged["our_revenue"] / merged["total_sam_dollars"] * 100
    ).round(4)
    return merged.sort_values("period")


def growth_opportunity_by_region(df_market: pd.DataFrame,
                                  df_sales:   pd.DataFrame) -> pd.DataFrame:
    """
    For each region: current SOM (captured) vs. SAM (addressable).
    'Untapped' = SAM - SOM (in $M).  Higher untapped = bigger opportunity.
    """
    snap = df_market[df_market["period"] == df_market["period"].max()].copy()

    # Our actual revenue in the latest period per region ($M)
    self_df = df_sales[df_sales["is_self"] == 1] if "is_self" in df_sales.columns \
              else df_sales.copy()
    latest_sales = df_sales["period"].max()
    our_rev = (
        self_df[self_df["period"] == latest_sales]
        .groupby("region", as_index=False)["revenue"].sum()
    )
    our_rev["our_rev_M"] = our_rev["revenue"] / 1_000_000

    merged = snap.merge(our_rev[["region","our_rev_M"]], on="region", how="left")
    merged["untapped_M"]       = (merged["sam"] - merged["som"]).round(1)
    merged["our_rev_M"]        = merged["our_rev_M"].fillna(0).round(3)
    merged["opportunity_score"] = (
        merged["untapped_M"] * merged["growth_rate"] / 100
    ).round(2)
    return merged.sort_values("opportunity_score", ascending=False).reset_index(drop=True)
