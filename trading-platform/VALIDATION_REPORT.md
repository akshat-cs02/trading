# Data validation report — chart data (2026-12-10)

Canonical chart series = primary CSV + 2026-12-10 refresh gap file merged (dedupe keep-last; refresh replaces the partial 2026-12-02 bucket). XAUUSD is **spot only** (ForexSB/Dukascopy + Kaggle MT4 spot splice); GC=F futures never used. All timestamps UTC, bar-open time. Prices are never altered; no rows were excluded.

## Invariant checks (every bar, all 45 symbol/timeframe series)

- NaN OHLC: **0** · non-positive prices: **0** · high < max(open,close): **0** · low > min(open,close): **0** · high < low: **0** · non-monotonic timestamps: **0**
- Total bars validated: **3,185,859** across 9 symbols x W1/D1/H4/H1/M15.
- Flat zero-range bars (holiday/no-trade, valid but flagged): 1254 (largest: XAUUSD H1 349, ETH M15 329, EURUSD D1 179). Kept as-is.
- Duplicate timestamps merged: 1 per forex/gold intraday+daily series (the partial 2026-12-02 bucket replaced by refresh), 0 elsewhere.

## Known issues / handling

- **XAUUSD D1 hole** 2025-09-13..2025-10-14 in primary file: patched with 30 bars from `spot-max/forexsb_XAUUSD_D1_from_H1.csv` (same ForexSB spot family), incl. 3 Sunday-evening stub bars (2025-09-07, 10-19, 10-26) absent from primary. Flagged `hole_patch_forexsb_d1` in code. **W1 fixed 2026-12-11:** the 8 Friday-anchored weeks 2025-09-12..2025-10-31 (4 missing + 4 partial) rebuilt by aggregating canonical D1 incl. hole patch, flagged `hole_patch_w1_from_d1`; W-FRI aggregation reproduces 1166/1170 pre-existing W1 bars exactly (the 4 exceptions were those partial weeks). Inserted weeks carry volume 0 (patch D1 volume is a bar count, not tick volume); rebuilt existing weeks keep their original W1 volume. Source CSVs untouched.
- Gaps are overwhelmingly normal weekend/holiday closures (forex/gold) and the daily gold break; BTC/ETH Feb-2018 Binance outage gap + off-grid timestamps remain in H1/M15 (documented in DATA_MANIFEST.md).
- Forex/gold D1 includes Sunday-evening stub bars in the ForexSB segment; splice seams: forex D1 2023-01-10, XAUUSD D1 2026-02-27 (see DATA_MANIFEST.md). Volume = tick-count proxy (forex/gold).

## Aggregation check (H1 -> H4, UTC buckets, open=first/high=max/low=min/close=last)

| Symbol | Compared | Exact | Within 0.01% | Max rel diff |
|---|---:|---:|---:|---:|
| EURUSD | 24,206 | 24,205 | 24,205 | 9.04e-04 |
| USDJPY | 24,203 | 24,202 | 24,203 | 8.77e-05 |
| GBPUSD | 24,204 | 24,203 | 24,203 | 1.13e-03 |
| AUDUSD | 24,205 | 24,204 | 24,204 | 2.66e-03 |
| USDCAD | 24,206 | 24,205 | 24,205 | 6.25e-04 |
| XAUUSD | 22,564 | 22,563 | 22,563 | 6.25e-03 |
| BTC | 20,357 | 20,357 | 20,357 | 0.00e+00 |
| ETH | 20,357 | 20,357 | 20,357 | 0.00e+00 |
| SOL | 13,857 | 13,857 | 13,857 | 0.00e+00 |

Crypto H4 is exact aggregation of H1. Forex/gold differ in exactly 1 bucket per symbol (first/partial bucket at series start).

## Canonical series (rows, range UTC)

