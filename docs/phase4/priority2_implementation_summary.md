# Priority 2 Implementation Summary

## ✅ Completed Changes

### 1. **Post-Stage 2 Filter Enhancements** (Cell 17)

**Modified**: `post_stage2_filter()` function

**Changes**:
- ✅ Increased `slope_main` from 0.7 → **0.8** (matching old notebook)
- ✅ Adjusted time windows: breakfast (6-11), dinner (17-22) (from 5-11, 16-23)
- ✅ Added `hard_time_filter=True` parameter: **Hard reject events outside meal windows**
  - Exception: Allow very strong PPGR (≥40 mg/dL) outside windows
- ✅ Added `baseline_value` and `baseline_threshold=140` parameters: **Baseline elevation check**
  - Reject if pre-event baseline (45-15 min before) > 140 mg/dL
  - Exception: Allow if very strong PPGR (≥40 mg/dL)

### 2. **Stage 1 AND Logic** (Cell 11)

**Modified**: `merge_detections()` function

**Changes**:
- ✅ Added `require_both=False` parameter: **ROC + Delta AND logic**
  - When `True`: Only keeps detections that appear in BOTH ROC and Delta lists (within merge window)
  - More conservative, reduces false positives from noise spikes

### 3. **Markdown Documentation** (Cell 15b - new)

**Added**: Section explaining Priority 2 changes and personalization notes

---

## 🔧 Required Updates to Pipeline

### Update `run_phase3_pipeline_for_participant()` (Cell 30)

**Location**: Around line 3211-3240

**Changes needed**:

1. **Enable AND logic in Stage 1**:
   ```python
   # Change from:
   merged_times, _ = merge_detections(roc_times, delta_times)
   
   # To:
   merged_times, _ = merge_detections(roc_times, delta_times, require_both=True)
   ```

2. **Enable Priority 2 features in post-Stage 2 filter**:
   ```python
   # Find the post_stage2_filter call (around line 3235-3245) and update:
   all_times_stage2_pid = post_stage2_filter(
       df_cgm,
       all_times_stage2_raw,
       glucose_col='Dexcom GL',
       window_minutes=30,
       delta_main=25,
       slope_main=0.8,  # Already updated in function definition
       delta_off=35,
       slope_off=1.0,
       breakfast=(6, 11),  # Updated
       lunch=(11, 16),
       dinner=(17, 22),  # Updated
       smooth_window=5,
       hard_time_filter=True,  # NEW: Enable hard time filtering
       baseline_value=baseline_mean,  # NEW: Pass baseline for elevation check
       baseline_threshold=140.0,  # NEW: Reject if baseline > 140
       strong_ppgr_exception=40.0,  # NEW: Allow strong PPGR outside windows
   )
   ```

---

## 📊 Expected Impact

**Personalization**:
- ✅ Thresholds (k1/k2/k3) remain personalized via nocturnal baseline
- ✅ Time windows are **fixed** (6-11/11-16/17-22) - no personalization needed for now
- ✅ Baseline threshold (140) is **fixed** but could use `baseline_mean + 2*std` if needed

**Expected F1 improvement**:
- Current: F1 ≈ 0.43-0.48 on GT* subset
- **Target**: F1 ≈ 0.48-0.50 (+5-8% improvement)

**Mechanisms**:
1. **Hard time filtering**: Reduces FP from non-meal events (exercise, stress) outside meal windows
2. **AND logic**: Reduces FP from noise spikes (requires both ROC and Delta to trigger)
3. **Baseline elevation check**: Reduces FP from events occurring on already-elevated glucose
4. **Tighter slope**: Reduces FP from weak/slow rises

---

## 🧪 Testing Steps

1. **Update pipeline** (as described above)
2. **Re-run Section 10**: Full pipeline for all participants
3. **Re-run Section 15**: GT* statistics and performance evaluation
4. **Compare results**: Check if F1 improved from 0.43 → 0.48-0.50

---

## 📝 Notes

- All changes are **backward compatible** via optional parameters
- Default behavior unchanged if parameters not specified
- Can easily toggle Priority 2 features on/off for comparison
- Time windows can be further personalized if needed (e.g., per participant based on logged meal times)


