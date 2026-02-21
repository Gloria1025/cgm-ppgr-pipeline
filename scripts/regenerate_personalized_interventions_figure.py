#!/usr/bin/env python3
"""Regenerate personalized_interventions_summary.png with corrected y-axis limits."""
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PHASE5_OUTPUT = BASE_DIR / 'outputs' / 'phase5'

def main():
    intervention_df = pd.read_csv(PHASE5_OUTPUT / 'personalized_interventions.csv')
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    
    # Risk score distribution
    risk_counts = intervention_df['risk_score'].value_counts().sort_index()
    axes[0,0].bar(risk_counts.index, risk_counts.values, color='steelblue')
    axes[0,0].set_xlabel('Risk Score')
    axes[0,0].set_ylabel('Number of Participants')
    axes[0,0].set_title('Personalized Risk Score Distribution')
    axes[0,0].grid(True, alpha=0.3)
    
    # Personalized threshold distribution
    axes[0,1].hist(intervention_df['personalized_delta_threshold'], bins=15, color='coral', edgecolor='black')
    axes[0,1].axvline(20, color='red', linestyle='--', label='Standard (20)')
    axes[0,1].set_xlabel('Personalized Delta Threshold (mg/dL)')
    axes[0,1].set_ylabel('Frequency')
    axes[0,1].set_title('Personalized Detection Thresholds')
    axes[0,1].legend()
    axes[0,1].grid(True, alpha=0.3)
    
    # Monitoring frequency — fix y-axis so bars are fully visible
    monitor_counts = intervention_df['monitoring_frequency'].value_counts()
    axes[1,0].bar(range(len(monitor_counts)), monitor_counts.values, color='mediumseagreen')
    axes[1,0].set_xticks(range(len(monitor_counts)))
    axes[1,0].set_xticklabels(monitor_counts.index, rotation=45, ha='right')
    axes[1,0].set_ylabel('Number of Participants')
    axes[1,0].set_title('Recommended Monitoring Frequency')
    axes[1,0].set_ylim(0, max(monitor_counts.values) * 1.15)  # Ensure bars fully visible
    axes[1,0].grid(True, alpha=0.3)
    
    # Risk score by group — fix y-axis so bars are fully visible
    risk_by_group = intervention_df.groupby('group')['risk_score'].mean().sort_index()
    axes[1,1].bar(range(len(risk_by_group)), risk_by_group.values, color='goldenrod')
    axes[1,1].set_xticks(range(len(risk_by_group)))
    axes[1,1].set_xticklabels(risk_by_group.index, rotation=45, ha='right')
    axes[1,1].set_ylabel('Average Risk Score')
    axes[1,1].set_title('Average Risk Score by Group')
    axes[1,1].set_ylim(0, max(risk_by_group.values) * 1.15)  # Ensure bars fully visible
    axes[1,1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    out_path = PHASE5_OUTPUT / 'personalized_interventions_summary.png'
    plt.savefig(out_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {out_path}")

if __name__ == '__main__':
    main()
