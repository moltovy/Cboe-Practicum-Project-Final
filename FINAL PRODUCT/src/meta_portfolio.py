"""
Multi-strategy overlay (overlay on top of Buy & Hold) with vol-gap regimes, hysteresis, and IV Rank gating.
"""

from __future__ import annotations

import pandas as pd

from . import config


def select_regime(vol_gap: float, panic: float, cheap: float) -> str:
    if vol_gap > panic:
        return "panic"
    if vol_gap < cheap:
        return "cheap"
    return "normal"


def build_multi_strategy_portfolio(
    market_df: pd.DataFrame,
    equity_df: pd.DataFrame,
    mapping: dict | None = None,
    overlay_weight: float | None = None,
    panic_threshold: float | None = None,
    cheap_threshold: float | None = None,
    gap_ema: int | None = None,
    panic_exit: float | None = None,
    cheap_exit: float | None = None,
    iv_rank_sell_min: float | None = None,
    iv_rank_buy_max: float | None = None,
) -> pd.DataFrame:
    if mapping is None:
        mapping = {"panic": "Cash-Secured Put", "cheap": "Collar", "normal": "Covered Call"}
    w = overlay_weight if overlay_weight is not None else config.META_OVERLAY_WEIGHT
    w = max(0.0, min(1.0, w))
    panic = config.PANIC_THRESHOLD if panic_threshold is None else panic_threshold
    cheap = config.CHEAP_THRESHOLD if cheap_threshold is None else cheap_threshold
    panic_exit = config.PANIC_EXIT_THRESHOLD if panic_exit is None else panic_exit
    cheap_exit = config.CHEAP_EXIT_THRESHOLD if cheap_exit is None else cheap_exit
    iv_rank_sell_min = config.IV_RANK_SELL_MIN if iv_rank_sell_min is None else iv_rank_sell_min
    iv_rank_buy_max = config.IV_RANK_BUY_MAX if iv_rank_buy_max is None else iv_rank_buy_max

    iv_rank_series = market_df.get("iv_rank")
    gap_series = market_df["vol_gap"].copy()
    if gap_ema and gap_ema > 1:
        gap_series = gap_series.ewm(span=gap_ema, adjust=False).mean()

    if "Buy & Hold" not in equity_df.columns:
        raise ValueError("Buy & Hold equity series required for overlay.")

    eq = config.INITIAL_CAPITAL
    history = []
    returns = equity_df.pct_change().fillna(0.0)
    returns = returns.reindex(market_df["date"]).fillna(0.0)
    prev_regime = None

    for idx, (date, gap) in enumerate(zip(market_df["date"], gap_series)):
        desired = select_regime(gap, panic, cheap)
        if prev_regime == "panic" and gap > panic_exit:
            desired = "normal"
        if prev_regime == "cheap" and gap < cheap_exit:
            desired = "normal"
        regime = desired
        strat_name = mapping.get(regime, "")

        ret_sel = returns.loc[date, strat_name] if strat_name in returns.columns else 0.0
        ret_bh = returns.loc[date, "Buy & Hold"] if "Buy & Hold" in returns.columns else 0.0

        iv_rank_ok = True
        if iv_rank_series is not None and idx < len(iv_rank_series):
            iv_val = iv_rank_series.iloc[idx]
            if pd.notna(iv_val):
                if regime in {"panic", "normal"} and iv_val < iv_rank_sell_min:
                    iv_rank_ok = False
                if regime == "cheap" and iv_val > iv_rank_buy_max:
                    iv_rank_ok = False
        if not iv_rank_ok:
            ret_sel = 0.0

        ret_combined = (1 - w) * ret_bh + w * ret_sel
        eq = eq * (1 + ret_combined)
        history.append(
            {
                "date": date,
                "equity": eq,
                "regime": regime,
                "strategy": strat_name,
                "cum_return": eq / config.INITIAL_CAPITAL - 1,
                "regime_change": regime != prev_regime,
                "iv_rank_ok": iv_rank_ok,
            }
        )
        prev_regime = regime

    return pd.DataFrame(history)


__all__ = ["build_multi_strategy_portfolio", "select_regime"]
