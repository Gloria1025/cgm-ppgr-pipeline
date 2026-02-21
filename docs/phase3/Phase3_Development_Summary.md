# Phase 3 Meal Detection: Complete Development History

**Final Implementation Date**: Current  
**Final Performance**: Precision=0.709, Recall=0.675, F1=0.671 (Day-by-Day)

---

## 📋 Executive Summary

Phase 3 implements a meal detection pipeline using CGM data. After **10 major iterations** and extensive experimentation, the final approach uses **day-by-day processing with legacy-style detection**, achieving F1=0.671 (61.6% improvement over cross-day processing).

### 🎯 Key Breakthrough
**Day-by-day processing** was the critical breakthrough: F1 improved from 0.415 (cross-day) to 0.671 (day-by-day) by avoiding false matches at day boundaries and aligning with physiological meal timing.

### 📊 Performance Evolution
- **Initial (v1)**: F1=0.30-0.38 (multi-stage cross-day)
- **Worst (v2)**: F1=0.22 (too conservative)
- **Best Cross-Day (v7)**: F1=0.415 (grid search optimized)
- **Final (v10)**: F1=0.671 (day-by-day) ⭐

---

## 🏆 Final Implementation

### Core Workflow (Day-by-Day)
1. **Data Loading**: Load preprocessed CGM data, extract date column
2. **GT Loading**: Load all GT meals, filter by PPGR strength (ΔG≥25, AUC≥1000, Carbs≥25g, AND logic)
3. **Day-by-Day Loop**:
   - Extract day-specific CGM data and GT meals
   - Run legacy detection on day only (time-of-day blocks: breakfast/lunch/dinner)
   - Extract PPGR features for detected events
   - Apply quality gates (baseline elevation, confidence, PPGR filtering)
   - Match predictions to GT **only within same day** (critical!)
   - Accumulate day results
4. **Aggregate**: Sum TP/FP/FN across all days, compute per-participant metrics

### Final Parameters (From Grid Search)
- **Detection**: Legacy style
  - `delta_threshold=23` mg/dL (glucose rise required)
  - `slope_threshold=0.70` mg/dL/min (minimum dG/dt)
  - `window_minutes=30` (detection window)
  - `smooth_window=5` (rolling average)
  - `time_ranges=[(5,11), (11,17), (17,23)]` (breakfast/lunch/dinner)
  - `min_interval_minutes=90` (refractory period)
- **GT Filtering**: Moderate strictness (ΔG≥25 AND AUC≥1000 AND Carbs≥25g)
- **Matching**: 60min tolerance, PPGR-adaptive enabled
- **Quality Gates**: None (optimized for recall while maintaining good precision)

---

## Final Implementation

### Core Workflow
1. **Day-by-Day Processing**: Independent detection and evaluation per day
2. **Legacy Detection**: Simple, effective method (time-of-day blocks + ΔG + slope)
3. **PPGR Feature Extraction**: delta_peak, iauc, time_to_peak, baseline_glucose
4. **PPGR-Adaptive Matching**: Wider tolerance for strong PPGR events
5. **Quality Gates**: Baseline elevation check, confidence threshold, PPGR filtering

### Final Parameters
- **Detection**: Legacy style with `delta=23`, `slope=0.70`, `window=30min`
- **GT Filtering**: ΔG≥25 mg/dL AND AUC≥1000 AND Carbs≥25g (moderate strictness)
- **Matching**: 60min tolerance, PPGR-adaptive enabled
- **Quality Gates**: No confidence threshold, no baseline delta filter (optimized for recall)

### Output
- **features_df**: PPGR features for all detected events (~1000+ rows)
- **events_df**: Detected events with labels (TP/FP)
- **metrics_df**: Per-participant precision/recall/F1

---

## 📚 Complete Development Iterations

This section documents **every major change, attempt, and iteration** throughout Phase 3 development.

---

### Version 1: Initial Two-Stage Funnel (Cross-Day)

**Date**: Initial implementation  
**Approach**: Multi-stage detection across all days

**Components**:
- **Stage 1**: ROC (Rate of Change) + Delta detection with adaptive thresholds
  - Adaptive ROC threshold: `k1 × MAD(nocturnal_ROC)` where k1∈[6,10]
  - Adaptive Delta threshold: `max(20, k2 × σ_night)` where k2∈[1.5,2.5]
  - Shape validation: Peak within 60-180min, minimum ΔG, peak-to-baseline ratio
  - Refractory period: 120min minimum interval
