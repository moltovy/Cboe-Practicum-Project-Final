# Covered Call Template (IBIT monthly)

Purpose: overlay income for BTC spot holders using liquid monthlies, respecting observed corridor and spreads.

Strike / tenor
- k_call (OTM): default **+5%**; allow **+10%** when vol-rich, **+15%** if corridor check passes (DTE 21–30 shows volume support to +10%, DTE 30–45 to +15%).
- T_call (DTE): **21–30** primary; fallback **30–45**.

Allocation
- Cover **50–100%** of BTC units; default **80%** for better risk/reward vs full cover.
- Optional cap ladder: split 50% at +5%, 30% at +10%, 20% at +15% when volume allows.

Filters / gating
- Liquidity: require volume >0 in chosen bin; if absent, slide to nearest strike inside corridor with volume >0.
- Spread check: prefer bins with median spread <0.75% of mid (all corridor bins pass).
- IV Rank: sell only when **IV Rank ≥ 30** (from `IBIT_spot.csv`); relax to 20 if no fill and day-of-week = Friday.

Roll rules
- Roll schedule: **Friday** default (highest volume); **Monday** alt (best spreads).
- Roll trigger: **DTE < 7** or **spot breach 95% of strike**; roll to next monthly in corridor.
- Assignment handling: if called away, rebuy spot next session at market; reset covered fraction.

Execution notes
- Use `pricing.get_market_price(..., action='sell')` with calibrated DVOL spreads; set zero-spread mode only for sensitivity.
- If DVOL missing, rely on Blend proxy (HAR+EWMA) then RV30 floor.
