# Data & Methods Clarification Document

**Purpose**: Clearly document which phases/tasks use pure CGM data vs. mixed data (CGM + nutrition), and what each method requires.

---

## Summary Table

| Phase | Task | Primary Input | Additional Context | Pure CGM? |
|-------|------|---------------|-------------------|-----------|
| **Phase 3** | Meal Detection | Raw CGM time series | None | ✅ **Yes - Pure CGM** |
| **Phase 4** | Clustering | 9 PPGR features (CGM-derived) | None | ✅ **Yes - Pure CGM** |
| **Phase 4** | Supervised Learning | PPGR features + matched metadata | `matched_hour`, `matched_carbs` (for training) | ⚠️ **Mixed - Requires meal logs for training** |
| **Phase 5** | Phenotype Definition | Phenotype labels from Phase 4 | N/A (already defined) | ✅ **Yes - Pure CGM** (inherited from Phase 4) |
| **Phase 5** | Phenotype-Nutrition Mapping | Phenotype labels | `matched_carbs/protein/fat` (for validation) | ⚠️ **Mixed - Phenotypes are CGM-only; nutrition used for interpretation** |
| **Phase 5** | Participant Profiling | Phenotype labels + PPGR metrics | Participant group (HbA1c from enrollment) | ✅ **Yes - Pure CGM + enrollment data** |
| **Phase 5** | Recommendation Rules | Phenotype labels + time-of-day | Optional: nutrition if meal logs available | ⚠️ **Can be CGM-only or enhanced** |

---

## Detailed Breakdown

### Phase 3: Meal Detection

**Input**: Raw CGM time series (glucose values + timestamps)

**Method**: Rule-based detection
- ΔG threshold (glucose rise)
- Slope threshold (rate of change)
- Time-of-day priors (breakfast/lunch/dinner windows)
- Quality gates (baseline elevation check, confidence scoring)

**Output**: Detected meal events with timestamps

**Data Dependency**: ✅ **Pure CGM** - No nutrition data required

---

### Phase 4: Phenotype Clustering

**Input**: PPGR features extracted from CGM curves around detected events:
- `delta_peak`: Maximum glucose rise (mg/dL)
- `iauc`, `iauc_0_120`: Incremental AUC (mg·min/dL)
- `delta_60`, `delta_120`: Glucose increment at 60/120 min
- `ttp_min`: Time-to-peak (minutes)
- `return_to_baseline_min`: Return-to-baseline time
- `baseline_glucose`: Pre-event baseline (mg/dL)
- `confidence_score`: Phase 3 heuristic score (0-1)

**Method**: UMAP (dimensionality reduction) + KMeans clustering on 9 PPGR features

**Output**: Phenotype labels (P0, P1, P2) for each event

**Data Dependency**: ✅ **Pure CGM** - All features derived from CGM signals only, no nutrition data used

**Key Point**: Phenotypes are **defined purely from glucose curve shapes**, independent of meal composition.

---

### Phase 4: Supervised Learning (Classification)

**Task 1: Meal-Type Classification**
- **Input**: PPGR features + `matched_hour` + `matched_carbs` (if available)
- **Output**: Breakfast/Lunch/Dinner/Snack labels
- **Data Dependency**: ⚠️ **Mixed** - Best performance uses time-of-day + nutrition metadata, but PPGR-only models exist (lower performance)

**Task 2: TP/FP Re-ranker**
- **Input Option A**: PPGR features + `matched_carbs/protein/calories` → F1=0.880
- **Input Option B**: PPGR features only → F1~0.76
- **Data Dependency**: ⚠️ **Can be pure CGM** (PPGR-only model) or enhanced with nutrition (macro-based model)

---

### Phase 5: Phenotype Analysis & Recommendations

#### 5.1 Phenotype Definition (Already Done in Phase 4)
- **Source**: Phase 4 clustering results (UMAP+KMeans k=3)
- **Data Dependency**: ✅ **Pure CGM** (inherited from Phase 4)

#### 5.2 Phenotype-Nutrition Mapping (WS2)
- **Purpose**: Understand what each phenotype means (external validation)
- **Methods**: 
  - ANOVA: Test if `matched_carbs/protein/fat/calories` differ across phenotypes
  - Chi-square: Test if `matched_meal_type`, `matched_hour_bucket`, participant group differ across phenotypes
- **Data Dependency**: ⚠️ **Mixed**
  - **Phenotypes**: Already defined from CGM-only (Phase 4)
  - **Nutrition data**: Used **only for interpretation/validation**, NOT for phenotype assignment
  - **Key Insight**: This analysis reveals that "P2 events tend to have higher carbs (~70g)" but does NOT change how P2 is defined

