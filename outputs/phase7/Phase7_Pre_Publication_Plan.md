# Phase 7: Pre-Publication Robustness & Validation

**Objective**: Address critical gaps for publication readiness  
**Timeline**: 3-4 days of focused work  
**Status**: Planning Complete → Implementation In Progress

---

## Overview

Phase 7 focuses on robustness checks and validation analyses to strengthen the publication readiness of Phase 6 findings. These tasks address critical reviewer concerns and demonstrate methodological rigor.

---

## Tasks Overview

### 🔴 Critical Tasks (Must Do - 2-3 days)

**Task 1**: Parameter Sensitivity Analysis  
**Task 3**: Naive Baseline Comparison  
**Task 5**: Claim Boundaries (Writing)

### 🟡 Important Tasks (Should Do - 1 day)

**Task 2**: P1 Phenotype Positioning  
**Task 6**: Reproducibility Documentation

### 🟢 Nice-to-Have (Optional - 0.5 days)

**Task 4**: Subject Drop Test

---

## Task 1: Parameter Sensitivity Analysis ⭐⭐⭐

### Objective
Prove that results do not depend on arbitrary parameter choices for matching tolerances.

### Coding Requirements
- **Only change parameters, keep pipeline identical**
- Test matching ε combinations:
  - ε_cal ∈ {50, 75, 100} kcal
  - ε_carb ∈ {5, 7.5, 10} g
- Test normalization references:
  - Normalize by calories
  - Normalize by carbs

### Outputs
1. **Supplemental figure**: Same phenotype comparison under different ε values
   - Show curves or key metrics (tailAUC difference) across parameter combinations
2. **Table**: Effect sizes (tailAUC difference ratio) across parameter sets
   - Goal: Show stability (e.g., ratio stays ~6-7× regardless of ε)

### Success Criteria
- Effect size remains stable (within reasonable range, e.g., 500-700% difference)
- No dramatic changes in conclusion
- Simple table/figure showing "robust to parameter choice"

### Implementation Plan
1. Create sensitivity loop over ε combinations
2. Run matching and normalization for each combination
3. Extract key metrics (tailAUC means, ratios)
4. Visualize results (heatmap or line plot)
5. Create summary table

---

## Task 2: P1 Phenotype Positioning ⭐⭐

### Objective
Clarify whether P1 is truly intermediate, a mixture, or variance-driven.

### Coding Requirements
- Use already computed features:
  - `delta_peak`
  - `AUC_0_60` (early AUC)
  - `tailAUC` (late AUC)
- Plot distributions for P0, P1, P2 on 2-3 key metrics

### Outputs
1. **Supporting figure**: Distribution plots (histograms or boxplots)
   - Show P0, P1, P2 distributions side-by-side
   - Metrics: peak, early AUC, late AUC
2. **Text statement**: "Phenotype P1 shows intermediate characteristics between P0 and P2, with mean values positioned at approximately X% between P0 and P2 across all metrics."

### Success Criteria
- Clear visual evidence that P1 is intermediate (not distinct category)
- Quantitative statement of intermediate position

### Implementation Plan
1. Extract key features from existing data
2. Create distribution plots (3 metrics × 1 figure)
3. Calculate intermediate percentages
4. Write positioning statement

---

## Task 3: Naive Baseline Comparison ⭐⭐⭐

### Objective
Show reviewers why matching and lagged features are necessary by demonstrating what happens without them.

### Coding Requirements
- **Naive approach**:
  - No matching
  - No lagged features
  - Simple normalization: ΔG / carbs only
- Compare to main approach:
  - Separation quality (can phenotypes be distinguished?)
  - tailAUC explanatory power (can it be explained?)

### Outputs
1. **Comparison figure** (main or supplement):
   - Naive normalized curves (by carbs only, no matching)
   - Main approach normalized curves (by calories, with matching)
   - Show that naive approach fails to separate phenotypes

### Success Criteria
- Demonstrate that naive approach shows weaker or no separation
- Clear visual/quantitative evidence that matching matters
- Reviewer can see "this naive approach fails"

### Implementation Plan
1. Create naive normalization (all events, no matching, just ΔG/carbs)
2. Plot naive curves for P0 vs P2
3. Calculate separation metrics (effect size, overlap)
4. Compare with main approach
5. Create side-by-side comparison figure

---

## Task 4: Subject Drop Test ⭐

### Objective
Simple robustness check: are results stable when removing some participants?

### Coding Requirements
- **Simplified approach** (not full LOSO):
  - Randomly remove 10-15% of participants
  - Re-run key summary statistics (not full curve analysis)
  - Compare: matched pairs count, tailAUC difference ratio

