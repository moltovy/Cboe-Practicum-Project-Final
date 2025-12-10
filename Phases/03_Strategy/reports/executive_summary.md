# Executive Summary (IBIT Options Overlay, 2019-01-01 to 2025-12-09)

Objective
- Show BTC spot holders how IBIT options overlays can enhance or protect yield using liquidity-aware execution and DVOL-driven vol inputs.

Method
- Vol input hierarchy: DVOL → Blend proxy (HAR+EWMA) → RV30 floor.
- Liquidity corridor (monthlies only): **primary 21–30 DTE, -5% to +10% moneyness**; **secondary 30–45 DTE, -10% to +15%**.
- Pricing includes calibrated spreads/skew by DVOL bucket (low/mid from IBIT options; high = conservative fallback).
- Execution: spread-inclusive, **Friday roll-day default** (highest observed volume).

Results (Friday default, spread-inclusive)
- Buy & Hold total return ~25x over window (benchmark).
- Best risk-adjusted: **Multi-Strategy Portfolio** (vol-gap regimes with CC/Collar/CSP) — Sharpe 1.31, Calmar ~1.09, TR ~37x.
- Covered Call/Collar improve Sharpe and reduce drawdown vs Buy & Hold while retaining upside participation.
- CSP/Wheel provide conservative carry; Chameleon offers a lighter regime toggle but trails the full overlay.

Recommendations
- Roll on Fridays within the corridor; keep weeklies excluded.
- Maintain IV Rank gates (sell ≥30, buy ≤50) and 10–15% cash buffer for short-vol legs.
- Use calibrated DVOL buckets for execution pricing; zero-spread only for sensitivity, not for reporting.
- Position the Multi-Strategy overlay as the client-facing enhancement path; CC/Collar as simpler, high-liquidity alternates.
