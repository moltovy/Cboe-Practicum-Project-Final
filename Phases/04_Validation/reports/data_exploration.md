# Data Exploration & Validation (2019-01-01 to 2025-12-09)

Data
- IBIT_options_master.csv (monthlies/quarterlies; weeklies excluded), IBIT_spot.csv (IV Rank/ratios), DVOL.csv, BTC_spot.csv, ust_curve.csv.
- Corridor-aligned defaults: DTE 21–45, moneyness roughly -10% to +15%.

Liquidity / tradeable region
- Bin stats (`results/liquidity_bin_stats.csv`): highest volume and tight spreads in **21–30 DTE, -5% to +10% moneyness** (mean vol ~415–420, median spread ~0.52–0.57% of mid, 25–36% of obs trade with vol>0).
- Secondary support: **30–45 DTE, -10% to +15%** (mean vol ~4–13, spreads ~0.52–0.65%).
- Day-of-week (`results/volume_by_dow.csv`, `spread_by_dow.csv`): **Friday = highest volume**, **Monday = tightest spreads**.

Microstructure calibration
- `results/microstructure_calibration.csv` (corridor-filtered): low DVOL skew≈3.63%, spreads 2.41%/3.59%; mid skew≈1.77%, spreads 2.90%/4.08%; high bucket kept as conservative fallback.

Volatility proxy
- `vol_index/vol_index_summary.md`: Blend (HAR+EWMA) remains best DVOL proxy (test MSE 0.00434, corr 0.728). Hierarchy: DVOL → Blend → RV30.
- RV30 spike around Mar–Apr 2020 reflects COVID crash volatility (annualized ~215%); data confirmed, not a missing point.

BSM validation (corridor only)
- Script: `scripts/validate_bsm_corridor.py`; outputs `results/bsm_corridor_metrics.csv`.
- Errors vs observed mids: MAPE **~5.9%** using DVOL+skew, **~0.9%** using chain IV (sanity check); MAE DVOL ~0.152, IV ~0.027.
- Calls slightly wider errors than puts (DVOL MAPE 6.9% vs 4.9%).
- Implication: DVOL+bucket skew is suitable for execution modeling; IV-based BSM matches mids as expected.

Recommended corridor & usage
- **Primary**: 21–30 DTE, strikes in [-5%, +10%]; **Secondary**: 30–45 DTE, [-10%, +15%].
- Roll on Fridays by default; use calibrated spreads/skew for pricing; zero-spread runs only for sensitivity.