### Outputs
1. **Text statement**: "Results were consistent after removing X subjects (Y% of sample). The tailAUC difference ratio remained [value] (original: [value])."

### Success Criteria
- Results remain qualitatively similar
- Key metrics (effect size ratio) stay within reasonable range

### Implementation Plan
1. Random sample 10-15% participants to remove
2. Re-filter events (exclude removed participants)
3. Re-run matching (get new matched pairs count)
4. Re-calculate tailAUC means and ratio
5. Compare with original results
6. Write consistency statement

---

## Task 5: Claim Boundaries (Writing) ⭐⭐⭐

### Objective
Explicitly state what we can and cannot claim to prevent reviewer pushback.

### Coding Requirements
**None** - This is pure writing.

### Required Statements
1. **Association ≠ Causation**: "Our analysis demonstrates associations between phenotypes and nutrient sensitivity. We do not claim causal relationships, as this is an observational study."

2. **Lag ≠ Direct Measurement**: "Lagged macro features are statistical constructs that model delayed nutrient effects. They do not represent direct measurements of nutrient digestion or absorption timing."

3. **PPGR Shape = Digital Proxy**: "Postprandial glucose response curves are digital proxies for physiological processes. They reflect glucose metabolism patterns but do not directly measure underlying biological mechanisms (e.g., insulin secretion, glucose uptake)."

### Output Location
- Add to Discussion section of report
- Create dedicated "Limitations and Claim Boundaries" subsection

---

## Task 6: Reproducibility Documentation ⭐⭐

### Objective
Ensure full reproducibility for journal requirements (especially JMIR).

### Coding Requirements
- Document all parameters:
  - Matching tolerances (ε_cal, ε_carb)
  - Normalization methods
  - Model hyperparameters (Ridge α, RF parameters)
  - Lag grid (if applicable)
- Set and document random seeds:
  - All random operations (matching, sampling, CV splits)
  - Model training

### Outputs
1. **Reproducibility section** in report or supplementary materials:
   - Table of all parameters
   - Random seed values
   - Software versions (Python, scikit-learn, pandas, numpy)
   - Package versions

### Success Criteria
- Complete parameter documentation
- Any researcher can reproduce results exactly

### Implementation Plan
1. Add random seed setting to notebook
2. Create parameter table
3. Document software versions
4. Add reproducibility section to report

---

## Implementation Order (Priority)

### Phase 1: Critical (Days 1-2)
1. **Task 1**: Parameter Sensitivity (1-2 days) ← Start here
2. **Task 3**: Naive Baseline (0.5 days)
3. **Task 5**: Claim Boundaries (0.5 days, writing)

### Phase 2: Important (Day 3)
4. **Task 2**: P1 Positioning (0.5 days)
5. **Task 6**: Reproducibility (0.5 days)

### Phase 3: Optional (Day 4)
6. **Task 4**: Subject Drop (0.5 days)

---

## Deliverables

### Code
- Updated `Phase6_NutrientDecomposition.ipynb` with new sections for Tasks 1-4, 6

### Figures
- Task 1: Sensitivity analysis figure/table
- Task 2: P1 distribution plots
- Task 3: Naive baseline comparison figure
- (Task 4: No figure needed, just text)

### Documentation
- Updated report with:
  - Task 1 results (supplemental section)
  - Task 2 positioning statement
  - Task 3 baseline comparison
  - Task 5 claim boundaries (Discussion section)
  - Task 6 reproducibility section
  - Task 4 consistency statement

---

## Success Metrics

**After Phase 7, we should have**:
1. ✅ Robustness to parameter choices demonstrated
2. ✅ Clear P1 phenotype positioning
3. ✅ Justification for methodological choices (naive baseline)
4. ✅ Appropriate claim boundaries stated
5. ✅ Full reproducibility documentation
6. ✅ Stability to participant removal (optional)

**Publication Readiness**: 8.5/10 → Ready for submission to good journals

---

## Timeline Summary

| Task | Priority | Effort | Day |
|------|----------|--------|-----|
| 1. Parameter Sensitivity | 🔴 Critical | 1-2 days | 1-2 |
| 3. Naive Baseline | 🔴 Critical | 0.5 days | 2 |
| 5. Claim Boundaries | 🔴 Critical | 0.5 days | 2 |
| 2. P1 Positioning | 🟡 Important | 0.5 days | 3 |
| 6. Reproducibility | 🟡 Important | 0.5 days | 3 |
| 4. Subject Drop | 🟢 Optional | 0.5 days | 4 |

**Total**: 3-4 days

---

**Status**: Ready to implement  
**Next Step**: Begin Task 1 (Parameter Sensitivity Analysis)
