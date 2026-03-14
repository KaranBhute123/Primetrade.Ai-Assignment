"""
Run all analysis scripts in sequence.

This master script executes all 9 analysis modules in order.
Each analysis generates visualizations and prints key insights.
"""

import warnings
warnings.filterwarnings('ignore')

import sys
import os
import runpy
from pathlib import Path

# Get project root
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

ANALYSIS_SCRIPTS = [
    'src/analysis/data_loading_merge.py',
    'src/analysis/performance_by_sentiment.py',
    'src/analysis/behavior_analysis.py',
    'src/analysis/win_rate_analysis.py',
    'src/analysis/per_trader_analysis.py',
    'src/analysis/contrarian_momentum.py',
    'src/analysis/liquidation_risk.py',
    'src/analysis/coin_level_insights.py',
    'src/analysis/timeseries_trends.py',
]

if __name__ == '__main__':
    print("=" * 80)
    print(" RUNNING ALL ANALYSIS SCRIPTS ".center(80))
    print("=" * 80)
    
    for i, script_path in enumerate(ANALYSIS_SCRIPTS, 1):
        print(f"\n[{i}/{len(ANALYSIS_SCRIPTS)}] Running {script_path}...")
        print("." * 80)
        
        try:
            full_path = project_root / script_path
            runpy.run_path(str(full_path), run_name='__main__')
            print(f"[OK] Completed: {script_path}")
        except Exception as e:
            print(f"[ERROR] Error in {script_path}: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 80)
    print(" ALL ANALYSES COMPLETE ".center(80))
    print("=" * 80)
    print("\nOutputs saved to: outputs/figures/")
