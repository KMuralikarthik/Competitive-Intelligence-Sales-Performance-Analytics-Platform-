"""
database/seed.py
────────────────────────────────────────────────────────────────────────────────
Generates and inserts 3 years (2022-01 → 2024-12) of realistic synthetic data:

  • 5 companies  (1 = NovaTech Systems / our firm; 4 competitors)
  • 5 products   across 3 categories
  • 4 regions    (NA, EMEA, APAC, LATAM)
  • 36 monthly   sales_transactions per company/product/region combo
  • 36 monthly   competitive_intel rows per competitor
  • 144 monthly  market_data rows (4 regions × 36 months)

Seasonal patterns, YoY growth, regional weighting, and random noise are all
baked in to produce a dataset that yields convincing charts.

Usage:
    python -m database.seed          # run from project root
"""

from __future__ import annotations

import os
import sys
import random
import sqlite3
from datetime import date, timedelta
from typing import List, Tuple

import numpy as np

# ── Path setup ────────────────────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.db_config import get_connection, SQLITE_DB_PATH, ENGINE

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")

# ── Deterministic seed for reproducibility ───────────────────────────────────
random.seed(42)
np.random.seed(42)

# ── Reference data ────────────────────────────────────────────────────────────
COMPANIES = [
    # (name, is_self, founded, hq, industry)
    ("NovaTech Systems",    1, 2015, "San Francisco, CA", "Enterprise Software"),
    ("AlphaEdge Corp",      0, 2012, "New York, NY",      "Enterprise Software"),
    ("BluePeak Solutions",  0, 2011, "London, UK",         "Cloud Infrastructure"),
    ("Vertex Dynamics",     0, 2017, "Singapore",          "Analytics & AI"),
    ("Meridian Tech",       0, 2009, "Austin, TX",         "Enterprise Software"),
]

PRODUCTS = [
    # (name, category, launch_year, unit_cost)
    ("CloudSync Pro",          "Cloud Infrastructure", 2019, 120.0),
    ("DataVault Enterprise",   "Data Management",      2018, 210.0),
    ("SecureShield Suite",     "Cybersecurity",        2020, 175.0),
    ("AnalyticsHub",           "Analytics & AI",       2021,  95.0),
    ("MarketPulse",            "Analytics & AI",       2022,  80.0),
]

REGIONS = [
    # (name, code, revenue_weight)
    ("North America", "NA",   0.40),
    ("Europe Middle East Africa", "EMEA", 0.28),
    ("Asia Pacific",  "APAC", 0.22),
    ("Latin America", "LATAM",0.10),
]

# Monthly seasonal index (Jan=0 … Dec=11)
SEASONAL = np.array([0.80, 0.82, 0.90, 0.92, 0.95, 0.97,
                     0.95, 0.93, 1.00, 1.05, 1.15, 1.30])

# YoY revenue growth by company (annualised)
COMPANY_GROWTH = {
    "NovaTech Systems":   0.18,   # our company — strong growth
    "AlphaEdge Corp":     0.08,
    "BluePeak Solutions": 0.11,
    "Vertex Dynamics":    0.20,
    "Meridian Tech":      0.04,
}

# Base monthly revenue by company & region (2022 baseline, $K)
BASE_REVENUE = {
    "NovaTech Systems":   750,
    "AlphaEdge Corp":     620,
    "BluePeak Solutions": 480,
    "Vertex Dynamics":    310,
    "Meridian Tech":      540,
}

# Product revenue weighting within a company
PRODUCT_WEIGHTS = [0.30, 0.25, 0.20, 0.15, 0.10]   # sums to 1.0

# Competitor market-share 2022-01 starting values (%, sums ~100)
MARKET_SHARE_START = {
    "NovaTech Systems":   18.5,
    "AlphaEdge Corp":     22.0,
    "BluePeak Solutions": 16.0,
    "Vertex Dynamics":     9.0,
    "Meridian Tech":      14.5,
    # rest = fragmented market
}

# Gross margin by product (as a fraction)
GROSS_MARGIN = {
    "CloudSync Pro":        0.68,
    "DataVault Enterprise": 0.72,
    "SecureShield Suite":   0.74,
    "AnalyticsHub":         0.66,
    "MarketPulse":          0.62,
}


def _periods() -> List[str]:
    """Return list of YYYY-MM strings from 2022-01 to 2024-12."""
    months = []
    d = date(2022, 1, 1)
    while d <= date(2024, 12, 1):
        months.append(d.strftime("%Y-%m"))
        # advance one month
        if d.month == 12:
            d = date(d.year + 1, 1, 1)
        else:
            d = date(d.year, d.month + 1, 1)
    return months


