#!/usr/bin/env python3
"""Regenerate task1_parameter_sensitivity.png: 2-panel figure (方案2).

Left: Cohen's d grouped by carb tolerance. Right: Number of matched P0-P2 pairs.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
PHASE7 = BASE / "outputs" / "phase7"


def main() -> None:
    csv_path = PHASE7 / "task1_sensitivity_results.csv"
    df = pd.read_csv(csv_path)

    carb_vals = sorted(df["eps_carb"].unique())
    x_base = np.arange(len(carb_vals))
    width = 0.25
    colors = ["#2ecc71", "#3498db", "#9b59b6"]

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))

    # Left: Cohen's d (cal-normalized)
    ax = axes[0]
    for i, cal in enumerate([50, 75, 100]):
        sub = df[df["eps_cal"] == cal].sort_values("eps_carb")
        offset = (i - 1) * width
        ax.bar(x_base + offset, sub["cohens_d_cal"], width, label=f"{cal} kcal", color=colors[i], alpha=0.85)
    ax.set_xticks(x_base)
    ax.set_xticklabels([str(c) for c in carb_vals])
    ax.set_xlabel("Carbohydrate tolerance (g)")
    ax.set_ylabel("Cohen's d (cal-normalized)")
    ax.set_title("Effect size by matching tolerance")
    ax.legend(fontsize=9)
    ax.grid(True, axis="y", alpha=0.3)

    # Right: n_pairs
    ax = axes[1]
    for i, cal in enumerate([50, 75, 100]):
        sub = df[df["eps_cal"] == cal].sort_values("eps_carb")
        offset = (i - 1) * width
        ax.bar(x_base + offset, sub["n_pairs"], width, label=f"{cal} kcal", color=colors[i], alpha=0.85)
    ax.set_xticks(x_base)
    ax.set_xticklabels([str(c) for c in carb_vals])
    ax.set_xlabel("Carbohydrate tolerance (g)")
    ax.set_ylabel("Number of matched P0-P2 pairs")
    ax.set_title("Matched pairs by tolerance")
    ax.legend(fontsize=9)
    ax.grid(True, axis="y", alpha=0.3)

    plt.tight_layout()
    out = PHASE7 / "task1_parameter_sensitivity.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()

