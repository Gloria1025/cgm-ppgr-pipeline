#!/usr/bin/env python3
"""Regenerate phenotype_carbs_boxplot.png (carbohydrate distribution by phenotype)."""
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
PHENO = BASE / 'outputs' / 'phase4' / 'phenotypes'
PHASE5 = BASE / 'outputs' / 'phase5'

def main():
    clusters = pd.read_parquet(PHENO / 'ppgr_clusters_all_methods.parquet')
    clusters = clusters[clusters['cluster_umap_kmeans'].notna() & clusters['matched_carbs'].notna()]
    clusters['phenotype'] = clusters['cluster_umap_kmeans'].astype(int).astype(str).map({
        '0': 'P0', '1': 'P1', '2': 'P2'
    })

    fig, ax = plt.subplots(figsize=(8, 5))
    sns.boxplot(data=clusters, x='phenotype', y='matched_carbs', order=['P0', 'P1', 'P2'], ax=ax)
    sns.stripplot(data=clusters, x='phenotype', y='matched_carbs', order=['P0', 'P1', 'P2'],
                  alpha=0.4, color='gray', ax=ax)
    ax.set_xlabel('Phenotype (UMAP+KMeans)')
    ax.set_ylabel('Matched carbs (g)')
    ax.set_title('Carbohydrate distribution by phenotype')
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    out = PHASE5 / 'phenotype_carbs_boxplot.png'
    plt.savefig(out, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Saved: {out}")

if __name__ == '__main__':
    main()
