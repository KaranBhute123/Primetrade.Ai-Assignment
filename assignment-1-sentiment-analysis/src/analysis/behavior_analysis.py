"""
03 · Behavior Analysis

Trade frequency, size distribution, volume patterns by sentiment.
"""

import sys
from pathlib import Path
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from src.data_loader import load_all, SENTIMENT_ORDER, SENTIMENT_COLORS
from src.feature_engineering import add_trade_features, get_sentiment_summary, get_daily_summary
from src.visualization import set_style, save_fig, bar_by_sentiment
set_style()


# Load & prepare data
merged, fg = load_all()
merged = add_trade_features(merged)

# Get aggregations
summary = get_sentiment_summary(merged)
daily = get_daily_summary(merged)

print("\n=== Trade Behavior by Sentiment ===")
print(summary[[
    'sentiment', 'trades_per_day', 'avg_trade_size_usd', 'total_volume_usd'
]].to_string(index=False))

# Trade frequency analysis
print("\n=== Trade Frequency ===")
for _, row in summary.iterrows():
    total_trades = row['total_trades']
    unique_days = row['unique_days']
    trades_per_day = row['trades_per_day']
    print(f"{row['sentiment']:15s}: {total_trades:7,.0f} trades over {unique_days:3.0f} days "
          f"({trades_per_day:6.1f} per day)")

# Size distribution
size_by_sentiment = merged.groupby('sentiment', observed=True).agg({
    'size_usd': ['mean', 'median', 'std', 'min', 'max']
}).round(0)
print("\n=== Trade Size Distribution (USD) ===")
print(size_by_sentiment)


# Visualizations 
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Plot 1: Trades per day
bar_by_sentiment(summary, 'sentiment', 'trades_per_day', axes[0, 0],
                title='Avg Trades per Day', ylabel='Trades/day')

# Plot 2: Avg trade size
bar_by_sentiment(summary, 'sentiment', 'avg_trade_size_usd', axes[0, 1],
                title='Average Trade Size', ylabel='Size (USD)')

# Plot 3: Trade size distribution (box plot)
closes = merged[merged['is_closing']].copy()
# Clip for readability
clip_size = closes['size_usd'].quantile(0.95)
plot_df = closes[closes['size_usd'] <= clip_size]

palette = {s: SENTIMENT_COLORS.get(s, "#999") for s in SENTIMENT_ORDER}
sns.boxplot(data=plot_df, x='sentiment', y='size_usd',
           order=SENTIMENT_ORDER, hue='sentiment', palette=palette,
           width=0.5, linewidth=0.8, legend=False,
           flierprops=dict(marker='.', markersize=2, alpha=0.3),
           ax=axes[1, 0])
axes[1, 0].set_title('Trade Size Distribution (clipped at 95th %ile)', fontweight='bold')
axes[1, 0].set_xlabel('')
axes[1, 0].set_ylabel('Trade Size (USD)')
axes[1, 0].tick_params(axis='x', rotation=15)

# Plot 4: Daily volume trends
daily_volume = daily.sort_values('date')
daily_volume_grouped = daily_volume.groupby('sentiment', observed=True)['total_volume_usd'].mean()
ordered_vol = daily_volume_grouped.reindex(SENTIMENT_ORDER)
colors = [SENTIMENT_COLORS.get(s, "#999") for s in ordered_vol.index]
axes[1, 1].bar(ordered_vol.index, ordered_vol.values / 1e6, color=colors, edgecolor='white')
axes[1, 1].set_title('Average Daily Volume by Sentiment', fontweight='bold')
axes[1, 1].set_xlabel('')
axes[1, 1].set_ylabel('Volume ($M)')
axes[1, 1].tick_params(axis='x', rotation=15)

plt.tight_layout()
save_fig(fig, '03_behavior_analysis')


# Volume concentration 
print("\n=== Volume Concentration ===")
for _, row in summary.iterrows():
    pct_of_total = (row['total_volume_usd'] / summary['total_volume_usd'].sum()) * 100
    print(f"{row['sentiment']:15s}: {pct_of_total:.1f}% of total volume")
