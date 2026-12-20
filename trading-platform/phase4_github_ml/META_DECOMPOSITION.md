# ML meta-filter decomposition + honest weekly sizing (13 Dec 2026)

Source: `trackB_ml/trades_meta_combined_logreg_oos.csv` (277 OOS trades, 2021+)
and `monthly_meta_combined_logreg_oos.csv` (71 months), logreg filter,
D1 thr 0.40 / W1 thr 0.50, 0.5% risk, gross (charges not calculated per
user instruction), RR >= 1:1, long+short, demo/paper only.

## Where the +0.491R actually comes from

| Slice | Trades | Exp R | Sum R |
|---|---:|---:|---:|
| All | 277 | +0.491 | +136.1 |
| D1 ATR-trail leg | 253 | +0.414 | +104.7 |
| W1 fixed-3R leg | 24 | +1.309 | +31.4 |
| Ex-gold | 246 | +0.397 | +97.6 |
| Ex-crypto | 105 | +0.583 | +61.2 |
| Forex only | 74 | +0.307 | +22.7 |
| Long only | 201 | +0.576 | +115.8 |
| Short only | 76 | +0.267 | +20.3 |

- The D1 leg is the real sample (253 trades, every exit-year 2021-2026
  positive: +0.19R to +0.61R). The W1 leg is 24 trades contributing 23%
  of sum R, and 23 of those 24 are crypto (BTC 7, ETH 9, SOL 7; 22 of
  24 long) plus 1 USDJPY long; W1 forex evidence is effectively one trade.
  W1 shorts: 2 trades. Treat the W1 filtered number as unproven.
- Reassuring part: the filter is not purely gold/crypto beta. Ex-gold
  still +0.397R, forex-only +0.307R (73 of 74 from the D1 leg), shorts
  positive. Biggest single contributor is still D1 gold (+38.5R of
  +136.1R, 31 trades at +1.243R) and D1 ETH (+28.6R).
- Weakest: D1 USDCAD -0.216R (10 trades), D1 BTC only +0.049R (60 trades).

## Weekly-return sizing, with the meta-filter included

Monthly OOS returns at 0.5% risk: final 18,262 from 10,000 over 71
months, 67.6% positive months, worst month -3.3%, monthly DD -3.4%.
Risk scaling below is a linear approximation on monthly returns
(compounding/concurrency second-order; intramonth DD will be worse
than the monthly DD shown, as Phase 2 established for the base legs).

| Risk/trade | Final (approx) | CAGR | Weekly equiv | Worst month | Monthly DD |
|---:|---:|---:|---:|---:|---:|
| 0.5% | 18,262 | 10.7% | +0.20%/wk | -3.3% | -3.4% |
| 1.0% | 32,490 | 22.0% | +0.38%/wk | -6.5% | -6.9% |
| 1.5% | 56,394 | 34.0% | +0.56%/wk | -9.8% | -10.5% |
| 2.5% | 158,467 | 59.5% | +0.90%/wk | -16.4% | -17.8% |

Verdict unchanged: even if the meta-filter edge is real (paper-shadow
has to prove it, >=6 months / >=30 closed trades), 1%/week needs
roughly 2.7% risk per trade with ~-18% worst months on OOS numbers
that are selection-inflated; 5-6%/week is not reachable at any sane
risk. The honest band at survivable risk is +0.2 to +0.4%/week.
Tracker and shadow risk stay at 0.5%; nothing here changes them.