#### 5.3 Participant Profiling (WS3)
- **Input**: 
  - Phenotype labels (CGM-only, from Phase 4)
  - PPGR metrics per participant (CGM-derived)
  - Participant group (HbA1c from enrollment, static metadata)
- **Data Dependency**: ✅ **Pure CGM + enrollment metadata** - No meal logs needed at runtime

#### 5.4 Recommendation Rules (WS4)
- **Input Options**:
  - **CGM-only path**: Phenotype labels + time-of-day + participant group → Basic recommendations
  - **Enhanced path**: Phenotype labels + nutrition data (if meal logs available) → Detailed recommendations
- **Data Dependency**: ⚠️ **Can be CGM-only** or enhanced with nutrition

---

## Critical Distinctions

### 1. Phenotype Definition vs. Phenotype Interpretation

- **Definition** (Phase 4): Pure CGM clustering → P0/P1/P2 labels
- **Interpretation** (Phase 5): Nutrition data used to understand phenotypes (e.g., "P2 = high-carb meals") but does NOT change phenotype assignment

**Analogy**: 
- Phenotype = "red car" (defined by color, CGM-only)
- Interpretation = "red cars tend to be sports cars" (external observation, nutrition correlation)

### 2. Training vs. Runtime

**Training Phase** (retrospective analysis):
- Can use nutrition data to understand patterns and validate models
- Example: Phase 4 supervised models trained on PPGR + macros

**Runtime/Deployment** (real-time CGM-only):
- Use PPGR-only models or pure CGM features
- Example: Phase 4 PPGR-only TP/FP model, Phase 5 phenotype-based recommendations

### 3. Required vs. Optional Data

**Required for core pipeline**:
- ✅ CGM time series (Phase 3 detection)
- ✅ Participant group/HbA1c (from enrollment, static)

**Optional for enhancement**:
- Meal logs (for training better models, retrospective analysis)
- Nutrition data (for richer recommendations, but can work without)

---

## Deployment Scenarios

### Scenario A: Pure CGM Deployment (No Meal Logs)

**Can Do**:
- ✅ Phase 3: Detect meals from CGM only
- ✅ Phase 4: Cluster PPGR features → Assign phenotype labels
- ✅ Phase 5: Profile participants, generate basic recommendations (phenotype + time-of-day + group)

**Cannot Do**:
- ❌ Train meal-type classifiers with high accuracy (needs time-of-day at minimum)
- ❌ Use macro-based TP/FP re-ranker (needs nutrition data)
- ❌ Generate detailed nutrition-based recommendations

**Use Case**: Real-time CGM monitoring app, personalized feedback based on glucose patterns only

### Scenario B: Enhanced Deployment (With Meal Logs)

**Can Do**:
- ✅ Everything from Scenario A, PLUS:
- ✅ Train/use macro-based TP/FP re-ranker (better precision)
- ✅ Meal-type classification with high accuracy
- ✅ Detailed nutrition-based recommendations

**Use Case**: Retrospective analysis, clinical research, comprehensive glycemic management system

---

## Files & Artifacts by Data Dependency

### Pure CGM Artifacts (No meal logs needed)
- `phase3_detection_events_all.csv` - Detected events
- `phase3_ppgr_features_all.csv` - PPGR metrics (9 features)
- `outputs/phase4/phenotypes/ppgr_clusters_all_methods.parquet` - Phenotype labels
- `outputs/phase4/models/tp_logreg_ppgr_only.joblib` - PPGR-only TP/FP re-ranker
- `outputs/phase5/participant_phenotype_profiles.csv` - Participant risk profiles (if group from enrollment)

### Mixed Artifacts (Require meal logs)
- `outputs/phase4/phase4_ppgr_all.parquet` - Includes `matched_carbs/protein/fat` columns
- `outputs/phase4/models/tp_logreg_with_macros.joblib` - Macro-based TP/FP re-ranker
- `outputs/phase5/phenotype_macro_stats.csv` - Phenotype-nutrition correlations

---

## Recommendations for Your Research

**If your research question is "Can we detect/classify/analyze meals from CGM alone?"**:
- ✅ Use pure CGM pipeline: Phase 3 → Phase 4 clustering → Phase 5 profiling (no nutrition)
- ✅ Use PPGR-only models for re-ranking (F1~0.76, acceptable for CGM-only)
- ✅ Generate recommendations based on phenotype + time-of-day + participant group

**If your research includes "How do meal compositions relate to PPGR patterns?"**:
- ✅ Use enhanced pipeline with nutrition data for validation and interpretation
- ✅ Use macro-based models for best performance
- ✅ Generate detailed recommendations with nutrition context

**Key Insight**: The phenotypes themselves are **CGM-only discoveries**. Nutrition data helps **interpret** what they mean, but doesn't change what they are.

