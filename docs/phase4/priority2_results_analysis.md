# Priority 2 Results Analysis

## 📊 Current Performance (After Priority 2)

### Overall Metrics (All Events, ±60 min window)
- **Macro Precision**: 0.54 (↑ from ~0.38-0.46 before)
- **Macro Recall**: 0.15 (↓↓ from ~0.26-0.31 before)
- **Macro F1**: 0.22 (↓ from ~0.31-0.38 before)

### GT* Subset (Meaningful Big-Meals, ±60 min window)
- **Macro Precision**: 0.664 (↑ from ~0.43-0.48 before)
- **Macro Recall**: 0.222 (↓ from ~0.35-0.44 before)
- **Macro F1**: 0.310 (↓ from ~0.43-0.48 before)

### Confidence Threshold Analysis (Conditional Recall)
- **Threshold 0.6**: Precision=0.61, Recall=0.90, F1=0.70
  - ⚠️ **Note**: This is "conditional recall" on already-matched events, not true recall
- **Threshold 0.8**: Precision=0.67, Recall=0.67, F1=0.63

---

## 🔍 Key Observations

### 1. **Precision Improved, Recall Dropped Significantly**

**Why Precision improved**:
- ✅ **AND logic** (`require_both=True`): Only keeps detections where both ROC and Delta trigger → reduces FP from noise spikes
- ✅ **Hard time filtering**: Rejects events outside meal windows → reduces FP from exercise/stress spikes
- ✅ **Baseline elevation check**: Rejects events on already-elevated glucose → reduces FP from consecutive meals
- ✅ **Tighter slope (0.8)**: Reduces FP from weak rises

**Why Recall dropped**:
- ❌ **AND logic too strict**: Many legitimate meals are missed if only one signal (ROC or Delta) triggers
- ❌ **Hard time filtering too strict**: Some meals occur outside typical windows (late breakfast, early dinner, snacks)
- ❌ **Baseline elevation check**: May reject meals that occur during elevated glucose periods (realistic in free-living)
- ❌ **Combined effect**: All filters together create a very conservative detector

### 2. **41 Participants with GT (not 45)**

**Possible reasons**:
1. **4 participants have no GT* meals after PPGR filtering**:
   - Their meal logs exist but after applying PPGR thresholds (ΔG≥30, AUC≥1200), all meals are filtered out
   - These participants may have consistently weak PPGR responses

2. **4 participants have no meal logs**:
   - Their CSV files may not have `Meal Type` entries
   - This is less likely if all files were collected similarly

3. **4 participants have preprocessing failures**:
   - `load_participant_data()` may fail for these participants
   - PPGR calculation requires preprocessed CGM data, so failure leads to empty GT

**Action**: Check which 4 participants have `gt_count == 0` in `metrics_all_df` to diagnose.

---

## ⚠️ Critical Issue: Priority 2 is TOO Conservative

### The Trade-off Problem

**Before Priority 2**:
- Precision: ~0.38-0.46 (too many FP)
- Recall: ~0.26-0.31 (acceptable for free-living)
- F1: ~0.31-0.38

**After Priority 2**:
- Precision: 0.54-0.66 ✅ (better, but still not ideal)
- Recall: 0.15-0.22 ❌ (too low - missing 78-85% of meals!)
- F1: 0.22-0.31 ❌ (worse overall)

**Conclusion**: Priority 2 **over-corrected**. We reduced FP (good) but at the cost of losing too many true meals (bad).

---

## 🎯 Recommendations

### **✅ IMPLEMENTED: Relax Priority 2 Rules**

**Applied fixes**:
1. **AND logic → OR logic** ✅:
   - Changed `require_both=False` (back to original OR behavior)
   - Reason: AND logic was too strict - many meals only trigger one signal

2. **Wider time windows** ✅:
   - Breakfast: (6-12h) expanded from (6-11h)
   - Dinner: (17-23h) expanded from (17-22h)
   - Reason: Allows late breakfast, early dinner, and evening snacks

3. **Lower strong PPGR exception** ✅:
   - Changed from 40.0 → 30.0 mg/dL
   - Reason: Allows more meals outside windows to pass (still requires reasonable slope)

4. **Baseline elevation check** ✅ (already adaptive):
   - Uses `max(140, baseline_mean + 2*std)` (already implemented)
   - This is good - personalized threshold

5. **Slope threshold** ✅:
   - Kept at 0.8 (reasonable balance)

### **Option 2: Selective Priority 2 Features**

**Enable only high-impact, low-recall-cost features**:
- ✅ Keep: Slope threshold 0.8 (low impact on recall)
- ✅ Keep: Baseline elevation check with adaptive threshold (moderate impact)
- ❌ Disable: AND logic (too strict - major recall loss)
- ❌ Disable: Hard time filtering (too strict - loses late/early meals)

### **Option 3: Two-Stage Threshold Strategy**

**Use Priority 2 as "high-confidence" subset**:
- Stage 1: Original OR logic (to maximize recall)
- Stage 2: Apply Priority 2 filter → high-confidence events
- Stage 3: Use confidence score to rank (Priority 2 events get higher scores)
- Evaluation: Report both "all events" and "high-confidence subset" metrics

---

## 📋 Immediate Next Steps

1. **Identify missing GT participants**:
   ```python
   # In notebook, after Section 10
   missing_gt = metrics_all_df[metrics_all_df['gt_count'] == 0]
   print(f"Participants without GT: {len(missing_gt)}")
   print(missing_gt[['participant_id', 'pred_count', 'gt_count']])
   ```

2. **Relax AND logic** (Option 1, item 1):
   ```python
   # In run_phase3_pipeline_for_participant
   merged_times, _ = merge_detections(roc_times, delta_times, require_both=False)  # Back to OR
   ```

3. **Soft time filtering** (Option 1, item 2):
   ```python
   # In post_stage2_filter call
   breakfast=(6, 12),  # Expanded from (6, 11)
   dinner=(17, 23),    # Expanded from (17, 22)
   strong_ppgr_exception=30.0,  # Lowered from 40.0
   ```

4. **Re-run pipeline** and compare:
   - Target: F1 ≥ 0.35-0.40 (between old and current)
   - Precision: ≥ 0.45-0.50 (better than old)
   - Recall: ≥ 0.25-0.30 (better than current 0.15)

---

## 📈 Expected Outcome After Relaxation

**Target metrics**:
- **Macro Precision**: 0.50-0.55 (compromise between old and current)
- **Macro Recall**: 0.25-0.30 (recover from current 0.15)
- **Macro F1**: 0.35-0.40 (better balance)

**GT* Subset**:
- **Macro Precision**: 0.60-0.65
- **Macro Recall**: 0.35-0.40
- **Macro F1**: 0.45-0.50

This would be a **better trade-off** than the current overly conservative settings.

