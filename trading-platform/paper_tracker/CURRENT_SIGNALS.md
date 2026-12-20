# Current signals — paper tracker (demo/paper only)

Data cutoff: D1 2026-12-17 (all 9 symbols, complete bars only), W1 2026-12-11. Tracker start 2026-12-11: signals on bars dated before the start are shown for context only and are NOT taken (no inherited positions). A signal on the last closed bar would enter at the next bar open; stop/TP below are indicative at the last close (actual levels use the actual entry open: stop = entry -/+ 1.5xATR14, W1 TP = entry +/- 4.5xATR14; D1 atr_trail has no fixed TP).

| Symbol | Strategy | Last bar | Close | Donchian20 high | Donchian20 low | To long breakout | To short breakout | ATR14 | ATR % | Signal on last bar | Indicative stop | Indicative TP |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| EURUSD | donchian20_w1_fixed_3r | 2026-12-11 | 1.07825 | 1.17115 | 1.07897 | +8.62% | -0.07% | 0.013314 | 1.23% | none | — | — |
| USDJPY | donchian20_w1_fixed_3r | 2026-12-11 | 161.357 | 163.989 | 152.889 | +1.63% | +5.25% | 2.16691 | 1.34% | none | — | — |
| GBPUSD | donchian20_w1_fixed_3r | 2026-12-11 | 1.29148 | 1.36755 | 1.29184 | +5.89% | -0.03% | 0.0166137 | 1.29% | none | — | — |
| AUDUSD | donchian20_w1_fixed_3r | 2026-12-11 | 0.65219 | 0.72374 | 0.65536 | +10.97% | -0.49% | 0.0117577 | 1.80% | SHORT | 0.669827 | 0.59928 |
| USDCAD | donchian20_w1_fixed_3r | 2026-12-11 | 1.43785 | 1.43843 | 1.37318 | +0.04% | +4.50% | 0.0153387 | 1.07% | none | — | — |
| XAUUSD | donchian20_w1_fixed_3r | 2026-12-11 | 3730.26 | 4696.64 | 3426.41 | +25.91% | +8.15% | 234.622 | 6.29% | none | — | — |
| BTC | donchian20_w1_fixed_3r | 2026-12-11 | 46962.9 | 87395.7 | 42000 | +86.10% | +10.57% | 7860.42 | 16.74% | none | — | — |
| ETH | donchian20_w1_fixed_3r | 2026-12-11 | 1449.66 | 2807.34 | 1300 | +93.66% | +10.32% | 280.688 | 19.36% | none | — | — |
| SOL | donchian20_w1_fixed_3r | 2026-12-11 | 57.33 | 124.95 | 52 | +117.95% | +9.30% | 12.8342 | 22.39% | none | — | — |
| EURUSD | donchian20_d1_atr_trail | 2026-12-17 | 1.07294 | 1.09927 | 1.06627 | +2.45% | +0.62% | 0.00612958 | 0.57% | none | — | — |
| USDJPY | donchian20_d1_atr_trail | 2026-12-17 | 161.48 | 162.264 | 158.661 | +0.49% | +1.75% | 0.715925 | 0.44% | none | — | — |
| GBPUSD | donchian20_d1_atr_trail | 2026-12-17 | 1.27904 | 1.31345 | 1.27279 | +2.69% | +0.49% | 0.00686236 | 0.54% | none | — | — |
| AUDUSD | donchian20_d1_atr_trail | 2026-12-17 | 0.64454 | 0.66815 | 0.63748 | +3.66% | +1.10% | 0.00510386 | 0.79% | none | — | — |
| USDCAD | donchian20_d1_atr_trail | 2026-12-17 | 1.44387 | 1.44919 | 1.41755 | +0.37% | +1.82% | 0.00641133 | 0.44% | none | — | — |
| XAUUSD | donchian20_d1_atr_trail | 2026-12-17 | 3690.15 | 3854.09 | 3426.41 | +4.44% | +7.15% | 90.7322 | 2.46% | none | — | — |
| BTC | donchian20_d1_atr_trail | 2026-12-17 | 44843.4 | 62248.9 | 40832.9 | +38.81% | +8.94% | 3146.06 | 7.02% | none | — | — |
| ETH | donchian20_d1_atr_trail | 2026-12-17 | 1437.69 | 1755.22 | 1243.2 | +22.09% | +13.53% | 104.686 | 7.28% | none | — | — |
| SOL | donchian20_d1_atr_trail | 2026-12-17 | 56.11 | 74.25 | 52 | +32.33% | +7.32% | 4.20951 | 7.50% | none | — | — |

Distance reading: 'to long breakout' = (20-bar high / close - 1); negative means close already above the channel. 'To short breakout' = (1 - 20-bar low / close); negative means close already below the channel. A signal needs a FIRST cross: previous close not already beyond the previous channel, plus the engine cooldown (W1 2 bars, D1 5 bars per direction). An indicative TP at or below zero (high-ATR crypto shorts) is the literal 3R level and is effectively unreachable; such a trade would exit by stop or timeout, as in the backtest.

Open paper positions: 4; pending eligible signals: 0; closed trades: 0; realized equity: 10000.00. Kill criteria triggered: False (month kill False, expectancy kill False; threshold month return -2.09%).

Selection-inflation caveat: these are the top candidates from 182 screened configs; backtest numbers are inflated and no profit is guaranteed. See README.md.
