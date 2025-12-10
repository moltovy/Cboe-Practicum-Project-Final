"""
Build DVOL proxies for backfill (DVOL absent).
Inputs: DVOL.csv, BTC_spot.csv from Final Data.
Outputs: vol_proxies.csv, vol_proxy_metrics.csv, and plots in vol_index/.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(BASE_DIR))
from src import config

DATA_DIR = config.DATA_DIR
OUT_DIR = config.VOL_INDEX_RESULTS_DIR
VIS_DIR = config.VOL_INDEX_VISUALS_DIR
OUT_DIR.mkdir(parents=True, exist_ok=True)
VIS_DIR.mkdir(parents=True, exist_ok=True)


def load_btc():
    df = pd.read_csv(DATA_DIR / "BTC_spot.csv", parse_dates=["Date"])
    df = df.rename(columns={"Date": "date", "price": "price", "Close": "price"})
    return df[["date", "price"]].sort_values("date").drop_duplicates(subset="date", keep="last")


def load_dvol():
    df = pd.read_csv(DATA_DIR / "DVOL.csv", parse_dates=["date"])
    df = df.rename(columns={"close": "dvol", "Close": "dvol"})
    if df["dvol"].max() > 2:
        df["dvol"] = df["dvol"] / 100.0
    return df[["date", "dvol"]].sort_values("date").drop_duplicates(subset="date", keep="last")


def realized_vol(series: pd.Series, window: int) -> pd.Series:
    log_ret = np.log(series / series.shift(1))
    return log_ret.rolling(window, min_periods=window - 1).std() * np.sqrt(365)


def fit_ewma(rv, target, lambdas=None):
    if lambdas is None:
        lambdas = np.linspace(0.90, 0.99, 10)
    best_mse = None
    best_lambda = None
    best_series = None
    for lam in lambdas:
        ewma = rv.ewm(alpha=1 - lam, adjust=False).mean()
        df = pd.concat([ewma, target], axis=1).dropna()
        mse = ((df.iloc[:, 0] - df.iloc[:, 1]) ** 2).mean()
        if best_mse is None or mse < best_mse:
            best_mse = mse
            best_lambda = lam
            best_series = ewma
    return best_lambda, best_series


def fit_har(df):
    cols = ["rv5", "rv10", "rv20", "rv30"]
    data = df.dropna(subset=["dvol"] + cols).copy()
    X = data[cols].values
    y = data["dvol"].values
    X = np.column_stack([np.ones(len(X)), X])
    coef, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
    preds = np.dot(np.column_stack([np.ones(len(df)), df[cols]]), coef)
    return coef, pd.Series(preds, index=df.index)


def metrics(pred, target, label):
    df = pd.concat([pred, target], axis=1).dropna()
    if df.empty:
        return {"label": label, "mse": np.nan, "mae": np.nan, "mape": np.nan, "corr": np.nan}
    err = df.iloc[:, 0] - df.iloc[:, 1]
    return {
        "label": label,
        "mse": (err**2).mean(),
        "mae": err.abs().mean(),
        "mape": (err.abs() / df.iloc[:, 1].replace(0, np.nan)).mean(),
        "corr": df.iloc[:, 0].corr(df.iloc[:, 1]),
    }


def main():
    btc = load_btc()
    dvol = load_dvol()
    df = btc.merge(dvol, on="date", how="left").sort_values("date").reset_index(drop=True)
    for w in [5, 10, 20, 30]:
        df[f"rv{w}"] = realized_vol(df["price"], w)

    lam, ewma_series = fit_ewma(df["rv30"], df["dvol"])
    df["ewma_pred"] = ewma_series
    coef, har_series = fit_har(df)
    df["har_pred"] = har_series
    df["blend_pred"] = 0.5 * df["har_pred"] + 0.5 * df["ewma_pred"]

    split_idx = int(len(df) * 0.7)
    train = df.iloc[:split_idx]
    test = df.iloc[split_idx:]

    rows = []
    for label, series in [
        ("rv30", df["rv30"]),
        ("ewma", df["ewma_pred"]),
        ("har", df["har_pred"]),
        ("blend", df["blend_pred"]),
    ]:
        rows.append(metrics(series.loc[train.index], df["dvol"].loc[train.index], f"{label}_train"))
        rows.append(metrics(series.loc[test.index], df["dvol"].loc[test.index], f"{label}_test"))

    pd.DataFrame(rows).to_csv(OUT_DIR / "vol_proxy_metrics.csv", index=False)
    df.to_csv(OUT_DIR / "vol_proxies.csv", index=False)

    plt.figure(figsize=(12, 5))
    plt.plot(df["date"], df["dvol"], label="DVOL", color="black", linewidth=1.4)
    plt.plot(df["date"], df["blend_pred"], label="Blend", color="#1f77b4", linewidth=1.2)
    plt.plot(df["date"], df["rv30"], label="RV30", color="#ff7f0e", linewidth=1.0, alpha=0.8)
    plt.title(f"DVOL vs Proxies (EWMA λ={lam:.2f}, HAR coef={coef.round(3).tolist()})")
    plt.legend()
    plt.tight_layout()
    plt.savefig(VIS_DIR / "dvol_proxy_timeseries.png", dpi=300)
    plt.close()

    plt.figure(figsize=(5, 4))
    plt.scatter(df["dvol"], df["blend_pred"], alpha=0.4, s=10, label="Blend", color="#1f77b4")
    plt.scatter(df["dvol"], df["rv30"], alpha=0.2, s=8, label="RV30", color="#ff7f0e")
    plt.xlabel("DVOL")
    plt.ylabel("Proxy")
    plt.title("DVOL vs Proxies")
    plt.legend()
    plt.tight_layout()
    plt.savefig(VIS_DIR / "dvol_proxy_scatter.png", dpi=300)
    plt.close()

    print(f"Saved proxies to {OUT_DIR/'vol_proxies.csv'}, metrics to vol_proxy_metrics.csv")
    print(f"EWMA lambda={lam:.4f}, HAR coef={coef}")


if __name__ == "__main__":
    main()
