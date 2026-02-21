CGM Project Workspace Index
============================

This document provides a high-level map of the `AI-READI` workspace so that the core code, reports, and future work are easy to find without moving existing files.

## 1. Final Project Submission Package

- `STATS402_FinalProject_GaoJiayu/`
  - Clean, self-contained code package for the STATS 402 final project.
  - Includes:
    - `src/` – main Python scripts.
    - `notebooks/` – ordered notebooks `01`–`06` covering preprocessing, meal detection, PPGR phenotyping, and risk screening.
    - `outputs_sample/` – example figures.
    - `README.md`, `SIGNIFICANCE_NOVELTY.md`, and `requirements.txt`.
  - This is the folder to zip or push to GitHub for the course submission.

## 2. Core Development Notebooks (by Phase)

These notebooks reflect the development history and contain more exploratory work than the clean submission package.

- **Phase 2 – Preprocessing**
  - `CGMacros_Phase2_DataPreprocessing.ipynb` – main preprocessing notebook (mirrored as `01_phase2_preprocessing.ipynb` in the submission folder).
  - `phase2_batch_processing_summary.csv` – summary of preprocessing results.
  - `phase2_data_preprocessing_plan.md`, `phase2_evaluation_report.md`, `phase2_fixes_applied.md` – planning and bug-fix notes.

- **Phase 3 – Meal Detection**
  - `CGMacros_Phase3_MealDetection_Finalized.ipynb` – finalized rule-based detector (mirrored as `02_phase3_meal_detection_rulebased.ipynb`).
  - `CGMacros_Phase3_MealDetection.ipynb` – earlier, more exploratory version.
  - `Phase3_ML_Reranker_Integration.ipynb` – Random Forest re-ranker integration (mirrored as `03_phase3_reranker_ml.ipynb`).
  - `phase3_detection_events_all.csv`, `phase3_detection_metrics_all.csv` – exported detection events and metrics.
  - `phase3_ppgr_features_all.csv` – PPGR features for re-ranker / phenotyping.
  - `phase3_meal_detection_plan.md`, `Phase3_Development_Summary.md`, `phase3_gt_star_evaluation_and_next_steps.md` – design and evaluation notes.

- **Phase 4 – Phenotyping and Supervised Models**
  - `Phase4_Clustering.ipynb` – PPGR feature extraction, UMAP, and K-means clustering (mirrored as `04_phase4_ppgr_clustering.ipynb`).
  - `Phase4_Supervised.ipynb` – participant-level classifiers and risk scores (mirrored as `05_phase4_supervised_risk_screening.ipynb`).
  - `phase4_prepare_datasets.py` – script version of dataset preparation (also included in `STATS402_FinalProject_GaoJiayu/src/`).
  - `Phase4_Plan.md`, `Phase4_Report.md` – phase 4 planning and reporting.
  - `outputs/phase4/` – full set of models, intermediate parquet files, and figures (while `outputs_sample/` in the submission folder shows only a small subset).

- **Phase 5 – Final Phenotype Analysis and Write-up**
  - `Phase5_PhenotypeAnalysis.ipynb` – detailed analysis of phenotypes and clinical interpretation (mirrored as `06_phase5_phenotype_analysis.ipynb`).
  - `phase5/` – documentation files:
    - `Phase5_Plan.md`, `Phase5_Final_Report.md`,
    - `Comprehensive_Results_Evaluation.md`, `Final_Results_Evaluation.md`,
    - `DATA_METHODS_CLARIFICATION.md`, `Results_Interpretation_Answers.md`,
    - `SOP_Description_Versions.md`.
  - `Phase5_phenotype_selection_summary.md` – summary of phenotype selection decisions.

## 3. Supporting Scripts and Notes

- `create_ppgr_adaptation_plot.py`, `run_ppgr_adaptation_analysis.py`
  - Utility scripts used during development and also mirrored in the submission package.
- `Milestone1.ipynb`, `Milestone1_environment_setup.md`
  - Early milestone work for environment setup and initial exploration.
- `ML_Reranker_Explanation.md`, `PPGR_Only_Analysis_Explanation.md`,
  `priority2_implementation_summary.md`, `priority2_results_analysis.md`
  - Additional written explanations of model choices and secondary analyses.
- `comprehensive_meal_detection_plan_v2.txt`
  - Early free-form planning notes for the meal detection component.

## 4. Data and External Resources

- `CGMacros/`
  - Original CGMacros CSV/XLSX files for CGM, meals, microbes, and related measures.
  - All code assumes these are available but they are **not** re-distributed in the final submission folder.
- `AI-READI CGM INDS-5.docx`
  - External document related to the broader AI-READI project (not part of the STATS 402 submission).

## 5. Recommended Workflow for Future Work

For new experiments or extensions, the recommended pattern is:

1. Keep the clean submission in `STATS402_FinalProject_GaoJiayu/` unchanged as a stable reference.
2. For new analyses, either:
   - create new notebooks with a clear prefix such as `FW_` (Future Work) in the project root, or
   - add a `future_work/` folder and place new notebooks there.
3. When a future-work notebook becomes stable and important, mirror it into a structured `src/` script or into a new numbered notebook in the submission-style folder.

This way the development history remains traceable, while the submission folder stays clean and ready for reuse in other contexts.


