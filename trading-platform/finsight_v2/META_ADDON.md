# Task C — Intraday ML meta-labeling addon (FinSight-style signals)

Date: 13 Dec 2026. Clean-room code (`meta_run.py`), FinSight repo code NOT executed/imported.
Demo/paper only. No charges (user rule). Frame: $100, 0.01 lot, ~1 trade/day, target $1/day avg, RR>=1.

## Setup
- Symbols: EURUSD, USDJPY, GBPUSD, AUDUSD, USDCAD (multi-asset data) + XAUUSD **spot** (spot-max merged). M15 (2018-11→) + H1 (2010→), UTC.
- Signals (known at signal-bar close, entry next bar open, no lookahead):
  1. **Donchian20 breakout** — close beyond prior-20 high/low (excl. current bar), 06–20 UTC.
  2. **EMA pullback** — EMA20/50 trend, prior bar touched/crossed EMA20, close back through it, 06–20 UTC.
  3. **Session range breakout** — Asian 00–07 UTC range, first breakout close 07–16 UTC, 1/day/symbol/TF.
- Exit: SL = 1.5×ATR14, TP = 2R baseline, same-UTC-day forced exit at last bar close, SL-first if both hit same bar. One position at a time per symbol/TF/strategy.
- $ at 0.01 lot: EUR/GBP/AUD $0.10/pip; USDJPY/USDCAD pnl$ = dir×Δ×1000/price; XAUUSD 0.01 lot = 1 oz ($1 per $1).
  Median 1R risk OOS: forex M15 $0.76–1.30, H1 $1.52–2.48; **gold M15 $4.32, H1 $8.16** — gold dominates $ PnL and DD on a $100 account.
- Total trades generated: 154,929 (IS train ≤2020-12-26 after 5-day embargo: 66,598; OOS 2021-01-01→2026-12-02: 88,113).
- Meta-labeling: label R>0; features at signal bar only (ATR percentile, ATR/close, RSI14, EMA20/50/200 distances/ATR, HTF trend EMA50−200, Donchian position + range/ATR, bar range/body, session hour sin/cos, day-of-week, direction, $ risk, symbol/TF/strategy one-hot). Models: logreg, HistGB, XGBoost. Threshold chosen **IS-only** (inner split train ≤2018, validate 2019–20, max expectancy), then retrain on full IS, apply OOS.
- Full numbers: `meta_results.csv`, RR sweep: `meta_rr_sweep.csv`, placebo: `meta_summary.json`.

## 1) Baseline OOS (2021+, TP=2R) — pooled across 6 symbols, so trades/day is NOT the 1/day frame
| variant | n | win% | exp R | $/week | trades/day | DD $ |
|---|---|---|---|---|---|---|
| Donchian H1 | 10,453 | 42.7 | +0.009 | +5.74 | 4.84 | −403 |
| Donchian M15 | 32,520 | 35.4 | −0.026 | −2.02 | 15.05 | −1,113 |
| EMA pullback H1 | 6,837 | 41.6 | −0.022 | −1.24 | 3.16 | −715 |
| EMA pullback M15 | 21,089 | 37.3 | +0.007 | +4.62 | 9.76 | −548 |
| Session range H1 | 8,452 | 41.0 | +0.027 | +5.45 | 3.91 | −462 |
| Session range M15 | 8,762 | 33.7 | −0.006 | +1.58 | 4.06 | −327 |
| ALL pooled | 88,113 | 37.6 | −0.007 | +14.12 | 40.77 | −1,417 |
| ALL, first signal/day only | 1,540 | 33.8 | +0.012 | +0.15 | 0.71 | −239 |

Pooled $/week is a scaling artifact (41 concurrent 0.01-lot trades/day, DD 14× the $100 capital) — only the 1/day rows map to the user frame. Per symbol OOS expectancy: USDJPY +0.022R, XAUUSD +0.014R, EURUSD −0.001R, GBPUSD −0.016R, USDCAD −0.026R, AUDUSD −0.030R. Forex-only pooled expectancy −0.011R; the positive pooled $ is gold $ weighting, not edge breadth.

## 2) Meta-labeling filter OOS (TP=2R)
| model | keep% | AUC OOS | n kept | win% | exp R | $/week (pooled) | placebo p (exp / $) |
|---|---|---|---|---|---|---|---|
| logreg | 36.5 | 0.550 | 32,160 | 42.2 | −0.001 | +7.11 | 0.173 / 0.239 |
| HistGB | 26.6 | 0.549 | 23,403 | 43.6 | +0.017 | +7.47 | 0.001 / 0.080 |
| XGBoost | 29.6 | 0.553 | 26,079 | 43.4 | +0.013 | +10.56 | 0.003 / 0.007 |

