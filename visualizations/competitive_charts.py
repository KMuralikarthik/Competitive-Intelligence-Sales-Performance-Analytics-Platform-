"""
visualizations/competitive_charts.py
────────────────────────────────────────────────────────────────────────────────
Competitive visualization charts:
  • Competitor Radar Chart (Multi-dimensional benchmarking)
  • Market Share Tracker (Stacked Area / Waterfall style)
"""

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from visualizations.style_config import set_professional_style

def plot_competitor_radar(df_radar: pd.DataFrame, save_path: str = None) -> plt.Figure:
    """Plot multi-dimensional radar chart for competitors."""
    palette, bg, text_main, text_muted = set_professional_style()
    
    # We want to plot our company vs top competitor
    if "is_self" in df_radar.columns:
        companies_to_plot = df_radar.nlargest(2, "market_share")["company"].tolist()
        df_radar = df_radar[df_radar["company"].isin(companies_to_plot)]
    else:
        df_radar = df_radar.head(2)

    categories = ["Market\nShare", "Price\nPremium", "Product\nRating", "Win\nRate", "NPS"]
    N = len(categories)
    
    angles = [n / float(N) * 2 * np.pi for n in range(N)]
    angles += angles[:1]
    
    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))
    
    # Needs to match dimensions in Radar dataframe
    dim_cols = ["market_share_norm", "price_index_norm", "product_rating_norm", 
                "win_rate_norm", "nps_score_norm"]
    
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    
    plt.xticks(angles[:-1], categories, color=text_main, size=10)
    ax.set_rlabel_position(0)
    plt.yticks([0.25, 0.5, 0.75, 1.0], ["", "", "", ""], color=text_muted, size=7)
    plt.ylim(0, 1.1)
    
    ax.grid(color=text_muted, alpha=0.3)
    ax.spines['polar'].set_color(bg) # Hide outer ring
    
    for idx, (i, row) in enumerate(df_radar.iterrows()):
        values = row[dim_cols].tolist()
        values += values[:1]
        color = palette[0] if (row.get("is_self") == 1 or idx == 0) else palette[2]
        linewidth = 2.5 if (row.get("is_self") == 1 or idx == 0) else 1.5
        
        ax.plot(angles, values, color=color, linewidth=linewidth, linestyle='solid', label=row["company"])
        ax.fill(angles, values, color=color, alpha=0.25 if (row.get("is_self") == 1 or idx == 0) else 0.1)

    ax.set_title("Competitive Positioning Benchmarks (Normalized)", y=1.1)
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))
    
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path)
        
    return fig

def plot_market_share_tracker(df_trend: pd.DataFrame, save_path: str = None) -> plt.Figure:
    """Plot market share trend over time as stacked area."""
    palette, bg, text_main, text_muted = set_professional_style()
    
    # Ensure dates
    df_trend["period_dt"] = pd.to_datetime(df_trend["period"] + "-01")
    
    pivot = df_trend.pivot(index="period_dt", columns="company", values="market_share").fillna(0)
    
    # Sort columns to put "is_self" company on bottom
    if "NovaTech Systems" in pivot.columns:
        cols = ["NovaTech Systems"] + [c for c in pivot.columns if c != "NovaTech Systems"]
        pivot = pivot[cols]
        
    fig, ax = plt.subplots(figsize=(10, 5))
    
    ax.stackplot(pivot.index, pivot.T, labels=pivot.columns, colors=palette[:len(pivot.columns)], alpha=0.85)

    ax.set_title("Market Share Trend (%) by Competitor")
    ax.set_ylabel("Market Share (%)")
    ax.set_ylim(0, pivot.sum(axis=1).max() * 1.1) # Scale appropriately
    
    # Move legend to side
    ax.legend(loc='center left', bbox_to_anchor=(1, 0.5))
    
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path, bbox_inches="tight")
        
    return fig
