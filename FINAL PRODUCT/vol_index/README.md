# vol_index/
- `build_vol_proxies.py`: builds DVOL proxies (RV30, EWMA, HAR, Blend) using BTC spot; outputs metrics and plots.
- `vol_proxies.csv`: DVOL, RVs, EWMA/HAR/Blend predictions by date.
- `vol_proxy_metrics.csv`: error/correlation stats (train/test).
- `dvol_proxy_timeseries.png`, `dvol_proxy_scatter.png`: visuals of DVOL vs proxies.
- `vol_index_summary.md`: recommendations (use DVOL; else Blend; else RV floor).
