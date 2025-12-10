# Volatility Index Proxy Evaluation (2019-01-01 to 2025-12-09)

Inputs: `DVOL.csv`, `BTC_spot.csv` (Final Data).

Methods (see `vol_index/build_vol_proxies.py`):
- RV30 (30d realized vol).
- EWMA on RV30 (λ tuned on DVOL overlap).
- HAR on RV5/10/20/30 (linear regression).
- Blend = 50% HAR + 50% EWMA.

Metrics (70/30 chronological split; see `vol_proxy_metrics.csv`):
- **Blend (test)**: MSE 0.00434, MAE 0.0519, MAPE 0.0999, Corr 0.728.
- HAR (test): MSE 0.00778, Corr 0.698.
- EWMA (test): MSE 0.0100, Corr 0.434 (λ ≈ 0.99).
- RV30 (test): MSE 0.0133, Corr 0.681.

Recommendation:
- Use DVOL when available. When missing, backfill with the **Blend (HAR+EWMA)** proxy. It outperforms RV30/EWMA/HAR alone on out-of-sample error and correlation.
- HAR coef ≈ [0.195, 0.025, 0.119, 0.119, 0.551] (intercept, RV5, RV10, RV20, RV30).
- EWMA λ ≈ 0.99 (very persistent).

Outputs:
- `vol_proxies.csv`: date, price, dvol, rv5/10/20/30, ewma_pred, har_pred, blend_pred.
- Plots: `dvol_proxy_timeseries.png`, `dvol_proxy_scatter.png`.
- Metrics: `vol_proxy_metrics.csv`.

Integration guidance:
- Hierarchy: DVOL → Blend → RV30 floor.
- Refit if data updates; script auto-tunes λ and HAR coef.
