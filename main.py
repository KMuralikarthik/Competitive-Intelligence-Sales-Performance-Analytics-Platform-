"""
main.py
────────────────────────────────────────────────────────────────────────────────
CLI entry point for the Competitive Intelligence & Sales Performance Analytics Platform.
"""

import argparse
import sys
import os

from database.seed import run_seed
from scheduler.monthly_runner import run_monthly_pipeline

def main():
    parser = argparse.ArgumentParser(description="Sales Analytics Platform CLI")
    
    parser.add_argument(
        "--mode", 
        type=str, 
        choices=["seed", "report", "all"], 
        default="all",
        help="Mode of operation: 'seed' initializes DB, 'report' runs ETL & Viz for period, 'all' runs seed then report."
    )
    
    parser.add_argument(
        "--period", 
        type=str, 
        default="2024-12",
        help="Reporting period in YYYY-MM format (e.g. 2024-12). Defaults to 2024-12."
    )
    
    args = parser.parse_args()
    
    print("\n" + "="*80)
    print(" COMPETITIVE INTELLIGENCE & SALES PERFORMANCE ANALYTICS PLATFORM ")
    print("="*80 + "\n")
    
    if args.mode in ["seed", "all"]:
        print(">> Running Database Seeder...")
        run_seed()
        
    if args.mode in ["report", "all"]:
        print(f"\n>> Running Monthly Reporting Pipeline for {args.period}...")
        run_monthly_pipeline(args.period)
        
if __name__ == "__main__":
    # Ensure package root is in path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    main()
