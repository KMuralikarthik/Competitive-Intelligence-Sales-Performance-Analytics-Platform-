"""
analytics/regional.py
────────────────────────────────────────────────────────────────────────────────
Regional performance analysis:
  • Revenue by region over time
  • Regional CAGR computation
  • Top / bottom performer identification
  • Pivot matrix (regions × months) for heatmap visualisation
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def revenue_by_region(df: pd.DataFrame,
                      period_from: str = "2022-01",
                      period_to:   str = "2024-12") -> pd.DataFrame:
    """
    Aggregate total revenue (self only) by region × period.
    Returns tidy DataFrame: period, region, revenue, mom_growth.
    """
    self_df = df[df["is_self"] == 1] if "is_self" in df.columns else df
    mask = (self_df["period"] >= period_from) & (self_df["period"] <= period_to)
    filtered = self_df[mask].copy()

    agg = (
        filtered.groupby(["period", "region"], as_index=False)["revenue"].sum()
        .sort_values(["region", "period"])
    )
    agg["period_dt"] = pd.to_datetime(agg["period"] + "-01")
    agg["mom_growth"] = (
        agg.groupby("region")["revenue"].pct_change(1) * 100
    ).round(2)
    return agg


def regional_heatmap_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """
    Build a pivot table (region × period) of revenue for seaborn heatmap.
    Values are revenue in $K for readability.
    """
    rbr = revenue_by_region(df)
    pivot = rbr.pivot(index="region", columns="period", values="revenue")
    # Convert to $K
    return (pivot / 1_000).round(1)


def regional_cagr(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute Compound Annual Growth Rate per region over the full date range.
    Returns: region, start_revenue, end_revenue, n_years, cagr_pct.
    """
    rbr = revenue_by_region(df).sort_values(["region", "period"])

    first = rbr.groupby("region").first().reset_index()[["region", "period", "revenue"]]
    last  = rbr.groupby("region").last().reset_index()[["region", "period", "revenue"]]
    first.rename(columns={"revenue": "start_rev", "period": "start_period"}, inplace=True)
    last.rename( columns={"revenue": "end_rev",   "period": "end_period"},   inplace=True)

    merged = first.merge(last, on="region")
    merged["n_months"] = merged.apply(
        lambda r: (pd.to_datetime(r["end_period"] + "-01") -
                   pd.to_datetime(r["start_period"] + "-01")).days / 30.44,
        axis=1,
    )
    merged["n_years"] = merged["n_months"] / 12
    merged["cagr_pct"] = (
        (merged["end_rev"] / merged["start_rev"]) ** (1 / merged["n_years"]) - 1
    ) * 100
    merged["cagr_pct"] = merged["cagr_pct"].round(2)
    return merged[["region", "start_rev", "end_rev", "n_years", "cagr_pct"]]


def top_bottom_regions(df: pd.DataFrame,
                        n: int = 2,
                        metric: str = "total_revenue") -> dict:
    """
    Identify top-n and bottom-n regions by total revenue (or other metric).
    Returns dict with keys 'top' and 'bottom'.
    """
    self_df = df[df["is_self"] == 1] if "is_self" in df.columns else df
    ranked = (
        self_df.groupby("region", as_index=False)["revenue"].sum()
        .sort_values("revenue", ascending=False)
        .rename(columns={"revenue": "total_revenue"})
    )
    return {
        "top":    ranked.head(n).reset_index(drop=True),
        "bottom": ranked.tail(n).reset_index(drop=True),
    }


def regional_revenue_share(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute each region's % share of total company revenue.
    """
    self_df = df[df["is_self"] == 1] if "is_self" in df.columns else df
    totals = self_df.groupby("region", as_index=False)["revenue"].sum()
    grand_total = totals["revenue"].sum()
    totals["share_pct"] = (totals["revenue"] / grand_total * 100).round(2)
    return totals.sort_values("revenue", ascending=False)