| Symbol | TF | Rows | First | Last | Flat bars |
|---|---|---:|---|---|---:|
| EURUSD | W1 | 2,398 | 1980-12-26 00:00:00 | 2026-12-04 00:00:00 | 0 |
| EURUSD | D1 | 12,112 | 1980-12-26 00:00:00 | 2026-12-09 00:00:00 | 179 |
| EURUSD | H4 | 25,905 | 2010-11-15 16:00:00 | 2026-12-10 08:00:00 | 1 |
| EURUSD | H1 | 100,223 | 2010-11-15 17:00:00 | 2026-12-10 13:00:00 | 2 |
| EURUSD | M15 | 200,864 | 2018-11-20 09:00:00 | 2026-12-10 13:45:00 | 58 |
| USDJPY | W1 | 2,039 | 1987-11-13 00:00:00 | 2026-12-04 00:00:00 | 0 |
| USDJPY | D1 | 10,367 | 1987-11-13 00:00:00 | 2026-12-09 00:00:00 | 6 |
| USDJPY | H4 | 25,909 | 2010-11-12 16:00:00 | 2026-12-10 08:00:00 | 1 |
| USDJPY | H1 | 100,223 | 2010-11-12 19:00:00 | 2026-12-10 13:00:00 | 2 |
| USDJPY | M15 | 200,864 | 2018-11-20 09:15:00 | 2026-12-10 13:45:00 | 18 |
| GBPUSD | W1 | 1,702 | 1994-04-29 00:00:00 | 2026-12-04 00:00:00 | 0 |
| GBPUSD | D1 | 8,707 | 1994-04-26 00:00:00 | 2026-12-09 00:00:00 | 20 |
| GBPUSD | H4 | 25,905 | 2010-11-15 04:00:00 | 2026-12-10 08:00:00 | 0 |
| GBPUSD | H1 | 100,222 | 2010-11-15 04:00:00 | 2026-12-10 13:00:00 | 1 |
| GBPUSD | M15 | 200,864 | 2018-11-20 02:00:00 | 2026-12-10 13:45:00 | 25 |
| AUDUSD | W1 | 1,704 | 1994-04-15 00:00:00 | 2026-12-04 00:00:00 | 0 |
| AUDUSD | D1 | 8,721 | 1994-04-11 00:00:00 | 2026-12-09 00:00:00 | 17 |
| AUDUSD | H4 | 25,909 | 2010-11-12 12:00:00 | 2026-12-10 08:00:00 | 0 |
| AUDUSD | H1 | 100,225 | 2010-11-12 12:00:00 | 2026-12-10 13:00:00 | 0 |
| AUDUSD | M15 | 200,864 | 2018-11-20 06:45:00 | 2026-12-10 13:45:00 | 29 |
| USDCAD | W1 | 1,704 | 1994-04-15 00:00:00 | 2026-12-04 00:00:00 | 0 |
| USDCAD | D1 | 8,700 | 1994-04-12 00:00:00 | 2026-12-09 00:00:00 | 3 |
| USDCAD | H4 | 25,906 | 2010-11-15 00:00:00 | 2026-12-10 08:00:00 | 1 |
| USDCAD | H1 | 100,225 | 2010-11-15 03:00:00 | 2026-12-10 13:00:00 | 2 |
| USDCAD | M15 | 200,864 | 2018-11-20 02:15:00 | 2026-12-10 13:45:00 | 29 |
| XAUUSD | W1 | 1,174 | 2004-06-11 00:00:00 | 2026-12-04 00:00:00 | 0 |
| XAUUSD | D1 | 5,831 | 2004-06-11 00:00:00 | 2026-12-09 00:00:00 | 0 |
| XAUUSD | H4 | 26,915 | 2010-02-16 20:00:00 | 2026-12-10 08:00:00 | 0 |
| XAUUSD | H1 | 100,557 | 2010-02-16 20:00:00 | 2026-12-10 13:00:00 | 349 |
| XAUUSD | M15 | 200,819 | 2018-06-13 20:45:00 | 2026-12-10 13:45:00 | 6 |
| BTC | W1 | 486 | 2017-08-18 00:00:00 | 2026-12-04 00:00:00 | 0 |
| BTC | D1 | 3,402 | 2017-08-17 00:00:00 | 2026-12-09 00:00:00 | 0 |
| BTC | H4 | 20,394 | 2017-08-17 04:00:00 | 2026-12-09 20:00:00 | 0 |
| BTC | H1 | 81,517 | 2017-08-17 04:00:00 | 2026-12-09 23:00:00 | 4 |
| BTC | M15 | 326,014 | 2017-08-17 04:00:00 | 2026-12-09 23:45:00 | 147 |
| ETH | W1 | 486 | 2017-08-18 00:00:00 | 2026-12-04 00:00:00 | 0 |
| ETH | D1 | 3,402 | 2017-08-17 00:00:00 | 2026-12-09 00:00:00 | 0 |
| ETH | H4 | 20,394 | 2017-08-17 04:00:00 | 2026-12-09 20:00:00 | 0 |
| ETH | H1 | 81,517 | 2017-08-17 04:00:00 | 2026-12-09 23:00:00 | 8 |
| ETH | M15 | 326,014 | 2017-08-17 04:00:00 | 2026-12-09 23:45:00 | 329 |
| SOL | W1 | 330 | 2020-08-14 00:00:00 | 2026-12-04 00:00:00 | 0 |
| SOL | D1 | 2,312 | 2020-08-11 00:00:00 | 2026-12-09 00:00:00 | 0 |
| SOL | H4 | 13,871 | 2020-08-11 04:00:00 | 2026-12-09 20:00:00 | 0 |
| SOL | H1 | 55,463 | 2020-08-11 06:00:00 | 2026-12-09 23:00:00 | 3 |
| SOL | M15 | 221,835 | 2020-08-11 06:00:00 | 2026-12-09 23:45:00 | 14 |

## Spot-check evidence (CSV -> API -> standalone payload, exact OHLC match)

- XAUUSD D1 2025-09-22 (hole-patch): O 3686.085 H 3748.948 L 3685.235 C 3747.598 — match
- XAUUSD D1 2026-12-09 (refresh): O 3752.46 H 3854.095 L 3717.695 C 3823.05 — match
- EURUSD H4 2026-12-10 08:00 (refresh): O 1.08653 H 1.08754 L 1.08451 C 1.08611 — match
- BTC D1 2026-12-09 (refresh): O 47328.09 H 51100.24 L 46830.64 C 50433.05 — match
- USDJPY D1 2024-06-03 (primary): O 157.182 H 157.47 L 155.948 C 156.089 — match
- SOL H1 2026-12-09 23:00 (refresh): O 62.22 H 62.52 L 61.91 C 62.36 — match

Reproduce: `python3 validate_data.py`, `python3 build_standalone.py`, start `platform/server.py --port 18766`, run `python3 test_platform.py`.
