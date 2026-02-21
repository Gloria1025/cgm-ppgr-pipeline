# Phase 3 GT* Subset Evaluation and Next Steps

## 📊 Current Performance Assessment (from Section 15 results)

### Overall GT* Performance
- **GT* definition**: Carbs ≥30g + ΔG ≥30 mg/dL + AUC ≥1200 mg·dL·min
- **Macro F1 (11-20 meals category)**: **0.432**
- **Macro F1 (21+ meals category)**: **0.476** (best subset)
- **Target F1**: 0.55-0.65 (still **15-20% gap**)

### Key Observations

1. **Performance by GT* Count Category**:
   - **1-5 meals**: F1 = 0.18 (n=2 participants) - Poor, likely due to sparse events
   - **6-10 meals**: F1 = 0.18 (n=7 participants) - Very poor, high FN rate
   - **11-20 meals**: F1 = 0.43 (n=27 participants) - Main group, moderate performance
   - **21+ meals**: F1 = 0.48 (n=9 participants) - Best but still below target

2. **Per-Participant Variability**:
   - Best: Participant 2 (F1 = 0.812)
   - Worst: Participant 9 (F1 = 0.000) - Complete failure
   - Median F1: ~0.45 (estimated from stratification)

3. **Common Failure Modes** (from per-participant table):
   - **High FN (low Recall)**: Many participants with 10+ FN (e.g., Participant 4: 17 FN)
   - **High FP (low Precision)**: Some participants with 8-15 FP (e.g., Participant 10: 8 FP, Participant 5: 11 FP)
   - **Complete failure cases**: Participant 9 has 0 TP, 4 FP, 4 FN

## 🎯 Priority Actions to Improve F1 (Ranked by Expected Impact)

### **Priority 1: Parameter Grid Search** (Expected F1 gain: +5-10%)

**Why**: Current parameters are fixed defaults (k1=8, k2=2.0, k3=2.5), not optimized for GT* subset.

**Action Items**:
1. Implement GroupKFold cross-validation (5-fold by participant) to avoid data leakage
2. Grid search over Stage 1/2/post-filter parameters:
   - **k1** (ROC multiplier): [6, 7, 8, 9, 10]
   - **k2** (Delta multiplier): [1.5, 1.8, 2.0, 2.2, 2.5]
   - **k3** (Peak multiplier): [2.0, 2.5, 3.0]
   - **Post-filter delta_min_meal_window**: [20, 25, 30] mg/dL
   - **Post-filter slope_min_meal_window**: [0.5, 0.7, 0.9] mg/dL per 10min
3. **Constraint**: Precision ≥ 0.50 (to avoid too many FP)
4. **Metric**: Maximize Macro F1 on GT* subset (11-20 + 21+ categories)

**Implementation**: Add Section 16 to notebook with grid search code.

---

### **Priority 2: Incorporate Legacy Notebook Heuristics** (Expected F1 gain: +5-8%)

**Why**: Old notebook achieved F1 ≈ 0.6, suggesting some heuristics work well for this dataset.

**Action Items**:

1. **Time-of-Day Hard Filtering**:
   - Current: Post-filter has time-of-day but permissive (allows outside windows if strong PPGR)
   - **Change**: Hard reject events outside meal windows (breakfast: 6-11h, lunch: 11-16h, dinner: 17-22h)
   - **Exception**: Allow very strong PPGR (ΔG ≥40 mg/dL) to pass outside windows

2. **ROC + Delta AND Logic**:
   - Current: ROC and Delta are independent triggers (OR logic)
   - **Change**: Require **both** ROC ≥ threshold **AND** Delta ≥ threshold in Stage 1
   - **Rationale**: More conservative, reduces FP from noise spikes

3. **Baseline Elevation Check**:
   - **Add**: Reject if pre-event baseline (45-15 min before) > 140 mg/dL
   - **Exception**: Allow if very strong signal (ΔG ≥35 mg/dL)

4. **Tighter Post-Filter Slopes**:
   - **Current**: `slope_min_meal_window = 0.7` mg/dL per 10min
   - **Change**: Increase to 0.8-0.9 mg/dL per 10min (from old notebook: 0.8)

**Implementation**: Modify Stage 1 and post-filter functions.

---

### **Priority 3: Weak PPGR Hard Rejection** (Expected F1 gain: +3-5%)

**Why**: Align detector output with GT* definition (strong PPGR only), reduces FP from weak events.

**Action Items**:

1. **Stage 1 Enhancement**:
   - After shape validation, compute quick PPGR estimate:
     - Baseline: median glucose [-30, 0) min before event
     - Peak: max glucose [0, 90] min after event
     - ΔG_quick = peak - baseline
   - **Reject if**: `ΔG_quick < 20 mg/dL` OR insufficient rise pattern
   - This happens before Stage 2, reducing computational load

2. **Stage 3 Quality Flagging**:
   - Mark events with `delta_peak < 20` OR `iauc_0_120 < 800` as `low_quality=True`
   - **Exclude** from primary evaluation (but keep in CSV for sensitivity analysis)
   - This ensures only strong PPGR events are evaluated against GT*

**Implementation**: Add quick PPGR check in `validate_meal_shape` and quality flags in `extract_ppgr_features_for_events`.

---

### **Priority 4: Error Analysis on Worst Cases** (Expected F1 gain: Insights → +2-5%)

