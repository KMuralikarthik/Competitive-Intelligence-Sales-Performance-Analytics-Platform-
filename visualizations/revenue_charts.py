"""
visualizations/revenue_charts.py
────────────────────────────────────────────────────────────────────────────────
Revenue visualization charts:
  • Revenue Trend (Actual + Forecast)
  • YoY Growth Rate (Bar Chart)
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np

from visualizations.style_config import set_professional_style

def plot_revenue_trend(df_forecast: pd.DataFrame, save_path: str = None) -> plt.Figure:
    """Plot actual revenue trend line with forecast and confidence interval."""
    palette, bg, text_main, text_muted = set_professional_style()
    
    fig, ax = plt.subplots(figsize=(10, 5))
    
    actual = df_forecast[~df_forecast["is_forecast"]]
    forecast = df_forecast[df_forecast["is_forecast"]]
    
    # Plot Actual
    ax.plot(actual["period_dt"], actual["revenue"] / 1_000_000, 
            color=palette[0], label="Actual Revenue", marker='o', markersize=4)
    
    # Plot Forecast
    ax.plot(df_forecast["period_dt"], df_forecast["forecast"] / 1_000_000, 
            color=palette[1], linestyle="--", label="Trend/Forecast", alpha=0.8)
    
    # Confidence Interval
    if not forecast.empty:
        ax.fill_between(forecast["period_dt"], 
                        forecast["lower_ci"] / 1_000_000, 
                        forecast["upper_ci"] / 1_000_000, 
                        color=palette[1], alpha=0.2, label="95% CI Forecast")

    ax.set_title("Revenue Trend & Forecast ($M)")
    ax.set_ylabel("Revenue ($M)")
    
    # Formatting dates
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %y'))
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    
    ax.legend(loc="upper left")
    
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path)
    
    return fig

def plot_yoy_growth(df_yoy: pd.DataFrame, save_path: str = None) -> plt.Figure:
    """Plot YoY growth rates as a bar chart formatting positive/negative colors."""
    palette, bg, text_main, text_muted = set_professional_style()
    
    fig, ax = plt.subplots(figsize=(10, 5))
    
    df_yoy = df_yoy.dropna(subset=["yoy_growth"]).copy()
    
    colors = [palette[3] if val >= 0 else palette[2] for val in df_yoy["yoy_growth"]]
    
    ax.bar(df_yoy["period_dt"], df_yoy["yoy_growth"], width=20, color=colors, alpha=0.8)
    
    ax.axhline(0, color=text_main, linewidth=1, alpha=0.3)
    
    ax.set_title("Year-over-Year Revenue Growth (%)")
    ax.set_ylabel("Growth (%)")
    
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %y'))
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path)
        
    return fig
