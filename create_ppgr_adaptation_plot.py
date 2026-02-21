#!/usr/bin/env python3
"""
Create visualization for PPGR-only model per-group performance
"""

import pandas as pd
import numpy as np
from pathlib import Path
import joblib
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

# Paths
BIO_CSV_PATH = Path('CGMacros/bio.csv')
PHASE4_PATH = Path('outputs/phase4/phase4_ppgr_all.parquet')
MODEL_PATH = Path('outputs/phase4/models/tp_logreg_ppgr_only.joblib')
OUTPUT_DIR = Path('outputs/phase4')
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PPGR_BASE_FEATURES = [
    'delta_peak','iauc','iauc_0_120','delta_60','delta_120',
    'ttp_min','return_to_baseline_min','baseline_glucose','confidence_score'
]

def main():
    # Load data
    bio_df = pd.read_csv(BIO_CSV_PATH)
    bio_df.columns = [c.strip() for c in bio_df.columns]
    
    a1c_col = [c for c in bio_df.columns if 'a1c' in c.lower()][0]
    subj_col = 'subject' if 'subject' in bio_df.columns else bio_df.columns[0]
    
    bio_df = bio_df.rename(columns={subj_col: 'Participant', a1c_col: 'HbA1c'})
    bio_df = bio_df.dropna(subset=['HbA1c'])
    bio_df['Participant'] = bio_df['Participant'].astype(str).str.zfill(3)
    
    def assign_group(a1c):
        if a1c < 5.7:
            return 'Healthy'
        elif a1c < 6.5:
            return 'Pre-Diabetes'
        else:
            return 'Diabetes'
    
    bio_df['Group'] = bio_df['HbA1c'].apply(assign_group)
    group_map = dict(zip(bio_df['Participant'], bio_df['Group']))
    
    phase4_df = pd.read_parquet(PHASE4_PATH)
    phase4_df['participant_id'] = phase4_df['participant_id'].astype(str).str.zfill(3)
    phase4_df['group'] = phase4_df['participant_id'].map(group_map)
    phase4_df = phase4_df[phase4_df['group'].notna()]
    
    # Load model and get predictions
    ppgr_only_model = joblib.load(MODEL_PATH)
    X_ppgr = phase4_df[PPGR_BASE_FEATURES].copy()
    for col in PPGR_BASE_FEATURES:
        X_ppgr[col] = pd.to_numeric(X_ppgr[col], errors='coerce').fillna(0.0)
    
    prob_ppgr = ppgr_only_model.predict_proba(X_ppgr[PPGR_BASE_FEATURES])[:, 1]
    phase4_df['ppgr_only_prob'] = prob_ppgr
    
    # Calculate performance by group and threshold
    thresholds = [0.3, 0.4, 0.5, 0.6, 0.7]
    group_performance = {}
    
    for group in ['Healthy', 'Pre-Diabetes', 'Diabetes']:
        group_data = phase4_df[phase4_df['group'] == group]
        if len(group_data) == 0:
            continue
        
        group_performance[group] = {}
        tp_total = group_data['is_true_meal'].sum()
        
        for threshold in thresholds:
            filtered = group_data[group_data['ppgr_only_prob'] >= threshold]
            
            ml_tp = filtered['is_true_meal'].sum()
            ml_fp = (~filtered['is_true_meal']).sum()
            
            ml_precision = ml_tp / (ml_tp + ml_fp) if (ml_tp + ml_fp) > 0 else 0
            ml_recall = ml_tp / tp_total if tp_total > 0 else 0
            ml_f1 = 2 * ml_precision * ml_recall / (ml_precision + ml_recall) if (ml_precision + ml_recall) > 0 else 0
            
            group_performance[group][threshold] = {
                'precision': ml_precision,
                'recall': ml_recall,
                'f1': ml_f1
            }
    
    # Create visualization
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    
    colors = {'Healthy': '#2ecc71', 'Pre-Diabetes': '#f39c12', 'Diabetes': '#e74c3c'}
    markers = {'Healthy': 'o', 'Pre-Diabetes': 's', 'Diabetes': '^'}
    
    for idx, metric in enumerate(['precision', 'recall', 'f1']):
        ax = axes[idx]
        
        for group in ['Healthy', 'Pre-Diabetes', 'Diabetes']:
            if group in group_performance:
                values = [group_performance[group][t][metric] for t in thresholds]
                ax.plot(thresholds, values, marker=markers[group], label=group, 
                       linewidth=2, markersize=8, color=colors[group], alpha=0.8)
        
        ax.set_xlabel('Threshold', fontsize=12, fontweight='bold')
        ax.set_ylabel(metric.capitalize(), fontsize=12, fontweight='bold')
        ax.set_title(f'PPGR-Only Model {metric.capitalize()} by Group', 
                    fontsize=13, fontweight='bold')
        ax.legend(fontsize=10, loc='best')
        ax.grid(True, alpha=0.3, linestyle='--')
        ax.set_xlim([0.25, 0.75])
        
        if metric == 'f1':
            ax.set_ylim([0.7, 0.87])
        
        # Add vertical line for global best threshold (0.5)
        ax.axvline(x=0.5, color='gray', linestyle='--', linewidth=1, alpha=0.5, label='Global Best')
    
    plt.tight_layout()
    output_path = OUTPUT_DIR / 'ppgr_only_per_group_performance.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f'✅ Saved plot to {output_path}')
    plt.close()
    
    # Create comparison bar chart
    fig, ax = plt.subplots(1, 1, figsize=(10, 6))
    
    groups = ['Healthy', 'Pre-Diabetes', 'Diabetes']
    best_f1s = []
    best_thresholds = []
    
    for group in groups:
        if group in group_performance:
            best_thresh = max(group_performance[group].keys(), 
                             key=lambda t: group_performance[group][t]['f1'])
            best_f1 = group_performance[group][best_thresh]['f1']
            best_f1s.append(best_f1)
            best_thresholds.append(best_thresh)
    
    x = np.arange(len(groups))
    width = 0.6
    
    bars = ax.bar(x, best_f1s, width, color=[colors[g] for g in groups], alpha=0.8, edgecolor='black', linewidth=1.5)
    
    # Add threshold labels on bars
    for i, (bar, thresh) in enumerate(zip(bars, best_thresholds)):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 0.005,
               f'thresh={thresh}',
               ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    ax.set_xlabel('Participant Group', fontsize=12, fontweight='bold')
    ax.set_ylabel('Best F1 Score', fontsize=12, fontweight='bold')
    ax.set_title('PPGR-Only Model: Best F1 Score by Group\n(Using Group-Specific Optimal Thresholds)', 
                fontsize=13, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(groups, fontsize=11)
    ax.set_ylim([0.78, 0.87])
    ax.grid(True, alpha=0.3, axis='y', linestyle='--')
    
    # Add global best F1 line
    global_best_f1 = max([group_performance[g][0.5]['f1'] for g in groups if g in group_performance])
    ax.axhline(y=global_best_f1, color='gray', linestyle='--', linewidth=2, 
              alpha=0.7, label=f'Global Best (thresh=0.5): {global_best_f1:.3f}')
    ax.legend(fontsize=10, loc='upper right')
    
    plt.tight_layout()
    output_path2 = OUTPUT_DIR / 'ppgr_only_group_comparison.png'
    plt.savefig(output_path2, dpi=300, bbox_inches='tight')
    print(f'✅ Saved comparison plot to {output_path2}')
    plt.close()
    
    print('\n✅ Visualization complete!')

if __name__ == '__main__':
    main()

