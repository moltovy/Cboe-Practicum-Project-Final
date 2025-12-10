# Project Overview & Workflow (new team member guide)

Scope
- IBIT option overlays for BTC spot holders (2019-01-01 to 2025-12-09).
- DVOL-driven vol hierarchy, liquidity-discovered corridor, Friday roll-day default.
- Monthlies/quarterlies only; weeklies excluded.

Data (Final Data/)
- IBIT_options_master.csv (calibration/liquidity; not direct fills), IBIT_spot.csv (IV Rank/ratios), BTC_spot.csv (pre-IBIT scaled), DVOL.csv, ust_curve.csv.
- synthetic_ibit_options_final.csv: live chain + synthetic 30D 1.05C/0.95P, forward moneyness.

Vol index (Phases/01_Vol_Index/)
- Proxies: RV30, EWMA, HAR, Blend (HAR+EWMA best; test MSE ~0.00434, corr ~0.728). Use DVOL → Blend → RV30.
- VIX-style single-term (30D) in `ibit_vix_style.csv` (decimal vol), ATM30 IV series in `atm30_iv_series.csv`.

Liquidity corridor (Phases/02_Liquidity/)
- Script `scripts/run_liquidity_maps.py`; corridor: 21–30 DTE, -5% to +10% (primary); 30–45 DTE, -10% to +15% (secondary). Friday = highest volume; Monday = tightest spreads.
- Bin stats: `results/liquidity/liquidity_bin_stats.csv`; heatmaps in `visualizations/liquidity/`.

Microstructure
- `scripts/calibrate_microstructure.py`: DVOL buckets used in config:
  - Low (<0.50): skew_put_90 ~3.63%, spreads 2.41% / 3.59%
  - Mid (<0.70): skew_put_90 ~1.77%, spreads 2.90% / 4.08%
  - High: conservative fallback

Pricing & validation
- `src/pricing.py`: BSM with DVOL bucket spreads/skew; forward-consistent moneyness.
- BSM corridor validation (`results/bsm_summary.txt`): IV best (MAPE ~1.6%), ATM30/DVOL intermediate, RV30/VIX weaker.

Strategies & overlay (Phases/03_Strategy/)
- `src/strategy.py`: Buy & Hold, CC, CSP, Collar, Wheel, Chameleon (weekday gating, corridor clamps).
- `src/meta_portfolio.py`: Multi-Strategy overlay (vol-gap DVOL–RV, EMA=5, thresholds 0.30/-0.05, hysteresis, IV Rank gates).
- Templates: `templates/*.md` for parameters/roll rules; execution rules shared.
- Outputs in `results/strategy` and `visualizations/strategy` (equity, drawdown, rolling Sharpe, regime gap, meta transitions, meta vs B&H, summary_table).
- Friday highlights: Multi-Strategy Sharpe ~1.31, TR ~37x; CC Sharpe ~1.22, Collar ~1.18; B&H TR ~25x.

Validation (Phases/04_Validation/)
- BSM corridor tests (IV vs DVOL vs ATM30 vs RV30 vs VIX-style), bucket metrics, and heatmaps.
- Microstructure calibration per DVOL bucket.

Archives
- Variants in `archive/` (base, mid-price, explicit Friday scripts/outputs).

Assumptions/controls
- Monthlies only; corridor-enforced DTE/moneyness; Friday rolls.
- IV Rank gates: sell ≥30, buy ≤50; 10–15% cash buffer.
- No slippage beyond calibrated spreads; European options; blended spot (IBIT, BTC pre-listing).

Rerun (Friday default)
```bash
python scripts/run_backtest.py
python scripts/run_liquidity_maps.py
python scripts/calibrate_microstructure.py
python scripts/validate_bsm_corridor.py
python vol_index/build_vol_proxies.py
```
