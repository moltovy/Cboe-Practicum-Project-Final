"""
Summarize BSM validation bucket metrics and plot heatmaps for MAE/MAPE by model.
Reads: results/bsm_bucket_metrics.csv (output of BSM validation script).
Writes: results/bsm_bucket_summary.csv; visualizations/bsm_mae_heatmap.png, bsm_mape_heatmap.png
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(BASE_DIR))
from src import config

RESULTS = config.VALIDATION_RESULTS_DIR
VIS = config.BSM_VISUALS_DIR


def main():
    df = pd.read_csv(RESULTS / "bsm_bucket_metrics.csv")
    # Focus on corridor: DTE 20-45, mny -15% to +15%
    keep_dte = ["(14, 21]", "(21, 30]", "(30, 45]"]  # covers ~20-45 in our binning
    # mny_bin looks like "(-0.10, -0.05]"; grab numeric bounds
    df[["mny_lo", "mny_hi"]] = df["mny_bin"].str.extract(r"\((-?\d+\.?\d*),\s*(-?\d+\.?\d*)\]")
    df["mny_lo"] = df["mny_lo"].astype(float)
    df["mny_hi"] = df["mny_hi"].astype(float)
    corridor = df[df["dte_bin"].isin(keep_dte) & (df["mny_hi"] >= -0.15) & (df["mny_lo"] <= 0.15)]

    # Best model per bucket by MAPE (corridor only)
    idx = corridor.groupby(["dte_bin", "mny_bin"])["mape"].idxmin()
    best = corridor.loc[idx, ["dte_bin", "mny_bin", "model", "mape", "mae"]]
    best.to_csv(RESULTS / "bsm_bucket_summary.csv", index=False)

    # Heatmaps for each model: pivot MAPE and MAE (corridor only)
    for metric in ["mae", "mape"]:
        for model in corridor["model"].unique():
            sub = corridor[corridor["model"] == model].pivot(index="dte_bin", columns="mny_bin", values=metric)
            plt.figure(figsize=(8, 5))
            sns.heatmap(sub, annot=False, cmap="magma_r")
            plt.title(f"{model.upper()} {metric.upper()} by DTE × Moneyness (Corridor)")
            plt.tight_layout()
            plt.savefig(VIS / f"bsm_{model}_{metric}_heatmap.png", dpi=300)
            plt.close()

    print("Saved:")
    print(" -", RESULTS / "bsm_bucket_summary.csv")
    print(" - heatmaps in", VIS)


if __name__ == "__main__":
    main()
