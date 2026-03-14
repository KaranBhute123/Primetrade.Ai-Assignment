"""
01 · Data Loading & Merge

Load both datasets, clean timestamps, merge on date, and save a cached CSV for downstream notebooks.
"""

import sys
from pathlib import Path
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from src.data_loader import load_all, SENTIMENT_ORDER, SENTIMENT_COLORS
from src.visualization import set_style, save_fig
set_style()


# Load & merge
merged, fg = load_all(save_cache=True)
print(merged.shape)
merged.head(3)


# Dataset overview
print("=== Trader data ===")
print(f"Trades          : {len(merged):,}")
print(f"Unique traders  : {merged['account'].nunique()}")
print(f"Unique coins    : {merged['coin'].nunique()}")
print(f"Date range      : {merged['date'].min().date()} -> {merged['date'].max().date()}")
print(f"Unique days     : {merged['date'].nunique()}")

print("\n=== Sentiment distribution (trade count) ===")
print(merged['sentiment'].value_counts().reindex(SENTIMENT_ORDER))


# Sentiment timeline
fig, axes = plt.subplots(2, 1, figsize=(14, 7))

# Plot 1: FG index over time
daily_fg = fg.groupby('date')['value'].first()
axes[0].fill_between(daily_fg.index, daily_fg.values,
                     alpha=0.6, color='#1f77b4', label='FG Value')
axes[0].axhline(50, color='gray', linestyle='--', alpha=0.5)
axes[0].set_ylim(0, 100)
axes[0].set_title('Bitcoin Fear & Greed Index (2018 – 2025)', fontweight='bold')
axes[0].set_ylabel('FG Value')
axes[0].legend(fontsize=8)

# Plot 2: counts of trade days per sentiment
trade_days = merged.groupby(['date', 'sentiment'], observed=True).size().reset_index()
trade_days_count = trade_days['sentiment'].value_counts().reindex(SENTIMENT_ORDER)
colors = [SENTIMENT_COLORS[s] for s in trade_days_count.index]
axes[1].bar(trade_days_count.index, trade_days_count.values, color=colors, edgecolor='white')
axes[1].set_title('Number of trading days per sentiment label', fontweight='bold')
axes[1].set_ylabel('Trading days')
axes[1].tick_params(axis='x', rotation=15)

plt.tight_layout()
save_fig(fig, '01_overview')


# Column reference
merged.dtypes.to_frame('dtype').T