def _apply_schema(conn) -> None:
    """Execute schema.sql against the connection."""
    with open(SCHEMA_PATH, "r") as f:
        sql = f.read()
    # SQLite executescript handles multiple statements
    if ENGINE == "sqlite":
        conn.executescript(sql)
    else:
        cursor = conn.cursor()
        for stmt in sql.split(";"):
            stmt = stmt.strip()
            if stmt:
                cursor.execute(stmt)
        conn.commit()


def _insert_companies(conn) -> dict:
    """Insert companies; return {name: id}."""
    cur = conn.cursor()
    ids = {}
    for name, is_self, founded, hq, industry in COMPANIES:
        cur.execute(
            """INSERT OR IGNORE INTO companies
               (name, is_self, founded_year, headquarters, industry)
               VALUES (?, ?, ?, ?, ?)""",
            (name, is_self, founded, hq, industry),
        )
        cur.execute("SELECT company_id FROM companies WHERE name = ?", (name,))
        ids[name] = cur.fetchone()[0]
    conn.commit()
    return ids


def _insert_products(conn) -> dict:
    """Insert products; return {name: id}."""
    cur = conn.cursor()
    ids = {}
    for name, category, launch_year, unit_cost in PRODUCTS:
        cur.execute(
            """INSERT OR IGNORE INTO products
               (name, category, launch_year, unit_cost)
               VALUES (?, ?, ?, ?)""",
            (name, category, launch_year, unit_cost),
        )
        cur.execute("SELECT product_id FROM products WHERE name = ?", (name,))
        ids[name] = cur.fetchone()[0]
    conn.commit()
    return ids


def _insert_regions(conn) -> Tuple[dict, dict]:
    """Insert regions; return ({name: id}, {name: weight})."""
    cur = conn.cursor()
    ids, weights = {}, {}
    for name, code, weight in REGIONS:
        cur.execute(
            "INSERT OR IGNORE INTO regions (name, code) VALUES (?, ?)",
            (name, code),
        )
        cur.execute("SELECT region_id FROM regions WHERE code = ?", (code,))
        ids[name] = cur.fetchone()[0]
        weights[name] = weight
    conn.commit()
    return ids, weights


def _monthly_growth_factor(base_growth: float, month_idx: int) -> float:
    """Convert annualised growth to a per-month multiplicative factor."""
    monthly_rate = (1 + base_growth) ** (1 / 12) - 1
    return (1 + monthly_rate) ** month_idx


