"""
Performance analytics and plotting.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from . import config

plt.style.use("seaborn-v0_8-whitegrid")


def _compute_metrics(series: pd.Series) -> dict:
    ret = series.pct_change().dropna()
    total = series.iloc[-1] / series.iloc[0] - 1
    days = (series.index[-1] - series.index[0]).days
    ann = (1 + total) ** (365 / days) - 1 if days > 0 else np.nan
    vol = ret.std() * np.sqrt(365)
    sharpe = (ret.mean() * 365) / vol if vol > 0 else np.nan
    roll_max = series.cummax()
    dd = (series - roll_max) / roll_max
    max_dd = dd.min()
    calmar = ann / abs(max_dd) if max_dd != 0 else np.nan
    win_rate = (ret > 0).mean()
    # Additional risk/shape stats
    downside = ret[ret < 0]
    sortino = (ret.mean() * 365) / (downside.std() * np.sqrt(365)) if len(downside) > 0 and downside.std() > 0 else np.nan
    var_95 = ret.quantile(0.05) if not ret.empty else np.nan
    cvar_95 = ret[ret <= var_95].mean() if not ret.empty else np.nan
    skewness = ret.skew() if not ret.empty else np.nan
    kurt = ret.kurtosis() if not ret.empty else np.nan
    worst_day = ret.min() if not ret.empty else np.nan
    return {
        "total_return": total,
        "ann_return": ann,
        "sharpe": sharpe,
        "sortino": sortino,
        "max_dd": max_dd,
        "volatility": vol,
        "calmar": calmar,
        "win_rate": win_rate,
        "var_95": var_95,
        "cvar_95": cvar_95,
        "skewness": skewness,
        "kurtosis": kurt,
        "worst_day": worst_day,
    }


def _save_metrics(equity_df: pd.DataFrame, out_csv) -> pd.DataFrame:
    rows = []
    for col in equity_df.columns:
        m = _compute_metrics(equity_df[col])
        m["strategy"] = col
        rows.append(m)
    df = pd.DataFrame(rows).set_index("strategy")
    df.to_csv(out_csv)
    return df


def _plot_equity(equity_df: pd.DataFrame, path):
    plt.figure(figsize=(12, 6))
    for col in equity_df.columns:
        plt.plot(equity_df.index, equity_df[col], label=col, linewidth=1.5)
    plt.legend()
    plt.title("Equity Curves")
    plt.ylabel("Account Value")
    plt.tight_layout()
    plt.savefig(path, dpi=300)
    plt.close()


def _plot_drawdown(equity_df: pd.DataFrame, path):
    plt.figure(figsize=(12, 6))
    for col in equity_df.columns:
        roll_max = equity_df[col].cummax()
        dd = (equity_df[col] - roll_max) / roll_max
        plt.plot(equity_df.index, dd, label=col, linewidth=1.3)
        plt.fill_between(equity_df.index, dd, 0, alpha=0.05)
    plt.legend()
    plt.title("Drawdown")
    plt.tight_layout()
    plt.savefig(path, dpi=300)
    plt.close()


def _plot_regime_gap(market_df: pd.DataFrame, path):
    if market_df is None or "vol_gap" not in market_df:
        return
    plt.figure(figsize=(12, 4))
    plt.plot(market_df["date"], market_df["vol_gap"], color="black", linewidth=1.4)
    plt.axhline(0, color="gray", linestyle="--")
    plt.axhline(config.PANIC_THRESHOLD, color="#d62728", linestyle=":")
    plt.axhline(config.CHEAP_THRESHOLD, color="#1f77b4", linestyle=":")
    plt.title("Vol Gap (DVOL - RV)")
    plt.tight_layout()
    plt.savefig(path, dpi=300)
    plt.close()


def _plot_rolling_sharpe(equity_df: pd.DataFrame, path, window=252):
    plt.figure(figsize=(12, 4))
    for col in equity_df.columns:
        ret = equity_df[col].pct_change()
        roll = ret.rolling(window).mean() / ret.rolling(window).std()
        plt.plot(equity_df.index, roll * np.sqrt(252), label=col, linewidth=1.2)
    plt.axhline(0, color="gray", linestyle="--")
    plt.legend()
    plt.title("Rolling Sharpe (252d)")
    plt.tight_layout()
    plt.savefig(path, dpi=300)
    plt.close()


def _plot_meta_transitions(meta_history: pd.DataFrame, path):
    if meta_history is None or meta_history.empty:
        return
    colors = {"panic": "#d62728", "normal": "#2ca02c", "cheap": "#1f77b4"}
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(meta_history["date"], meta_history["equity"], color="#111111", linewidth=1.6, label="Multi-Strategy")
    changes = meta_history[meta_history["regime_change"]]
    for _, row in changes.iterrows():
        ax.scatter(row["date"], row["equity"], color=colors.get(row["regime"], "#888"), s=15)
    ax.set_title("Multi-Strategy Regime Transitions")
    ax.legend()
    plt.tight_layout()
    plt.savefig(path, dpi=300)
    plt.close()


def _plot_meta_vs_bh(equity_df: pd.DataFrame, path):
    if not {"Buy & Hold", "Multi-Strategy Portfolio"}.issubset(set(equity_df.columns)):
        return
    plt.figure(figsize=(10, 4))
    plt.plot(equity_df.index, equity_df["Buy & Hold"], label="Buy & Hold", linewidth=1.5, color="#555")
    plt.plot(equity_df.index, equity_df["Multi-Strategy Portfolio"], label="Multi-Strategy", linewidth=1.5, color="#1f77b4")
    plt.legend()
    plt.title("Multi-Strategy vs Buy & Hold")
    plt.tight_layout()
    plt.savefig(path, dpi=300)
    plt.close()


def _plot_summary_table(metrics_df: pd.DataFrame, path):
    # Pretty-print table similar to teammate summary_table.png
    fmt = metrics_df.copy()
    # Select and rename columns for a compact table
    fmt.insert(0, "Strategy", fmt.index)
    fmt = fmt[[
        "Strategy",
        "total_return",
        "ann_return",
        "sharpe",
        "sortino",
        "volatility",
        "max_dd",
        "calmar",
        "win_rate",
        "var_95",
        "cvar_95",
        "worst_day",
        "skewness",
        "kurtosis",
    ]]
    fmt.columns = [
        "Strategy",
        "TotRet",
        "AnnRet",
        "Sharpe",
        "Sortino",
        "Vol",
        "MaxDD",
        "Calmar",
        "Win%",
        "VaR95",
        "CVaR95",
        "WorstDay",
        "Skew",
        "Kurt",
    ]
    fmt["TotRet"] = (fmt["TotRet"] * 100).map("{:.2f}%".format)
    fmt["AnnRet"] = (fmt["AnnRet"] * 100).map("{:.2f}%".format)
    fmt["Sharpe"] = fmt["Sharpe"].map("{:.2f}".format)
    fmt["Sortino"] = fmt["Sortino"].map("{:.2f}".format)
    fmt["Vol"] = (fmt["Vol"] * 100).map("{:.2f}%".format)
    fmt["MaxDD"] = (fmt["MaxDD"] * 100).map("{:.2f}%".format)
    fmt["Calmar"] = fmt["Calmar"].map("{:.2f}".format)
    fmt["Win%"] = (fmt["Win%"] * 100).map("{:.1f}%".format)
    fmt["VaR95"] = (fmt["VaR95"] * 100).map("{:.2f}%".format)
    fmt["CVaR95"] = (fmt["CVaR95"] * 100).map("{:.2f}%".format)
    fmt["WorstDay"] = (fmt["WorstDay"] * 100).map("{:.2f}%".format)
    fmt["Skew"] = fmt["Skew"].map("{:.2f}".format)
    fmt["Kurt"] = fmt["Kurt"].map("{:.2f}".format)
    alias = {
        "Multi-Strategy Portfolio": "Multi-Strategy",
        "Cash-Secured Put": "CSP",
        "Covered Call": "CC",
        "Buy & Hold": "B&H",
    }
    fmt["Strategy"] = fmt["Strategy"].replace(alias)

    fig, ax = plt.subplots(figsize=(11, 0.55 * (len(fmt) + 2)))
    ax.axis("off")
    table = ax.table(cellText=fmt.values, colLabels=fmt.columns, cellLoc="center", loc="center")
    table.auto_set_font_size(False)
    table.set_fontsize(8.5)
    table.scale(1, 1.2)
    for (i, j), cell in table.get_celld().items():
        if i == 0:
            cell.set_facecolor("#1f77b4")
            cell.get_text().set_color("white")
            cell.get_text().set_weight("bold")
        elif i % 2 == 0:
            cell.set_facecolor("#f5f5f5")
    plt.title("Performance Summary", pad=10)
    plt.tight_layout()
    plt.savefig(path, dpi=300, bbox_inches="tight")
    plt.close()


def run_analytics(strategies: dict, market_df: pd.DataFrame = None, meta_history: pd.DataFrame = None):
    equity_frames = {}
    for name, strat in strategies.items():
        if not strat.history:
            continue
        hist = pd.DataFrame(strat.history).set_index("date")
        hist = hist[~hist.index.duplicated(keep="last")]
        equity_frames[name] = hist["equity"]
    if not equity_frames:
        raise ValueError("No strategy histories.")
    equity_df = pd.DataFrame(equity_frames).sort_index().ffill()

    metrics_df = _save_metrics(equity_df, config.RESULTS_DIR / "performance_summary.csv")

    _plot_equity(equity_df, config.VISUALS_DIR / "equity_curves.png")
    _plot_drawdown(equity_df, config.VISUALS_DIR / "drawdown_comparison.png")
    _plot_regime_gap(market_df, config.VISUALS_DIR / "regime_gap.png")
    _plot_rolling_sharpe(equity_df, config.VISUALS_DIR / "rolling_sharpe.png")
    _plot_meta_transitions(meta_history, config.VISUALS_DIR / "meta_portfolio_transitions.png")
    _plot_meta_vs_bh(equity_df, config.VISUALS_DIR / "meta_vs_buyhold.png")
    _plot_summary_table(metrics_df, config.VISUALS_DIR / "summary_table.png")

    return metrics_df


__all__ = ["run_analytics"]
