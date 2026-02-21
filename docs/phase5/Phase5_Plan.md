# Phase 5 Plan – Translating PPGR Models into Clinical Insights

**Date**: Current  
**Status**: Proposed (awaiting approval)

---

## 1. Objectives
1. **Operationalize Phase 3 & 4 outputs** to deliver clinically interpretable insights (phenotypes, scores, recommendations).
2. **Connect PPGR patterns with interventions** (nutrition, timing, lifestyle) to inform Phase 6 implementation studies.
3. **Package reproducible analytics pipelines** for stakeholders (clinical, data science, product) with validation checkpoints.

---

## 2. Inputs & Dependencies
- **Detections & PPGR features** (`phase3_detection_events_all.csv`, `phase3_ppgr_features_all.csv`).
- **Re-ranked events** using macro-based and PPGR-only Stage 3 models.
- **Phase 4 datasets & models**:
  - `phase4_ppgr_all.parquet` (features + labels + metadata)
  - Clustering labels (`ppgr_clusters_all_methods.parquet`)
  - Supervised models (`outputs/phase4/models/…`)
- **Raw GT baseline** (meal logs, nutrition, context tags).
- **Participant metadata** (bio.csv with A1c group labels).

---

## 3. Deliverables
1. **Phenotype Intelligence Pack**
   - Finalized cluster taxonomy (names, definitions, exemplar curves).
   - Group-level prevalence charts (Healthy / Pre-Diabetes / Diabetes).
   - Phenotype ↔ nutrition associations (carbs, macros, meal timing).
2. **Scoring & Recommendation Engine**
   - Per-event scores: `meal_type_prob`, `is_true_meal_prob`, `phenotype_id`.
   - Participant summary report (dominant phenotype, variability, risk flags).
   - Rule templates for clinician-facing recommendations.
3. **Evaluation & Validation Report**
   - Cross-validation of phenotype stability.
   - External validation (hold-out participants / days).
   - Bias & fairness assessment (group-level performance).
4. **Automation Assets**
   - Notebooks/scripts for batch scoring new participants.
   - API-ready data contracts (input schema, output schema).

---

## 4. Workstreams & Timeline

| Week | Workstream | Key Tasks | Outputs |
|------|------------|-----------|---------|
| 1 | **WS1: Phenotype Finalization** | Review KMeans/HDBSCAN/UMAP clusters; select final taxonomy; assign human-readable labels; quantify stability | Phenotype dictionary, stability metrics |
| 2 | **WS2: Phenotype ↔ Nutrition/Context Linkage** | Join clusters with matched macros, time-of-day, participant groups; perform statistical testing (ANOVA, chi-square); visualize relationships | Phenotype association report, plots |
| 3 | **WS3: Per-Participant Profiling** | Aggregate per participant: frequency of phenotypes, average PPGR metrics, TP/FP rates; create scorecards | Participant dashboards, CSV exports |
| 4 | **WS4: Recommendation Prototyping** | Translate phenotype insights into rule templates (e.g., “Slow sustained + late dinner = recommend earlier carb timing”); validate with SMEs | Recommendation rulebook, examples |
| 5 | **WS5: Validation & QA** | Run leave-one-group-out validation; evaluate fairness metrics; stress-test automation scripts | Validation report, checklist |
| 6 | **WS6: Packaging & Handoff** | Bundle notebooks, scripts, documentation; record walkthrough demo; prepare Phase 6 proposal | Phase 5 completion kit, next-step brief |

---

## 5. Detailed Task Breakdown

### WS1 – Phenotype Finalization
- Re-run clustering with bootstrapped samples (seed sweep) to measure stability.
- Select canonical method (likely UMAP+KMeans k=3 or KMeans k=4) based on interpretability + stability.
- Produce:
  - Naming conventions (e.g., “Fast Spike”, “Slow Sustained”).
  - Per-cluster stats (ΔG_peak, TTP, iAUC, return-to-baseline).
  - Visualization deck with average curves (mean, ±1 SD), annotated features.

