"""
Build ATM30 IV series and a VIX-style variance index for IBIT options.

Outputs:
- vol_index/atm30_iv_series.csv: date, atm30_iv (volume-weighted over 25-35 DTE, mny 0.98-1.02)
- vol_index/ibit_vix_style.csv: date, vix_var, vix_vol (single-term, nearest-to-30D expiry)
"""

import sys
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(BASE_DIR))

from src.data_loader import _load_options_master, merge_market_panel
from src import config


def load_with_maps():
    opts = _load_options_master()
    mkt = merge_market_panel().set_index("date")
    opts["date_dt"] = pd.to_datetime(opts["Date"])
    opts["spot"] = opts["date_dt"].map(mkt["price"])
    opts["r"] = opts["date_dt"].map(mkt["r"])
    opts = opts.dropna(subset=["spot", "r", "IV", "Midpoint"])
    opts["IV_clean"] = pd.to_numeric(opts["IV"], errors="coerce").apply(lambda x: x / 100 if x and x > 2 else x)
    opts["Midpoint"] = pd.to_numeric(opts["Midpoint"], errors="coerce")
    opts["mny"] = opts["Strike"] / opts["spot"]
    return opts


def build_atm30(opts: pd.DataFrame) -> pd.DataFrame:
    # Filter to 25-35 DTE and near-ATM
    df = opts[(opts["DTE"].between(25, 35)) & (opts["mny"].between(0.98, 1.02))]
    if df.empty:
        return pd.DataFrame(columns=["date", "atm30_iv"])
    grouped = df.groupby(df["date_dt"].dt.date)
    records = []
    for date, g in grouped:
        g = g.dropna(subset=["IV_clean", "Midpoint"])
        if g.empty:
            continue
        # volume-weighted IV; fallback to mean
        if "Volume" in g.columns:
            w = pd.to_numeric(g["Volume"], errors="coerce").fillna(0)
            if w.sum() > 0:
                iv = np.average(g["IV_clean"], weights=w)
            else:
                iv = g["IV_clean"].mean()
        else:
            iv = g["IV_clean"].mean()
        records.append({"date": date, "atm30_iv": iv})
    return pd.DataFrame(records).sort_values("date")


def compute_vix_single_term(group: pd.DataFrame, r: float) -> float:
    # Simplified single-term VIX-style variance
    if group.empty:
        return np.nan
    T = group["DTE"].iloc[0] / 365.0
    S = group["spot"].iloc[0]
    F = S * np.exp(r * T)
    # K0 = strike closest to F
    K0 = group.iloc[(group["Strike"] - F).abs().argmin()]["Strike"]
    calls = group[group["Strike"] >= K0].copy()
    puts = group[group["Strike"] <= K0].copy()
    # use OTM quotes
    q = []
    for _, row in puts.iterrows():
        q.append(row["Midpoint"])
    for _, row in calls.iterrows():
        q.append(row["Midpoint"])
    if not q:
        return np.nan
    # strike grid sorted
    g = pd.concat([puts, calls]).sort_values("Strike")
    Ks = g["Strike"].values
    Qs = g["Midpoint"].values
    # Delta K
    dK = np.zeros_like(Ks)
    dK[1:-1] = (Ks[2:] - Ks[:-2]) / 2
    dK[0] = Ks[1] - Ks[0]
    dK[-1] = Ks[-1] - Ks[-2]
    variance = (2 / T) * np.sum((dK / (Ks**2)) * Qs) * np.exp(r * T) - (1 / T) * ((F / K0 - 1) ** 2)
    return variance


def build_vix_style(opts: pd.DataFrame) -> pd.DataFrame:
    # Keep expiries 20-60 DTE; for each date choose nearest to 30D expiry
    df = opts[opts["DTE"].between(20, 60)]
    records = []
    for date, g in df.groupby(df["date_dt"].dt.date):
        # pick expiry with DTE closest to 30
        g_exp = g.iloc[(g["DTE"] - 30).abs().argsort()]
        if g_exp.empty:
            continue
        # use the chosen expiry's r
        r = g_exp["r"].iloc[0]
        var = compute_vix_single_term(g_exp, r)
        if np.isnan(var) or var <= 0:
            continue
        # Express vol in decimal (0-1), not percent
        records.append({"date": date, "vix_var": var, "vix_vol": np.sqrt(var) / 100.0})
    return pd.DataFrame(records).sort_values("date")


def main():
    opts = load_with_maps()
    atm30 = build_atm30(opts)
    vix_style = build_vix_style(opts)
    # Clean VIX series: drop extreme outliers (>3.0) that likely reflect sparse strikes
    if not vix_style.empty:
        vix_style = vix_style[vix_style["vix_vol"] < 3.0]

    out_atm = config.VOL_INDEX_RESULTS_DIR / "atm30_iv_series.csv"
    out_vix = config.VOL_INDEX_RESULTS_DIR / "ibit_vix_style.csv"
    atm30.to_csv(out_atm, index=False)
    vix_style.to_csv(out_vix, index=False)
    print("Saved", out_atm, "rows", len(atm30))
    print("Saved", out_vix, "rows", len(vix_style))


if __name__ == "__main__":
    main()
