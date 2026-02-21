# Phase 4 Plan – PPGR Classification, Clustering, and Readiness for Phase 5

## 1. Objectives
1. **Transform Phase 3 outputs** (events/PPGR features) into ML-ready datasets for *both* supervised and unsupervised tasks.
2. **Develop comparative baselines** that leverage raw ground truth (meal logs, carbs, GT labels) so we can quantify the incremental value of PPGR-driven modeling.
3. **Deliver Phase 4 models and analyses** that (a) predict meal/PPGR attributes, (b) cluster curves into interpretable phenotypes, and (c) hand off clean artifacts for Phase 5.

## 2. Phase 3 → Phase 4 Inputs
- `events_df` (per participant): Detected events with timestamps, time-of-day slot, confidence score, TP/FP labels, matched GT meal IDs, and matching deltas.
- `features_df`: PPGR metrics per detected event (ΔG_peak, iAUC₀₋₁₂₀, ΔG₆₀, ΔG₁₂₀, time-to-peak, return-to-baseline, baseline glucose, post-peak slope, etc.).
- `metrics_df`: Participant-level precision/recall/F1 summaries, useful for weighting participants in ML splits.
- **External annotations** (optional, if available): meal composition (carbs/fat/protein), participant group labels (Healthy/Pre-Diabetes/Diabetes), contextual tags (exercise, medication).
- **Raw GT tables** (Phase 2 meal logs): needed for GT-only baselines and for attaching nutrition labels or manual tags to detected events.

## 3. Deliverables
1. **Data packages**
   - `phase4_train.parquet`, `phase4_val.parquet`, `phase4_test.parquet` with standardized schema for PPGR features and aligned GT labels.
   - `phase4_gt_baseline.parquet`: GT-only feature set (carbs, meal labels, metadata) for direct comparison.
   - Documentation of preprocessing, filtering rules, and splitting logic.
2. **Model artifacts**
   - Supervised models predicting meal class / nutrient bin / PPGR quality using PPGR features.
   - GT-only baseline classifiers to quantify lift provided by PPGR curves.
   - Unsupervised clustering notebooks + cluster definitions (e.g., “fast peak”, “slow sustained”, “flat”), plus optional sequence embedding models.
3. **Evaluation report**
   - Metrics per supervised task (accuracy/F1, calibration) with clear comparison between PPGR-powered vs GT-only baselines.
   - Cluster quality diagnostics (silhouette, Davies-Bouldin, stability across splits) and clinical interpretations.
   - Error analysis highlighting mismatches between GT labels and PPGR-derived labels.
4. **Phase 5 hand-off**
   - Scripts/notebooks to regenerate datasets, run classifiers, and assign cluster labels for new events.
   - Recommendations on how to use PPGR pattern labels and predictions within Phase 5 analyses.

## 4. Workstreams & Milestones
### 4.1 Data Engineering & Baselines (Week 1)
- Freeze detector configuration (`best_detector_params` = Ultra Recall day-by-day) and regenerate outputs.
- Build `prepare_phase4_dataset.py` to produce:
  - PPGR-feature dataset (TP/FP events) with GT joins and participant covariates.
  - GT-only baseline dataset using raw meal logs (carbs, meal labels, manual notes) without PPGR features.
- Define train/val/test splits via GroupKFold (consistent across PPGR and GT-only datasets).
- Run exploratory stats and validation checks (missing values, feature distributions, overlap between PPGR and GT-only feature spaces).

### 4.2 Supervised Modeling (Weeks 2–3)
- **Meal-type / nutrient classification**
  - Predict logged meal categories (Breakfast/Lunch/Dinner, carb bins, manual big-meal tags) from PPGR features.
  - Compare against GT-only baseline that uses carbs/time-of-day alone to highlight PPGR lift.
  - Baselines: Logistic Regression, Random Forest, XGBoost; evaluate macro F1, calibration (Brier), group-specific confusion matrices.
