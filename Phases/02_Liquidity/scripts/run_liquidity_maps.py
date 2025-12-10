import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(BASE_DIR))

from src import config
from src.data_loader import _load_options_master


def main():
    opts = _load_options_master()
    # focus on monthly/quarterly (weeklies excluded via config)
    opts = opts[(opts["DTE"] >= config.MIN_DTE) & (opts["DTE"] <= config.MAX_DTE)]
    opts["mny"] = opts["Strike"] / opts["Midpoint"] - 1

    dte_bins = [0, 7, 14, 21, 30, 45, 60, 90, 180]
    mny_bins = [-0.25, -0.15, -0.10, -0.05, 0.0, 0.05, 0.10, 0.15, 0.20, 0.30]

    dte_b = pd.cut(opts["DTE"], bins=dte_bins)
    mny_b = pd.cut(opts["mny"], bins=mny_bins)

    vol_heat = opts.groupby([dte_b, mny_b])["Volume"].mean().unstack()
    spread_heat = opts.groupby([dte_b, mny_b])["SpreadPct"].median().unstack()

    out_vol = config.LIQUIDITY_RESULTS_DIR / "liquidity_volume_heatmap.csv"
    out_spread = config.LIQUIDITY_RESULTS_DIR / "liquidity_spread_heatmap.csv"
    vol_heat.to_csv(out_vol)
    spread_heat.to_csv(out_spread)

    plt.figure(figsize=(10, 6))
    sns.heatmap(vol_heat, cmap="viridis")
    plt.title("Median Volume by DTE x Moneyness")
    plt.tight_layout()
    plt.savefig(config.LIQUIDITY_VISUALS_DIR / "heatmap_volume.png", dpi=300)
    plt.close()

    plt.figure(figsize=(10, 6))
    sns.heatmap(spread_heat, cmap="magma_r")
    plt.title("Median SpreadPct by DTE x Moneyness")
    plt.tight_layout()
    plt.savefig(config.LIQUIDITY_VISUALS_DIR / "heatmap_spread.png", dpi=300)
    plt.close()

    # Bin-level stats (mean/median volume, pct non-zero volume, median spread)
    def bin_stats(x: pd.Series) -> pd.Series:
        return pd.Series(
            {
                "mean_volume": x["Volume"].mean(),
                "median_volume": x["Volume"].median(),
                "pct_nonzero_volume": (x["Volume"] > 0).mean(),
                "median_spread": x["SpreadPct"].median(),
            }
        )

    stats = (
        opts.groupby([dte_b, mny_b])[["Volume", "SpreadPct"]]
        .apply(bin_stats)
        .reset_index()
        .rename(columns={"DTE": "dte_bin", "mny": "moneyness_bin"})
    )
    stats.to_csv(config.LIQUIDITY_RESULTS_DIR / "liquidity_bin_stats.csv", index=False)

    # DOW stats
    opts["dow"] = pd.to_datetime(opts["Date"]).dt.day_name()
    volume_by_dow = opts.groupby("dow")["Volume"].sum().sort_values(ascending=False)
    spread_by_dow = opts.groupby("dow")["SpreadPct"].median().sort_values()
    volume_by_dow.to_csv(config.LIQUIDITY_RESULTS_DIR / "volume_by_dow.csv")
    spread_by_dow.to_csv(config.LIQUIDITY_RESULTS_DIR / "spread_by_dow.csv")

    print("Saved liquidity heatmaps and DOW stats.")


if __name__ == "__main__":
    main()
