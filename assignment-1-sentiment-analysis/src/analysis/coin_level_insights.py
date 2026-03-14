"""
08 · Coin-Level Insights

Performance by cryptocurrency, sentiment effects on specific coins.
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
from src.feature_engineering import add_trade_features, get_coin_summary
from src.visualization import set_style, save_fig
set_style()


# Load & prepare data
merged, fg = load_all()
merged = add_trade_features(merged)

# Get coin-level summary
coin_summary = get_coin_summary(merged, top_n=20)

print("\n=== Top 20 Coins by Trading Volume ===")
top_coins = merged.groupby('coin')['size_usd'].sum().nlargest(20)
for i, (coin, vol) in enumerate(top_coins.items(), 1):
    print(f"{i:2d}. {coin:10s}: ${vol/1e6:10.1f}M")

# Overall coin performance
print("\n=== Coin Performance Summary ===")
coin_overall = merged.groupby('coin').agg({
    'trade_id': 'count',
    'size_usd': 'sum',
    'closed_pnl': 'sum',
}).rename(columns={'trade_id': 'trades', 'size_usd': 'volume'})
coin_overall = coin_overall[coin_overall['volume'] > coin_overall['volume'].quantile(0.2)]  # Filter low volume
coin_overall['pnl_per_trade'] = coin_overall['closed_pnl'] / coin_overall['trades']
coin_overall = coin_overall.sort_values('closed_pnl', ascending=False)

print("\nMost profitable coins (top 10):")
for coin, row in coin_overall.head(10).iterrows():
    print(f"  {coin:10s}: {row['trades']:5.0f} trades | ${row['volume']/1e6:8.1f}M | "
          f"${row['closed_pnl']:12,.0f} | ${row['pnl_per_trade']:8,.0f}/trade")

print("\nLeast profitable coins (bottom 10):")
for coin, row in coin_overall.tail(10).iterrows():
    print(f"  {coin:10s}: {row['trades']:5.0f} trades | ${row['volume']/1e6:8.1f}M | "
          f"${row['closed_pnl']:12,.0f} | ${row['pnl_per_trade']:8,.0f}/trade")

# By sentiment
print("\n=== Top 5 Coins by Sentiment Performance ===")
top5_coins = merged.groupby('coin')['size_usd'].sum().nlargest(5).index.tolist()

for coin in top5_coins:
    coin_data = merged[merged['coin'] == coin]
    print(f"\n{coin}:")
    for sent in SENTIMENT_ORDER:
        sent_data = coin_data[coin_data['sentiment'] == sent]
        if len(sent_data) > 0:
            closing = sent_data[sent_data['is_closing']]
            wr = (closing['is_profitable'].sum() / len(closing) * 100) if len(closing) > 0 else 0
            pnl = closing['closed_pnl'].sum()
            print(f"  {sent:15s}: {len(sent_data):5,} trades | ${sent_data['size_usd'].sum()/1e6:7.1f}M | "
                  f"${pnl:12,.0f} | WR: {wr:5.1f}%")


# Visualizations 
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Plot 1: Top 15 coins by volume
top15_vol = merged.groupby('coin')['size_usd'].sum().nlargest(15).sort_values()
axes[0, 0].barh(range(len(top15_vol)), top15_vol.values/1e6, color='#1F77B4', edgecolor='white', alpha=0.7)
axes[0, 0].set_yticks(range(len(top15_vol)))
axes[0, 0].set_yticklabels(top15_vol.index, fontsize=9)
axes[0, 0].set_title('Top 15 Coins by Trading Volume', fontweight='bold')
axes[0, 0].set_xlabel('Volume ($M)')

# Plot 2: Top coins profit by PnL
top15_pnl = merged.groupby('coin')['closed_pnl'].sum().nlargest(10)
bottom_pnl = merged.groupby('coin')['closed_pnl'].sum().nsmallest(5)
all_pnl = pd.concat([top15_pnl, bottom_pnl]).sort_values()

colors_pnl = ['#2CA02C' if x > 0 else '#D62728' for x in all_pnl.values]
axes[0, 1].barh(range(len(all_pnl)), all_pnl.values/1e6, color=colors_pnl, edgecolor='white', alpha=0.7)
axes[0, 1].set_yticks(range(len(all_pnl)))
axes[0, 1].set_yticklabels(all_pnl.index, fontsize=9)
axes[0, 1].axvline(0, color='black', linestyle='-', linewidth=0.8)
axes[0, 1].set_title('Top/Bottom Coins by Total PnL', fontweight='bold')
axes[0, 1].set_xlabel('Total PnL ($M)')

# Plot 3: Heatmap of top 10 coins x sentiment
top10_coins = merged.groupby('coin')['size_usd'].sum().nlargest(10).index.tolist()
coin_sent_pnl = []
coin_sent_wr = []

for coin in top10_coins:
    coin_data = merged[merged['coin'] == coin]
    pnl_row = []
    wr_row = []
    for sent in SENTIMENT_ORDER:
        sent_data = coin_data[coin_data['sentiment'] == sent]
        closing = sent_data[sent_data['is_closing']]
        pnl_row.append(closing['closed_pnl'].sum() / 1e5)  # Scale for readability
        wr = (closing['is_profitable'].sum() / len(closing) * 100) if len(closing) > 0 else 0
        wr_row.append(wr)
    coin_sent_pnl.append(pnl_row)
    coin_sent_wr.append(wr_row)

coin_sent_pnl_df = pd.DataFrame(coin_sent_pnl, index=top10_coins, columns=SENTIMENT_ORDER)
sns.heatmap(coin_sent_pnl_df, ax=axes[1, 0], cmap='RdYlGn', center=0,
           linewidths=0.5, linecolor='white', annot=True, fmt='.0f',
           cbar_kws={'label': 'PnL ($100k)'})
axes[1, 0].set_title('PnL by Coin × Sentiment', fontweight='bold')
axes[1, 0].set_xlabel('Sentiment')
axes[1, 0].set_ylabel('Coin')
axes[1, 0].tick_params(axis='x', rotation=15)

# Plot 4: Win rate by coin
coin_wr = []
coin_names = []
for coin in top10_coins:
    coin_data = merged[merged['coin'] == coin]
    closing = coin_data[coin_data['is_closing']]
    if len(closing) > 0:
        wr = closing['is_profitable'].sum() / len(closing) * 100
        coin_wr.append(wr)
        coin_names.append(coin)

coin_wr_sorted = sorted(zip(coin_names, coin_wr), key=lambda x: x[1])
coin_names_sorted = [c[0] for c in coin_wr_sorted]
wr_sorted = [c[1] for c in coin_wr_sorted]

bars = axes[1, 1].barh(range(len(coin_names_sorted)), wr_sorted, 
                        color='#1F77B4', edgecolor='white', alpha=0.7)
axes[1, 1].axvline(50, color='black', linestyle='--', linewidth=1, alpha=0.6)
axes[1, 1].set_yticks(range(len(coin_names_sorted)))
axes[1, 1].set_yticklabels(coin_names_sorted, fontsize=9)
axes[1, 1].set_title('Win Rate by Coin', fontweight='bold')
axes[1, 1].set_xlabel('Win Rate (%)')
axes[1, 1].set_xlim(0, 100)

plt.tight_layout()
save_fig(fig, '08_coin_level_insights')

# Correlation analysis 
print("\n=== Correlation: Sentiment -> Performance ===")
print("(Checking if specific coins perform better in certain sentiment regimes)")

for coin in top5_coins:
    coin_data = merged[merged['coin'] == coin]
    sent_performance = []
    
    for sent in SENTIMENT_ORDER:
        sent_data = coin_data[coin_data['sentiment'] == sent]
        closing = sent_data[sent_data['is_closing']]
        if len(closing) > 0:
            wr = closing['is_profitable'].sum() / len(closing) * 100
            sent_performance.append((sent, wr))
    
    best_sent = max(sent_performance, key=lambda x: x[1])
    worst_sent = min(sent_performance, key=lambda x: x[1])
    print(f"\n{coin}:")
    print(f"  Best:  {best_sent[0]:15s} ({best_sent[1]:5.1f}% WR)")
    print(f"  Worst: {worst_sent[0]:15s} ({worst_sent[1]:5.1f}% WR)")
