"""
etl/transformer.py
────────────────────────────────────────────────────────────────────────────────
Cleans raw DataFrames, detects outliers, and engineers derived metrics
(MoM growth, YoY growth, profit margin, market share %) ready for analytics
and visualisation modules.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


# ── 1. Cleaning ────────────────────────────────────────────────────────────────

def clean_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """
    • Drop exact duplicates
    • Fill / impute missing numerics
    • Clip negative revenues to 0
    • Parse period into datetime
    • Add year / month integer columns
    """
    df = df.copy()
    df.drop_duplicates(inplace=True)

    num_cols = ["revenue", "units_sold", "avg_price", "cost_of_goods", "gross_margin"]
    for col in num_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Clip nonsensical values
    df["revenue"]      = df["revenue"].clip(lower=0)
    df["units_sold"]   = df["units_sold"].clip(lower=0)
    df["gross_margin"] = df["gross_margin"].clip(lower=0, upper=1)

    # Fill remaining NaNs with column median
    for col in num_cols:
        if col in df.columns:
            df[col].fillna(df[col].median(), inplace=True)

    # Temporal columns
    df["period_dt"] = pd.to_datetime(df["period"] + "-01")
    df["year"]      = df["period_dt"].dt.year
    df["month"]     = df["period_dt"].dt.month

    return df


def clean_market_data(df: pd.DataFrame) -> pd.DataFrame:
    """Validate TAM ≥ SAM ≥ SOM and parse periods."""
    df = df.copy()
    df["period_dt"] = pd.to_datetime(df["period"] + "-01")
    df["year"]      = df["period_dt"].dt.year
    df["month"]     = df["period_dt"].dt.month

    # Enforce hierarchy
    df["sam"] = df[["tam", "sam"]].min(axis=1)
    df["som"] = df[["sam", "som"]].min(axis=1)

    df["growth_rate"] = df["growth_rate"].clip(lower=-50, upper=100)
    return df


def clean_competitive_intel(df: pd.DataFrame) -> pd.DataFrame:
    """Parse periods, clip market share, normalise price index."""
    df = df.copy()
    df["period_dt"]   = pd.to_datetime(df["period"] + "-01")
    df["year"]        = df["period_dt"].dt.year
    df["month"]       = df["period_dt"].dt.month
    df["market_share"] = df["market_share"].clip(lower=0, upper=100)
    df["win_rate"]     = df["win_rate"].clip(lower=0, upper=100)
    df["nps_score"]    = df["nps_score"].clip(lower=-100, upper=100)
    return df


# ── 2. Outlier detection ───────────────────────────────────────────────────────

def flag_outliers(df: pd.DataFrame,
                  column: str = "revenue",
                  method: str = "iqr",
                  z_threshold: float = 3.0) -> pd.DataFrame:
    """
    Mark rows where `column` is a statistical outlier.
    method: 'iqr' (Tukey fence) | 'zscore'
    Returns df with new boolean column `is_outlier`.
    """
    df = df.copy()
    x = df[column].dropna()

    if method == "iqr":
        q1, q3 = x.quantile(0.25), x.quantile(0.75)
        iqr = q3 - q1
        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        df["is_outlier"] = ~df[column].between(lo, hi)
    else:
        zscores = np.abs(stats.zscore(x))
        df["is_outlier"] = False
        df.loc[x.index, "is_outlier"] = zscores > z_threshold

    return df


# ── 3. Derived metrics ────────────────────────────────────────────────────────

def compute_growth_rates(df: pd.DataFrame,
                          group_by: list[str] | None = None,
                          value_col: str = "revenue") -> pd.DataFrame:
    """
    Compute Month-over-Month (MoM) and Year-over-Year (YoY) growth rates.
    Groups by `group_by` columns before computing pct_change.
    """
    df = df.copy().sort_values("period_dt")

    if group_by:
        grp = df.groupby(group_by)
        df["mom_growth"] = grp[value_col].pct_change(1)   * 100
        df["yoy_growth"] = grp[value_col].pct_change(12)  * 100
    else:
        df["mom_growth"] = df[value_col].pct_change(1)    * 100
        df["yoy_growth"] = df[value_col].pct_change(12)   * 100

    return df


def compute_profit_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Add gross_profit and gross_margin_pct columns."""
    df = df.copy()
    df["gross_profit"]     = df["revenue"] - df["cost_of_goods"]
    df["gross_margin_pct"] = (df["gross_profit"] / df["revenue"] * 100).round(2)
    return df


def compute_market_share_pct(df_sales: pd.DataFrame,
                              df_market: pd.DataFrame) -> pd.DataFrame:
    """
    Compute our revenue as a % of SAM for each period × region.
    Merges sales (self only) with market_data on period + region.
    """
    self_sales = (
        df_sales[df_sales["is_self"] == 1]
        .groupby(["period", "region"], as_index=False)["revenue"]
        .sum()
    )
    market_agg = df_market.groupby(["period", "region"], as_index=False)["sam"].mean()
    merged = self_sales.merge(market_agg, on=["period", "region"], how="left")
    # SAM is in $M; revenue is in $ → convert SAM to $
    merged["market_share_pct"] = (merged["revenue"] / (merged["sam"] * 1_000_000) * 100).round(3)
    return merged


# ── 4. Master aggregation ─────────────────────────────────────────────────────

def build_monthly_kpis(df_sales: pd.DataFrame,
                        df_market: pd.DataFrame,
                        df_intel: pd.DataFrame) -> pd.DataFrame:
    """
    Create a region-level monthly KPI summary DataFrame ready for the loader.
    Columns: period, region, total_revenue, total_units, avg_gross_margin,
             mom_growth, yoy_growth, market_share, top_product
    """
    self_tx = df_sales[df_sales["is_self"] == 1].copy()

    # Aggregate by period + region
    agg = (
        self_tx.groupby(["period", "region"], as_index=False)
        .agg(
            total_revenue    = ("revenue",      "sum"),
            total_units      = ("units_sold",   "sum"),
            avg_gross_margin = ("gross_margin", "mean"),
        )
    )

    # Top product per period + region
    top_prod = (
        self_tx.groupby(["period", "region", "product"], as_index=False)["revenue"].sum()
        .sort_values("revenue", ascending=False)
        .groupby(["period", "region"], as_index=False)
        .first()[["period", "region", "product"]]
        .rename(columns={"product": "top_product"})
    )
    agg = agg.merge(top_prod, on=["period", "region"], how="left")

    # Growth rates
    agg["period_dt"] = pd.to_datetime(agg["period"] + "-01")
    agg.sort_values(["region", "period_dt"], inplace=True)
    agg["mom_growth"] = (
        agg.groupby("region")["total_revenue"].pct_change(1) * 100
    ).round(2)
    agg["yoy_growth"] = (
        agg.groupby("region")["total_revenue"].pct_change(12) * 100
    ).round(2)

    # Market share (from intel)
    our_share = (
        df_intel[df_intel["is_self"] == 1][["period", "market_share"]]
        .rename(columns={"market_share": "mkt_share_intel"})
    )
    agg = agg.merge(our_share, on="period", how="left")
    agg.rename(columns={"mkt_share_intel": "market_share"}, inplace=True)

    # Round revenue
    agg["total_revenue"]    = agg["total_revenue"].round(2)
    agg["avg_gross_margin"] = (agg["avg_gross_margin"] * 100).round(2)

    return agg.drop(columns=["period_dt"])
