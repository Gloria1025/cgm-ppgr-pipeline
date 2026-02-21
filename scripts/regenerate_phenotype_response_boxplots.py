#!/usr/bin/env python3
"""Regenerate phenotype_average_curves.png as boxplots of key PPGR features by phenotype.

This replaces the original average-curve visualization with a more compact
distributional summary while keeping the same filename used in the thesis.
"""
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
PHENO = BASE / "outputs" / "phase4" / "phenotypes"
PHASE5 = BASE / "outputs" / "phase5"


def main() -> None:
    clusters = pd.read_parquet(PHENO / "ppgr_clusters_all_methods.parquet")
    clusters = clusters[clusters["cluster_umap_kmeans"].notna()]
    clusters["phenotype"] = (
        clusters["cluster_umap_kmeans"].astype(int).astype(str).map(
            {"0": "High-response (P0)", "1": "Moderate-response (P1)", "2": "Low-response (P2)"}
        )
    )

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharex=True)

    # Peak excursion boxplots
    sns.boxplot(
        data=clusters,
        x="phenotype",
        y="delta_peak",
        order=["Low-response (P2)", "Moderate-response (P1)", "High-response (P0)"],
        ax=axes[0],
    )
    axes[0].set_xlabel("Phenotype")
    axes[0].set_ylabel(r"Peak excursion $\Delta g_{\max}$ (mg/dL)")
    axes[0].set_title("Peak excursions by phenotype")
    axes[0].grid(True, axis="y", alpha=0.3)
    axes[0].tick_params(axis="x", rotation=20)

    # iAUC boxplots
    sns.boxplot(
        data=clusters,
        x="phenotype",
        y="iauc",
        order=["Low-response (P2)", "Moderate-response (P1)", "High-response (P0)"],
        ax=axes[1],
    )
    axes[1].set_xlabel("Phenotype")
    axes[1].set_ylabel("iAUC (mg/dL·min)")
    axes[1].set_title("iAUC by phenotype")
    axes[1].grid(True, axis="y", alpha=0.3)
    axes[1].tick_params(axis="x", rotation=20)

    plt.tight_layout()
    out = PHASE5 / "phenotype_average_curves.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()

