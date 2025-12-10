# Wheel Template (IBIT monthly)

Purpose: rotate CSP → covered call with physical settlement to harvest skew in selloffs and earn carry in normal regimes.

Parameters
- CSP leg: use `cash_secured_put` template (k_put -5% default, T_put 21–30).
- CC leg after assignment: k_call **+5%** default, T_call **21–30**.
- Size: start with **50% cash-secured**; scale to **75%** when DVOL gap > 0.30 and IV Rank ≥ 30.

Triggers / state machine
- State 1 (Cash): sell CSP; if expires OTM, re-sell next monthly.
- State 2 (Assigned): hold IBIT units; write CC on **80–100%** of holdings.
- If called away: return to State 1 after 1 session (rebuy spot).

Filters
- Use Friday entries for fills; Monday when spreads are priority.
- Skip CSP if IV Rank < 20 or no volume in corridor.
- Skip CC if spot drawdown >20% from last 30d high (avoid capping too low).

Risk controls
- Maintain **10–15% extra cash** even when short puts to absorb gaps.
- If spot falls >15% below put strike before expiry, consider rolling down/out within corridor to avoid assignment at stale strike.

Execution
- Always use spread-inclusive pricing; zero-spread runs only for sensitivity analysis.
- Keep monthlies/quarterlies; avoid weeklies.
