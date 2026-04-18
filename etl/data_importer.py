"""
etl/data_importer.py
────────────────────────────────────────────────────────────────────────────────
Ultra-flexible data importer that attempts to extract an analytics schema
from *any* provided dataset, regardless of column names.
"""

from __future__ import annotations

import sys
import os
import pandas as pd
import numpy as np
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.db_config import get_connection

def ultra_flexible_mapping(df: pd.DataFrame) -> pd.DataFrame:
    """
    Force-maps any DataFrame to a sales-analytics schema.
    Tries fuzzy matching first, then falls back to column types.
    """
    mapping = {
        'period': ['period', 'month', 'date', 'time', 'year', 'mo', 'dt', 'timestamp'],
        'company': ['company', 'firm', 'org', 'organization', 'client', 'brand', 'employer', 'dept', 'department'],
        'product': ['product', 'item', 'sku', 'name', 'title', 'category', 'type'],
        'region': ['region', 'location', 'country', 'market', 'area', 'territory', 'city', 'state'],
        'revenue': ['revenue', 'sales', 'amount', 'total', 'salary', 'price', 'cost', 'val', 'value'],
        'units_sold': ['units_sold', 'quantity', 'qty', 'volume', 'count', 'num', 'units']
    }
    
    found_cols = {}
    remaining_cols = list(df.columns)
    
    # 1. Fuzzy match
    for target, aliases in mapping.items():
        for col in remaining_cols:
            if col.lower() in aliases:
                found_cols[col] = target
                remaining_cols.remove(col)
                break
                
    # 2. Fallback by type for missing mandatory columns
    # If no revenue, pick the first numeric column that hasn't been used
    if 'revenue' not in found_cols.values():
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        unused_numeric = [c for c in numeric_cols if c not in found_cols]
        if unused_numeric:
            found_cols[unused_numeric[0]] = 'revenue'
            
    # If no string entities, pick the first string columns
    str_cols = df.select_dtypes(include=[object, 'string']).columns.tolist()
    unused_str = [c for c in str_cols if c not in found_cols]
    
    for target in ['company', 'product', 'region']:
        if target not in found_cols.values() and unused_str:
            found_cols[unused_str.pop(0)] = target
            
    df = df.rename(columns=found_cols)
    
    # 3. Handle missing mandatory columns with defaults
    if 'period' not in df.columns:
        df['period'] = datetime.now().strftime("%Y-%m")
    
    # Force convert Revenue and Units Sold to numeric BEFORE math
    if 'revenue' in df.columns:
        # Clean currency symbols and commas if it's a string
        if df['revenue'].dtype == object:
            df['revenue'] = df['revenue'].astype(str).str.replace(r'[$,\u00A0]', '', regex=True)
        df['revenue'] = pd.to_numeric(df['revenue'], errors='coerce').fillna(100.0)
    else:
        df['revenue'] = 100.0

    if 'units_sold' in df.columns:
        df['units_sold'] = pd.to_numeric(df['units_sold'], errors='coerce').fillna(1)
    else:
        df['units_sold'] = 1
        
    if 'company' not in df.columns: df['company'] = 'Default Entity'
    if 'product' not in df.columns: df['product'] = 'Default Item'
    if 'region' not in df.columns:  df['region']  = 'Global'
    
    # Now math is safe
    if 'avg_price' not in df.columns:   df['avg_price'] = df['revenue'] / df['units_sold']
    if 'cost_of_goods' not in df.columns: df['cost_of_goods'] = df['revenue'] * 0.3
    if 'gross_margin' not in df.columns:
        df['gross_margin'] = (df['revenue'] - df['cost_of_goods']) / df['revenue'].replace(0, 1) # Avoid div by zero
        
    return df

def import_data_to_db(file_path: str):
    """Reads a file, applies ultra-flexible mapping, and inserts into DB."""
    print(f"  [+] Importing data with ultra-flex mapping: {file_path}")
    
    ext = os.path.splitext(file_path)[1].lower()
    if ext == '.csv':
        df = pd.read_csv(file_path)
    elif ext in ['.xlsx', '.xls', '.xlsm', '.xlsb']:
        df = pd.read_excel(file_path)
    else:
        raise ValueError(f"Unsupported format: {ext}")
    
    df = ultra_flexible_mapping(df)
    
    # Ensure all values are sanitized for DB
    df['period'] = df['period'].astype(str)
    df['company'] = df['company'].fillna('Unknown').astype(str)
    df['product'] = df['product'].fillna('Unknown').astype(str)
    df['region'] = df['region'].fillna('Unknown').astype(str)
    df['revenue'] = pd.to_numeric(df['revenue'], errors='coerce').fillna(0)
    df['units_sold'] = pd.to_numeric(df['units_sold'], errors='coerce').fillna(1).astype(int)
    
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        cur.execute("DELETE FROM sales_transactions")
        
        # Upsert entities
        for n in df['company'].unique(): cur.execute("INSERT OR IGNORE INTO companies (name, is_self) VALUES (?, ?)", (str(n), 1 if "Nova" in str(n) or "My" in str(n) else 0))
        for n in df['product'].unique(): cur.execute("INSERT OR IGNORE INTO products (name, category, unit_cost) VALUES (?, ?, ?)", (str(n), "General", 0))
        for n in df['region'].unique():  cur.execute("INSERT OR IGNORE INTO regions (name, code) VALUES (?, ?)", (str(n), str(n)[:2].upper()))
        conn.commit()
        
        cur.execute("SELECT company_id, name FROM companies"); company_map = {n: i for i, n in cur.fetchall()}
        cur.execute("SELECT product_id, name FROM products"); product_map = {n: i for i, n in cur.fetchall()}
        cur.execute("SELECT region_id, name FROM regions");  region_map  = {n: i for i, n in cur.fetchall()}
        
        rows = []
        for _, row in df.iterrows():
            entity_name = str(row['company'])
            product_name = str(row['product'])
            region_name = str(row['region'])
            
            rows.append((
                company_map.get(entity_name, 1),
                product_map.get(product_name, 1),
                region_map.get(region_name, 1),
                str(row['period']),
                float(row['revenue']),
                int(row['units_sold']),
                float(row['avg_price']),
                float(row['cost_of_goods']),
                float(row['gross_margin'])
            ))
            
        cur.executemany(
            "INSERT INTO sales_transactions (company_id, product_id, region_id, period, revenue, units_sold, avg_price, cost_of_goods, gross_margin) VALUES (?,?,?,?,?,?,?,?,?)",
            rows
        )
        conn.commit()
    finally:
        conn.close()
