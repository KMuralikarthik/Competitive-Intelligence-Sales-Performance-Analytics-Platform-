"""
etl/loader.py
────────────────────────────────────────────────────────────────────────────────
Writes cleaned and aggregated KPI data back to the monthly_kpi_snapshots table.
Uses UPSERT (INSERT OR REPLACE in SQLite) so re-runs are idempotent.
"""

from __future__ import annotations

import sys
import os

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.db_config import get_connection


def _get_region_id_map(conn) -> dict[str, int]:
    """Return {region_name: region_id} from the regions table."""
    cur = conn.cursor()
    cur.execute("SELECT region_id, name FROM regions")
    return {row[1]: row[0] for row in cur.fetchall()}


def upsert_kpi_snapshots(df: pd.DataFrame) -> int:
    """
    Upsert rows from the DataFrame (output of transformer.build_monthly_kpis)
    into monthly_kpi_snapshots.

    Returns the number of rows written.
    """
    conn = get_connection()
    region_map = _get_region_id_map(conn)
    cur = conn.cursor()

    rows_written = 0
    for _, row in df.iterrows():
        region_id = region_map.get(row.get("region"))

        cur.execute(
            """INSERT OR REPLACE INTO monthly_kpi_snapshots
               (period, region_id, total_revenue, total_units,
                avg_gross_margin, mom_growth, yoy_growth,
                market_share, top_product)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                row.get("period"),
                region_id,
                row.get("total_revenue"),
                row.get("total_units"),
                row.get("avg_gross_margin"),
                row.get("mom_growth"),
                row.get("yoy_growth"),
                row.get("market_share"),
                row.get("top_product"),
            ),
        )
        rows_written += 1

    conn.commit()
    conn.close()
    print(f"  [+] Upserted {rows_written:,} KPI snapshot rows")
    return rows_written


def clear_snapshots(period: str | None = None) -> None:
    """
    Delete KPI snapshots.
    If period is supplied, delete only that month; otherwise delete all.
    """
    conn = get_connection()
    cur = conn.cursor()
    if period:
        cur.execute("DELETE FROM monthly_kpi_snapshots WHERE period = ?", (period,))
        print(f"  [+] Cleared KPI snapshots for {period}")
    else:
        cur.execute("DELETE FROM monthly_kpi_snapshots")
        print("  [+] Cleared all KPI snapshots")
    conn.commit()
    conn.close()
