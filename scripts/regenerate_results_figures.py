#!/usr/bin/env python3
"""
Regenerate key Results figures.
Run with: python scripts/regenerate_results_figures.py
Uses same environment as notebooks (requires pandas, matplotlib, etc.).
"""
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
PHASE5 = BASE / 'outputs' / 'phase5'

def main():
    # 1. Personalized interventions summary (with y-axis fix)
    import subprocess
    subprocess.run([sys.executable, BASE / 'scripts' / 'regenerate_personalized_interventions_figure.py'], check=True)
    print("✓ personalized_interventions_summary.png")
    subprocess.run([sys.executable, BASE / 'scripts' / 'regenerate_phenotype_carbs_boxplot.py'], check=True)
    print("✓ phenotype_carbs_boxplot.png")

    print("\n✅ Script-based Results figures regenerated.")
    print("   For full regeneration (phenotype_average_curves, normalized_curves, clinical_validation,")
    print("   task1_parameter_sensitivity, etc.): run Phase5, Phase6, Phase7 notebooks.")

if __name__ == '__main__':
    sys.path.insert(0, str(BASE / 'scripts'))
    main()
