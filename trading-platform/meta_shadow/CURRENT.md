# Meta-shadow current state (demo/paper log only)

Start 2026-12-11; thresholds D1 p>0.4, W1 p>0.5 (pre-registered, phase4 Track B). Charges not calculated; both portfolios gross. The real paper_tracker is untouched by this shadow.

| Strategy | Symbol | Dir | Signal date | meta p | Threshold | Decision | Shadow status | Unfiltered status |
|---|---|---:|---|---:|---:|---|---|---|
| donchian20_w1_fixed_3r | AUDUSD | SHORT | 2026-12-11 | 0.3391 | 0.50 | SKIP | skipped_meta_filter | entered |
| donchian20_d1_atr_trail | USDJPY | LONG | 2026-12-14 | 0.3687 | 0.40 | SKIP | skipped_meta_filter | entered |
| donchian20_d1_atr_trail | EURUSD | SHORT | 2026-12-16 | 0.4703 | 0.40 | TAKE | entered | entered |
| donchian20_d1_atr_trail | USDCAD | LONG | 2026-12-16 | 0.4534 | 0.40 | TAKE | entered | entered |

Shadow (filtered): realized equity 10000.00, open 2, pending 0, closed 0, expectancy None, kill False.

Unfiltered: realized equity 10000.00, open 4, pending 0, closed 0, expectancy None, kill False.

Judge after >=6 full months AND >=30 closed shadow trades on positive-month share + worst month + expectancy vs unfiltered. Nothing proven, no profit guarantee. See README.md.
