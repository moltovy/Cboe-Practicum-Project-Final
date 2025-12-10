# Strategy Analysis (2019-01-01 to 2025-12-09)

Run: spread-inclusive, Friday roll-day (default). Weeklies excluded; corridor for strikes (primary 21–30 DTE, -5% to +10% moneyness; secondary 30–45 DTE, -10% to +15%).

Summary
- Multi-Strategy Portfolio leads risk-adjusted performance (Sharpe 1.31, Calmar ~1.09).
- Covered Call and Collar materially improve Sharpe and drawdown vs Buy & Hold while retaining upside participation.
- CSP/Wheel remain conservative; Chameleon is a lighter regime toggle but trails the full overlay.
- Buy & Hold total return ~25x over the window; overlays reshape risk/return rather than absolute return dominance.

Performance (results/performance_summary.csv)
| strategy | total_return | ann_return | sharpe | max_dd |
|:--|--:|--:|--:|--:|
| Buy & Hold | 25.43 | 0.61 | 1.07 | -0.77 |
| Covered Call | 26.56 | 0.62 | 1.22 | -0.58 |
| Cash-Secured Put | 2.42 | 0.20 | 0.80 | -0.42 |
| Collar | 23.56 | 0.59 | 1.18 | -0.57 |
| Wheel | 1.37 | 0.13 | 0.56 | -0.42 |
| Chameleon | 8.14 | 0.38 | 1.19 | -0.48 |
| Multi-Strategy Portfolio | 36.95 | 0.70 | 1.31 | -0.64 |

Takeaways
- Friday rolls align with observed liquidity and deliver the best risk-adjusted profile.
- Corridor stays tight (spreads <0.75% of mid); calibrated DVOL buckets used for execution pricing.
- Meta overlay adds value vs Buy & Hold by reallocating to CC/Collar/CSP according to vol-gap regimes with IV Rank gating and hysteresis.
