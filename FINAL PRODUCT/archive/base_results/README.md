# results/
- `performance_summary.csv`: metrics from base spread-inclusive run.
- `equity_curves.csv`: base equity series (incl. Multi-Strategy).
- `liquidity_volume_heatmap.csv`, `liquidity_spread_heatmap.csv`: mean volume and median spread by DTE × moneyness.
- `liquidity_bin_stats.csv`: bin-level mean/median volume, pct non-zero volume, median spread.
- `volume_by_dow.csv`, `spread_by_dow.csv`: day-of-week liquidity stats (Fri highest volume, Mon best spreads).
- `microstructure_calibration.csv`: DVOL-bucket skew/spread (low/mid calibrated on IBIT options; high = conservative fallback).
- `bsm_corridor_validation.csv`, `bsm_corridor_metrics.csv`: BSM vs observed mids inside corridor (DVOL+skew vs chain IV).
- Scenario folders: `results_midprice/`, `results_friday/` for mid-price and roll-day variants; corresponding plots in `visualizations*`.
