#!/usr/bin/env python3
"""
Run PPGR-Only Model Per-Participant Adaptation Analysis
"""

import pandas as pd
import numpy as np
from pathlib import Path
import joblib
import warnings
warnings.filterwarnings('ignore')

# Paths
BIO_CSV_PATHS = [Path('CGMacros/bio.csv'), Path('bio.csv'), Path('data/bio.csv')]
PHASE4_PATH = Path('outputs/phase4/phase4_ppgr_all.parquet')
MODEL_PATH = Path('outputs/phase4/models/tp_logreg_ppgr_only.joblib')

# PPGR features
PPGR_BASE_FEATURES = [
    'delta_peak','iauc','iauc_0_120','delta_60','delta_120',
    'ttp_min','return_to_baseline_min','baseline_glucose','confidence_score'
]

def main():
    print('='*70)
    print('PPGR-Only Model Per-Participant Adaptation Analysis')
    print('='*70)
    
    # Find bio.csv
    bio_csv_path = None
    for p in BIO_CSV_PATHS:
        if p.exists():
            bio_csv_path = p
            break
    
    if not bio_csv_path:
        print('\n❌ bio.csv not found in any of these locations:')
        for p in BIO_CSV_PATHS:
            print(f'   - {p}')
        return
    
    if not PHASE4_PATH.exists():
        print(f'\n❌ Phase 4 dataset not found: {PHASE4_PATH}')
        return
    
    if not MODEL_PATH.exists():
        print(f'\n❌ PPGR-only model not found: {MODEL_PATH}')
        return
    
    print(f'\n✅ Files found:')
    print(f'   - bio.csv: {bio_csv_path}')
    print(f'   - Phase 4 data: {PHASE4_PATH}')
    print(f'   - PPGR-only model: {MODEL_PATH}')
    
    # Load data
    print('\n' + '='*70)
    print('Loading Data...')
    print('='*70)
    
    bio_df = pd.read_csv(bio_csv_path)
    bio_df.columns = [c.strip() for c in bio_df.columns]
    
    # Find A1c column
    a1c_candidates = [c for c in bio_df.columns if 'a1c' in c.lower()]
    if not a1c_candidates:
        print('❌ A1c column not found in bio.csv')
        return
    
    a1c_col = a1c_candidates[0]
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
    
    # Load Phase 4 data
    phase4_df = pd.read_parquet(PHASE4_PATH)
    phase4_df['participant_id'] = phase4_df['participant_id'].astype(str).str.zfill(3)
    phase4_df['group'] = phase4_df['participant_id'].map(group_map)
    phase4_df = phase4_df[phase4_df['group'].notna()]
    
    print(f'\nLoaded {len(phase4_df)} events with group information')
    
    # Load model
    ppgr_only_model = joblib.load(MODEL_PATH)
    
    # Get predictions
    print('\n' + '='*70)
    print('Generating PPGR-Only Model Predictions...')
    print('='*70)
    
    X_ppgr = phase4_df[PPGR_BASE_FEATURES].copy()
    for col in PPGR_BASE_FEATURES:
        X_ppgr[col] = pd.to_numeric(X_ppgr[col], errors='coerce').fillna(0.0)
    
    prob_ppgr = ppgr_only_model.predict_proba(X_ppgr[PPGR_BASE_FEATURES])[:, 1]
    phase4_df['ppgr_only_prob'] = prob_ppgr
    
    # Analyze by group
    print('\n' + '='*70)
    print('Group Distribution')
    print('='*70)
    print(phase4_df['group'].value_counts())
    
    print('\n' + '='*70)
    print('Baseline Precision by Group (Phase 3 detections)')
    print('='*70)
    
    for group in ['Healthy', 'Pre-Diabetes', 'Diabetes']:
        group_data = phase4_df[phase4_df['group'] == group]
        if len(group_data) > 0:
            tp = group_data['is_true_meal'].sum()
            fp = (~group_data['is_true_meal']).sum()
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0
            print(f'  {group:15s}: {precision:.3f} (TP={tp:3d}, FP={fp:3d}, Total={len(group_data):3d})')
    
    # Performance by group and threshold
    print('\n' + '='*70)
    print('PPGR-Only Model Performance by Group')
    print('='*70)
    
    thresholds = [0.3, 0.4, 0.5, 0.6, 0.7]
    
    print(f'\n{"Group":<15} {"Threshold":<10} {"Precision":<12} {"Recall":<12} {"F1":<12} {"Events Kept":<12}')
    print('-' * 90)
    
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
            events_kept_pct = len(filtered) / len(group_data) * 100
            
            group_performance[group][threshold] = {
                'precision': ml_precision,
                'recall': ml_recall,
                'f1': ml_f1,
                'events_kept': events_kept_pct
            }
            
            print(f'{group:<15} {threshold:<10.1f} {ml_precision:<12.3f} {ml_recall:<12.3f} {ml_f1:<12.3f} {events_kept_pct:<12.1f}%')
    
    # Find best threshold per group
    print('\n' + '='*70)
    print('Best Threshold per Group (Maximizing F1)')
    print('='*70)
    
    best_by_group = {}
    for group in ['Healthy', 'Pre-Diabetes', 'Diabetes']:
        if group in group_performance:
            best_thresh = max(group_performance[group].keys(), 
                             key=lambda t: group_performance[group][t]['f1'])
            best_metrics = group_performance[group][best_thresh]
            best_by_group[group] = {'threshold': best_thresh, **best_metrics}
            
            print(f'\n{group}:')
            print(f'  Best threshold: {best_thresh}')
            print(f'  Precision: {best_metrics["precision"]:.3f}')
            print(f'  Recall: {best_metrics["recall"]:.3f}')
            print(f'  F1: {best_metrics["f1"]:.3f}')
            print(f'  Events kept: {best_metrics["events_kept"]:.1f}%')
    
    # Calculate global performance
    print('\n' + '='*70)
    print('Global Model Performance (All Groups Combined)')
    print('='*70)
    
    global_results = []
    tp_total_global = phase4_df['is_true_meal'].sum()
    
    for threshold in thresholds:
        filtered = phase4_df[phase4_df['ppgr_only_prob'] >= threshold]
        
        ml_tp = filtered['is_true_meal'].sum()
        ml_fp = (~filtered['is_true_meal']).sum()
        
        ml_precision = ml_tp / (ml_tp + ml_fp) if (ml_tp + ml_fp) > 0 else 0
        ml_recall = ml_tp / tp_total_global if tp_total_global > 0 else 0
        ml_f1 = 2 * ml_precision * ml_recall / (ml_precision + ml_recall) if (ml_precision + ml_recall) > 0 else 0
        
        global_results.append({
            'threshold': threshold,
            'precision': ml_precision,
            'recall': ml_recall,
            'f1': ml_f1
        })
    
    global_results_df = pd.DataFrame(global_results)
    global_best = global_results_df.loc[global_results_df['f1'].idxmax()]
    
    print(f'\nGlobal Best Threshold: {global_best["threshold"]}')
    print(f'  Global F1: {global_best["f1"]:.3f}')
    print(f'  Global Precision: {global_best["precision"]:.3f}')
    print(f'  Global Recall: {global_best["recall"]:.3f}')
    
    # Calculate potential improvement
    if len(best_by_group) > 0:
        print('\n' + '='*70)
        print('Potential Improvement from Per-Group Adaptation')
        print('='*70)
        
        # Weighted average using per-group thresholds
        weighted_f1_per_group = 0
        total_events = len(phase4_df)
        
        for group in best_by_group:
            group_data = phase4_df[phase4_df['group'] == group]
            group_weight = len(group_data) / total_events
            weighted_f1_per_group += best_by_group[group]['f1'] * group_weight
        
        # Weighted average using global threshold
        weighted_f1_global = 0
        global_thresh = global_best['threshold']
        for group in ['Healthy', 'Pre-Diabetes', 'Diabetes']:
            if group in group_performance and global_thresh in group_performance[group]:
                group_data = phase4_df[phase4_df['group'] == group]
                group_weight = len(group_data) / total_events
                group_metrics = group_performance[group][global_thresh]
                weighted_f1_global += group_metrics['f1'] * group_weight
        
        improvement = weighted_f1_per_group - weighted_f1_global
        
        print(f'\nWeighted Average F1 (using global threshold {global_thresh}): {weighted_f1_global:.3f}')
        print(f'Weighted Average F1 (using per-group thresholds): {weighted_f1_per_group:.3f}')
        print(f'Potential Improvement: +{improvement:.3f} ({improvement/weighted_f1_global*100:.1f}%)')
        
        # Recommendation
        print('\n' + '='*70)
        print('SUMMARY RECOMMENDATION')
        print('='*70)
        
        if len(best_by_group) > 0:
            f1_values = [best_by_group[g]['f1'] for g in best_by_group]
            f1_range = max(f1_values) - min(f1_values)
            
            print(f'\nF1 Range Across Groups: {f1_range:.3f}')
            
            if f1_range > 0.10:
                print('\n✅ ADAPTATION RECOMMENDED')
                print('   Large performance variance across groups')
                print('   Consider training per-group models or using group-specific thresholds')
            elif f1_range > 0.05:
                print('\n⚠️  ADAPTATION MAY HELP')
                print('   Moderate performance variance')
                print('   Try group-specific thresholds first (simpler than separate models)')
            else:
                print('\n❌ ADAPTATION NOT NECESSARY')
                print('   Small performance variance')
                print('   Global model with single threshold is sufficient')
            
            print(f'\nIf implementing adaptation:')
            print(f'  - Improvement potential: +{improvement:.3f} F1 ({improvement/weighted_f1_global*100:.1f}%)')
            print(f'  - Simple approach: Use global model + group-specific thresholds')
            print(f'  - Advanced approach: Train separate models per group')

if __name__ == '__main__':
    main()

