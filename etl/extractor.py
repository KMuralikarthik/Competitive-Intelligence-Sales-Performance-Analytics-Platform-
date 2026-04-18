"""
etl/extractor.py
────────────────────────────────────────────────────────────────────────────────
Pulls raw tables from the database and returns them as pandas DataFrames.
All queries are parameterized to prevent SQL injection and to support
flexible period filtering.
"""

from __future__ import annotations

import sys
import os
from typing import Optional

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.db_config import get_connection


# ── Helper ─────────────────────────────────────────────────────────────────────

def _query(sql: str, params: tuple = ()) -> pd.DataFrame:
    """Execute a SELECT query and return the result as a DataFrame."""
    conn = get_connection()
    try:
        df = pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()
    return df


# ── Public extraction functions ────────────────────────────────────────────────

def get_transactions(
    period_from: str = "2022-01",
    period_to:   str = "2024-12",
    company_is_self: Optional[bool] = None,
) -> pd.DataFrame:
    """
    Return sales_transactions joined with dimension tables.
    Optionally filter to only our company (company_is_self=True)
    or only competitors (company_is_self=False).
    """
    self_filter = ""
    params = [period_from, period_to]
    if company_is_self is True:
        self_filter = "AND c.is_self = 1"
    elif company_is_self is False:
        self_filter = "AND c.is_self = 0"

    sql = f"""
        SELECT
            st.transaction_id,
            c.name          AS company,
            c.is_self,
            p.name          AS product,
            p.category,
            r.name          AS region,
            r.code          AS region_code,
            st.period,
            st.revenue,
            st.units_sold,
            st.avg_price,
            st.cost_of_goods,
            st.gross_margin
        FROM sales_transactions st
        JOIN companies c ON c.company_id = st.company_id
        JOIN products  p ON p.product_id = st.product_id
        JOIN regions   r ON r.region_id  = st.region_id
        WHERE st.period BETWEEN ? AND ?
        {self_filter}
        ORDER BY st.period, c.name, p.name, r.code
    """
    return _query(sql, tuple(params))


def get_market_data(
    period_from: str = "2022-01",
    period_to:   str = "2024-12",
) -> pd.DataFrame:
    """Return market_data joined with regions."""
    sql = """
        SELECT
            md.period,
            r.name  AS region,
            r.code  AS region_code,
            md.tam,
            md.sam,
            md.som,
            md.growth_rate
        FROM market_data md
        JOIN regions r ON r.region_id = md.region_id
        WHERE md.period BETWEEN ? AND ?
        ORDER BY md.period, r.code
    """
    return _query(sql, (period_from, period_to))


def get_competitive_intel(
    period_from: str = "2022-01",
    period_to:   str = "2024-12",
) -> pd.DataFrame:
    """Return competitive_intel joined with company names."""
    sql = """
        SELECT
            ci.period,
            c.name      AS company,
            c.is_self,
            ci.market_share,
            ci.avg_price_index,
            ci.product_rating,
            ci.win_rate,
            ci.nps_score
        FROM competitive_intel ci
        JOIN companies c ON c.company_id = ci.company_id
        WHERE ci.period BETWEEN ? AND ?
        ORDER BY ci.period, c.name
    """
    return _query(sql, (period_from, period_to))


def get_kpi_snapshots(
    period_from: str = "2022-01",
    period_to:   str = "2024-12",
) -> pd.DataFrame:
    """Return pre-aggregated monthly KPI snapshots."""
    sql = """
        SELECT
            ks.period,
            COALESCE(r.name, 'All Regions') AS region,
            ks.total_revenue,
            ks.total_units,
            ks.avg_gross_margin,
            ks.mom_growth,
            ks.yoy_growth,
            ks.market_share,
            ks.top_product,
            ks.created_at
        FROM monthly_kpi_snapshots ks
        LEFT JOIN regions r ON r.region_id = ks.region_id
        WHERE ks.period BETWEEN ? AND ?
        ORDER BY ks.period, region
    """
    return _query(sql, (period_from, period_to))


def get_company_list() -> pd.DataFrame:
    """Return all companies."""
    return _query("SELECT * FROM companies ORDER BY is_self DESC, name")


def get_product_list() -> pd.DataFrame:
    """Return all products."""
    return _query("SELECT * FROM products ORDER BY name")
