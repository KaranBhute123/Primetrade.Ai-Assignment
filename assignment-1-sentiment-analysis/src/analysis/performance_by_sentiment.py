"""
02 · Performance by Sentiment

Key metrics: PnL, win rate, avg trade size, volume aggregated by sentiment label.
"""

import sys
from pathlib import Path
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from src.data_loader import load_all, SENTIMENT_ORDER, SENTIMENT_COLORS
from src.feature_engineering import add_trade_features, get_sentiment_summary
from src.visualization import set_style, save_fig, bar_by_sentiment, win_rate_bar
set_style()


# Load & prepare data
merged, fg = load_all()
merged = add_trade_features(merged)

# Get sentiment aggregation
summary = get_sentiment_summary(merged)
print("\n=== Sentiment Performance Summary ===")
print(summary[[
    'sentiment', 'total_trades', 'total_pnl', 'win_rate_pct',
    'avg_pnl_per_trade', 'total_volume_usd', 'unique_traders'
]].to_string(index=False))

# Calculate additional metrics
print("\n=== Key Insights ===")
best_sentiment = summary.loc[summary['total_pnl'].idxmax(), 'sentiment']
worst_sentiment = summary.loc[summary['total_pnl'].idxmin(), 'sentiment']
print(f"Best performing sentiment: {best_sentiment} (${summary['total_pnl'].max():,.0f})")
print(f"Worst performing sentiment: {worst_sentiment} (${summary['total_pnl'].min():,.0f})")
print(f"Highest win rate: {summary['win_rate_pct'].max():.1f}% ({summary.loc[summary['win_rate_pct'].idxmax(), 'sentiment']})")


# Visualizations
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Plot 1: Total PnL by sentiment
bar_by_sentiment(summary, 'sentiment', 'total_pnl', axes[0, 0],
                title='Total PnL by Sentiment', ylabel='PnL (USD)', fmt_millions=True)

# Plot 2: Win rate by sentiment
win_rate_bar(summary, ax=axes[0, 1], title='Win Rate by Sentiment')

# Plot 3: Avg PnL per trade
bar_by_sentiment(summary, 'sentiment', 'avg_pnl_per_trade', axes[1, 0],
                title='Average PnL per Trade', ylabel='Avg PnL (USD)')

# Plot 4: Volume by sentiment
summary['volume_millions'] = summary['total_volume_usd'] / 1e6
bar_by_sentiment(summary, 'sentiment', 'volume_millions', axes[1, 1],
                title='Total Trading Volume', ylabel='Volume ($M)')

plt.tight_layout()
save_fig(fig, '02_performance_by_sentiment')

# Distribution details 
print("\n=== Volume & Trader Distribution ===")
for _, row in summary.iterrows():
    print(f"{row['sentiment']:15s}: {row['total_trades']:6,.0f} trades | "
          f"${row['total_volume_usd']/1e6:7.1f}M | "
          f"{row['unique_traders']:3.0f} traders | "
          f"Win: {row['win_rate_pct']:5.1f}%")