### WS2 – Phenotype ↔ Nutrition / Context
- Compare macros, meal types, matched-hour distributions per phenotype.
- Hypothesis tests:
  - ANOVA/Kruskal-Wallis for continuous (carbs, calories).
  - Chi-square for categorical (meal type, weekday).
- Explore covariates: participant group, confidence score, matched big-meal flag.
- Outcome: actionable statements (e.g., “Phenotype 3 is predominantly evening, high-fat meals”).

### WS3 – Participant Profiling
- For each participant:
  - Phenotype histogram (% occurrence).
  - Average PPGR metrics per phenotype.
  - TP/FP precision pre/post reranker.
- Flag “risk” participants (e.g., high % of “Sustained Hyperglycemia” phenotype).
- Export summary tables + optional Power BI / Tableau-ready extract.

### WS4 – Recommendation Prototyping
- Translate insights into decision rules:
  - IF phenotype=“Slow sustained” AND carbs>60g THEN recommend carb timing shift.
  - IF PPGR-only model probability low but macro model high THEN request meal log confirmation.
- Work with SMEs to prioritize recommendations (clinical feasibility).
- Document rationale, required inputs, expected outputs.

### WS5 – Validation & QA
- Hold-out validation: reserve subset of participants for final check.
- Fairness: compare reranker + phenotype performance by group (Healthy/Pre-DM/DM).
- Sensitivity: vary thresholds (0.4–0.7) and record effect on precision/recall.
- Automation QA: rerun `phase4_prepare_datasets.py` + scoring scripts end-to-end.

### WS6 – Packaging & Handoff
- Curate repository structure (Phase5 notebooks, README, configs).
- Generate user guide: “How to score new participants” + FAQ.
- Record Loom/video walkthrough for stakeholders.
- Draft Phase 6 scope (pilot study, personalization engine, integration plan).

---

## 6. Success Criteria
| Area | Target | Metric |
|------|--------|--------|
| Phenotype Stability | ≥80% assignment consistency across bootstraps | Adjusted Rand Index, silhouette variance |
| Association Strength | ≥2 statistically significant phenotype↔nutrition findings (p<0.05) | ANOVA / chi-square results |
| Participant Profiling | 100% participants scored with phenotype mix + TP/FP metrics | Coverage report |
| Recommendation Quality | ≥5 vetted recommendation rules with SME sign-off | Review log |
| Validation | Macro reranker precision ≥0.89, PPGR-only precision ≥0.74 on hold-out | Evaluation notebook |
| Documentation | All scripts/notebooks reproducible, README completed | QA checklist |

---

## 7. Risks & Mitigations
| Risk | Impact | Mitigation |
|------|--------|------------|
| Cluster instability across reruns | Medium | Use bootstrapping, fixed seeds, document variability |
| Limited SME availability for recommendations | High | Schedule early review sessions, provide concise briefs |
| Participant imbalance (few Diabetes cases) | Medium | Apply weighting, report per-group metrics separately |
| Automation drift (new data schema) | Medium | Add schema validation, version configs |

---

## 8. Resource Needs
- Data scientist (primary owner) + ML engineer (automation support).
- Clinical SME / nutritionist for recommendation validation.
- Analytics environment with pandas, sklearn, umap-learn, hdbscan, seaborn, plotly.
- Visualization tool access (Matplotlib/Seaborn + optional BI dashboard).

---

## 9. Next Immediate Actions
1. Approve Phase 5 scope and success criteria.
2. Schedule SME checkpoint for phenotype naming & recommendation alignment.
3. Kick off WS1 bootstrapped clustering experiments.
4. Prepare Phase 4 outputs snapshot (hash + S3/Drive backup) for reproducibility.

---

**Plan prepared by**: AI-READI Team  
**Last updated**: Current  
**Version**: Draft 1.0

