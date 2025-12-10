"""
Validate BSM pricing vs observed mids inside the tradeable corridor.
Uses: DTE 21–45, moneyness -10% to +15%, monthlies only.
Outputs:
- results/bsm_corridor_validation.csv (sample-level)
- results/bsm_corridor_metrics.csv (aggregate error metrics)
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(BASE_DIR))

from src import config
from src import pricing
from src.data_loader import _load_options_master, merge_market_panel


def clean_iv(x: float) -> float:
    if pd.isna(x):
        return np.nan
    v = float(x)
    return v / 100.0 if v > 2 else v


def main():
    opts = _load_options_master()
    # Corridor filters
    opts = opts[(opts["DTE"] >= 21) & (opts["DTE"] <= 45)]
    opts["mny"] = opts["Strike"] / opts["spot"] - 1
    opts = opts[(opts["mny"] >= -0.10) & (opts["mny"] <= 0.15)]

    # Attach rates and dvol
    mkt = merge_market_panel().set_index("date")
    opts["r"] = pd.to_datetime(opts["Date"]).map(mkt["r"])
    opts["dvol"] = pd.to_datetime(opts["Date"]).map(mkt["dvol"])
    opts = opts.dropna(subset=["r", "dvol", "Midpoint", "IV", "spot"])

    rows = []
    for _, row in opts.iterrows():
        S = row["spot"]
        K = row["Strike"]
        T = row["DTE"] / 365.0
        r = row["r"]
        iv = clean_iv(row["IV"])
        option_type = row["C_P"].lower()
        mid_obs = row["Midpoint"]
        dvol = row["dvol"]

        # BSM with observed IV
        mid_iv = pricing.bsm_price(S, K, T, r, iv, option_type)

        # BSM with DVOL + bucket skew for 90% put analog
        regime = pricing.get_regime_params(dvol)
        skew = regime["skew_put_90"] if option_type == "put" and (K / S) <= 0.95 else 0.0
        sigma_dvol = max(dvol + skew, 1e-4)
        mid_dvol = pricing.bsm_price(S, K, T, r, sigma_dvol, option_type)

        rows.append(
            {
                "date": row["Date"],
                "option_type": option_type,
                "DTE": row["DTE"],
                "mny": row["mny"],
                "mid_obs": mid_obs,
                "mid_iv": mid_iv,
                "mid_dvol": mid_dvol,
                "abs_err_dvol": abs(mid_dvol - mid_obs),
                "abs_err_iv": abs(mid_iv - mid_obs),
            }
        )

    res = pd.DataFrame(rows)
    out_csv = config.VALIDATION_RESULTS_DIR / "bsm_corridor_validation.csv"
    res.to_csv(out_csv, index=False)

    def summarize(df):
        return pd.Series(
            {
                "count": len(df),
                "mae_dvol": (df["mid_dvol"] - df["mid_obs"]).abs().mean(),
                "mape_dvol": ((df["mid_dvol"] - df["mid_obs"]).abs() / df["mid_obs"]).replace([np.inf, -np.inf], np.nan).dropna().mean(),
                "mae_iv": (df["mid_iv"] - df["mid_obs"]).abs().mean(),
                "mape_iv": ((df["mid_iv"] - df["mid_obs"]).abs() / df["mid_obs"]).replace([np.inf, -np.inf], np.nan).dropna().mean(),
            }
        )

    metrics_total = summarize(res)
    metrics_by_type = res.groupby("option_type").apply(summarize)
    metrics = pd.concat([metrics_total.rename("all").to_frame().T, metrics_by_type], axis=0)
    metrics.to_csv(config.VALIDATION_RESULTS_DIR / "bsm_corridor_metrics.csv", index=True)

    print("Saved:", out_csv)
    print(metrics)


if __name__ == "__main__":
    main()