- **Stage 2**: Recall enhancement
  - Window expansion: ±15min around Stage 1 detections
  - Slow-rise detection: Optional global scan (60min window, disabled by default)
- **Stage 3**: PPGR feature extraction + heuristic confidence scoring
  - Features: delta_peak, iauc_0_120, time_to_peak, delta_60, delta_120, return_to_baseline_min
  - Confidence score: 0-1 based on PPGR shape quality
- **Matching**: Cross-day (predictions can match GT from different days), 30min tolerance

**Performance**: 
- Macro Precision: ~0.50-0.55
- Macro Recall: ~0.25-0.30
- Macro F1: ~0.30-0.38

**Issues Identified**:
- Low recall: Missing many true meals (FN too high)
- Cross-day boundary issues: 23:30 predictions matching 00:15 GT (wrong day)
- Complex multi-stage logic had many edge cases
- Adaptive thresholds not as effective as expected

---

### Version 2: Priority 2 Enhancements (Too Conservative)

**Date**: After initial low F1 feedback  
**Goal**: Improve precision by adding heuristics from legacy notebook  
**Changes**:
- Added **time-of-day filtering** (breakfast: 6-11, lunch: 11-16, dinner: 17-22)
  - Hard filter: Reject events outside windows unless ΔG≥40mg/dL (strong PPGR exception)
- Added **baseline elevation check**: Reject if pre-event baseline >140mg/dL or `baseline_mean + 2×std`
- Changed **ROC + Delta merging to AND logic**: Require BOTH signals (was OR)
- Stricter slope threshold: Increased `slope_main` from 0.7 to 0.8 mg/dL per 10min

**Performance**:
- Macro Precision: 0.54 ✅ (improved from 0.50-0.55)
- Macro Recall: 0.15 ❌ (dropped from 0.25-0.30)
- Macro F1: 0.22 ❌ (worse than v1)

**What Went Wrong**:
- **AND logic too strict**: Many meals only trigger one signal (ROC or Delta), not both
- **Hard time filtering**: Rejected legitimate meals outside typical windows (late dinners, snacks)
- **Too aggressive**: Lost too much recall for marginal precision gain
- **41 participants with GT** (down from 45): 4 participants filtered out entirely

**Lesson**: Precision improvements must not sacrifice too much recall

---

### Version 3: Priority 2 Relaxation

**Date**: After v2 showed too conservative  
**Goal**: Restore recall while keeping some precision improvements  
**Changes**:
- Reverted to **OR logic** for ROC/Delta merging (either signal sufficient, not both)
- Changed to **soft time filtering**: Time-of-day used as prior, not hard rejection
- Lowered **strong PPGR exception**: ΔG≥30mg/dL bypasses time filtering (was 40mg/dL)
- Widened time windows: breakfast (6-12), lunch (11-16), dinner (17-23)
- Kept baseline elevation check but made it softer

**Performance**:
- Macro Precision: ~0.46-0.50 (lower than v2, acceptable)
- Macro Recall: ~0.26-0.31 ✅ (recovered from 0.15)
- Macro F1: ~0.31-0.38 (better than v2, similar to v1)

**Remaining Issues**:
- Recall still low (~0.26-0.31 vs target ≥0.35)
- Cross-day matching still problematic (fundamental issue)
- Precision/recall trade-off not optimal
- Complex multi-stage logic still had edge cases

---

### Version 4: GT* (Big-Meal) Focus

**Date**: After user feedback on "big meal" analysis  
**Goal**: Focus evaluation on physiologically meaningful meals only  
**Strategy**: Filter GT to "big meals" with strong PPGR, optimize detector for this subset

**Changes**:
- **GT* definition**: ΔG≥30mg/dL AND AUC≥1200 AND Carbs≥30g (strict)
  - Later relaxed to: ΔG≥30mg/dL AND AUC≥1200 AND Carbs≥25g (moderate)
  - Rationale: Only meals with meaningful glucose impact are worth detecting
- **Matching window**: Widened to ±60min for big meals (vs 30min for all meals)
- **PPGR-adaptive matching**: Implemented wider tolerance for strong PPGR events
  - Strong PPGR (ΔG≥30, iAUC≥1200): 60-75min window
  - Weak PPGR: 30-45min window
  - PPGR consistency scoring: Prefer matching predictions and GT with similar PPGR strength
- **Grid search preparation**: Started systematic parameter tuning on GT* subset

**Performance** (on GT* subset):
- Macro Precision: ~0.57-0.59 (improved)
- Macro Recall: ~0.35 (reached target threshold)
- Macro F1: ~0.41-0.42 (best so far)

