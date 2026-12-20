# Crypto M5/M1 sub-bars — source + validation notes (fetched 2026-12-11)

Purpose: crypto M15 live-forming replay (BTC/ETH/SOL had no M1/M5 on disk,
so M15 replay stepped bar-by-bar). Fetcher: `../fetch_crypto_subbars.py`;
validator: `../check_crypto_subbars.py`. No API keys, no login;
`api.binance.com` returns HTTP 451 from this VM, archive only.
HTTP 429 would have been a hard stop (none hit).

## Source

Binance public spot archive, USDT pairs (same source/pair conventions as
canonical crypto M15), UTC bar-open, columns
`datetime_utc,open,high,low,close,volume`:

- M5 full history: `https://data.binance.vision/data/spot/monthly/klines/{SYMBOL}/5m/{SYMBOL}-5m-{YYYY-MM}.zip`
  from listing month (BTC/ETH 2017-08, SOL 2020-08) to 2026-11, plus daily
  archives 2026-12-01..09. Ends 2026-12-09 23:55 UTC — exactly completing
  the last canonical M15 bucket (2026-12-09 23:45); nothing past the
  canonical cutoff kept.
- M1 recent window only: monthly 2026-06..2026-11 + daily 2026-12-01..09
  (server-only finer forming, like forex/gold M1; standalone embeds M5
  only). 2026-06-01 00:00 -> 2026-12-09 23:59 UTC.
- 372 zips total, raw cache in `binance_raw/` (~159 MB, resume-safe).
  Parsing mirrors `forex-gold/multi-asset/download_data.py`
  (microsecond timestamps in 2025+ archives handled). Duplicate
  timestamps: 0 in every series. Prices never altered.

## Coverage

| Symbol | TF | Bars | First (UTC) | Last (UTC) | CSV bytes |
|---|---|---:|---|---|---:|
| BTCUSDT | M5 | 978,025 | 2017-08-17 04:00 | 2026-12-09 23:55 | 62,668,239 |
| ETHUSDT | M5 | 978,025 | 2017-08-17 04:00 | 2026-12-09 23:55 | 58,332,789 |
| SOLUSDT | M5 | 665,501 | 2020-08-11 06:00 | 2026-12-09 23:55 | 36,412,113 |
| BTCUSDT | M1 | 276,480 | 2026-06-01 00:00 | 2026-12-09 23:59 | 17,471,983 |
| ETHUSDT | M1 | 276,480 | 2026-06-01 00:00 | 2026-12-09 23:59 | 16,566,689 |
| SOLUSDT | M1 | 276,480 | 2026-06-01 00:00 | 2026-12-09 23:59 | 14,695,135 |

First M5 bar = first canonical M15 bar timestamp per symbol, so server
M15 forming covers the full canonical history.

## Validation (check_crypto_subbars.py, 2026-12-11)

- OHLC invariants, all 6 series: NaN 0, non-positive 0,
  high<max(open,close) 0, low>min(open,close) 0, high<low 0.
  Flat bars (high==low, early low-liquidity): BTC M5 2,177, ETH M5 3,632,
  SOL M5 518, M1 0 each.
- Timestamps: duplicates 0, non-monotonic 0 everywhere.
- Gaps >1.5x step: BTC/ETH M5 33 each (Binance outages; max 2,013 min,
  2018-02-08 00:25 -> 2018-02-09 09:58:14), SOL M5 10 (max 285 min,
  2021-04-25), M1 0 each (max interval exactly 1 min, no gaps at all in
  the 2026-06..12 window).
- Off-grid timestamps: BTC/ETH M5 241 each, all in the Feb-2018 outage
  recovery (2018-02-09 09:58:14 -> 2018-02-10 05:58:14, stamps at :x8:14),
  matching the 81 off-grid canonical M15 bars there. SOL/M1: 0.
  Kept as-is; replay buckets are [T, T+15m) so those bars still form.

## Aggregation exactness vs canonical M15

Canonical = primary CSV + `*_M15_refresh_2026-12-10.csv` keep-last
(`validate_data.load_canonical`). Complete bucket = 3 M5 (or 15 M1)
sub-bars in [T, T+15m), first at T, last at T+10m (T+14m for M1).

| Symbol | M5->M15 exact | Mismatch | Partial buckets | M1->M15 exact |
|---|---|---|---|---|
| BTC | 325,795/326,001 = 99.9368% | 206 | 13 (4x1 sub, 9x2 subs) | 18,432/18,432 = 100% |
| ETH | 325,619/326,001 = 99.8828% | 382 | 13 (4x1, 9x2) | 18,432/18,432 = 100% |
| SOL | 221,790/221,832 = 99.9811% | 42 | 3 (1x1, 2x2) | 18,432/18,432 = 100% |

- Mismatches are early-era only: BTC 2017-08-17..2018-03-04 (204 in
  2017, 2 in 2018), ETH 2017-08-19..2018-03-04 (380 + 2), SOL
  2020-08-22..2021-12-25 (39 in 2020, 3 in 2021). Pattern: canonical
  M15 open/low sometimes equals a later sub-bar's price instead of the
  first sub-bar's open (early Binance archive M15 vs M5 inconsistency,
  low-liquidity era). Max |rel diff| BTC 1.92%, ETH 7.60%, SOL 0.38%.
  Zero mismatches after those ranges; refresh-seam era
  (>=2026-12-02) 768/768 exact per symbol; last canonical bucket
  (2026-12-09 23:45) exact from both M5 and M1.
- Partial buckets (outage edges, 2017-12-18..2023-03-24 BTC/ETH,
  2020-12-21..2023-03-24 SOL): aggregate of the present sub-bars still
  equals canonical OHLC in all 13/13/3 cases; replay shows fewer
  forming steps (label shows e.g. "M5 sub-bars 1/2"), completion =
  canonical bar. No canonical M15 bucket has zero sub-bars; no orphan
  sub-bars.
- Volume: sub-bar volume sum equals canonical except float epsilon,
  plus 13/13/9 buckets with rel diff >1e-6 (same early/outage era,
  max 71%/85%/36%).

## Wiring

- Server (`platform/server.py`): crypto M5/M1 served as sub-bars from
  this folder; crypto M30 still 400. M15 replay candidates M1 (2026-06+)
  else M5, full history.
- Standalone (`build_standalone.py`): crypto M5 embedded 4000/symbol
  (2026-11-26 02:40..2026-12-09 23:55 UTC), same cap as forex/gold;
  standalone crypto M15 forms live from 2026-11-26 02:45, embedded M15
  bars before that step bar-by-bar (labelled). File 4,439,032 ->
  4,956,997 bytes (+517,965).
