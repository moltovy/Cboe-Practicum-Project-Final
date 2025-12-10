# FINAL PRODUCT — CBOE IBIT Options Deliverable (2019-01-01 to 2025-12-09)

IBIT-only option overlays for BTC spot holders, with DVOL-driven volatility inputs, liquidity-driven parameter selection, and Friday roll-day as the default.

Key folders
- `Final Data/`: IBIT_options_master.csv, IBIT_spot.csv (IV Rank/ratios), DVOL.csv, BTC_spot.csv, ust_curve.csv, synthetic_ibit_options_final.csv.
- `src/`: config, data loading, pricing (DVOL buckets), strategies (weekday gating), meta overlay, analytics.
- `scripts/`: backtest (Friday default), liquidity maps, vol proxy build, microstructure calibration, BSM validations. (Archived variants: see `archive/scripts/`.)
- `results/`: organized subfolders:
  - `strategy/` (performance_summary, equity_curves),
  - `liquidity/` (heatmap CSVs, DOW stats),
  - `validation/` (BSM bucket metrics/summary).
- `visualizations/`: subfolders:
  - `strategy/` (equity, drawdown, rolling Sharpe, regime gap, meta plots, summary_table),
  - `liquidity/` (heatmap_volume/spread),
  - `BSM/` (validation heatmaps).
- `vol_index/`: DVOL proxy build and metrics; ATM30 and VIX-style series.
- `templates/`: strategy parameter templates (CC, CSP, Collar, Wheel, Multi-Strategy) and execution rules.
- `reports/`: liquidity corridor, strategy analysis, executive summary, data exploration, project overview.
- `archive/`: prior base/mid-price outputs and scripts for reference.

Current defaults
- Window: 2019-01-01 to 2025-12-09.
- Spread-inclusive; weeklies excluded (monthlies/quarterlies only).
- Vol hierarchy: DVOL → Blend proxy (HAR+EWMA) → RV30 floor.
- DVOL buckets: recalibrated low/mid from IBIT options; high = conservative fallback.
- Corridor: primary 21–30 DTE, -5% to +10% moneyness; secondary 30–45 DTE, -10% to +15%.
- Strategies: CC (1.05A-), CSP (0.95A-), Collar (0.95/1.05), Wheel, Chameleon; Multi-Strategy overlay with hysteresis + IV Rank gating.
- Roll-day: Friday default (highest observed volume/returns); Monday has tightest spreads.

How to run
```bash
python scripts/run_backtest.py            # Friday default (spread-inclusive)
python scripts/run_liquidity_maps.py      # corridor heatmaps and DOW stats
python scripts/calibrate_microstructure.py # DVOL bucket skew/spread
python vol_index/build_vol_proxies.py     # DVOL proxy rebuild
python scripts/validate_bsm_corridor.py   # BSM vs observed mids inside corridor
python scripts/summarize_bsm_buckets.py   # heatmaps + best-per-bucket summary
python scripts/build_atm30_vix_style.py   # ATM30 IV series + VIX-style index
```