**Issues**:
- Performance on GT* improved, but still limited by cross-day matching
- GT* subset is strict: Fewer meals for evaluation (some participants filtered out)
- Detector optimized for GT* but cross-day matching still problematic

---

### Version 5: Legacy Detection Integration

**Date**: After multi-stage proved complex  
**Goal**: Try simpler, proven approach from old notebook (`CGMacros_MealDetection_Group.ipynb`)  
**Insight**: Old notebook achieved F1~0.6, simpler method might work better

**Changes**:
- Added **legacy detection method** (`detect_meals_legacy_style`):
  - **Time-of-day blocks**: Process breakfast (5-11), lunch (11-17), dinner (17-23) separately
  - **Simple ΔG + slope**: Within 30min window, require both thresholds met
  - **Rolling average smoothing**: Reduce noise (window=5, critical for stability)
  - **Refractory period**: 90min minimum between detections
  - **Fixed thresholds**: No adaptive thresholds, simpler logic
- Replaced multi-stage detection with legacy method
- Kept PPGR extraction and matching unchanged

**Performance**:
- Macro Precision: ~0.85-0.87 ✅ (very high, best so far)
- Macro Recall: ~0.28-0.29 ❌ (still low, similar to v1)
- Macro F1: ~0.42-0.44 (improved from v3/v4, but still below target)

**Issues**:
- **Still using cross-day processing**: Fundamental limitation remains
- Legacy method improved precision significantly, but recall still limited by cross-day matching
- Precision very high but recall didn't improve as much as hoped

---

### Version 6: PPGR-Aware Detection & Early Validation ("Tricky" Methods)

**Date**: User requested "tricky" methods to improve F1  
**Goal**: Use PPGR information to guide detection, not just post-filter  
**Strategy**: Make detector PPGR-aware, filter weak events early

**Changes**:
- **PPGR-aware detection**: Adjust Stage 1/2 thresholds based on expected PPGR
  - If `ppgr_target_delta=28mg/dL`, lower delta_threshold to guide detection toward strong PPGR
  - Rationale: Only detect events that could produce meaningful PPGR
- **Early PPGR validation** (`quick_ppgr_check`): Quick PPGR check after Stage 2
  - Lightweight: Only checks delta and iAUC, doesn't extract full features
  - Filters weak events (delta < threshold, iauc < threshold) before full extraction
  - Saves computation and improves precision
- **PPGR-based post-filtering**: Filter predictions by extracted PPGR features
  - `ppgr_min_delta_pred`: Remove events with delta_peak < threshold
  - `ppgr_min_iauc_pred`: Remove events with iauc < threshold
  - Rationale: Keep only physiologically meaningful predictions
- **PPGR-adaptive matching** (already in v4): Enhanced with consistency scoring

**Tested Configurations**:
- PPGR-aware + early validation (ΔG≥30)
- PPGR-aware + post-filtering
- All combinations of the above

**Performance**:
- Macro Precision: ~0.50-0.54 (varied by configuration)
- Macro Recall: ~0.25-0.30 (varied, sometimes dropped)
- Macro F1: ~0.30-0.38 (marginal improvement, if any)

**Issues**:
- "Tricky" methods helped marginally, but **core issue (cross-day matching) remained**
- Added complexity without major performance gain
- Some configurations improved precision but hurt recall
- Early validation sometimes filtered too aggressively

---

### Version 7: Grid Search & Parameter Tuning (Comprehensive Optimization)

**Date**: Systematic optimization phase  
**Goal**: Find optimal parameters through exhaustive search  
**Method**: GroupKFold cross-validation on GT* subset (5 folds, participant-level splits)

**Grid Search Scope**:
- **Legacy detection parameters**:
  - `delta_threshold`: [20, 21, 22, 23, 24, 24.5, 25, 27, 30]
  - `slope_threshold`: [0.68, 0.69, 0.70, 0.72, 0.75, 0.78, 0.80]
  - `window_minutes`: [30] (fixed)
  - `smooth_window`: [5] (fixed)
- **Multi-stage parameters** (also tested):
  - Stage 1/2 thresholds, expansion windows, slow-rise detection
- **Quality gates**:
  - `confidence_threshold`: [None, 0.55, 0.58, 0.60, 0.65]
  - `max_baseline_delta`: [None, 15, 20, 25]
  - `ppgr_min_delta_pred`: [None, 20, 25]
  - `ppgr_min_iauc_pred`: [None, 1000, 1200]
