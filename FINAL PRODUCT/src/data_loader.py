"""
Data loading and feature engineering for IBIT backtests.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Tuple, List

import numpy as np
import pandas as pd

from . import config


@dataclass
class TimeSeriesData:
    data: pd.DataFrame

    @property
    def dates(self) -> pd.Index:
        return self.data["date"]

    @property
    def price(self) -> pd.Series:
        return self.data["price"]


def _parse_rates(path: str) -> pd.Series:
    df = pd.read_csv(path, parse_dates=["Date"])
    df = df.rename(columns={"Date": "date"})
    if "r" in df.columns:
        rate = df.set_index("date")["r"]
    else:
        # ust_curve.csv likely has a column of rates; assume first numeric
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        rate = df.set_index("date")[numeric_cols[0]]
    rate = rate.astype(float)
    if rate.median() > 1:
        rate = rate / 100.0
    return rate.asfreq("D").ffill()


def load_spot_with_metrics() -> pd.DataFrame:
    """
    Load IBIT spot with IV Rank/Percentile, put/call ratios, etc.
    """
    spot = pd.read_csv(config.IBIT_SPOT_FILE, parse_dates=["Date"])
    spot = spot.rename(columns={"Date": "date", "Close": "price"})
    metric_map = {
        "Imp Vol": "imp_vol",
        "IV Chg": "iv_chg",
        "IV Rank": "iv_rank",
        "IV Percentile": "iv_percentile",
        "Put/Call Volume Ratio": "pc_volume_ratio",
        "Call Volume": "call_volume",
        "Put Volume": "put_volume",
        "Options Vol": "options_volume",
        "Put/Call Open Interest Ratio": "pc_oi_ratio",
        "Call OI": "call_oi",
        "Put OI": "put_oi",
        "Total OI": "total_oi",
    }
    keep = {k: v for k, v in metric_map.items() if k in spot.columns}
    spot = spot[["date", "price", *keep.keys()]]
    spot = spot.rename(columns=keep)
    spot = spot.sort_values("date").drop_duplicates(subset="date", keep="last")
    return spot


def load_btc_spot() -> pd.Series:
    btc = pd.read_csv(config.BTC_FILE, parse_dates=["Date"])
    btc = btc.rename(columns={"Date": "date", "price": "price", "Close": "price"})
    btc = btc[["date", "price"]].sort_values("date").drop_duplicates(subset="date", keep="last")
    return btc.set_index("date")["price"].astype(float)


def load_dvol_series() -> pd.Series:
    df = pd.read_csv(config.DVOL_FILE, parse_dates=["date"])
    df = df.rename(columns={"close": "dvol", "Close": "dvol"})
    dvol = df.set_index("date")["dvol"].astype(float) / 100.0 if df["dvol"].max() > 2 else df.set_index("date")["dvol"]
    return dvol.sort_index().drop_duplicates()


def load_vol_proxy() -> pd.Series:
    proxy_file = config.VOL_INDEX_DIR / "vol_proxies.csv"
    if not proxy_file.exists():
        return pd.Series(dtype=float)
    df = pd.read_csv(proxy_file, parse_dates=["date"])
    if "blend_pred" not in df.columns:
        return pd.Series(dtype=float)
    return df.set_index("date")["blend_pred"]


def merge_market_panel() -> pd.DataFrame:
    spot_metrics = load_spot_with_metrics()
    btc = load_btc_spot()
    dvol_obs = load_dvol_series()
    dvol_proxy = load_vol_proxy()
    dvol = dvol_obs.combine_first(dvol_proxy)
    rates = _parse_rates(config.IRX_FILE)

    # Use IBIT spot when available; otherwise scaled BTC
    spot_metrics = spot_metrics.set_index("date")
    ibit_price = spot_metrics["price"]
    overlap = ibit_price.dropna().index.intersection(btc.index)
    if len(overlap) > 0:
        anchor = overlap.min()
        scale = ibit_price.loc[anchor] / btc.loc[anchor]
        btc_scaled = btc * scale
    else:
        btc_scaled = btc

    blended_spot = btc_scaled.copy()
    blended_spot.update(ibit_price.dropna())
    blended_spot = blended_spot.sort_index()

    base = pd.concat(
        [
            blended_spot.rename("price"),
            rates.rename("r"),
            dvol.rename("dvol"),
        ],
        axis=1,
        join="inner",
    ).sort_index()
    if not spot_metrics.drop(columns=["price"], errors="ignore").empty:
        base = base.join(spot_metrics.drop(columns=["price"], errors="ignore"), how="left")

    base["log_ret"] = np.log(base["price"] / base["price"].shift(1))
    base["rv_30"] = base["log_ret"].rolling(30, min_periods=25).std() * math.sqrt(365)
    base["vol_gap"] = base["dvol"] - base["rv_30"]
    base = base.dropna(subset=["price", "r", "dvol", "rv_30", "vol_gap"])

    # Apply date window
    if config.START_DATE:
        base = base[base.index >= pd.to_datetime(config.START_DATE)]
    if config.END_DATE:
        base = base[base.index <= pd.to_datetime(config.END_DATE)]

    base = base.reset_index().rename(columns={"index": "date"})
    return base


def load_time_series() -> TimeSeriesData:
    return TimeSeriesData(merge_market_panel())


def _load_options_master(nrows: Optional[int] = None) -> pd.DataFrame:
    df = pd.read_csv(config.IBIT_OPTIONS_FILE, nrows=nrows, parse_dates=["Date", "Expiry Date"])
    if config.EXCLUDE_WEEKLIES:
        if "Weekly_Monthly" in df.columns:
            df = df[(df["Weekly_Monthly"].isna()) | (df["Weekly_Monthly"].str.lower() != "weekly")]
    df["Bid"] = pd.to_numeric(df["Bid"], errors="coerce")
    df["Ask"] = pd.to_numeric(df["Ask"], errors="coerce")
    df["Strike"] = pd.to_numeric(df["Strike"], errors="coerce")
    if "Midpoint" not in df.columns:
        df["Midpoint"] = (df["Bid"] + df["Ask"]) / 2.0
    else:
        df["Midpoint"] = pd.to_numeric(df["Midpoint"], errors="coerce")

    # Map spot to compute true moneyness
    spot_map = load_spot_with_metrics().set_index("date")["price"]
    df["spot"] = pd.to_datetime(df["Date"]).map(spot_map)

    df["Moneyness"] = df["Strike"] / df["spot"]
    df["SpreadPct"] = (df["Ask"] - df["Bid"]) / df["Midpoint"]
    df["Volume"] = pd.to_numeric(df["Volume"], errors="coerce").fillna(0)
    df["OpenInterest"] = pd.to_numeric(df["OpenInterest"], errors="coerce").fillna(0)
    df = df.dropna(subset=["Bid", "Ask", "Midpoint", "SpreadPct", "IV", "Strike", "DTE", "spot"])

    if config.START_DATE:
        df = df[df["Date"] >= pd.to_datetime(config.START_DATE)]
    if config.END_DATE:
        df = df[df["Date"] <= pd.to_datetime(config.END_DATE)]
    return df


def summarize_liquidity(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    dte_bins = [0, 7, 14, 21, 30, 45, 60, 90, 180]
    mny_bins = [-0.25, -0.15, -0.10, -0.05, 0.0, 0.05, 0.10, 0.15, 0.20, 0.30]

    df = df.copy()
    if "spot" in df.columns:
        df["mny"] = df["Strike"] / df["spot"] - 1
    else:
        df["mny"] = df["Strike"] / df["Midpoint"] - 1

    dte_b = pd.cut(df["DTE"], bins=dte_bins)
    mny_b = pd.cut(df["mny"], bins=mny_bins)

    heat_vol = df.groupby([dte_b, mny_b])["Volume"].median().unstack()
    heat_spread = df.groupby([dte_b, mny_b])["SpreadPct"].median().unstack()
    return heat_vol, heat_spread


__all__ = [
    "TimeSeriesData",
    "load_time_series",
    "merge_market_panel",
    "_load_options_master",
    "summarize_liquidity",
]
