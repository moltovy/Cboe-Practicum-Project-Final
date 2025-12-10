# Cash-Secured Put Template (IBIT monthly)

Purpose: monetize rich downside skew in panic regimes while respecting liquidity.

Strike / tenor
- k_put (OTM): default **-5%**; allow **-10%** when DVOL gap > 0.20 and volume present; avoid < -10% (liquidity thin).
- T_put (DTE): **21–30** primary; fallback **30–45**.

Allocation / margin
- Cash allocation = **notional of sold puts** ÷ spot; default size = **50% of BTC notional** (so breach risk limited).
- Keep **10–15% extra cash buffer** for gap moves and assignment.

Filters / gating
- IV Rank: sell only when **IV Rank ≥ 30**; if absent, wait (do not chase low vol).
- Liquidity: volume >0 in bin; prefer median spread <0.75%.
- Skew: favour put strikes with IV at least **1–2 vol points above ATM** (from DVOL bucket skew).

Roll / assignment
- Roll schedule: **Friday** preferred; **Monday** acceptable when spreads dominate.
- Early roll if **DTE < 7** or **spot < 97% of strike** and DVOL gap stays positive.
- If assigned, convert to spot and either hold (for Wheel) or write calls after 1–2 sessions.

Execution notes
- Use `action='sell'` with calibrated DVOL spreads; no zero-spread for PnL reporting.
- Panic regime targeting: DVOL–RV gap > 0.30 (configurable) is the green light for sizing up within corridor.
