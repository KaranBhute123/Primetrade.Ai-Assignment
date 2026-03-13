"""
05 · Per-Trader Analysis

Trader rankings, quality metrics, performance distribution.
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
from src.feature_engineering import add_trade_features, get_trader_overall, get_trader_summary
from src.visualization import set_style, save_fig
set_style()


# Load & prepare data
merged, fg = load_all()
merged = add_trade_features(merged)

# Get trader aggregations
trader_overall = get_trader_overall(merged)
trader_by_sentiment = get_trader_summary(merged)

print("\n=== Top 10 Traders by Total PnL ===")
top_traders = trader_overall.head(10)[[
    'rank', 'short_account', 'total_pnl', 'win_rate_pct', 'total_trades', 'profit_factor'
]]
print(top_traders.to_string(index=False))

print("\n=== Trader Statistics ===")
print(f"Total unique traders: {len(trader_overall)}")
print(f"Positive PnL traders: {(trader_overall['total_pnl'] > 0).sum()}")
print(f"Mean PnL per trader: ${trader_overall['total_pnl'].mean():,.0f}")
print(f"Median PnL per trader: ${trader_overall['total_pnl'].median():,.0f}")
print(f"Mean win rate: {trader_overall['win_rate_pct'].mean():.1f}%")
print(f"Highest single win: ${trader_overall['best_trade'].max():,.0f}")
print(f"Worst single loss: ${trader_overall['worst_trade'].min():,.0f}")


#  Visualizations 
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Plot 1: Top 15 traders by PnL
top_15 = trader_overall.head(15).sort_values('total_pnl')
colors_pnl = ['#2CA02C' if x > 0 else '#D62728' for x in top_15['total_pnl']]
axes[0, 0].barh(range(len(top_15)), top_15['total_pnl'], color=colors_pnl, edgecolor='white')
axes[0, 0].set_yticks(range(len(top_15)))
axes[0, 0].set_yticklabels(top_15['short_account'], fontsize=8)
axes[0, 0].axvline(0, color='black', linestyle='-', linewidth=0.8)
axes[0, 0].set_title('Top 15 Traders by Total PnL', fontweight='bold')
axes[0, 0].set_xlabel('Total PnL (USD)')
axes[0, 0].set_ylabel('')

# Plot 2: Win rate distribution
axes[0, 1].hist(trader_overall['win_rate_pct'], bins=20, color='#1F77B4', edgecolor='white', alpha=0.7)
axes[0, 1].axvline(50, color='black', linestyle='--', linewidth=1.5, label='50% baseline')
axes[0, 1].axvline(trader_overall['win_rate_pct'].mean(), color='#FF7F0E', linestyle='--', 
                   linewidth=1.5, label=f'Mean: {trader_overall["win_rate_pct"].mean():.1f}%')
axes[0, 1].set_title('Win Rate Distribution Across Traders', fontweight='bold')
axes[0, 1].set_xlabel('Win Rate (%)')
axes[0, 1].set_ylabel('Number of Traders')
axes[0, 1].legend(fontsize=9)

# Plot 3: Profit factor vs Win rate scatter
pf_valid = trader_overall[trader_overall['profit_factor'].notna()]
scatter = axes[1, 0].scatter(pf_valid['win_rate_pct'], pf_valid['profit_factor'],
                            s=pf_valid['total_trades']/2, alpha=0.4, color='#1F77B4')
axes[1, 0].axvline(50, color='gray', linestyle='--', alpha=0.5)
axes[1, 0].axhline(1, color='gray', linestyle='--', alpha=0.5)
axes[1, 0].set_title('Profit Factor vs Win Rate', fontweight='bold')
axes[1, 0].set_xlabel('Win Rate (%)')
axes[1, 0].set_ylabel('Profit Factor (wins/|losses|)')
axes[1, 0].set_ylim(0, 5)

# Plot 4: PnL vs Total Volume
pnl_vol = trader_overall.head(30)
scatter2 = axes[1, 1].scatter(pnl_vol['total_volume']/1e6, pnl_vol['total_pnl']/1e6,
                             s=100, alpha=0.6, c=pnl_vol['win_rate_pct'], 
                             cmap='RdYlGn', edgecolor='white', linewidth=0.5)
axes[1, 1].axhline(0, color='black', linestyle='-', linewidth=0.8)
axes[1, 1].set_title('Top 30 Traders: Volume vs PnL', fontweight='bold')
axes[1, 1].set_xlabel('Total Volume Traded ($M)')
axes[1, 1].set_ylabel('Total PnL ($M)')
cbar = plt.colorbar(scatter2, ax=axes[1, 1])
cbar.set_label('Win Rate (%)', fontsize=9)

plt.tight_layout()
save_fig(fig, '05_per_trader_analysis')


#  Performance distribution 
print("\n=== Profitability Distribution ===")
bins = [-np.inf, -100000, 0, 100000, 500000, np.inf]
labels = ['Loss > $100k', 'Loss $0-$100k', 'Profit $0-$100k', 'Profit $100k-$500k', 'Profit > $500k']
trader_overall['pnl_bin'] = pd.cut(trader_overall['total_pnl'], bins=bins, labels=labels)
print(trader_overall['pnl_bin'].value_counts().sort_index())

# Trader by sentiment performance
print("\n=== Top Traders' Sentiment Performance ===")
top_trader = trader_overall.iloc[0]
top_trader_account = top_trader['account']
trader_sent = trader_by_sentiment[trader_by_sentiment['account'] == top_trader_account]
if len(trader_sent) > 0:
    print(f"\nTop trader ({top_trader['short_account']}) by sentiment:")
    print(trader_sent[[
        'sentiment', 'total_trades', 'total_pnl', 'win_rate_pct'
    ]].to_string(index=False))