- **PPGR quality scoring**
  - Predict TP vs FP (or high vs low confidence) to create an ML-based Stage 3 re-ranker.
  - Provide GT-only baseline (simple heuristics), then show PPGR feature model improvements.
- **Model selection & interpretation**
  - SHAP/feature importance to explain which PPGR metrics drive predictions.
  - Save tuned hyperparameters, calibration curves, and serialized models.

### 4.3 Unsupervised / Phenotyping (Weeks 3–4)
- **Feature normalization**: z-score per participant or global min-max.
- **Dimensionality reduction**: PCA/UMAP on PPGR features; optionally add encoder-based embeddings.
- **Clustering**:
  - Start with 3–6 clusters (KMeans/GMM) and evaluate; iterate with HDBSCAN for irregular shapes.
  - Use GT-only curves as a sanity check to ensure PPGR-driven clusters add new insight.
- **Cluster profiling**:
  - Summaries of representative PPGR shapes, linked meal metadata, participant demographics.
  - Assign human-readable labels (e.g., “Fast spike”, “Slow sustained”, “Flat response”) for Phase 5 consumption.

### 4.4 Advanced Modeling (Optional, Weeks 4–5)
- **Sequence models**: Train lightweight RNN/Temporal CNN on raw PPGR windows to learn embeddings.
- **Meta-detector**: Use ML outputs to re-rank Phase 3 detections (Stage 3 ML option).
- **Per-participant adaptation**: Fine-tune classifiers per participant group; evaluate via leave-one-group-out.

### 4.5 Evaluation & Reporting (Week 5)
- Consolidate metrics, plots, and interpretations into `Phase4_Report.md`, explicitly contrasting PPGR-based models vs GT-only baselines.
- Highlight gaps (e.g., participants with low PPGR-model accuracy, clusters lacking GT support).
- Provide Phase 5 recommendations on how to use supervised predictions and unsupervised pattern labels for downstream clinical/behavioral studies.

## 5. Success Criteria
- **Data readiness**: ≥95% of TP events have complete PPGR features and metadata; splits reproducible.
- **Classification**: Macro F1 ≥0.60 for meal-type; PPGR quality model meeting Precision ≥0.80 at Recall ≥0.60.
- **Clustering**: At least one clinically interpretable cluster taxonomy approved by stakeholders.
- **Documentation**: All scripts/notebooks runnable end-to-end with clear instructions.

## 6. Risks & Mitigations
| Risk | Impact | Mitigation |
|------|--------|------------|
| Incomplete metadata (meal labels, participant info) | Limits supervised tasks | Add imputation rules, fall back to unsupervised tasks, document assumptions. |
| Class imbalance (e.g., few big meals) | Biased classifiers | Use stratified GroupKFold, class weights, focal loss variants. |
| Detector drift (future re-runs change events) | Non-reproducible datasets | Version `best_detector_params`, store hashes of raw inputs + outputs. |
| Overfitting to participants | Poor generalization | Group-based splits, cross-site validation, hold-out participants for final test. |

## 7. Resource Checklist
- Phase 3 finalized notebook + config (locked commit hash).
- Processed participant CSVs (Phase 2 outputs).
- Compute: environment with pandas, numpy, scikit-learn, lightgbm/xgboost, umap-learn.
- Visualization libraries (matplotlib, seaborn, plotly) for cluster/metric dashboards.

## 8. Next Actions
1. Regenerate Phase 3 outputs with finalized parameters and store under `outputs/phase3_final/`.
2. Implement `prepare_phase4_dataset.py` to merge events, features, GT metadata, and participant info.
3. Define participant splits and export train/val/test parquet files.
4. Start supervised modeling notebook (`Phase4_Supervised.ipynb`) and clustering notebook (`Phase4_Clustering.ipynb`).
5. Schedule weekly checkpoints to review metrics with stakeholders and adjust scope if needed.

*Last Updated: Current*

