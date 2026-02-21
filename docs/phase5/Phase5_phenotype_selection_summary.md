# Phase 5 – WS1 Phenotype Finalization

## 1. Candidate methods reviewed

| Method | Settings | Silhouette | Notes |
|--------|----------|------------|-------|
| KMeans | k=4 | 0.284 | Balanced cluster sizes; captures extreme spikes (cluster 2) but overlap between clusters 0/3 |
| KMeans | k=3 | 0.251 | Reduced resolution; mixes moderate and sustained responses |
| HDBSCAN | best (min_cluster_size=5, min_samples=5) | N/A (density-based) | Identified 3 clusters + 8.4% noise; sensitive to parameter changes |
| **UMAP+KMeans** | **UMAP (n_neighbors=15, min_dist=0.1) + KMeans (k=3)** | **0.641** | Best separation in reduced space, stable across seeds |

**Decision**: Adopt **UMAP+KMeans (k=3)** as the canonical taxonomy for Phase 5. Provides high silhouette, intuitive ordering (gradual increase), and compact artifacts.

## 2. Phenotype definitions (UMAP+KMeans k=3)

| Cluster | Size | ΔG_peak (mg/dL) | iAUC₀₋₁₂₀ (mg·min/dL) | TTP (min) | Baseline (mg/dL) | Confidence |
|---------|------|-----------------|----------------------|-----------|------------------|------------|
| **P0 – Moderate spike** | 325 | 43 ± 13 | 2,000 ± 900 | 55 ± 28 | 129 ± 22 | 0.69 |
| **P1 – Sustained response** | 201 | 88 ± 27 | 5,200 ± 2,400 | 78 ± 33 | 150 ± 25 | 0.76 |
| **P2 – Strong/high baseline** | 190 | 82 ± 26 | 6,900 ± 2,800 | 81 ± 29 | 165 ± 31 | 0.93 |

> Size counts derived from `ppgr_clusters_all_methods.parquet` filters (`cluster_umap_kmeans` labels). Exact values will be recomputed when notebook is executed in WS1.

## 3. Deliverables for WS1

1. Notebook: `Phase5_PhenotypeFinalization.ipynb` (to be created) – reruns UMAP+KMeans with seed sweep, logs metrics, exports final cluster labels.
2. Artifacts (outputs/phase5/phenotypes/):
   - `phenotype_taxonomy.csv` – cluster metadata table
   - `phenotype_average_curves.png` – annotated mean ±1 SD curves
   - `phenotype_stability_metrics.csv` – silhouette, ARI across 5 seeds
3. Markdown brief summarizing rationale (this file) + highlights for stakeholders.

## 4. Next steps (WS2 preview)

- Join `cluster_umap_kmeans` with matched macros, time-of-day, participant group.
- Produce significance tests (ANOVA for carbs/calories, chi-square for meal types, hour buckets).
- Generate plots (boxplots, stacked bars) to highlight phenotype↔nutrition relationships.
