"""
visualizations/product_charts.py
────────────────────────────────────────────────────────────────────────────────
Product visualization charts:
  • Product Mix Donut Chart
  • Product Performance Scatter Matrix (BCG Matrix style)
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from visualizations.style_config import set_professional_style

def plot_product_mix_donut(df_mix: pd.DataFrame, save_path: str = None) -> plt.Figure:
    """Plot a donut chart of product revenue mix."""
    palette, bg, text_main, text_muted = set_professional_style()
    
    fig, ax = plt.subplots(figsize=(7, 7))
    
    wedges, texts, autotexts = ax.pie(
        df_mix["revenue"], 
        labels=df_mix["product"], 
        autopct='%1.1f%%', 
        startangle=90, 
        colors=palette[:len(df_mix)],
        textprops=dict(color=text_main),
        wedgeprops=dict(width=0.4, edgecolor=bg, linewidth=2)
    )
    
    plt.setp(autotexts, size=9, weight="bold", color="white")
    plt.setp(texts, size=10)
    
    # Centre text
    total_rev_M = df_mix["revenue"].sum() / 1_000_000
    ax.text(0, 0, f"${total_rev_M:.1f}M\nTotal Rev", ha='center', va='center', 
            fontsize=12, fontweight='bold', color=text_main)
    
    ax.set_title("Product Revenue Mix")
    
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path)
        
    return fig

def plot_product_performance_matrix(df_perf: pd.DataFrame, save_path: str = None) -> plt.Figure:
    """Plot Margin vs Revenue scatter plot with quadrant lines."""
    palette, bg, text_main, text_muted = set_professional_style()
    
    fig, ax = plt.subplots(figsize=(9, 6))
    
    rev_median = df_perf["revenue_M"].median()
    margin_median = df_perf["avg_margin_pct"].median()
    
    # Colour mapping by quadrant
    quad_colors = {
        "Star": palette[3],           # Green
        "Cash Cow": palette[0],       # Blue
        "Question Mark": palette[4],  # Orange/Yellow
        "Dog": palette[2]             # Red
    }
    
    colors = df_perf["quadrant"].map(quad_colors)
    
    sc = ax.scatter(df_perf["revenue_M"], df_perf["avg_margin_pct"], 
                    s=df_perf["revenue_M"]*50, c=colors, alpha=0.7, edgecolors="white")
    
    # Add median lines (crosshairs)
    ax.axvline(rev_median, color=text_muted, linestyle='--', alpha=0.5)
    ax.axhline(margin_median, color=text_muted, linestyle='--', alpha=0.5)
    
    # Annotate points
    for idx, row in df_perf.iterrows():
        ax.text(row["revenue_M"] * 1.02, row["avg_margin_pct"], row["product"], 
                fontsize=9, color=text_main, va="center")
        
    # Annotate quadrants
    ax.text(0.95, 0.95, "Star", transform=ax.transAxes, ha='right', va='top', fontsize=12, alpha=0.3, color=text_main, weight='bold')
    ax.text(0.95, 0.05, "Cash Cow", transform=ax.transAxes, ha='right', va='bottom', fontsize=12, alpha=0.3, color=text_main, weight='bold')
    ax.text(0.05, 0.95, "Question Mark", transform=ax.transAxes, ha='left', va='top', fontsize=12, alpha=0.3, color=text_main, weight='bold')
    ax.text(0.05, 0.05, "Dog", transform=ax.transAxes, ha='left', va='bottom', fontsize=12, alpha=0.3, color=text_main, weight='bold')

    ax.set_title("Product Performance Matrix")
    ax.set_xlabel("Total Revenue ($M)")
    ax.set_ylabel("Average Gross Margin (%)")
    
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path)
        
    return fig
