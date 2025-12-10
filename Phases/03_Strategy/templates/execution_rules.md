# Execution Rules & Rolling Playbook

Universe & filters
- Use **monthlies/quarterlies**; weeklies excluded.
- Corridor: **Primary 21–30 DTE, -5% to +10% moneyness**; **Secondary 30–45 DTE, -10% to +15%**.
- Liquidity thresholds: volume >0 in bin; median spread <0.75% of mid (met in corridor). If no volume, slide toward ATM within corridor.

Roll-day preference
- **Friday** for highest observed volume (best fill probability, best returns in backtests).
- **Monday** when minimizing spreads is priority (tightest median spread).

Pricing
- Use `pricing.get_market_price` with calibrated DVOL bucket spreads (low/mid calibrated on IBIT history; high bucket conservative fallback).
- Hierarchy for vol input: DVOL → Blend proxy (HAR+EWMA) → RV30 floor.
- Zero-spread mode only for sensitivity; base results are spread-inclusive.

Risk / sizing
- Keep **10–15% cash buffer** beyond option notional for CSP/Wheel.
- Cap gross option notional to **80–100%** of spot notional depending on strategy template.
- Respect IV Rank gates: sell ≥ 30, buy ≤ 50 (adjustable per strategy).

Rolling triggers
- Time: DTE < 7 for all short positions.
- Spot breach: if spot crosses 95% of strike for CC (up) or CSP (down), consider rolling to maintain moneyness inside corridor.
- Regime changes: for Multi-Strategy, rebalance when vol_gap crosses thresholds/hysteresis.

Data-driven validation
- Liquidity diagnostics: `results/liquidity_bin_stats.csv`, heatmaps in `visualizations/`.
- Microstructure calibration: `results/microstructure_calibration.csv`.
- Vol proxy quality: `vol_index/vol_proxy_metrics.csv` (Blend recommended).
