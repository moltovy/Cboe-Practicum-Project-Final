# Collar Template (IBIT monthly)

Purpose: downside protection with financed upside cap for BTC holders; uses liquid monthlies.

Strikes / tenor
- Put: **-5%** default; allow **-10%** when skew rich and volume present.
- Call cap: **+5%** default; allow **+10% / +15%** if premium needs reduction and corridor volume exists.
- Tenor: **21–30 DTE** primary; **30–45 DTE** fallback.

Cost targets
- Net premium near **0 to +0.5% of notional**; relax to +1% if DVOL gap < 0 (cheap vol).
- If net credit achievable (panic regimes), increase put size to 100% cover.

Filters / gating
- IV Rank buy-put ceiling: **≤ 50** to avoid overpaying; skip collar if IV Rank > 50 and use CSP/CC instead.
- Liquidity: both legs must satisfy volume >0; spreads <0.75%.

Roll logic
- Scheduled roll: **Friday** preferred, **Monday** alternate.
- Early roll if **DTE < 7** or **spot breach 95% of cap or floor**.
- Maintain same tenor for both legs unless volume requires staggering (then keep within corridor).

Execution notes
- Price using calibrated spreads; if put side illiquid, downsize or widen cap to finance.
- Hedge sizing: 100% notional default; allow 50–75% when IV Rank high but downside view mild.
