# scripts/
- `run_backtest.py`: base spread-inclusive backtest (all days), writes to `results/`, `visualizations/`.
- `run_backtest_midprice.py`: zero-spread best-case run, writes to `results_midprice/`, `visualizations_midprice/`.
- `run_backtest_friday.py`: spread-inclusive with Friday-only entries, writes to `results_friday/`, `visualizations_friday/`.
- `run_liquidity_maps.py`: builds DTE×moneyness volume/spread heatmaps and DOW stats (weeklies excluded per config).
- `vol_index/build_vol_proxies.py` (under vol_index/): DVOL proxy builder (RV, EWMA, HAR, Blend).