**Why**: Understanding failure modes helps prioritize fixes.

**Action Items**:

1. **Analyze High-FN Participants** (e.g., Participant 4: 17 FN):
   - Load their GT* meals and detector outputs
   - Plot glucose traces around missed meals
   - Check: Are GT* meals actually visible in CGM? Too weak? Wrong timing?
   - **Hypothesis**: Some GT* meals might have weak PPGR despite meeting thresholds (logging error? delay?)

2. **Analyze High-FP Participants** (e.g., Participant 10: 8 FP, Participant 5: 11 FP):
   - Plot FP detections (no GT within ±60 min)
   - Check: Are these false alarms (noise, exercise) or unlogged meals?
   - **Action**: If real meals (strong PPGR, reasonable time-of-day), may need to adjust GT definition

3. **Analyze Complete Failures** (e.g., Participant 9: 0 TP, 4 FP, 4 FN):
   - Full diagnostic: What's different about this participant?
   - Check: CGM quality, meal patterns, baseline stability

**Implementation**: Add Section 17 with error analysis code and visualizations.

---

### **Priority 5: Adaptive Matching Window** (Expected F1 gain: +2-3%)

**Why**: Large meals may have longer delay between log time and CGM peak.

**Action Items**:
- **Current**: Fixed ±60 min for all GT*
- **Change**: Per-event adaptive window based on meal carbs:
  - Carbs ≥50g: ±75 min
  - Carbs 30-50g: ±60 min
  - Carbs <30g (if included): ±45 min
- **Note**: This improves evaluation metrics but doesn't change detector behavior

**Implementation**: Modify `match_events_to_ground_truth` to accept per-event windows (requires carb info in GT).

---

### **Priority 6: ML Re-Ranking on GT* Labels** (If rule-based improvements plateau)

**When to use**: After Priority 1-5, if F1 still < 0.55.

**Action Items**:
- Train Logistic Regression or XGBoost on GT* TP/FP labels
- Features: PPGR metrics (delta_peak, TTP, iAUC, ΔG60, ΔG120) + time-of-day + baseline + shape flags
- Threshold selection: Choose confidence score threshold that maximizes F1 on validation set
- Replace heuristic confidence score with ML score

**Expected gain**: +3-5% if rule-based methods plateau

---

## 📋 Implementation Roadmap

### **Week 1: Quick Wins** (Priority 2 + Priority 3)
1. Implement time-of-day hard filtering
2. Add ROC + Delta AND logic
3. Add baseline elevation check
4. Implement weak PPGR hard rejection
5. Re-run Section 15 evaluation
6. **Expected result**: F1 0.43 → 0.48-0.50

### **Week 2: Systematic Optimization** (Priority 1)
1. Implement grid search framework (GroupKFold)
2. Run grid search on GT* subset
3. Select best parameter set
4. Re-run full pipeline with optimized parameters
5. **Expected result**: F1 0.50 → 0.53-0.55

### **Week 3: Error Analysis & Refinement** (Priority 4 + Priority 5)
1. Error analysis on worst cases (high FN/FP)
2. Implement adaptive matching window
3. Fine-tune based on error analysis insights
4. Final evaluation report
5. **Expected result**: F1 0.55 → 0.57-0.60 (approaching target)

---

## 🔍 Critical Questions to Answer (via Error Analysis)

1. **Are high-FN cases due to**:
   - Weak CGM signal for some meals? (sensor issues)
   - Logging timing errors? (meal logged but PPGR happens earlier/later)
   - Genuine detection failures? (algorithm misses visible rises)

2. **Are high-FP cases due to**:
   - Unlogged meals? (participant forgot to log, but strong PPGR visible)
   - Non-meal glucose rises? (exercise, stress, sensor noise)
   - Algorithm too sensitive? (need stricter thresholds)

3. **Why do some participants have very few GT* meals?** (1-5 meals category)
   - Low-carb diet? (Carbs <30g most meals)
   - Weak PPGR response? (genetic/metabolic factors)
   - Poor meal logging? (forgot to log big meals)

---

## 📈 Success Criteria

**Minimal success** (after Priority 1-3):
- Macro F1 (11-20 meals): ≥ 0.50
- Macro F1 (21+ meals): ≥ 0.53
- Precision ≥ 0.55 (to reduce FP)

**Target success** (after Priority 1-5):
- Macro F1 (11-20 meals): ≥ 0.55
- Macro F1 (21+ meals): ≥ 0.60
- Precision ≥ 0.60, Recall ≥ 0.50

**Stretch goal** (if Priority 6 needed):
- Macro F1 (11-20 meals): ≥ 0.60
- Macro F1 (21+ meals): ≥ 0.65
- Precision ≥ 0.65, Recall ≥ 0.55

---

## 🚀 Next Immediate Steps

1. **Start with Priority 2** (Legacy notebook heuristics) - **Quick to implement, likely effective**
2. **Add Priority 3** (Weak PPGR rejection) - **Simple, aligns with GT* definition**
3. **Re-evaluate**: Run Section 15 again, see if F1 improves to 0.50+
4. **Then proceed to Priority 1** (Grid search) if still below target

**Recommended first implementation**: Priority 2 items (time-of-day hard filter + ROC+Delta AND logic) can be done in ~30 minutes and likely provide immediate F1 improvement.

