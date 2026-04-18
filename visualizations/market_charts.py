"""
visualizations/market_charts.py
────────────────────────────────────────────────────────────────────────────────
Market visualization charts:
  • TAM/SAM/SOM Funnel / Nested Donuts
  • Market Growth Trend (Area Chart)
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from visualizations.style_config import set_professional_style

def plot_tam_sam_som(df_snapshot: pd.DataFrame, save_path: str = None) -> plt.Figure:
    """Plot TAM > SAM > SOM nested rings or horizontal bars representing the funnel."""
    palette, bg, text_main, text_muted = set_professional_style()
    
    # Sum across all regions for the snapshot
    tam = df_snapshot["tam"].sum()
    sam = df_snapshot["sam"].sum()
    som = df_snapshot["som"].sum()
    
    metrics = ["TAM (Total Addressable)", "SAM (Serviceable Addressable)", "SOM (Serviceable Obtainable)"]
    values = [tam, sam, som]
    
    fig, ax = plt.subplots(figsize=(9, 4))
    
    # Plot horizontal funnel
    y_pos = range(len(metrics))
    bars = ax.barh(y_pos, values, height=0.6, align='center', color=[palette[0], palette[1], palette[3]], alpha=0.8)
    
    ax.set_yticks(y_pos)
    ax.set_yticklabels(metrics, color=text_main, fontweight="bold")
    ax.invert_yaxis()
    
    # Data labels
    for bar, val in zip(bars, values):
        width = bar.get_width()
        pct_tam = (val / tam * 100)
        ax.text(width + (tam * 0.02), bar.get_y() + bar.get_height()/2, 
                f"${val:,.0f}M ({pct_tam:.1f}% of TAM)", 
                va='center', color=text_main, fontsize=10)
        
    ax.set_title("Market Sizing Overview ($M)")
    ax.set_xlabel("Market Size ($M)")
    ax.spines['right'].set_visible(False)
    ax.spines['top'].set_visible(False)
    
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path)
        
    return fig

def plot_market_growth(df_trend: pd.DataFrame, save_path: str = None) -> plt.Figure:
    """Plot total market growth (TAM/SAM) over time."""
    palette, bg, text_main, text_muted = set_professional_style()
    
    fig, ax = plt.subplots(figsize=(10, 5))
    
    ax.fill_between(df_trend["period_dt"], df_trend["total_tam"], color=palette[0], alpha=0.2, label="TAM Area")
    ax.plot(df_trend["period_dt"], df_trend["total_tam"], color=palette[0], label="Total Addressable Market (TAM)", linewidth=3)
    
    ax.plot(df_trend["period_dt"], df_trend["total_sam"], color=palette[1], linestyle="--", label="Serviceable Addressable Market (SAM)", linewidth=2)
    
    ax.set_title("Market Growth Trend ($M)")
    ax.set_ylabel("Market Size ($M)")
    
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %y'))
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    ax.legend(loc="upper left")
    
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path)
        
    return fig