def seed_sales_transactions(conn, company_ids, product_ids, region_ids,
                             region_weights, periods) -> None:
    """Generate and insert sales_transaction rows."""
    cur = conn.cursor()
    rows = []

    for company_name, company_id in company_ids.items():
        base = BASE_REVENUE[company_name]
        growth = COMPANY_GROWTH[company_name]

        for month_idx, period in enumerate(periods):
            month_num = int(period.split("-")[1]) - 1  # 0-based
            seasonal = SEASONAL[month_num]
            growth_f = _monthly_growth_factor(growth, month_idx)

            for r_name, r_id in region_ids.items():
                r_weight = region_weights[r_name]

                for p_idx, (p_name, p_id) in enumerate(product_ids.items()):
                    p_weight = PRODUCT_WEIGHTS[p_idx]

                    # Base revenue with seasonal + growth + noise
                    noise = np.random.normal(1.0, 0.05)
                    rev = (base * r_weight * p_weight * seasonal
                           * growth_f * noise * 1000)   # → dollars

                    unit_cost = dict(PRODUCTS)[p_name][3] if False else \
                        next(uc for n, _, _, uc in PRODUCTS if n == p_name)
                    margin = GROSS_MARGIN[p_name]
                    avg_price = unit_cost / (1 - margin) * np.random.normal(1.0, 0.03)
                    units = max(1, int(rev / avg_price))
                    cogs = rev * (1 - margin) * np.random.normal(1.0, 0.02)
                    actual_margin = (rev - cogs) / rev

                    rows.append((
                        company_id, p_id, r_id, period,
                        round(rev, 2), units,
                        round(avg_price, 2), round(cogs, 2),
                        round(actual_margin, 4),
                    ))

    cur.executemany(
        """INSERT INTO sales_transactions
           (company_id, product_id, region_id, period,
            revenue, units_sold, avg_price, cost_of_goods, gross_margin)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        rows,
    )
    conn.commit()
    print(f"  [+] Inserted {len(rows):,} sales_transaction rows")


def seed_market_data(conn, region_ids, periods) -> None:
    """Generate and insert market_data rows."""
    cur = conn.cursor()
    rows = []

    # Base TAM 2022-01 by region ($M)
    tam_base = {
        "North America": 8_500,
        "Europe Middle East Africa": 5_200,
        "Asia Pacific": 4_100,
        "Latin America": 1_400,
    }
    tam_growth = {
        "North America": 0.12,
        "Europe Middle East Africa": 0.10,
        "Asia Pacific": 0.16,
        "Latin America": 0.09,
    }
    sam_ratio = 0.35   # SAM = 35% of TAM
    som_ratio = 0.06   # SOM = 6% of TAM (our realistic obtainable share)

    for month_idx, period in enumerate(periods):
        for r_name, r_id in region_ids.items():
            gf = _monthly_growth_factor(tam_growth[r_name], month_idx)
            tam = tam_base[r_name] * gf * np.random.normal(1.0, 0.01)
            sam = tam * sam_ratio * np.random.normal(1.0, 0.015)
            som = tam * som_ratio * np.random.normal(1.0, 0.02)
            growth_rate = tam_growth[r_name] * np.random.normal(1.0, 0.1)
            rows.append((period, r_id,
                         round(tam, 1), round(sam, 1),
                         round(som, 1), round(growth_rate * 100, 2)))

    cur.executemany(
        """INSERT INTO market_data
           (period, region_id, tam, sam, som, growth_rate)
           VALUES (?,?,?,?,?,?)""",
        rows,
    )
    conn.commit()
    print(f"  [+] Inserted {len(rows):,} market_data rows")


def seed_competitive_intel(conn, company_ids, periods) -> None:
    """Generate and insert competitive_intel rows."""
    cur = conn.cursor()
    rows = []

    # NPS and win-rate by company
    nps_base = {
        "NovaTech Systems":   52,
        "AlphaEdge Corp":     38,
        "BluePeak Solutions": 44,
        "Vertex Dynamics":    61,
        "Meridian Tech":      29,
    }
    price_index = {
        "NovaTech Systems":   1.05,
        "AlphaEdge Corp":     1.08,
        "BluePeak Solutions": 0.95,
        "Vertex Dynamics":    1.12,
        "Meridian Tech":      0.90,
    }
    rating_base = {
        "NovaTech Systems":   4.3,
        "AlphaEdge Corp":     3.9,
        "BluePeak Solutions": 4.1,
        "Vertex Dynamics":    4.5,
        "Meridian Tech":      3.6,
    }

    # Simulate market share drift over 36 months
    shares = {n: MARKET_SHARE_START[n] for n in MARKET_SHARE_START}

    for month_idx, period in enumerate(periods):
        # Drift shares slightly each month
        total_drift = 0.0
        drifts = {}
        for c_name in company_ids:
            d = np.random.normal(0, 0.15)
            drifts[c_name] = d
            total_drift += d
        # Normalise so company shares don't wander too far
        for c_name in company_ids:
            shares[c_name] = max(1.0, min(35.0,
                shares[c_name] + drifts[c_name] - total_drift / len(company_ids)))

        for c_name, c_id in company_ids.items():
            win_rate = max(5, min(80,
                60 if c_name == "NovaTech Systems" else
                np.random.normal(40, 8)))
            rows.append((
                c_id, period,
                round(shares[c_name], 2),
                round(price_index[c_name] * np.random.normal(1.0, 0.02), 3),
                round(min(5.0, max(1.0,
                    rating_base[c_name] + np.random.normal(0, 0.1))), 2),
                round(win_rate + np.random.normal(0, 2), 2),
                round(nps_base[c_name] + np.random.normal(0, 3), 1),
            ))

    cur.executemany(
        """INSERT INTO competitive_intel
           (company_id, period, market_share, avg_price_index,
            product_rating, win_rate, nps_score)
           VALUES (?,?,?,?,?,?,?)""",
        rows,
    )
    conn.commit()
    print(f"  [+] Inserted {len(rows):,} competitive_intel rows")


def run_seed(clear_existing: bool = True) -> None:
    """Main entry-point: apply schema, optionally wipe data, seed everything."""
    print("\n[+] Starting database seed ...\n")

    conn = get_connection()

    print("  Applying schema ...")
    _apply_schema(conn)

    if clear_existing:
        print("  Clearing existing data ...")
        tables = [
            "monthly_kpi_snapshots", "competitive_intel",
            "market_data", "sales_transactions",
            "regions", "products", "companies",
        ]
        cur = conn.cursor()
        for t in tables:
            cur.execute(f"DELETE FROM {t}")
        conn.commit()

    periods = _periods()
    print(f"  Generating data for {len(periods)} periods "
          f"({periods[0]} -> {periods[-1]}) ...\n")

    company_ids = _insert_companies(conn)
    product_ids = _insert_products(conn)
    region_ids, region_weights = _insert_regions(conn)

    seed_sales_transactions(conn, company_ids, product_ids,
                            region_ids, region_weights, periods)
    seed_market_data(conn, region_ids, periods)
    seed_competitive_intel(conn, company_ids, periods)

    conn.close()
    print(f"\n[OK] Seed complete -> {SQLITE_DB_PATH}\n")


if __name__ == "__main__":
    run_seed()