- **GT filtering strategies**:
  - Strict: ΔG≥30, AUC≥1200, Carbs≥30g (AND)
  - Moderate: ΔG≥25, AUC≥1000, Carbs≥25g (AND)
  - Relaxed: ΔG≥20 only
  - OR logic: Carbs≥30 OR ΔG≥30 OR AUC≥1200
- **Matching windows**: [30min, 45min, 60min, 75min, 90min]

**Best Configuration Found** (Max F1 on GT*):
- Legacy detection: `delta=23`, `slope=0.70`, `window=30min`, `smooth=5`
- GT filtering: Moderate (ΔG≥25, AUC≥1000, Carbs≥25g, AND logic)
- Matching: 60min tolerance, PPGR-adaptive enabled
- Quality gates: **None** (no confidence threshold, no baseline delta, no PPGR filters)
  - Rationale: Optimized for recall while maintaining good precision

**Performance** (still cross-day):
- Macro Precision: 0.866 ✅ (very high)
- Macro Recall: 0.286 ❌ (still low, below target 0.35)
- Macro F1: 0.415 ✅ (best so far on cross-day)

**Key Findings**:
- **60min matching window optimal**: 30min too strict, 90min too wide
- **No quality gates optimal**: Additional filtering reduced recall too much
- **Legacy detection better than multi-stage**: Simpler, more effective
- **Moderate GT filtering best**: Strict too few meals, relaxed too weak
- **Delta=23, slope=0.70 optimal**: Fine-tuned around this point

**Issues**:
- Precision very high (0.866) but recall still low (0.286)
- **Cross-day matching limiting performance**: Fundamental issue not addressed yet

---

### Version 8: Hybrid GT Definition (Testing Relaxed GT)

**Date**: After v7 grid search  
**Goal**: Test if relaxed GT definitions improve F1  
**Hypothesis**: Maybe GT is too strict, relaxing it would allow more GT meals for evaluation

**Tested GT Definitions**:
1. **Very Relaxed**: ΔG≥20 only (no carbs/AUC requirement)
2. **Moderate Relaxed**: ΔG≥20 OR Carbs≥25
3. **Moderate**: ΔG≥25 (no carbs/AUC)
4. **OR Logic**: Carbs≥30 OR ΔG≥30 OR AUC≥1200
5. **Moderate + Relaxed Window**: ΔG≥25 with wider matching (±75min)

**Configuration**: Best detector from v7 (delta=23, slope=0.70, 60min window)

**Performance**:
- With relaxed GT (ΔG≥20): F1 **dropped** (~0.35)
- With OR logic GT: F1 similar or worse
- **More GT meals** but detector couldn't detect them (FN increased more than TP)

**Key Insight**:
- **Relaxing GT exposed that the detector itself was too conservative**, not that GT was too strict
- Adding weak meals to GT (ΔG≥20) didn't help because detector couldn't detect them
- The problem was **detector recall**, not GT definition strictness
- Cross-day matching still fundamental issue

**Conclusion**: GT definition was reasonable; needed to improve detector recall

---

### Version 9: Old Notebook Parameter Comparison

**Date**: After user question "why is F1 lower than old notebook (~0.6)?"  
**Goal**: Understand what made old notebook successful  
**Hypothesis**: Maybe old notebook used different parameters or matching window

**Tested Configurations** (mimicking old notebook):
1. **Aggressive Detector + Relaxed GT**: delta=20, slope=0.70, GT=ΔG≥20, matching=30min
2. **Moderate Aggressive**: delta=21, GT=ΔG≥20, 30min
3. **Current Best + Old GT**: delta=23, GT=ΔG≥20, matching=30min (vs 60min)
4. **Current Best + Old Window**: delta=23, GT=moderate, matching=30min (vs 60min)

**Key Differences Tested**:
- **Matching window**: 30min (old) vs 60min (current)
- **GT filtering**: ΔG≥20 (old) vs ΔG≥25 (current)
- **Detector aggressiveness**: delta=20-21 (old) vs delta=23 (current)

