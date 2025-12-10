# src/
- `config.py`: paths, date window (2019-01-01 → 2025-12-09), DTE/moneyness bounds, DVOL buckets, meta overlay thresholds/hysteresis, toggles (zero spread, exclude weeklies).
- `data_loader.py`: builds market panel (DVOL + Blend proxy fallback, BTC→IBIT scaled spot, rates, IV Rank/ratios); loads options master (excludes weeklies), computes spreads/moneyness; liquidity helpers.
- `pricing.py`: BSM with DVOL bucket skew/spread and mid/spread toggle.
- `strategy.py`: Buy & Hold, CC, CSP, Collar, Wheel, Chameleon with DTE/moneyness clamps and weekday gating.
- `meta_portfolio.py`: overlay on Buy & Hold with vol-gap regimes, hysteresis exits, IV Rank gating.
- `analytics.py`: metrics and plots (equity, drawdown, rolling Sharpe, regime gap, meta transitions, meta vs B&H).
