# Liquidity Corridor Findings (IBIT Options, monthlies only)

Source: `Final Data/IBIT_options_master.csv` (weeklies excluded), window 2019-01-01 to 2025-12-09, DTE 14–60 screened.

Key observations (see `results/liquidity_bin_stats.csv`, `visualizations/heatmap_*`)
- Highest traded buckets: **DTE 21–30 days, moneyness -5% to +10%** (mean volume ~415–420, 25–36% of observations trade with volume >0, median spread ~0.52–0.57% of mid).
- Acceptable extension: **DTE 30–45 days, moneyness -10% to +15%** (mean volume 4–13, ~19–32% traded, median spread ~0.52–0.65%).
- Spreads stay tight across the corridor (all <0.75%), so liquidity, not cost, is the limiter.
- Day-of-week: **Friday leads volume (~7.65mm)**, **Monday has best spreads (~2.41%)**.

Recommended tradeable corridor
- Primary: **DTE 21–30**, strikes in **[-5%, +10%] moneyness** (use 1.05 calls, 0.95 puts as defaults; allow +15% for upside caps when needed).
- Secondary (when primary unavailable): **DTE 30–45**, moneyness **[-10%, +15%]**.
- Entry day: prefer **Friday** for turnover consistency and observed volume; consider **Monday** when minimising spread is more important than fill probability.

Usage guidance
- Clamp strike selection to the corridor; if no quotes with volume >0 in the primary bucket, fall back to the secondary bucket.
- Use calibrated spreads from `results/microstructure_calibration.csv` (low/mid DVOL) when modelling fills; retain high bucket as conservative default.
- Keep monthlies/quarterlies only (weeklies excluded to match available history).
