# Analysis Modules

Nine independent analysis scripts exploring the relationship between market sentiment and trader performance.

## Running Analyses

Execute all analyses:
```bash
python run_all_analyses.py
```

Run individual analyses:
```bash
python src/analysis/01_data_loading_merge.py
python src/analysis/02_performance_by_sentiment.py
# ... etc
```

## Modules

| # | Script | Focus |
|---|--------|-------|
| 01 | data_loading_merge.py | Data integrity verification and merging |
| 02 | performance_by_sentiment.py | PnL analysis by sentiment regime |
| 03 | behavior_analysis.py | Trading behavior patterns and frequency |
| 04 | win_rate_analysis.py | Win rate metrics across sentiments |
| 05 | per_trader_analysis.py | Individual trader rankings and profiles |
| 06 | contrarian_momentum.py | Strategy comparison: contrarian vs momentum |
| 07 | liquidation_risk.py | Liquidation analysis and risk metrics |
| 08 | coin_level_insights.py | Per-coin performance analysis |
| 09 | timeseries_trends.py | Rolling metrics and temporal patterns |

All outputs saved to `outputs/figures/`
