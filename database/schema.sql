-- ============================================================
-- Competitive Intelligence & Sales Performance Analytics Platform
-- Database Schema (SQLite-compatible; valid MySQL with minor tweaks)
-- ============================================================

-- Companies: our firm + competitors
CREATE TABLE IF NOT EXISTS companies (
    company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT    NOT NULL,
    is_self      INTEGER NOT NULL DEFAULT 0,  -- 1 = our company
    founded_year INTEGER,
    headquarters TEXT,
    industry     TEXT
);

-- Product catalogue
CREATE TABLE IF NOT EXISTS products (
    product_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT    NOT NULL,
    category     TEXT    NOT NULL,
    launch_year  INTEGER,
    unit_cost    REAL    NOT NULL
);

-- Geographic regions
CREATE TABLE IF NOT EXISTS regions (
    region_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT NOT NULL,
    code      TEXT NOT NULL UNIQUE
);

-- Core fact table: one row per company × product × region × month
CREATE TABLE IF NOT EXISTS sales_transactions (
    transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id     INTEGER NOT NULL REFERENCES companies(company_id),
    product_id     INTEGER NOT NULL REFERENCES products(product_id),
    region_id      INTEGER NOT NULL REFERENCES regions(region_id),
    period         TEXT    NOT NULL,  -- YYYY-MM format
    revenue        REAL    NOT NULL,
    units_sold     INTEGER NOT NULL,
    avg_price      REAL    NOT NULL,
    cost_of_goods  REAL    NOT NULL,
    gross_margin   REAL    NOT NULL   -- (revenue - cogs) / revenue
);

-- External market sizing data
CREATE TABLE IF NOT EXISTS market_data (
    market_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    period      TEXT    NOT NULL,
    region_id   INTEGER REFERENCES regions(region_id),
    tam         REAL    NOT NULL,   -- Total Addressable Market ($M)
    sam         REAL    NOT NULL,   -- Serviceable Addressable Market ($M)
    som         REAL    NOT NULL,   -- Serviceable Obtainable Market ($M)
    growth_rate REAL    NOT NULL    -- YoY market growth %
);

-- Competitive intelligence snapshots
CREATE TABLE IF NOT EXISTS competitive_intel (
    intel_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id      INTEGER NOT NULL REFERENCES companies(company_id),
    period          TEXT    NOT NULL,
    market_share    REAL    NOT NULL,   -- % of total market
    avg_price_index REAL    NOT NULL,   -- relative to market avg (1.0 = parity)
    product_rating  REAL,               -- 1-5 star rating
    win_rate        REAL,               -- % of competitive deals won vs this company
    nps_score       REAL                -- Net Promoter Score (-100 to 100)
);

-- Pre-aggregated monthly KPI snapshots (output of ETL loader)
CREATE TABLE IF NOT EXISTS monthly_kpi_snapshots (
    snapshot_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    period           TEXT    NOT NULL,
    region_id        INTEGER REFERENCES regions(region_id),
    total_revenue    REAL,
    total_units      INTEGER,
    avg_gross_margin REAL,
    mom_growth       REAL,   -- Month-over-Month %
    yoy_growth       REAL,   -- Year-over-Year %
    market_share     REAL,
    top_product      TEXT,
    created_at       TEXT    DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(period, region_id)
);

-- Indexes for query performance
CREATE INDEX IF NOT EXISTS idx_sales_period       ON sales_transactions(period);
CREATE INDEX IF NOT EXISTS idx_sales_company      ON sales_transactions(company_id);
CREATE INDEX IF NOT EXISTS idx_sales_region       ON sales_transactions(region_id);
CREATE INDEX IF NOT EXISTS idx_intel_period       ON competitive_intel(period);
CREATE INDEX IF NOT EXISTS idx_market_period      ON market_data(period);
CREATE INDEX IF NOT EXISTS idx_kpi_period         ON monthly_kpi_snapshots(period);
