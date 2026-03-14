"""
07 · Liquidation Risk Analysis

Track liquidation events, forced closes, drawdown patterns by sentiment.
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
from src.feature_engineering import add_trade_features
from src.visualization import set_style, save_fig
set_style()


# Load & prepare data
merged, fg = load_all()
merged = add_trade_features(merged)

# Identify liquidations
liquidations = merged[merged['is_liquidation']].copy()
forced_close = merged[merged['direction'].isin(['Liquidated Isolated Short', 'Auto-Deleveraging'])].copy()

print("\n=== Liquidation Events ===")
print(f"Total liquidation events: {len(liquidations):,}")
print(f"Total forced closes: {len(forced_close):,}")
print(f"Unique accounts liquidated: {liquidations['account'].nunique()}")
print(f"Liquidations as % of all trades: {len(liquidations) / len(merged) * 100:.2f}%")

# By sentiment
print("\n=== Liquidations by Sentiment ===")
liq_by_sentiment = liquidations.groupby('sentiment', observed=True).agg({
    'trade_id': 'count',
    'closed_pnl': 'sum',
    'account': 'nunique'
}).rename(columns={'trade_id': 'count', 'account': 'unique_accounts'})
liq_by_sentiment = liq_by_sentiment.reindex(SENTIMENT_ORDER)

for sent in liq_by_sentiment.index:
    row = liq_by_sentiment.loc[sent]
    pct_of_sent = (row['count'] / len(merged[merged['sentiment'] == sent]) * 100) if sent in merged['sentiment'].values else 0
    print(f"{sent:15s}: {row['count']:5.0f} events (${row['closed_pnl']:12,.0f}) | "
          f"{row['unique_accounts']:3.0f} accounts | {pct_of_sent:5.2f}% of sentiment trades")

# Largest losses
print("\n=== Largest Liquidation Losses ===")
largest_liq = liquidations.nsmallest(10, 'closed_pnl')[['date', 'account', 'coin', 'closed_pnl', 'sentiment']]
for i, (_, row) in enumerate(largest_liq.iterrows(), 1):
    print(f"{i:2d}. {row['account'][:12]} - {row['coin']:6s} ({row['sentiment']:15s}) | "
          f"${row['closed_pnl']:12,.0f}")

# Risk metrics by trader
print("\n=== Liquidation Risk by Account ===")
account_liq_risk = merged.groupby('account').agg({
    'trade_id': 'count',
    'is_liquidation': 'sum',
}).rename(columns={'trade_id': 'total_trades', 'is_liquidation': 'liquidations'})
account_liq_risk['liq_pct'] = (account_liq_risk['liquidations'] / account_liq_risk['total_trades'] * 100)
account_liq_risk = account_liq_risk[account_liq_risk['liquidations'] > 0].sort_values('liq_pct', ascending=False)

print(f"\nAccounts with highest liquidation risk (top 10):")
for account, row in account_liq_risk.head(10).iterrows():
    liquidations_count = int(row['liquidations']) if pd.notna(row['liquidations']) else 0
    total_trades_count = int(row['total_trades']) if pd.notna(row['total_trades']) else 0
    print(f"  {account:20s}: {row['liq_pct']:5.2f}% ({liquidations_count}/{total_trades_count} trades)")


# Visualizations
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Plot 1: Liquidation count by sentiment
liq_counts = [liq_by_sentiment.loc[s, 'count'] if s in liq_by_sentiment.index else 0 for s in SENTIMENT_ORDER]
liq_counts = [int(c) if pd.notna(c) else 0 for c in liq_counts]
colors = [SENTIMENT_COLORS.get(s, "#999") for s in SENTIMENT_ORDER]
bars1 = axes[0, 0].bar(SENTIMENT_ORDER, liq_counts, color=colors, edgecolor='white', alpha=0.7)
axes[0, 0].set_title('Liquidation Count by Sentiment', fontweight='bold')
axes[0, 0].set_ylabel('Number of Liquidations')
axes[0, 0].tick_params(axis='x', rotation=15)
for bar, val in zip(bars1, liq_counts):
    axes[0, 0].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                   f'{val}', ha='center', va='bottom', fontsize=9)

# Plot 2: Average liquidation loss by sentiment
avg_liq_loss = []
for sent in SENTIMENT_ORDER:
    liq_sent = liquidations[liquidations['sentiment'] == sent]
    if len(liq_sent) > 0:
        avg_liq_loss.append(liq_sent['closed_pnl'].mean())
    else:
        avg_liq_loss.append(0)

bars2 = axes[0, 1].bar(SENTIMENT_ORDER, avg_liq_loss, color=colors, edgecolor='white', alpha=0.7)
axes[0, 1].set_title('Average Liquidation Loss by Sentiment', fontweight='bold')
axes[0, 1].set_ylabel('Average Loss (USD)')
axes[0, 1].tick_params(axis='x', rotation=15)
for bar, val in zip(bars2, avg_liq_loss):
    axes[0, 1].text(bar.get_x() + bar.get_width()/2, val - 1000,
                   f'${val/1000:.1f}k', ha='center', va='top', fontsize=9)

# Plot 3: Liquidation PnL distribution
closed_liq = liquidations[liquidations['is_closing']]
axes[1, 0].hist(closed_liq['closed_pnl'], bins=30, color='#D62728', edgecolor='white', alpha=0.7)
axes[1, 0].axvline(closed_liq['closed_pnl'].mean(), color='#FF7F0E', linestyle='--', 
                   linewidth=2, label=f'Mean: ${closed_liq["closed_pnl"].mean():,.0f}')
axes[1, 0].set_title('Distribution of Liquidation Losses', fontweight='bold')
axes[1, 0].set_xlabel('Closed PnL (USD)')
axes[1, 0].set_ylabel('Frequency')
axes[1, 0].legend(fontsize=9)

# Plot 4: Liquidation risk by trader (top 15 most risky)
risky_accounts = account_liq_risk.head(15).sort_values('liq_pct')
short_accs = [acc[:12] + '…' for acc in risky_accounts.index]
axes[1, 1].barh(range(len(risky_accounts)), risky_accounts['liq_pct'], 
               color='#D62728', edgecolor='white', alpha=0.7)
axes[1, 1].set_yticks(range(len(risky_accounts)))
axes[1, 1].set_yticklabels(short_accs, fontsize=8)
axes[1, 1].set_title('Top 15 Traders by Liquidation Risk', fontweight='bold')
axes[1, 1].set_xlabel('Liquidation Rate (%)')

plt.tight_layout()
save_fig(fig, '07_liquidation_risk')

# Summary statistics 
print("\n=== Overall Risk Summary ===")
total_liq_loss = liquidations['closed_pnl'].sum()
total_all_loss = merged[merged['closed_pnl'] < 0]['closed_pnl'].sum()
liq_loss_pct = (total_liq_loss / total_all_loss * 100) if total_all_loss != 0 else 0

print(f"Total loss from liquidations: ${total_liq_loss:,.0f}")
print(f"Total loss from all trades: ${total_all_loss:,.0f}")
print(f"Liquidations as % of total losses: {liq_loss_pct:.1f}%")
print(f"Average loss per liquidation: ${liquidations['closed_pnl'].mean():,.0f}")
print(f"Median loss per liquidation: ${liquidations['closed_pnl'].median():,.0f}")
