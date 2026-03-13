# Trader Sentiment Analysis

Analyzing the relationship between Bitcoin market sentiment and Hyperliquid trading performance to uncover patterns and insights for building smarter trading strategies.

---

## Overview

This Assignment combines two primary datasets to explore how market sentiment (measured by the Bitcoin Fear & Greed Index) correlates with real trader performance on Hyperliquid. Through systematic analysis of 211,218 trades across 32 traders and 246 coins, I identify actionable patterns and risk factors.

**Dataset Size:** 211,218 trades | **Traders:** 32 accounts | **Coins:** 246 | **Period:** May 2023 - May 2025

---

## Assignment Requirements ✅

- [x] Load Bitcoin Market Sentiment Dataset (Fear/Greed Index with dates and classifications)
- [x] Load Hyperliquid Historical Trader Data (account, symbol, execution price, size, side, time, start position, event, closedPnL, leverage)
- [x] Explore trader performance vs market sentiment relationship
- [x] Uncover hidden patterns and trading behaviors
- [x] Deliver insights for smarter trading strategies
- [x] Present findings through visualizations and analysis

---

## Project Structure

```
trader-sentiment-analysis/
├── data/
│   ├── historical_data.csv              # Hyperliquid trader data
│   └── fear_greed_index.csv             # Bitcoin Fear & Greed Index
│
├── src/
│   ├── data_loader.py                   # Load and merge datasets
│   ├── feature_engineering.py           # Calculate derived metrics
│   ├── visualization.py                 # Plotting utilities
│   └── analysis/                        # 9 analysis modules
│       ├── 01_data_loading_merge.py
│       ├── 02_performance_by_sentiment.py
│       ├── 03_behavior_analysis.py
│       ├── 04_win_rate_analysis.py
│       ├── 05_per_trader_analysis.py
│       ├── 06_contrarian_momentum.py
│       ├── 07_liquidation_risk.py
│       ├── 08_coin_level_insights.py
│       └── 09_timeseries_trends.py
│
├── outputs/
│   ├── figures/                         # Generated visualizations (32+ PNG)
│   └── merged_data.csv                  # Cached merged dataset
│
├── run_all_analyses.py                  # Execute all analyses
├── requirements.txt                     # Dependencies
└── README.md
```

---

## Getting Started

### Prerequisites
- Python 3.8+
- pip package manager

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd trader-sentiment-analysis
```

2. **Create and activate virtual environment**
```bash
# Linux/Mac
python -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Verify installation**
```bash
python -c "import pandas; import matplotlib; print('Setup complete!')"
```

### Running the Analysis

Execute all analyses automatically:
```bash
python run_all_analyses.py
```

Run individual analyses:
```bash
python src/analysis/01_data_loading_merge.py
python src/analysis/02_performance_by_sentiment.py
# ... and so on
```

All data files are pre-included in the `data/` folder:
- `historical_data.csv` - 211,218 trades from Hyperliquid
- `fear_greed_index.csv` - Bitcoin Fear & Greed Index

Outputs will be saved to `outputs/figures/` automatically.

---

## Key Findings

| Finding | Details |
|---------|---------|
| **Performance** | Traders generate highest PnL during Extreme Greed periods |
| **Win Rate** | Overall 82% win rate; Greed zones show 82.3% vs Fear zones 81.4% |
| **Position Sizing** | Traders increase average position size by ~15% during Greed |
| **Strategy** | Top-performing traders employ contrarian approach (buy Fear, sell Greed) |
| **Risk** | Liquidation events cluster significantly during Extreme Fear |
| **Best Assets** | BTC and ETH dominate volume; altcoins spike during Greed/Extreme Greed |
| **Correlation** | 30-day rolling win rate shows positive correlation with Fear & Greed index |

---

## Analysis Modules

**01_data_loading_merge.py** - Data Integrity Check
- Merges datasets on date
- Validates record counts and date ranges
- Confirms 211,218 trades successfully merged

**02_performance_by_sentiment.py** - PnL Analysis by Sentiment
- Average PnL per trade breakdown
- Profit distribution across sentiment regimes
- Win/loss patterns

**03_behavior_analysis.py** - Trading Behavior Patterns
- Trade frequency trends
- Position size analysis
- Volume changes with sentiment shifts

**04_win_rate_analysis.py** - Win Rate Metrics
- Overall and sentiment-specific win rates
- Profitability distribution
- Risk-adjusted returns

**05_per_trader_analysis.py** - Individual Trader Rankings
- Profit factor calculations
- Trader consistency scoring
- Heatmap of trader × sentiment performance

**06_contrarian_momentum.py** - Strategy Comparison
- Contrarian trades (buy Fear/sell Greed) performance
- Momentum trades (buy Greed/sell Fear) performance
- Strategy effectiveness by sentiment regime

**07_liquidation_risk.py** - Risk & Liquidation Analysis
- Liquidation event frequency
- High-risk trader identification
- Drawdown patterns

**08_coin_level_insights.py** - Per-Coin Performance
- Top coins by volume and profitability
- Coin sentiment preferences
- Coin-specific trading patterns

**09_timeseries_trends.py** - Temporal Patterns
- Daily PnL trends
- Rolling win rate changes
- Monthly activity patterns

---

## Technical Stack

- **Data:** pandas, numpy
- **Visualization:** matplotlib, seaborn, plotly
- **Analysis:** scipy
- **Environment:** Python 3.8+, pip

---

## What's Included Beyond Requirements

### Advanced Feature Engineering
- Derived metrics: profit factor, return %, fee ratios
- Strategy classification: contrarian vs momentum detection
- Risk indicators: liquidation flags, position sizing analysis

### Comprehensive Visualizations
- 32+ publication-quality PNG outputs
- Consistent styling and color schemes
- Interactive and static charts

### Modular Architecture
- Reusable aggregation functions for daily, sentiment, trader, and coin-level analysis
- Pure functions with no side effects
- ML-ready engineered feature set

### Automated Pipeline
- Master execution script with status reporting
- Dataset caching for faster iteration
- Comprehensive error handling

### Risk Analysis
- Liquidation event tracking
- Profit/loss factor calculations  
- Drawdown pattern detection
- Risk-adjusted return metrics

### Time-Series Analysis
- Rolling metric calculations
- Regime transition detection
- Temporal correlation analysis
- Monthly and daily aggregations

---

## Output Files

All visualizations are saved to `outputs/figures/`:
- `01_overview.png` - Data overview and distributions
- `02_*.png` - PnL analysis (3 files)
- `03_*.png` - Behavior analysis (5 files)
- `04_*.png` - Win rate analysis (4 files)
- `05_*.png` - Trader rankings (4 files)
- `06_*.png` - Strategy comparison (4 files)
- `07_*.png` - Risk analysis (4 files)
- `08_*.png` - Coin insights (4 files)
- `09_*.png` - Time-series analysis (4 files)

Cached data: `outputs/merged_data.csv` - Complete merged dataset for reference

---

## Data Sources

- **Fear & Greed Index:** Assignment dataset
- **Hyperliquid Data:** Assignment dataset

