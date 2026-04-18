"""
visualizations/regional_charts.py
────────────────────────────────────────────────────────────────────────────────
Regional visualization charts:
  • Regional Revenue Heatmap
  • Revenue by Region (Horizontal Bar)
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from visualizations.style_config import set_professional_style

def plot_regional_heatmap(df_matrix: pd.DataFrame, save_path: str = None) -> plt.Figure:
    """Plot a heatmap of regional revenue over time."""
    palette, bg, text_main, text_muted = set_professional_style()
    
    fig, ax = plt.subplots(figsize=(10, 5))
    
    sns.heatmap(df_matrix, 
                cmap="mako", 
                annot=False, 
                fmt=".0f", 
                linewidths=.5, 
                cbar_kws={'label': 'Revenue ($K)'},
                ax=ax)
    
    ax.set_title("Regional Revenue Heatmap ($K)")
    ax.set_xlabel("")
    ax.set_ylabel("")
    
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", fontsize=8)
    
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path)
        
    return fig

def plot_regional_share_bar(df_share: pd.DataFrame, save_path: str = None) -> plt.Figure:
    """Plot horizontal bar chart for regional revenue and share."""
    palette, bg, text_main, text_muted = set_professional_style()
    
    fig, ax = plt.subplots(figsize=(8, 4))
    
    bars = ax.barh(df_share["region"], df_share["revenue"] / 1_000_000, 
                   color=palette[0], alpha=0.8)
    
    ax.set_title("Total Revenue by Region ($M)")
    ax.set_xlabel("Revenue ($M)")
    
    # Add data labels
    for bar, share in zip(bars, df_share["share_pct"]):
        width = bar.get_width()
        ax.text(width + (max(df_share["revenue"] / 1_000_000) * 0.02), 
                bar.get_y() + bar.get_height()/2, 
                f"${width:.1f}M ({share:.1f}%)", 
                va='center', color=text_main, fontsize=9, fontweight='bold')
        
    # Invert y-axis to have largest on top
    ax.invert_yaxis()
    ax.spines['right'].set_visible(False)
    ax.spines['top'].set_visible(False)
    
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path)
        
    return fig
