"""
Database configuration.
Default: SQLite (fully self-contained, no server required).
To switch to MySQL, set ENGINE = 'mysql' and fill in the credentials.
"""

import os

# ── Engine ────────────────────────────────────────────────────────────────────
# 'sqlite'  → uses a local file, no config required
# 'mysql'   → requires the mysql-connector-python package and credentials below
ENGINE = "sqlite"

# ── SQLite settings ───────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SQLITE_DB_PATH = os.path.join(BASE_DIR, "data", "platform.db")

# ── MySQL settings (used only when ENGINE = 'mysql') ─────────────────────────
MYSQL_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "your_password_here",
    "database": "sales_analytics",
}


def get_connection():
    """Return a database connection based on the configured ENGINE."""
    if ENGINE == "sqlite":
        import sqlite3, os
        os.makedirs(os.path.dirname(SQLITE_DB_PATH), exist_ok=True)
        conn = sqlite3.connect(SQLITE_DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn
    elif ENGINE == "mysql":
        import mysql.connector
        return mysql.connector.connect(**MYSQL_CONFIG)
    else:
        raise ValueError(f"Unsupported ENGINE: {ENGINE!r}")
