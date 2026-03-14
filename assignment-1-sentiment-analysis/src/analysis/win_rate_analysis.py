"""
04 · Win Rate Analysis

Win rate, closing trades, profitability by sentiment.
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
from src.feature_engineering import add_trade_features, get_sentiment_summary
from src.visualization import set_style, save_fig, win_rate_bar, box_pnl
set_style()


# Load & prepare data
merged, fg = load_all()
merged = add_trade_features(merged)

# Get aggregations
summary = get_sentiment_summary(merged)
closing_trades = merged[merged['is_closing']]

print("\n=== Win Rate Analysis ===")
print(summary[[
    'sentiment', 'closing_trades', 'winning_trades', 'win_rate_pct', 'total_pnl'
]].to_string(index=False))

# Calculate losing trades
summary['losing_trades'] = summary['closing_trades'] - summary['winning_trades']

print("\n=== Detailed Win/Loss Breakdown ===")
for _, row in summary.iterrows():
    print(f"{row['sentiment']:15s}: {row['winning_trades']:6.0f}W / {row['losing_trades']:6.0f}L "
          f"({row['win_rate_pct']:5.1f}%) | Total: ${row['total_pnl']:12,.0f}")

# Risk-reward analysis
print("\n=== Risk-Reward Analysis ===")
for sent in SENTIMENT_ORDER:
    mask = (closing_trades['sentiment'] == sent)
    trades = closing_trades[mask]
    if len(trades) > 0:
        win_trades = trades[trades['is_profitable']]
        loss_trades = trades[~trades['is_profitable']]
        
        avg_win = win_trades['closed_pnl'].mean() if len(win_trades) > 0 else 0
        avg_loss = loss_trades['closed_pnl'].mean() if len(loss_trades) > 0 else 0
        ratio = abs(avg_win / avg_loss) if avg_loss != 0 else np.nan
        
        print(f"{sent:15s}: Avg Win=${avg_win:8,.0f} | Avg Loss=${avg_loss:8,.0f} | "
              f"Ratio={ratio:.2f}x" if not np.isnan(ratio) else "∞")


# Visualizations 
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Plot 1: Win rate bars
win_rate_bar(summary, ax=axes[0, 0], title='Win Rate by Sentiment (%)')

# Plot 2: Winning vs Losing trades
x_pos = np.arange(len(SENTIMENT_ORDER))
width = 0.35
win_counts = []
loss_counts = []

for sent in SENTIMENT_ORDER:
    row = summary[summary['sentiment'] == sent].iloc[0]
    win_counts.append(row['winning_trades'])
    loss_counts.append(row['losing_trades'])

axes[0, 1].bar(x_pos - width/2, win_counts, width, label='Winning', color='#2CA02C', alpha=0.7)
axes[0, 1].bar(x_pos + width/2, loss_counts, width, label='Losing', color='#D62728', alpha=0.7)
axes[0, 1].set_xlabel('')
axes[0, 1].set_ylabel('Number of Trades')
axes[0, 1].set_title('Winning vs Losing Trades', fontweight='bold')
axes[0, 1].set_xticks(x_pos)
axes[0, 1].set_xticklabels(SENTIMENT_ORDER, rotation=15)
axes[0, 1].legend()

# Plot 3: PnL distribution by sentiment
box_pnl(merged, sentiment_col='sentiment', pnl_col='closed_pnl',
       ax=axes[1, 0], title='PnL Distribution by Sentiment')

# Plot 4: Total PnL by sentiment (comparing wins vs losses impact)
pnl_by_sentiment = []
for sent in SENTIMENT_ORDER:
    row = summary[summary['sentiment'] == sent].iloc[0]
    pnl_by_sentiment.append(row['total_pnl'])

colors = [SENTIMENT_COLORS.get(s, "#999") for s in SENTIMENT_ORDER]
bars = axes[1, 1].bar(SENTIMENT_ORDER, pnl_by_sentiment, color=colors, edgecolor='white')
axes[1, 1].axhline(0, color='black', linestyle='-', linewidth=0.8)
axes[1, 1].set_title('Total PnL by Sentiment', fontweight='bold')
axes[1, 1].set_xlabel('')
axes[1, 1].set_ylabel('Total PnL (USD)')
axes[1, 1].tick_params(axis='x', rotation=15)

# Add value labels
for bar, val in zip(bars, pnl_by_sentiment):
    height = bar.get_height()
    axes[1, 1].text(bar.get_x() + bar.get_width()/2., height * (1.01 if height > 0 else 0.99),
                   f'${val/1e6:.1f}M', ha='center', va='bottom' if height > 0 else 'top', fontsize=9)

plt.tight_layout()
save_fig(fig, '04_win_rate_analysis')


# Profitability threshold
print("\n=== Profitability Summary ===")
total_profitable = summary['winning_trades'].sum()
total_trades_closing = summary['closing_trades'].sum()
overall_wr = (total_profitable / total_trades_closing * 100) if total_trades_closing > 0 else 0
overall_pnl = summary['total_pnl'].sum()

print(f"Overall: {overall_wr:.1f}% win rate | ${overall_pnl:,.0f} total PnL")
print(f"Profitable sentiment count: {(summary['total_pnl'] > 0).sum()}/5")
