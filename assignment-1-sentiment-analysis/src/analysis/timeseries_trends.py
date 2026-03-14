"""
09 · Time-Series Trends

Rolling metrics, cumulative PnL, sentiment regime duration, trend analysis.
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
from src.feature_engineering import add_trade_features, get_daily_summary
from src.visualization import set_style, save_fig, timeseries_with_fg
set_style()


# Load & prepare data
merged, fg = load_all()
merged = add_trade_features(merged)

# Get daily aggregation
daily = get_daily_summary(merged)

print("\n=== Daily Trading Summary ===")
print(f"Date range: {daily['date'].min().date()} -> {daily['date'].max().date()}")
print(f"Total trading days: {len(daily)}")
print(f"Transactions: {daily['total_trades'].sum():,.0f}")
print(f"Total volume: ${daily['total_volume_usd'].sum()/1e6:,.1f}M")
print(f"Total PnL: ${daily['total_pnl'].sum():,.0f}")

# Daily stats
print("\n=== Daily Metrics Summary ===")
print(f"Avg trades per day: {daily['total_trades'].mean():.0f}")
print(f"Avg volume per day: ${daily['total_volume_usd'].mean()/1e6:.1f}M")
print(f"Avg PnL per day: ${daily['total_pnl'].mean():,.0f}")
print(f"Best day: ${daily['total_pnl'].max():,.0f} ({daily.loc[daily['total_pnl'].idxmax(), 'date'].date()})")
print(f"Worst day: ${daily['total_pnl'].min():,.0f} ({daily.loc[daily['total_pnl'].idxmin(), 'date'].date()})")

# Sentiment regime analysis
print("\n=== Sentiment Regime Length ===")
daily['sentiment_group'] = (daily['sentiment'] != daily['sentiment'].shift()).cumsum()
regime_length = daily.groupby(['sentiment_group', 'sentiment']).size().rename('duration')
regime_start = daily.groupby('sentiment_group')['date'].first()
regime_end = daily.groupby('sentiment_group')['date'].last()

print("Regime transitions and duration:")
for _, row in daily.groupby('sentiment_group')[['date', 'sentiment']].first().iterrows():
    group_id = row.name
    sentiment = row['sentiment']
    start = regime_start[group_id].date()
    end = regime_end[group_id].date()
    duration = (end - start).days + 1
    pnl = daily[daily['sentiment_group'] == group_id]['total_pnl'].sum()
    print(f"  {sentiment:15s}: {start} -> {end} ({duration:3d} days) | ${pnl:12,.0f}")

# Rolling metrics (7-day)
print("\n=== Rolling Metrics (7-day window) ===")
daily['rolling_pnl_7d'] = daily['total_pnl'].rolling(7).sum()
daily['rolling_volume_7d'] = daily['total_volume_usd'].rolling(7).sum()
daily['rolling_wr_7d'] = (daily['winning_trades'].rolling(7).sum() / 
                          daily['closing_trades'].rolling(7).sum() * 100)

print(f"Current 7-day PnL: ${daily['rolling_pnl_7d'].iloc[-1]:,.0f}")
print(f"Current 7-day volume: ${daily['rolling_volume_7d'].iloc[-1]/1e6:.1f}M")
print(f"Current 7-day WR: {daily['rolling_wr_7d'].iloc[-1]:.1f}%")
print(f"Peak 7-day PnL: ${daily['rolling_pnl_7d'].max():,.0f}")
print(f"Peak 7-day WR: {daily['rolling_wr_7d'].max():.1f}%")

# Cumulative PnL
daily['cumulative_pnl'] = daily['total_pnl'].cumsum()

print("\n=== Performance Milestones ===")
for milestone in [1e6, 5e6, 10e6]:
    rows = daily[daily['cumulative_pnl'] >= milestone]
    if len(rows) > 0:
        first = rows.iloc[0]
        print(f"  ${milestone/1e6:.0f}M reached on {first['date'].date()}")


# Visualizations 
fig, axes = plt.subplots(3, 1, figsize=(16, 12))

# Plot 1: Cumulative PnL with sentiment background
ax1 = axes[0]
for _, row in daily.iterrows():
    color = SENTIMENT_COLORS.get(str(row['sentiment']), '#CCCCCC')
    ax1.axvspan(row['date'], row['date'] + pd.Timedelta(days=1),
                alpha=0.08, color=color, linewidth=0)

ax1.plot(daily['date'], daily['cumulative_pnl']/1e6, color='#1F77B4', linewidth=2, label='Cumulative PnL')
ax1.fill_between(daily['date'], 0, daily['cumulative_pnl']/1e6, alpha=0.2, color='#1F77B4')
ax1.axhline(0, color='black', linestyle='-', linewidth=0.8)
ax1.set_title('Cumulative PnL Over Time with Sentiment Regimes', fontweight='bold', fontsize=12)
ax1.set_ylabel('Cumulative PnL ($M)')
ax1.set_xlabel('')
ax1.legend(fontsize=10)
ax1.grid(True, alpha=0.2)

# Plot 2: Daily metrics with dual axis
ax2 = axes[1]
ax2_twin = ax2.twinx()

# Daily PnL bars
colors_daily = ['#2CA02C' if x > 0 else '#D62728' for x in daily['total_pnl']]
ax2.bar(daily['date'], daily['total_pnl']/1e6, color=colors_daily, alpha=0.3, width=0.8, label='Daily PnL')
ax2.set_ylabel('Daily PnL ($M)', color='#1F77B4')
ax2.tick_params(axis='y', labelcolor='#1F77B4')
ax2.axhline(0, color='black', linestyle='-', linewidth=0.8)

# Daily win rate
ax2_twin.plot(daily['date'], daily['daily_win_rate'], color='#FF7F0E', linewidth=1.5, 
              label='Daily Win Rate', alpha=0.8)
ax2_twin.axhline(50, color='gray', linestyle='--', alpha=0.5)
ax2_twin.set_ylabel('Win Rate (%)', color='#FF7F0E')
ax2_twin.tick_params(axis='y', labelcolor='#FF7F0E')
ax2.set_title('Daily PnL & Win Rate Timeline', fontweight='bold', fontsize=12)
ax2.set_xlabel('')

# Plot 3: Rolling PnL with moving average
ax3 = axes[2]
for _, row in daily.iterrows():
    color = SENTIMENT_COLORS.get(str(row['sentiment']), '#CCCCCC')
    ax3.axvspan(row['date'], row['date'] + pd.Timedelta(days=1),
                alpha=0.08, color=color, linewidth=0)

ax3.plot(daily['date'], daily['rolling_pnl_7d']/1e6, color='#17BECF', linewidth=2, label='7-day rolling PnL')
ax3.fill_between(daily['date'], 0, daily['rolling_pnl_7d']/1e6, alpha=0.2, color='#17BECF')
ax3.axhline(0, color='black', linestyle='-', linewidth=0.8)
ax3.set_title('7-Day Rolling PnL with Sentiment Regimes', fontweight='bold', fontsize=12)
ax3.set_ylabel('Rolling PnL ($M)')
ax3.set_xlabel('Date')
ax3.legend(fontsize=10)
ax3.grid(True, alpha=0.2)

plt.tight_layout()
save_fig(fig, '09_timeseries_trends')


# Additional trends analysis
fig2, axes2 = plt.subplots(2, 2, figsize=(14, 10))

# Plot 1: Volume over time
timeseries_with_fg(daily, metric_col='total_volume_usd', ax1=axes2[0, 0],
                   title='Trading Volume Over Time', ylabel='Volume (USD)')

# Plot 2: Win rate over time
timeseries_with_fg(daily, metric_col='daily_win_rate', ax1=axes2[0, 1],
                   title='Daily Win Rate Over Time', ylabel='Win Rate (%)')

# Plot 3: Distribution of daily PnL
axes2[1, 0].hist(daily['total_pnl']/1e6, bins=30, color='#1F77B4', edgecolor='white', alpha=0.7)
axes2[1, 0].axvline(daily['total_pnl'].mean()/1e6, color='#FF7F0E', linestyle='--', 
                    linewidth=2, label=f'Mean: ${daily["total_pnl"].mean()/1e6:.2f}M')
axes2[1, 0].axvline(0, color='black', linestyle='-', linewidth=0.8)
axes2[1, 0].set_title('Distribution of Daily PnL', fontweight='bold')
axes2[1, 0].set_xlabel('Daily PnL ($M)')
axes2[1, 0].set_ylabel('Frequency')
axes2[1, 0].legend(fontsize=9)

# Plot 4: Sentiment cycle: average daily metrics
sentiment_daily_stats = daily.groupby('sentiment', observed=True).agg({
    'total_pnl': 'mean',
    'daily_win_rate': 'mean',
    'total_trades': 'mean',
    'total_volume_usd': 'mean',
}).reindex(SENTIMENT_ORDER)

x_pos = np.arange(len(SENTIMENT_ORDER))
width = 0.2

colors = [SENTIMENT_COLORS.get(s, "#999") for s in SENTIMENT_ORDER]

ax_twin2 = axes2[1, 1].twinx()
bars1 = axes2[1, 1].bar(x_pos - width/2, sentiment_daily_stats['total_pnl']/1e6, 
                         width, label='Avg PnL', color='#1F77B4', alpha=0.7)
line = ax_twin2.plot(x_pos, sentiment_daily_stats['daily_win_rate'], 
                      color='#FF7F0E', marker='o', linewidth=2, markersize=6, label='Avg WR')

axes2[1, 1].set_title('Average Metrics by Sentiment Regime', fontweight='bold')
axes2[1, 1].set_xlabel('Sentiment')
axes2[1, 1].set_ylabel('Avg Daily PnL ($M)', color='#1F77B4')
axes2[1, 1].set_xticks(x_pos)
axes2[1, 1].set_xticklabels(SENTIMENT_ORDER, rotation=15)
axes2[1, 1].tick_params(axis='y', labelcolor='#1F77B4')
ax_twin2.set_ylabel('Avg Win Rate (%)', color='#FF7F0E')
ax_twin2.tick_params(axis='y', labelcolor='#FF7F0E')
ax_twin2.axhline(50, color='gray', linestyle='--', alpha=0.5)

# Add legend
lines1, labels1 = axes2[1, 1].get_legend_handles_labels()
lines2, labels2 = ax_twin2.get_legend_handles_labels()
axes2[1, 1].legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=9)

plt.tight_layout()
save_fig(fig2, '09_timeseries_analysis_extended')

print("\n=== Analysis Complete ===")
print(f"Total figures saved: 2 (09_timeseries_trends and 09_timeseries_analysis_extended)")