Unfiltered: win 37.6%, exp −0.007R. Filter lifts win-rate +4.6 to +6.0pp and expectancy by ~+0.02R (HistGB/XGB). Placebo (2,000 random keeps of same size): HistGB/XGB expectancy lift is real vs random (p≈0.001–0.003), logreg is not (p=0.17). But AUC ~0.55 = weak ranking, and filtered expectancy is still only +0.013–0.017R — far below what $1/day needs (at ~$1–2 risk/trade and 1 trade/day, $1/day ≈ +0.5–1.0R/trade).
Filtered by strategy (XGB): session_range +0.067R (win 44.3%, n=4,220), donchian +0.007R, ema_pullback −0.005R. Gold-only filtered +0.058–0.065R vs forex-only −0.008 to +0.011R — again gold carries it.
Yearly decay (XGB filtered exp R): 2021 +0.020, 2022 +0.048, 2023 −0.013, 2024 +0.007, 2025 +0.002, 2026 +0.007. Edge is shrinking, not stable.

### 1-trade/day frame (the only rows comparable to $100 / $1-day target)
| variant | n | win% | exp R | $/day | $/week | %weeks ≥$5 | worst week $ | DD $ |
|---|---|---|---|---|---|---|---|---|
| base first-of-day | 1,540 | 33.8 | +0.012 | +0.02 | +0.15 | 17.2 | −98.2 | −239 |
| logreg filt, first-of-day | 1,539 | 41.0 | +0.045 | +0.14 | +0.98 | 26.5 | −43.1 | −144 |
| HistGB filt, first-of-day | 1,537 | 36.4 | −0.046 | −0.14 | −0.99 | 18.8 | −54.2 | −353 |
| XGB filt, first-of-day | 1,539 | 39.5 | +0.030 | +0.19 | +1.30 | 24.6 | −54.2 | −163 |
| XGB max-p/day (incl gold) | 1,540 | 48.4 | +0.016 | −0.17 | −1.19 | 29.1 | −181.1 | −876 |
| HistGB max-p/day forex-only | 1,540 | 47.7 | +0.023 | +0.08 | +0.58 | 14.9 | −14.2 | −43 |
| XGB max-p/day forex-only | 1,540 | 48.7 | +0.016 | +0.04 | +0.30 | 14.9 | −15.0 | −62 |

Best 1/day variant ≈ +$1.30/week (XGB filtered first-of-day) — about 1/5 of the $5–7/week target, with DD −$163 on $100 capital (gold trades inside). Forex-only max-p/day is the only DD-sane version (+$0.30–0.58/week, DD −$43 to −62, worst week ≈ −$15). Nothing here reaches $1/day.

## 3) Accuracy question — 60%+ win-rate at RR>=1?
**No.** OOS, all 88,113 signals, same entries, only TP changed (`meta_rr_sweep.csv`):
| TP | win% | exp R |
|---|---|---|
| 0.5R | 63.8 | −0.024 |
| 1.0R | 49.0 | −0.018 |
| 1.5R | 41.6 | −0.013 |
| 2.0R | 37.6 | −0.007 |
| 3.0R | 33.7 | +0.000 |

Meta-filtered (XGB keep 29.6%): RR0.5 win 62.9% exp −0.012R; RR1.0 win 50.0% exp +0.001R; RR2.0 win 43.4% exp +0.013R. Even top-5% model-confidence trades: win 47.6% at 2R, exp +0.050R. Max-p-per-day selection: win ~48–49% at 2R (many small EOD wins), exp ≈ 0 to +0.02R.
60%+ win-rate appears **only** at RR=0.5 (small target / big SL — exactly the construction the user banned), and there expectancy is negative: you win often and still lose money. At RR>=1 the ceiling in this test is ~49–50% win-rate, and expectancy is maximized at larger RR with lower win-rate — the usual trade-off, no free accuracy.

## Verdict
- Meta-labeling intraday: real but weak ranking signal (AUC ~0.55, placebo p≈0.001–0.003 for tree models), +~0.02R expectancy lift, win-rate 37.6%→~43.5% at 2R. Much weaker than the phase-4 D1/W1 Donchian result (+0.491R) — intraday noise eats it, and yearly decay shows it fading.
- $1/day / $5–7/week at 0.01 lot, 1 trade/day: **not reached**. Best ≈ +$1.30/week with DD exceeding capital; DD-sane forex-only ≈ +$0.3–0.6/week.
- 60%+ accuracy at RR>=1: **not found** in any variant (base, filtered, top-confidence, max-p/day). Only RR<1 manufactures 60%+, at negative expectancy.
- Demo/paper only. If anything is shadow-tracked, HistGB/XGB max-p-per-day **forex-only** is the least-bad candidate; gold at 0.01 lot risks $4–8/trade (4–8% of $100) and its DD (−$667 to −$921 pooled filtered) is incompatible with the account.
