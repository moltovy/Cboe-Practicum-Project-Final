# Multi-Strategy Portfolio Template

Goal: show BTC spot holders how IBIT options overlays can enhance/protect yield across regimes.

Signal
- Regime signal = **vol_gap = DVOL (or Blend proxy) – RV30**, EMA(**5**) for smoothing.
- Thresholds: **Panic > +0.30**, **Cheap < -0.05**, **Normal in between**.
- Hysteresis exits: Panic exit at +0.20, Cheap exit at 0.00.

Allocations (overlay weight = 80% by default; 20% stays Buy & Hold)
- Panic: **Cash-Secured Put** in corridor (k_put -5%, T 21–30), size up to 75% of overlay notional.
- Cheap: **Collar** (-5%/+5%, T 21–30) to buy protection when vol cheap.
- Normal: **Covered Call** (+5%, T 21–30, 80% cover).

Filters
- IV Rank gating: sell legs only if **IV Rank ≥ 30**; buy legs only if **IV Rank ≤ 50**.
- Liquidity: require volume >0 in corridor bin; otherwise fall back to secondary corridor (30–45 DTE, -10% to +15%).

Execution
- Prefer **Friday** rolls for consistency and volume; allow **Monday** as low-spread alternative.
- Rebalance when regime flips or on scheduled roll; avoid mid-cycle churn unless vol_gap crosses hysteresis exits.

Reporting
- Track both **portfolio equity** and **overlay P&L** (delta to Buy & Hold).
- Plot regime transitions with annotations of strategy in force.
