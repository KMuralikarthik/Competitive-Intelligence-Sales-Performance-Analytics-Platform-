"""
visualizations/style_config.py
────────────────────────────────────────────────────────────────────────────────
Global Matplotlib and Seaborn style configuration for a professional,
dark-mode enterprise look across all charts.
"""

import matplotlib.pyplot as plt
import seaborn as sns

def set_professional_style():
    """Apply global dark-mode theme and professional styling."""
    
    # ── Colors ─────────────────────────────────────────────────────────────────
    bg_color = "#0F172A"       # slate-900
    grid_color = "#334155"     # slate-700
    text_main = "#F8FAFC"      # slate-50
    text_muted = "#94A3B8"     # slate-400
    
    # Brand/Chart Palette (Teal, Blue, Indigo, Purple, Pink)
    palette = ["#0EA5E9", "#8B5CF6", "#F43F5E", "#10B981", "#F59E0B", "#3B82F6", "#EC4899"]
    
    # ── Seaborn setup ──────────────────────────────────────────────────────────
    sns.set_theme(style="dark")
    sns.set_palette(palette)
    
    # ── Matplotlib rcParams ────────────────────────────────────────────────────
    plt.rcParams.update({
        # Figure & Axes
        "figure.facecolor": bg_color,
        "axes.facecolor": bg_color,
        "axes.edgecolor": "none",
        "axes.labelcolor": text_muted,
        "axes.titlecolor": text_main,
        "axes.titleweight": "bold",
        "axes.titlesize": 14,
        "axes.labelsize": 10,
        "axes.axisbelow": True,       # Grid behind elements
        
        # Grid
        "axes.grid": True,
        "grid.color": grid_color,
        "grid.linestyle": "--",
        "grid.alpha": 0.5,
        
        # Ticks
        "xtick.color": text_muted,
        "ytick.color": text_muted,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "xtick.bottom": False,
        "ytick.left": False,
        
        # Legend
        "legend.facecolor": bg_color,
        "legend.edgecolor": grid_color,
        "legend.fontsize": 9,
        "legend.title_fontsize": 10,
        "legend.labelcolor": text_main,
        "legend.framealpha": 0.8,
        
        # Lines & Markers
        "lines.linewidth": 2.5,
        "lines.markersize": 8,
        
        # Fonts
        "font.family": "sans-serif",
        "font.sans-serif": ["Inter", "Roboto", "Helvetica", "Arial", "sans-serif"],
        
        # Saving
        "savefig.facecolor": bg_color,
        "savefig.edgecolor": bg_color,
        "savefig.transparent": False,
        "savefig.dpi": 300,
        "savefig.bbox": "tight"
    })
    
    return palette, bg_color, text_main, text_muted
