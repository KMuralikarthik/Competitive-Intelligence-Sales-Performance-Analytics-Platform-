"""
analytics/competitive.py
────────────────────────────────────────────────────────────────────────────────
Competitive intelligence analytics:
  • Market share trends over time (for all companies)
  • Price positioning relative to market average
  • Win-rate analysis vs. each competitor
  • Multi-dimension competitor scoring for radar chart
"""

from __future__ import annotations

import pandas as pd
import numpy as np


def market_share_trend(df_intel: pd.DataFrame) -> pd.DataFrame:
    """
    Return market share % over time for all companies.
    Sorted by period then company.
    """
    df = df_intel.copy().sort_values(["period", "company"])
    df["period_dt"] = pd.to_datetime(df["period"] + "-01")
    return df[["period", "period_dt", "company", "is_self", "market_share"]]


def market_share_summary(df_intel: pd.DataFrame) -> pd.DataFrame:
    """
    Latest-period market share snapshot with delta from 12 months ago.
    """
    df = df_intel.sort_values("period")
    latest_period = df["period"].max()

    # ~12 months ago
    latest_dt = pd.to_datetime(latest_period + "-01")
    prior_dt  = latest_dt - pd.DateOffset(months=12)
    prior_period = prior_dt.strftime("%Y-%m")

    latest = df[df["period"] == latest_period][["company", "market_share"]].rename(
        columns={"market_share": "share_now"}
    )
    prior  = df[df["period"] == prior_period][["company", "market_share"]].rename(
        columns={"market_share": "share_prior"}
    )
    summary = latest.merge(prior, on="company", how="left")
    summary["share_delta"] = (summary["share_now"] - summary["share_prior"]).round(2)
    summary.sort_values("share_now", ascending=False, inplace=True)
    return summary.reset_index(drop=True)


def price_positioning(df_intel: pd.DataFrame) -> pd.DataFrame:
    """
    Average price index vs. competitors.
    price_index > 1 means premium; < 1 means discount positioning.
    """
    return (
        df_intel.groupby("company", as_index=False)
        .agg(
            avg_price_index = ("avg_price_index", "mean"),
            latest_period   = ("period",          "max"),
        )
        .sort_values("avg_price_index", ascending=False)
        .reset_index(drop=True)
    )


def win_rate_analysis(df_intel: pd.DataFrame) -> pd.DataFrame:
    """
    Average win rate (% deals won) by opponent company.
    Excludes self.
    """
    competitors = df_intel[df_intel["is_self"] == 0].copy()
    return (
        competitors.groupby("company", as_index=False)
        .agg(avg_win_rate = ("win_rate", "mean"))
        .sort_values("avg_win_rate", ascending=False)
        .reset_index(drop=True)
    )


def competitor_radar_data(df_intel: pd.DataFrame) -> pd.DataFrame:
    """
    Build a normalised (0–1) multi-dimension scoring table per company
    for radar / spider chart visualisation.

    Dimensions: market_share, avg_price_index, product_rating,
                win_rate, nps_score.
    """
    agg = df_intel.groupby("company", as_index=False).agg(
        market_share    = ("market_share",    "mean"),
        price_index     = ("avg_price_index", "mean"),
        product_rating  = ("product_rating",  "mean"),
        win_rate        = ("win_rate",         "mean"),
        nps_score       = ("nps_score",        "mean"),
    )

    # Min-max normalise each dimension to [0, 1]
    dims = ["market_share", "price_index", "product_rating", "win_rate", "nps_score"]
    for d in dims:
        col_min = agg[d].min()
        col_max = agg[d].max()
        rng = col_max - col_min
        if rng > 0:
            agg[f"{d}_norm"] = (agg[d] - col_min) / rng
        else:
            agg[f"{d}_norm"] = 0.5

    return agg


def competitive_summary_table(df_intel: pd.DataFrame) -> pd.DataFrame:
    """
    Concise summary table combining key competitive metrics.
    """
    agg = df_intel.groupby(["company", "is_self"], as_index=False).agg(
        avg_market_share  = ("market_share",    "mean"),
        avg_price_index   = ("avg_price_index", "mean"),
        avg_rating        = ("product_rating",  "mean"),
        avg_nps           = ("nps_score",        "mean"),
        avg_win_rate      = ("win_rate",          "mean"),
    )
    agg["avg_market_share"] = agg["avg_market_share"].round(2)
    agg["avg_price_index"]  = agg["avg_price_index"].round(3)
    agg["avg_rating"]       = agg["avg_rating"].round(2)
    agg["avg_nps"]          = agg["avg_nps"].round(1)
    agg["avg_win_rate"]     = agg["avg_win_rate"].round(1)
    return agg.sort_values("avg_market_share", ascending=False).reset_index(drop=True)
