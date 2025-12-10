"""
Black-Scholes pricing with DVOL-bucket skew/spread adjustments.
"""

from __future__ import annotations

import math
from typing import Dict

from scipy.stats import norm

from . import config


def _clean_dvol(dvol: float) -> float:
    if dvol is None or math.isnan(dvol):
        return 0.0
    val = float(dvol)
    if val > 2:
        val = val / 100.0
    return max(val, 1e-4)


def get_regime_params(dvol: float) -> Dict[str, float]:
    dv = _clean_dvol(dvol)
    for bucket in config.DVOL_BUCKETS:
        if bucket["max"] is None or dv < bucket["max"]:
            return bucket
    return config.DVOL_BUCKETS[-1]


def bsm_price(S: float, K: float, T: float, r: float, sigma: float, option_type: str) -> float:
    if T <= 0:
        return max(0.0, S - K) if option_type == "call" else max(0.0, K - S)
    sigma = max(sigma, 1e-6)
    if S <= 0 or K <= 0:
        return 0.0
    sqrtT = math.sqrt(T)
    d1 = (math.log(S / K) + (r + 0.5 * sigma * sigma) * T) / (sigma * sqrtT)
    d2 = d1 - sigma * sqrtT
    if option_type == "call":
        return S * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2)
    else:
        return K * math.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)


def get_market_price(S: float, K: float, T_days: int, r: float, dvol: float, option_type: str, action: str = "sell"):
    option_type = option_type.lower()
    action = action.lower()
    regime = get_regime_params(dvol)
    mny = K / S if S > 0 else 1.0

    base_iv = _clean_dvol(dvol)
    skew = regime["skew_put_90"] if option_type == "put" and mny <= 0.95 else 0.0
    iv_used = max(base_iv + skew, 1e-4)

    T_years = max(T_days, 0) / 365.0
    mid_price = bsm_price(S, K, T_years, r, iv_used, option_type)

    spread_pct = 0.0 if config.USE_ZERO_SPREAD else (regime["spread_atm"] if 0.98 <= mny <= 1.02 else regime["spread_otm"])
    half = spread_pct / 2.0
    exec_price = mid_price * (1 - half if action == "sell" else 1 + half)
    exec_price = max(exec_price, 0.0)

    return {
        "price": exec_price,
        "mid_price": mid_price,
        "iv_used": iv_used,
        "spread_used": spread_pct,
        "regime": regime["name"],
    }


__all__ = ["bsm_price", "get_market_price", "get_regime_params"]
