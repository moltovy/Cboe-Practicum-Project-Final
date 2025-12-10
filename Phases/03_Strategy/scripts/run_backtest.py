import sys
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(BASE_DIR))

from src import config
from src.analytics import run_analytics
from src.data_loader import load_time_series
from src.meta_portfolio import build_multi_strategy_portfolio
from src.strategy import (
    BuyHoldStrategy,
    CashSecuredPutStrategy,
    ChameleonStrategy,
    CollarStrategy,
    CoveredCallStrategy,
    WheelStrategy,
)


def build_strategies(roll_weekdays=None) -> dict:
    return {
        "Buy & Hold": BuyHoldStrategy(config.INITIAL_CAPITAL, allowed_entry_weekdays=roll_weekdays),
        "Covered Call": CoveredCallStrategy(config.INITIAL_CAPITAL, call_otm=1.05, allowed_entry_weekdays=roll_weekdays),
        "Cash-Secured Put": CashSecuredPutStrategy(config.INITIAL_CAPITAL, put_otm=0.90, allowed_entry_weekdays=roll_weekdays),
        "Collar": CollarStrategy(config.INITIAL_CAPITAL, protect=0.95, cap=1.05, allowed_entry_weekdays=roll_weekdays),
        "Wheel": WheelStrategy(config.INITIAL_CAPITAL, put_otm=0.90, call_otm=1.10, allowed_entry_weekdays=roll_weekdays),
        "Chameleon": ChameleonStrategy(config.INITIAL_CAPITAL, allowed_entry_weekdays=roll_weekdays),
    }


def main():
    market = load_time_series().data
    # Friday-only entries are the default (highest observed volume / best risk-adjusted results)
    strategies = build_strategies(roll_weekdays={4})
    for name, strat in strategies.items():
        print(f"Running {name} (Friday entries)...")
        strat.run(market)

    equity_df = pd.DataFrame({k: pd.DataFrame(v.history).set_index("date")["equity"] for k, v in strategies.items()}).sort_index().ffill()

    meta_history = build_multi_strategy_portfolio(market, equity_df)
    meta_wrapper = type("MetaWrapper", (), {"history": meta_history.to_dict("records")})
    strategies_with_meta = {**strategies, "Multi-Strategy Portfolio": meta_wrapper}
    equity_df["Multi-Strategy Portfolio"] = meta_history.set_index("date")["equity"]

    # Write to strategy subfolders
    equity_df.to_csv(config.STRATEGY_RESULTS_DIR / "equity_curves.csv")
    orig_res, orig_vis = config.RESULTS_DIR, config.VISUALS_DIR
    config.RESULTS_DIR, config.VISUALS_DIR = config.STRATEGY_RESULTS_DIR, config.STRATEGY_VISUALS_DIR
    run_analytics(strategies_with_meta, market_df=market, meta_history=meta_history)
    config.RESULTS_DIR, config.VISUALS_DIR = orig_res, orig_vis
    print(f"Backtest complete -> {config.STRATEGY_RESULTS_DIR}")


if __name__ == "__main__":
    main()
