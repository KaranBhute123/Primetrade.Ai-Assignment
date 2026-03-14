"""
06 · Contrarian vs Momentum

Compare performance of contrarian trades (buy in fear, sell in greed) 
vs momentum trades (follow the prevailing sentiment).
"""

import sys
from pathlib import Path
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from src.data_loader import load_all, SENTIMENT_ORDER, SENTIMENT_COLORS, SENTIMENT_BROAD
from src.feature_engineering import add_trade_features, get_contrarian_summary
from src.visualization import set_style, save_fig
set_style()


# Load & prepare data
merged, fg = load_all()
merged = add_trade_features(merged)

# Get contrarian/momentum summary
contrarian_summary = get_contrarian_summary(merged)
print("\n=== Contrarian vs Momentum Performance ===")
print(contrarian_summary.to_string(index=False))

# Manual aggregation for more detail
closing = merged[merged['is_closing']].copy()

# Contrarian trades
contrarian_mask = merged['is_contrarian']
contrarian_trades = closing[closing['is_contrarian']]
contrarian_wr = (contrarian_trades['is_profitable'].sum() / len(contrarian_trades) * 100) if len(contrarian_trades) > 0 else 0
contrarian_pnl = contrarian_trades['closed_pnl'].sum()
contrarian_avg = contrarian_trades['closed_pnl'].mean()

# Momentum trades
momentum_mask = merged['is_momentum']
momentum_trades = closing[closing['is_momentum']]
momentum_wr = (momentum_trades['is_profitable'].sum() / len(momentum_trades) * 100) if len(momentum_trades) > 0 else 0
momentum_pnl = momentum_trades['closed_pnl'].sum()
momentum_avg = momentum_trades['closed_pnl'].mean()

# Neutral trades (neither contrarian nor momentum)
neutral_mask = ~(contrarian_mask | momentum_mask)
neutral_trades = closing[neutral_mask]
neutral_wr = (neutral_trades['is_profitable'].sum() / len(neutral_trades) * 100) if len(neutral_trades) > 0 else 0
neutral_pnl = neutral_trades['closed_pnl'].sum()
neutral_avg = neutral_trades['closed_pnl'].mean()

print("\n=== Trade Classification Summary ===")
print(f"Contrarian trades: {len(contrarian_trades):6,} | Win rate: {contrarian_wr:5.1f}% | "
      f"Total PnL: ${contrarian_pnl:12,.0f} | Avg: ${contrarian_avg:8,.0f}")
print(f"Momentum trades:   {len(momentum_trades):6,} | Win rate: {momentum_wr:5.1f}% | "
      f"Total PnL: ${momentum_pnl:12,.0f} | Avg: ${momentum_avg:8,.0f}")
print(f"Neutral trades:    {len(neutral_trades):6,} | Win rate: {neutral_wr:5.1f}% | "
      f"Total PnL: ${neutral_pnl:12,.0f} | Avg: ${neutral_avg:8,.0f}")

# By broad sentiment
print("\n=== Contrarian vs Momentum by Sentiment Regime ===")
for broad_sent in ['Fear Zone', 'Neutral', 'Greed Zone']:
    # Filter closing trades by sentiment regime
    closing_sent = closing[closing['sentiment_broad'] == broad_sent]
    
    # Get contrarian and momentum trades from this sentiment subset
    contrarian_sub = closing_sent[closing_sent['is_contrarian']]
    momentum_sub = closing_sent[closing_sent['is_momentum']]
    
    if len(contrarian_sub) > 0:
        c_wr = contrarian_sub['is_profitable'].sum() / len(contrarian_sub) * 100
        c_pnl = contrarian_sub['closed_pnl'].sum()
    else:
        c_wr, c_pnl = 0, 0
    
    if len(momentum_sub) > 0:
        m_wr = momentum_sub['is_profitable'].sum() / len(momentum_sub) * 100
        m_pnl = momentum_sub['closed_pnl'].sum()
    else:
        m_wr, m_pnl = 0, 0
    
    print(f"\n{broad_sent}:")
    print(f"  Contrarian: {len(contrarian_sub):5,} trades | {c_wr:5.1f}% WR | ${c_pnl:12,.0f}")
    print(f"  Momentum:   {len(momentum_sub):5,} trades | {m_wr:5.1f}% WR | ${m_pnl:12,.0f}")


