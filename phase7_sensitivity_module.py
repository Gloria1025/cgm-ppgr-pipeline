"""
Phase 7 Sensitivity Analysis Module (改动3: Reproducible Module)

This module provides a unified, reproducible interface for sensitivity analysis
as required by JMIR reproducibility standards.

Functions:
    run_sensitivity: Run sensitivity analysis with specified parameters
    run_sensitivity_grid: Run sensitivity across parameter grid

Author: AI Assistant
Date: December 2024
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Union
from functools import lru_cache
import warnings
warnings.filterwarnings('ignore')


def load_cgm(participant_id: str, cgm_dir: Path) -> Optional[pd.DataFrame]:
    """Load raw CGM data for a participant.
    
    Args:
        participant_id: Participant ID (e.g., '002')
        cgm_dir: Directory containing CGM CSV files
        
    Returns:
        DataFrame with columns ['time', 'glucose'] or None if not found
    """
    csv_path = cgm_dir / f'CGMacros-{participant_id}.csv'
    if not csv_path.exists():
        return None
    
    try:
        df = pd.read_csv(csv_path)
        df.columns = [c.strip() for c in df.columns]
        time_col = 'time' if 'time' in df.columns else 'Timestamp'
        if time_col not in df.columns:
            return None
        df['time'] = pd.to_datetime(df[time_col])
        glucose_col = 'DGL' if 'DGL' in df.columns else 'Dexcom GL'
        if glucose_col not in df.columns:
            return None
        df = df[['time', glucose_col]].dropna()
        df = df.rename(columns={glucose_col: 'glucose'})
        df = df.sort_values('time')
        return df.reset_index(drop=True)
    except Exception:
        return None


def extract_curve(
    participant_id: str,
    event_time,
    cgm_dir: Path,
    pre_minutes: int = 60,
    post_minutes: int = 240,
    res_minutes: int = 5
) -> Optional[pd.DataFrame]:
    """Extract CGM curve around an event time.
    
    Args:
        participant_id: Participant ID
        event_time: Event timestamp
        cgm_dir: Directory containing CGM files
        pre_minutes: Minutes before event to include
        post_minutes: Minutes after event to include
        res_minutes: Resampling interval (minutes)
        
    Returns:
        DataFrame with columns ['minutes_from_event', 'glucose'] or None
    """
    df = load_cgm(participant_id, cgm_dir)
    if df is None:
        return None
    
    try:
        event_time = pd.to_datetime(event_time)
        start = event_time - pd.Timedelta(minutes=pre_minutes)
        end = event_time + pd.Timedelta(minutes=post_minutes)
        window = df[(df['time'] >= start) & (df['time'] <= end)].copy()
        if window.empty:
            return None
        
        # Resample to fixed cadence
        timeline = pd.date_range(start, end, freq=f'{res_minutes}min')
        window = window.set_index('time').reindex(timeline).interpolate(method='time').reset_index()
        window['minutes_from_event'] = (window['index'] - event_time).dt.total_seconds() / 60.0
        window = window.rename(columns={'index': 'time'})
        return window[['minutes_from_event', 'glucose']]
    except Exception:
        return None


def create_matched_pairs(
    df: pd.DataFrame,
    cal_tol: float,
    carb_tol: float,
    random_state: int = 42
) -> pd.DataFrame:
    """Create matched pairs between P0 and P2 events.
    
    Args:
        df: DataFrame with events, must have 'phenotype', 'matched_calories', 'matched_carbs'
        cal_tol: Calorie matching tolerance (kcal)
        carb_tol: Carb matching tolerance (g)
        random_state: Random seed for reproducibility
        
    Returns:
        DataFrame with matched pairs
    """
    np.random.seed(random_state)
    p0_events = df[df['phenotype']=='P0'].copy()
    p2_events = df[df['phenotype']=='P2'].copy()
    
    matched_pairs = []
    p2_used = set()
    
    for _, p0_row in p0_events.iterrows():
        best_match = None
        best_distance = np.inf
        
        for idx, p2_row in p2_events.iterrows():
            if idx in p2_used:
                continue
            
            cal_diff = abs(p0_row['matched_calories'] - p2_row['matched_calories'])
            carb_diff = abs(p0_row['matched_carbs'] - p2_row['matched_carbs'])
            
            if cal_diff <= cal_tol and carb_diff <= carb_tol:
                distance = np.sqrt(cal_diff**2 + carb_diff**2)
                if distance < best_distance:
                    best_distance = distance
                    best_match = (p0_row, p2_row, idx)
        
        if best_match:
            p0_event, p2_event, p2_idx = best_match
            matched_pairs.append({
                'pair_id': len(matched_pairs),
                'p0_event_time': p0_event['event_time'],
                'p0_participant': p0_event['participant_id'],
                'p0_calories': p0_event['matched_calories'],
                'p0_carbs': p0_event['matched_carbs'],
                'p2_event_time': p2_event['event_time'],
                'p2_participant': p2_event['participant_id'],
                'p2_calories': p2_event['matched_calories'],
                'p2_carbs': p2_event['matched_carbs'],
                'cal_diff': abs(p0_event['matched_calories'] - p2_event['matched_calories']),
                'carb_diff': abs(p0_event['matched_carbs'] - p2_event['matched_carbs'])
            })
            p2_used.add(p2_idx)
    
    return pd.DataFrame(matched_pairs)


def compute_effect_sizes(
    p0_values: np.ndarray,
    p2_values: np.ndarray
) -> Dict[str, float]:
    """Compute effect sizes (absolute difference, Cohen's d, log-ratio).
    
    Args:
        p0_values: Array of values for phenotype P0
        p2_values: Array of values for phenotype P2
        
    Returns:
        Dictionary with effect size metrics
    """
    p0_values = np.array(p0_values)
    p2_values = np.array(p2_values)
    
    p0_values = p0_values[~np.isnan(p0_values)]
    p2_values = p2_values[~np.isnan(p2_values)]
    
    if len(p0_values) == 0 or len(p2_values) == 0:
        return {
            'delta_abs': np.nan,
            'cohens_d': np.nan,
            'log_ratio': np.nan,
            'ratio_pct': np.nan,
            'p0_mean': np.nan,
            'p2_mean': np.nan,
            'p0_std': np.nan,
            'p2_std': np.nan
        }
    
    p0_mean = np.mean(p0_values)
    p2_mean = np.mean(p2_values)
    p0_std = np.std(p0_values, ddof=1)
    p2_std = np.std(p2_values, ddof=1)
    
    # Absolute difference
    delta_abs = p0_mean - p2_mean
    
    # Cohen's d
    pooled_std = np.sqrt((p0_std**2 + p2_std**2) / 2)
    if pooled_std > 1e-6:
        cohens_d = (p0_mean - p2_mean) / pooled_std
    else:
        cohens_d = np.nan
    
    # Log-ratio and ratio
    if abs(p2_mean) > 1e-6:
        log_ratio = np.log(p0_mean / p2_mean)
        ratio_pct = (p0_mean / p2_mean - 1) * 100
    else:
        log_ratio = np.nan
        ratio_pct = np.nan
    
    return {
        'delta_abs': delta_abs,
        'cohens_d': cohens_d,
        'log_ratio': log_ratio,
        'ratio_pct': ratio_pct,
        'p0_mean': p0_mean,
        'p2_mean': p2_mean,
        'p0_std': p0_std,
        'p2_std': p2_std,
        'n_p0': len(p0_values),
        'n_p2': len(p2_values)
    }


def run_sensitivity(
    events_df: pd.DataFrame,
    cgm_dir: Path,
    eps_cal: float,
    eps_carb: float,
    normalize_by: str = 'calories',  # 'calories' | 'carbs'
    drop_subject_frac: float = 0.0,  # 0.0 or 0.1
    random_seed: int = 42,
    pre_minutes: int = 60,
    post_minutes: int = 240
) -> Dict:
    """
    Run sensitivity analysis with specified parameters.
    
    Args:
        events_df: DataFrame with events and phenotypes
        cgm_dir: Directory containing CGM CSV files
        eps_cal: Calorie matching tolerance (kcal)
        eps_carb: Carb matching tolerance (g)
        normalize_by: 'calories' or 'carbs'
        drop_subject_frac: Fraction of subjects to randomly drop (0.0 or 0.1)
        random_seed: Random seed for reproducibility
        pre_minutes: Minutes before event to extract
        post_minutes: Minutes after event to extract
        
    Returns:
        Dictionary with summary metrics:
            - n_pairs: int
            - delta_abs: float (absolute difference)
            - cohens_d: float (standardized mean difference)
            - log_ratio: float (log ratio, supplement only)
            - ratio_pct: float (percentage ratio, supplement only)
            - p0_mean, p2_mean: float
            - p0_std, p2_std: float
    """
    np.random.seed(random_seed)
    
    # Filter to P0 and P2 with nutrition data
    events_p0p2 = events_df[
        (events_df['matched_calories'].notna()) & 
        (events_df['matched_carbs'].notna()) &
        (events_df['phenotype'].isin(['P0', 'P2']))
    ].copy()
    
    # Optionally drop subjects
    if drop_subject_frac > 0:
        all_participants = events_p0p2['participant_id'].unique()
        n_to_drop = max(1, int(len(all_participants) * drop_subject_frac))
        participants_to_drop = np.random.choice(all_participants, size=n_to_drop, replace=False)
        events_p0p2 = events_p0p2[~events_p0p2['participant_id'].isin(participants_to_drop)].copy()
    
    # Create matched pairs
    matched_pairs_df = create_matched_pairs(
        events_p0p2,
        cal_tol=eps_cal,
        carb_tol=eps_carb,
        random_state=random_seed
    )
    
    if len(matched_pairs_df) == 0:
        return {
            'n_pairs': 0,
            'delta_abs': np.nan,
            'cohens_d': np.nan,
            'log_ratio': np.nan,
            'ratio_pct': np.nan
        }
    
    # Extract curves for matched pairs
    matched_curves = []
    for _, pair in matched_pairs_df.iterrows():
        try:
            # P0 curve
            p0_curve = extract_curve(
                pair['p0_participant'],
                pair['p0_event_time'],
                cgm_dir,
                pre_minutes=pre_minutes,
                post_minutes=post_minutes,
                res_minutes=5
            )
            if p0_curve is not None and len(p0_curve) > 0:
                p0_curve['pair_id'] = pair['pair_id']
                p0_curve['phenotype'] = 'P0'
                p0_curve['calories'] = pair['p0_calories']
                p0_curve['carbs'] = pair['p0_carbs']
                matched_curves.append(p0_curve)
            
            # P2 curve
            p2_curve = extract_curve(
                pair['p2_participant'],
                pair['p2_event_time'],
                cgm_dir,
                pre_minutes=pre_minutes,
                post_minutes=post_minutes,
                res_minutes=5
            )
            if p2_curve is not None and len(p2_curve) > 0:
                p2_curve['pair_id'] = pair['pair_id']
                p2_curve['phenotype'] = 'P2'
                p2_curve['calories'] = pair['p2_calories']
                p2_curve['carbs'] = pair['p2_carbs']
                matched_curves.append(p2_curve)
        except Exception:
            continue
    
    if len(matched_curves) == 0:
        return {
            'n_pairs': len(matched_pairs_df),
            'delta_abs': np.nan,
            'cohens_d': np.nan,
            'log_ratio': np.nan,
            'ratio_pct': np.nan
        }
    
    curves_df = pd.concat(matched_curves, ignore_index=True)
    
    # Calculate baseline and normalize
    baseline_df = curves_df[curves_df['minutes_from_event'] <= 0].groupby(['pair_id', 'phenotype'])['glucose'].mean().reset_index()
    baseline_df.columns = ['pair_id', 'phenotype', 'baseline']
    curves_df = curves_df.merge(baseline_df, on=['pair_id', 'phenotype'], how='left')
    
    # Merge nutrition data (already in curves_df from above)
    
    # Compute normalized curves
    curves_df['delta_glucose'] = curves_df['glucose'] - curves_df['baseline']
    
    if normalize_by == 'calories':
        curves_df['ppgr_norm'] = curves_df['delta_glucose'] / curves_df['calories']
    elif normalize_by == 'carbs':
        curves_df['ppgr_norm'] = curves_df['delta_glucose'] / curves_df['carbs']
    else:
        raise ValueError(f"normalize_by must be 'calories' or 'carbs', got {normalize_by}")
    
    # Handle zeros and NaNs
    curves_df = curves_df[
        (curves_df['calories'] > 0) & 
        (curves_df['carbs'] > 0) & 
        (curves_df['baseline'].notna())
    ].copy()
    
    # Compute tail region means
    tail_mask = (curves_df['minutes_from_event'] >= 120) & (curves_df['minutes_from_event'] <= 240)
    tail_df = curves_df[tail_mask].copy()
    
    if len(tail_df) == 0:
        return {
            'n_pairs': len(matched_pairs_df),
            'delta_abs': np.nan,
            'cohens_d': np.nan,
            'log_ratio': np.nan,
            'ratio_pct': np.nan
        }
    
    # Get values by phenotype
    p0_vals = tail_df[tail_df['phenotype']=='P0']['ppgr_norm'].dropna().values
    p2_vals = tail_df[tail_df['phenotype']=='P2']['ppgr_norm'].dropna().values
    
    # Compute effect sizes
    effect_sizes = compute_effect_sizes(p0_vals, p2_vals)
    
    # Add matching quality metrics
    effect_sizes['n_pairs'] = len(matched_pairs_df)
    effect_sizes['mean_cal_diff'] = matched_pairs_df['cal_diff'].mean()
    effect_sizes['mean_carb_diff'] = matched_pairs_df['carb_diff'].mean()
    effect_sizes['eps_cal'] = eps_cal
    effect_sizes['eps_carb'] = eps_carb
    effect_sizes['normalize_by'] = normalize_by
    effect_sizes['drop_subject_frac'] = drop_subject_frac
    effect_sizes['random_seed'] = random_seed
    
    return effect_sizes


def run_sensitivity_grid(
    events_df: pd.DataFrame,
    cgm_dir: Path,
    eps_cal_values: List[float],
    eps_carb_values: List[float],
    normalize_by: str = 'calories',
    drop_subject_frac: float = 0.0,
    random_seed: int = 42
) -> pd.DataFrame:
    """
    Run sensitivity analysis across parameter grid.
    
    Args:
        events_df: DataFrame with events and phenotypes
        cgm_dir: Directory containing CGM CSV files
        eps_cal_values: List of calorie tolerance values to test
        eps_carb_values: List of carb tolerance values to test
        normalize_by: 'calories' or 'carbs'
        drop_subject_frac: Fraction of subjects to drop (0.0 or 0.1)
        random_seed: Random seed for reproducibility
        
    Returns:
        DataFrame with one row per parameter combination, columns:
            - eps_cal, eps_carb, n_pairs
            - delta_abs, cohens_d, log_ratio, ratio_pct
            - p0_mean, p2_mean, p0_std, p2_std
            - mean_cal_diff, mean_carb_diff
    """
    results = []
    
    for eps_cal in eps_cal_values:
        for eps_carb in eps_carb_values:
            metrics = run_sensitivity(
                events_df,
                cgm_dir,
                eps_cal,
                eps_carb,
                normalize_by,
                drop_subject_frac,
                random_seed
            )
            results.append(metrics)
    
    return pd.DataFrame(results)


if __name__ == "__main__":
    # Example usage
    print("Phase 7 Sensitivity Analysis Module")
    print("Import this module and use run_sensitivity() or run_sensitivity_grid()")