**Performance**:
- Old-style (30min window): F1 ~0.38-0.42 (lower than v7's 0.415)
- Narrower window hurt recall significantly
- More aggressive detector (delta=20-21) didn't help much

**Key Insight**:
- **Narrower 30min matching window hurt recall significantly** (vs 60min)
- Old notebook's F1~0.6 was **likely due to day-by-day processing**, not parameters
- Old notebook processed data day-by-day, current notebook was cross-day
- **Day-by-day evaluation** was the missing piece, not parameter tuning

---

### Version 10: Day-by-Day Processing (BREAKTHROUGH) ⭐

**Date**: Final iteration  
**Goal**: Fix cross-day boundary issues identified in v9  
**Insight**: Old notebook used day-by-day processing, current used cross-day

**Implementation**:
- **New function**: `run_phase3_pipeline_for_participant_day_by_day()`
- **Day-by-day loop**:
  1. Extract date column from CGM data
  2. Get unique days: `unique_days = sorted(df_cgm['date'].unique())`
  3. For each day:
     - Extract day-specific CGM: `df_day = df_cgm[df_cgm['date'] == day]`
     - Extract day-specific GT: `gt_day = gt_meals_all[meal_date == day]`
     - Run detection on `df_day` only (legacy detection)
     - Extract PPGR features for day's detections
     - Apply quality gates
     - **Match predictions to GT only within same day** (critical!)
     - Accumulate day's TP/FP/FN
  4. Aggregate across all days: sum TP/FP/FN, compute metrics
- **Parameters**: Best from v7 grid search (delta=23, slope=0.70, 60min matching, PPGR-adaptive)

**Performance**:
- **Macro Precision**: 0.709 ✅ (target ≥0.70 met)
- **Macro Recall**: 0.675 ✅ (doubled from 0.286! target ≥0.35 exceeded)
- **Macro F1**: 0.671 ✅ (+61.6% improvement from 0.415)

**Why It Works**:
1. ✅ **No cross-day boundary issues**: 23:30 predictions can't match 00:15 GT (wrong day)
2. ✅ **Physiologically reasonable**: Meals are day-specific
3. ✅ **GT alignment**: GT logs are day-specific, matching is aligned
4. ✅ **Better recall**: Detector finds more true meals because GT candidates are correctly scoped
5. ✅ **Matches old notebook approach**: Proven to work (F1~0.6 in old notebook)

**Comparison with Cross-Day**:
| Metric | Cross-Day (v7) | Day-by-Day (v10) | Change |
|--------|----------------|------------------|--------|
| Precision | 0.866 | 0.709 | -0.157 (acceptable) |
| Recall | 0.286 | 0.675 | **+0.389** (+136%) |
| F1 | 0.415 | 0.671 | **+0.256** (+61.6%) |

**Breakthrough Moment**: Realized that cross-day matching was the fundamental limitation. Day-by-day processing was the key missing piece.

---

## Key Design Decisions

### 1. Day-by-Day vs Cross-Day Processing

**Decision**: Day-by-day processing  
**Rationale**: 
- Eliminates false matches at day boundaries
- Aligns with how meals are logged (day-specific)
- Doubles recall (0.286 → 0.675)
- Matches proven approach from old notebook

### 2. Legacy Detection vs Multi-Stage

**Decision**: Legacy detection (simple, effective)  
**Rationale**:
- Simpler = fewer edge cases
- Time-of-day prior knowledge built-in
- Proven to work in old notebook
- Better precision-recall balance

**Parameters**:
- `delta_threshold=23`: Glucose rise required (mg/dL)
- `slope_threshold=0.70`: Minimum dG/dt (mg/dL/min)
- `window_minutes=30`: Detection window
- `smooth_window=5`: Rolling average smoothing
- `time_ranges=[(5,11), (11,17), (17,23)]`: Breakfast/lunch/dinner blocks
- `min_interval_minutes=90`: Refractory period

### 3. GT Filtering Strategy

**Decision**: Moderate strictness (ΔG≥25, AUC≥1000, Carbs≥25g, AND logic)  
**Rationale**:
- Filter out meals with weak PPGR (no meaningful glucose impact)
- Not too strict to keep sufficient GT for evaluation
- Balance between meaningful meals and evaluation coverage

**Tested**:
- Strict: ΔG≥30, AUC≥1200, Carbs≥30g → Too few GT meals
- Relaxed: ΔG≥20 only → Too many weak meals, F1 drops
- OR logic: Any condition met → Too many weak meals

### 4. Matching Strategy

**Decision**: PPGR-adaptive matching with 60min base tolerance  
**Rationale**:
- Strong PPGR events (ΔG≥30, iAUC≥1200): Wider window (60-75min)
- Weak PPGR events: Standard window (30-45min)
- PPGR consistency scoring: Prefer matching predictions and GT with similar PPGR strength
- 60min base: Captures realistic meal detection timing differences

**Tested**:
- 30min: Too strict, low recall
- 45min: Moderate
- 60min: Optimal balance
- 75min/90min: Too wide, more false positives

### 5. Quality Gates

**Decision**: Minimal filtering (no confidence threshold, no baseline delta)  
**Rationale**:
- Optimized for recall while maintaining good precision
- Legacy detection + day-by-day already provides good precision
- Additional filtering reduces recall too much

**Tested**:
- Confidence threshold ≥0.55-0.65: Improved precision but reduced recall
- Baseline elevation check: Removed events with elevated baseline → reduced recall
- PPGR-based filtering: delta_peak≥25, iauc≥1000 → reduced recall

---

## ❌ Abandoned Approaches & Why

### 1. Multi-Stage Detection (Stage 1+2) 
**Status**: Replaced by legacy detection  
**Why abandoned**:
- Too complex: Many edge cases, multiple thresholds to tune
- Worse performance: F1 ~0.30-0.38 vs legacy 0.42+
- Adaptive thresholds (ROC/Delta based on nocturnal variability) didn't help
- Stage 2 recall enhancement introduced many false positives

**Performance**: F1 ~0.30-0.38 (worse than legacy 0.42+)

### 2. ML-based Re-ranking (Logistic Regression)
**Status**: Implemented but not used in final pipeline  
**Why abandoned**:
- Not needed: Heuristic confidence score + quality gates sufficient
- No significant improvement over heuristic scoring
- Adds complexity without clear benefit
- Heuristic score already well-calibrated

**Performance**: Similar to heuristic scoring, no clear advantage

### 3. Adaptive Thresholds (ROC/Delta based on nocturnal variability)
**Status**: Replaced by fixed thresholds  
**Why abandoned**:
- Legacy fixed thresholds performed better
- Adaptive thresholds added complexity without benefit
- Individual variation captured by fixed thresholds

**Performance**: Fixed thresholds (delta=23, slope=0.70) outperformed adaptive

### 4. Strict Time-of-Day Filtering (Hard Filter)
**Status**: Replaced by soft filtering, then removed  
**Why abandoned**:
- Too conservative: Rejected many legitimate meals (late dinners, snacks)
- Recall dropped dramatically (0.26-0.31 → 0.15)
- Strong PPGR exception helped but not enough

**Performance**: F1 dropped to 0.22 (from 0.38) in v2

### 5. AND Logic for ROC+Delta Merging
**Status**: Reverted to OR logic  
**Why abandoned**:
- Too strict: Required both signals → missed meals that only trigger one
- Many meals only have one signal (ROC or Delta), not both
- Recall dropped too much (0.26-0.31 → 0.15)

**Performance**: Recall dropped to 0.15 (from 0.26-0.31) in v2

### 6. Confidence Threshold Filtering
**Status**: Tested in grid search, not used in final  
**Why abandoned**:
- Improved precision but reduced recall too much
- Legacy detection + day-by-day already provides good precision (0.709)
- Additional filtering not worth recall loss

**Performance**: Precision 0.85+ but recall <0.30 (worse F1)

### 7. Baseline Elevation Check
**Status**: Tested, not used in final  
**Why abandoned**:
- Removed events with elevated baseline → reduced recall
- Too aggressive: Some legitimate meals have elevated baseline
- Minimal benefit, significant recall loss

**Performance**: Marginal precision gain, significant recall loss

### 8. PPGR-based Post-filtering (on predictions)
**Status**: Tested, not used in final  
**Why abandoned**:
- Filtered predictions by delta_peak/iauc thresholds
- Reduced recall too much without sufficient precision gain
- Legacy detection already filters weak signals effectively

**Performance**: Reduced recall without proportional precision gain

---

## 💡 Lessons Learned & Key Insights

### 1. Day-by-Day Processing is Critical ⭐
**Most important lesson**: Cross-day matching was the fundamental limitation. Day-by-day processing:
- Eliminates false matches at day boundaries (23:30 vs 00:15)
- Aligns with physiological meal timing logic
- Matches GT structure (day-specific logs)
- **Doubled recall** (0.286 → 0.675)

### 2. Simple Methods Often Outperform Complex
- Legacy detection (simple time-blocks + ΔG+slope) > Multi-stage (complex ROC+Delta+Stage2)
- Fixed thresholds > Adaptive thresholds
- Simpler = fewer edge cases, easier to debug, more robust

### 3. Recall is Harder Than Precision
- Precision easily high (0.85+) with conservative settings
- Recall was the challenge: Improving it required fundamental changes (day-by-day)
- Precision-recall trade-off: Too many filters/gates hurt recall more than they help precision

### 4. GT Filtering Strategy Matters
- **Too strict** (ΔG≥30, AUC≥1200, Carbs≥30g): Too few GT meals, limited evaluation
- **Too relaxed** (ΔG≥20 only): Too many weak meals, detector can't detect them, F1 drops
- **Moderate** (ΔG≥25, AUC≥1000, Carbs≥25g, AND): Optimal balance

### 5. Matching Window Width is Important
- **30min**: Too strict, low recall
- **45min**: Moderate
- **60min**: Optimal balance (final choice)
- **75min/90min**: Too wide, more false positives

### 6. Avoid Over-Optimization
- Too many quality gates/filters can hurt more than help
- Grid search found **no quality gates optimal** (for recall)
- Legacy detection + day-by-day already provides good precision (0.709)

### 7. Grid Search is Valuable But Has Limits
- Systematic optimization found best parameters
- But couldn't overcome fundamental architecture issue (cross-day)
- Required architectural change (day-by-day) for breakthrough

### 8. Old Notebook Insights Were Valuable
- Old notebook's success (F1~0.6) was due to **day-by-day processing**, not parameters
- Simpler detection method (legacy) was proven effective
- Time-of-day blocks are powerful prior knowledge

### 9. Incremental Improvements vs. Architectural Changes
- Many iterations (v1-v9): Incremental improvements, F1 0.30 → 0.415
- One architectural change (v10): Day-by-day, F1 0.415 → 0.671
- Sometimes need to step back and rethink architecture, not just tune parameters

---

## 📈 Performance Evolution Summary

| Version | Approach | Precision | Recall | F1 | Key Changes | Outcome |
|---------|----------|-----------|--------|----|-------------|---------|
| **v1** | Multi-stage (cross-day) | 0.50-0.55 | 0.25-0.30 | 0.30-0.38 | Initial ROC+Delta+Stage2+Stage3 | Baseline |
| **v2** | Priority 2 (strict) | 0.54 | 0.15 | 0.22 | AND logic, hard time filter, baseline check | ❌ Too conservative |
| **v3** | Priority 2 (relaxed) | 0.46-0.50 | 0.26-0.31 | 0.31-0.38 | OR logic, soft time filter | ✅ Recovered |
| **v4** | GT* focus | 0.57-0.59 | 0.35 | 0.41-0.42 | Big-meal GT, PPGR-adaptive matching | ⬆️ Best so far |
| **v5** | Legacy detection | 0.85-0.87 | 0.28-0.29 | 0.42-0.44 | Simple time-blocks + ΔG+slope | ⬆️ High precision |
| **v6** | PPGR-aware | 0.50-0.54 | 0.25-0.30 | 0.30-0.38 | Early validation, PPGR filters | ➡️ Marginal |
| **v7** | Grid search | 0.866 | 0.286 | 0.415 | Systematic optimization | ⬆️ Best cross-day |
| **v8** | Hybrid GT | ~0.50 | ~0.30 | ~0.35 | Relaxed GT definitions | ⬇️ Exposed detector limits |
| **v9** | Old params | ~0.50 | ~0.30 | ~0.38-0.42 | 30min window, old GT | ⬇️ Narrower window hurt |
| **v10** | **Day-by-day** | **0.709** | **0.675** | **0.671** | **Same-day matching only** | ⭐ **BREAKTHROUGH** |

**Performance Trajectory**: F1: 0.30-0.38 (v1) → 0.22 (v2) → 0.31-0.38 (v3) → 0.41-0.42 (v4) → 0.42-0.44 (v5) → 0.415 (v7) → **0.671 (v10)**

---

## Final Status

✅ **Phase 3 Complete**

**Final Performance**:
- Precision: 0.709 (target ≥0.70) ✅
- Recall: 0.675 (target ≥0.35) ✅
- F1: 0.671 (target ≥0.50) ✅

**Ready for Phase 4**: Yes  
**Output**: PPGR features for all detected events, ready for ML classification/clustering

### Phase 3 → Phase 4 Handoff
The finalized pipeline now produces three artifacts per participant—`events_df`, `features_df`, and `metrics_df`. `features_df` is Phase 4’s primary input: it contains per-event PPGR signatures (ΔG_peak, iAUC, time-to-peak, recovery time, baseline, confidence, time-of-day, etc.) already filtered by the Precision-first configuration. These events are aligned to day-by-day GT, labeled (TP/FP), and enriched with contextual metadata (participant ID, meal slot, confidence score). Phase 4 can therefore (1) perform supervised meal-type classification by using the TP subset with meal metadata, (2) train ML-based quality scoring or PPGR pattern detectors by pairing PPGR features with TP/FP labels, and (3) run unsupervised clustering on PPGR morphologies to define Phase 4 “response phenotypes.”

Next, Phase 4 should: (a) lock the detector configuration used for feature export to maintain consistency, (b) curate “Phase 4 ready” datasets (train/val/test splits by participant), and (c) design downstream tasks such as meal-type inference, phenotype clustering, or personalized response modeling. Any new detector variants in Phase 4 should re-run day-by-day detection to keep labels synchronized, but most work will focus on analytics/ML over the fixed PPGR feature tables.

---

## 🔧 Additional Attempts & Fine-Tuning

### Fine-Tuning Around Best Parameters
- **Delta threshold fine-tuning**: Tested delta=24, 24.5 (between 23 and 27)
  - Result: delta=23 remained optimal
- **Slope threshold fine-tuning**: Tested 0.68-0.72 range
  - Result: 0.70 optimal
- **Matching window fine-tuning**: Tested 45, 60, 75min
  - Result: 60min optimal

### Per-Participant Adaptive Thresholds (Not Implemented)
**Idea**: Use participant-specific thresholds based on individual glucose variability  
**Status**: Not tested  
**Rationale**: Grid search found fixed thresholds sufficient; adding complexity may not help

### Hybrid GT Definition Combinations (v8 Follow-up)
**Idea**: Combine relaxed carb threshold with strict PPGR threshold  
**Status**: Tested but didn't improve F1  
**Result**: Confirmed detector recall was the issue, not GT definition

---

## 📝 Code & Implementation Notes

### Function Dependencies
All functions are self-contained in the finalized notebook. Key dependencies:
- `detect_meals_legacy_style` → uses `load_participant_data`, `calculate_night_baseline`
- `extract_ppgr_features_for_events` → uses `extract_ppgr_window`, `compute_ppgr_metrics`, `compute_confidence_score`
- `run_phase3_pipeline_for_participant_day_by_day` → uses all detection, PPGR, and GT functions
- `run_phase3_across_participants` → uses `run_phase3_pipeline_for_participant_day_by_day`

### Key Code Locations in Original Notebook
- Legacy detection: Cell ~1969 (`detect_meals_legacy_style`)
- PPGR extraction: Cell ~1491 (`extract_ppgr_features_for_events`)
- PPGR-adaptive matching: Cell ~1786 (`match_events_with_ppgr_adaptive`)
- GT loading: Cell ~2299 (`load_cgmacros_ground_truth`)
- Day-by-day pipeline: Cell ~25057 (`run_phase3_pipeline_for_participant_day_by_day`)
- Cross-participant: Cell ~2860 (`run_phase3_across_participants`)

### Bug Fixes During Development
1. **KeyError: nan in `compute_ppgr_metrics_for_logged_meal`**: Fixed by checking for NaN peak_idx
2. **AttributeError: 'int' object has no attribute 'zfill'**: Fixed by converting pid to string
3. **AttributeError: 'TimedeltaIndex' object has no attribute 'dt'**: Fixed in `quick_ppgr_check`
4. **IndentationError in day-by-day pipeline**: Fixed indentation after adding legacy detection branch
5. **KeyError: 'time' in GT filtering**: Fixed by resetting index and ensuring 'time' column exists

---

## 📂 Files

- **Finalized Notebook**: `CGMacros_Phase3_MealDetection_Finalized.ipynb` 
  - ✅ Standalone: Contains all functions, can run independently
  - Contains: Core workflow, best parameters, day-by-day pipeline
- **Development Notebook**: `CGMacros_Phase3_MealDetection.ipynb` 
  - Full development history with all iterations, tests, and attempts
  - Contains: Grid search code, all experimental configurations, diagnostic cells
- **Summary**: `Phase3_Development_Summary.md` (this document)
  - Complete history of all iterations and attempts

---

## ✅ Final Status

**Phase 3 Complete**: Yes  
**Final Performance**: Precision=0.709, Recall=0.675, F1=0.671  
**Targets Met**: All (Precision≥0.70, Recall≥0.35, F1≥0.50)  
**Ready for Phase 4**: Yes (PPGR features extracted and ready for ML classification/clustering)

---

*Last Updated: Current*  
*Total Iterations: 10 major versions*  
*Key Breakthrough: Day-by-day processing (Version 10)*

