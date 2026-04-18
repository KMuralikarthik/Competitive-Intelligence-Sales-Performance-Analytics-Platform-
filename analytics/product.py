"""
analytics/product.py
────────────────────────────────────────────────────────────────────────────────
Product-level analytics:
  • Revenue mix (% share per product)
  • Gross margin analysis by SKU
  • Product performance matrix (revenue vs. margin scatter quadrant)
  • Period-level product trend
"""

from __future__ import annotations

import pandas as pd
import numpy as np


def product_revenue_mix(df: pd.DataFrame,
                         period: str | None = None) -> pd.DataFrame:
    """
    Revenue % share per product for our company.
    Optionally filter to a specific period (YYYY-MM).
    """
    self_df = df[df["is_self"] == 1] if "is_self" in df.columns else df.copy()
    if period:
        self_df = self_df[self_df["period"] == period]

    totals = (
        self_df.groupby("product", as_index=False)["revenue"].sum()
        .sort_values("revenue", ascending=False)
    )
    grand_total = totals["revenue"].sum()
    totals["share_pct"] = (totals["revenue"] / grand_total * 100).round(2)
    totals["revenue_M"]  = (totals["revenue"] / 1_000_000).round(3)
    return totals.reset_index(drop=True)


def margin_by_product(df: pd.DataFrame) -> pd.DataFrame:
    """
    Average gross margin % and total gross profit per product.
    """
    self_df = df[df["is_self"] == 1] if "is_self" in df.columns else df.copy()

    agg = self_df.groupby("product", as_index=False).agg(
        total_revenue    = ("revenue",      "sum"),
        total_cogs       = ("cost_of_goods","sum"),
        avg_margin_frac  = ("gross_margin", "mean"),
        total_units      = ("units_sold",   "sum"),
        avg_price        = ("avg_price",    "mean"),
    )
    agg["gross_profit"]     = agg["total_revenue"] - agg["total_cogs"]
    agg["avg_margin_pct"]   = (agg["avg_margin_frac"] * 100).round(2)
    agg.sort_values("total_revenue", ascending=False, inplace=True)
    return agg.reset_index(drop=True)


def product_performance_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """
    Build a 2-D performance matrix for scatter plot:
      x-axis = total revenue ($M)
      y-axis = avg gross margin (%)
    Also assigns a quadrant label:
      'Star'   → high revenue, high margin
      'Cash Cow' → high revenue, low margin
      'Question Mark' → low revenue, high margin
      'Dog'    → low revenue, low margin
    """
    perf = margin_by_product(df)
    rev_median    = perf["total_revenue"].median()
    margin_median = perf["avg_margin_pct"].median()

    def _quadrant(row):
        hi_rev    = row["total_revenue"] >= rev_median
        hi_margin = row["avg_margin_pct"] >= margin_median
        if hi_rev and hi_margin:   return "Star"
        if hi_rev:                 return "Cash Cow"
        if hi_margin:              return "Question Mark"
        return "Dog"

    perf["quadrant"] = perf.apply(_quadrant, axis=1)
    perf["revenue_M"] = (perf["total_revenue"] / 1_000_000).round(3)
    return perf


def product_revenue_trend(df: pd.DataFrame) -> pd.DataFrame:
    """
    Monthly revenue trend by product (self only).
    Useful for stacked/multi-line charts.
    """
    self_df = df[df["is_self"] == 1] if "is_self" in df.columns else df.copy()
    pivot = (
        self_df.groupby(["period", "product"])["revenue"].sum()
        .reset_index()
        .sort_values("period")
    )
    pivot["period_dt"] = pd.to_datetime(pivot["period"] + "-01")
    return pivot


def top_products_by_region(df: pd.DataFrame, top_n: int = 3) -> pd.DataFrame:
    """
    Identify top-N products per region by total revenue.
    """
    self_df = df[df["is_self"] == 1] if "is_self" in df.columns else df.copy()
    agg = (
        self_df.groupby(["region", "product"], as_index=False)["revenue"].sum()
        .sort_values(["region", "revenue"], ascending=[True, False])
    )
    return (
        agg.groupby("region")
        .head(top_n)
        .reset_index(drop=True)
    )