# Visualizations 
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Plot 1: Trade count comparison
styles = ['Contrarian', 'Momentum', 'Neutral']
trade_counts = [len(contrarian_trades), len(momentum_trades), len(neutral_trades)]
colors_bar = ['#D62728', '#2CA02C', '#7F7F7F']
bars1 = axes[0, 0].bar(styles, trade_counts, color=colors_bar, edgecolor='white', alpha=0.7)
axes[0, 0].set_title('Trade Count by Strategy Type', fontweight='bold')
axes[0, 0].set_ylabel('Number of Trades')
for bar, val in zip(bars1, trade_counts):
    axes[0, 0].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 5,
                   f'{val:,}', ha='center', va='bottom', fontsize=9)

# Plot 2: Win rate comparison
win_rates = [contrarian_wr, momentum_wr, neutral_wr]
bars2 = axes[0, 1].bar(styles, win_rates, color=colors_bar, edgecolor='white', alpha=0.7)
axes[0, 1].axhline(50, color='black', linestyle='--', linewidth=1, alpha=0.6)
axes[0, 1].set_title('Win Rate by Strategy Type', fontweight='bold')
axes[0, 1].set_ylabel('Win Rate (%)')
axes[0, 1].set_ylim(0, max(win_rates) * 1.15)
for bar, val in zip(bars2, win_rates):
    axes[0, 1].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                   f'{val:.1f}%', ha='center', va='bottom', fontsize=9)

# Plot 3: Total PnL comparison
pnls = [contrarian_pnl, momentum_pnl, neutral_pnl]
colors_pnl = ['#2CA02C' if p > 0 else '#D62728' for p in pnls]
bars3 = axes[1, 0].bar(styles, pnls, color=colors_pnl, edgecolor='white', alpha=0.7)
axes[1, 0].axhline(0, color='black', linestyle='-', linewidth=0.8)
axes[1, 0].set_title('Total PnL by Strategy Type', fontweight='bold')
axes[1, 0].set_ylabel('Total PnL (USD)')
for bar, val in zip(bars3, pnls):
    axes[1, 0].text(bar.get_x() + bar.get_width()/2, val * (1.02 if val > 0 else 0.98),
                   f'${val/1e6:.1f}M', ha='center', va='bottom' if val > 0 else 'top', fontsize=9)

# Plot 4: Strategy breakdown by sentiment regime
contrarian_by_broad = contrarian_trades.groupby('sentiment_broad', observed=True).size()
momentum_by_broad = momentum_trades.groupby('sentiment_broad', observed=True).size()
neutral_by_broad = neutral_trades.groupby('sentiment_broad', observed=True).size()

x_pos = np.arange(3)
width = 0.25

c_counts = [contrarian_by_broad.get('Fear Zone', 0), 
            contrarian_by_broad.get('Neutral', 0),
            contrarian_by_broad.get('Greed Zone', 0)]
m_counts = [momentum_by_broad.get('Fear Zone', 0),
            momentum_by_broad.get('Neutral', 0),
            momentum_by_broad.get('Greed Zone', 0)]
n_counts = [neutral_by_broad.get('Fear Zone', 0),
            neutral_by_broad.get('Neutral', 0),
            neutral_by_broad.get('Greed Zone', 0)]

axes[1, 1].bar(x_pos - width, c_counts, width, label='Contrarian', color='#D62728', alpha=0.7)
axes[1, 1].bar(x_pos, m_counts, width, label='Momentum', color='#2CA02C', alpha=0.7)
axes[1, 1].bar(x_pos + width, n_counts, width, label='Neutral', color='#7F7F7F', alpha=0.7)
axes[1, 1].set_title('Trade Distribution by Sentiment Regime', fontweight='bold')
axes[1, 1].set_ylabel('Number of Trades')
axes[1, 1].set_xticks(x_pos)
axes[1, 1].set_xticklabels(['Fear Zone', 'Neutral', 'Greed Zone'])
axes[1, 1].legend(fontsize=9)

plt.tight_layout()
save_fig(fig, '06_contrarian_momentum')

# Key insight
print("\n=== Key Insights ===")
if contrarian_wr > momentum_wr:
    diff = contrarian_wr - momentum_wr
    print(f"[+] Contrarian trades outperform momentum by {diff:.1f} percentage points")
else:
    diff = momentum_wr - contrarian_wr
    print(f"[+] Momentum trades outperform contrarian by {diff:.1f} percentage points")

if contrarian_pnl > momentum_pnl:
    print(f"[+] Contrarian strategy generated ${(contrarian_pnl - momentum_pnl)/1e6:.1f}M more PnL")
else:
    print(f"[+] Momentum strategy generated ${(momentum_pnl - contrarian_pnl)/1e6:.1f}M more PnL")
