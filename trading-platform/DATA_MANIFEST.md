# Data Manifest — 9 symbols (inventoried 2026-12-10)

Symbols: EURUSD, USDJPY, GBPUSD, AUDUSD, USDCAD, XAUUSD (**spot only — never GC=F futures**), BTC, ETH, SOL (crypto files are Binance USDT spot: BTCUSDT/ETHUSDT/SOLUSDT).
All timestamps UTC, bar-open time, unless noted. Every CSV header is `datetime_utc,open,high,low,close,volume`.
Full per-file inventory (147 rows: 101 existing CSVs + 45 refresh CSVs + 1 zip): `data_manifest.csv` in this folder
(columns: symbol, file_symbol, timeframe, source_dir, path, rows, first/last timestamp, columns, file_size_bytes,
duplicate_timestamps, non_monotonic_steps, unparseable_timestamps, intervals_gt_1p5x_expected, max_gap_minutes, median_interval_minutes).
Existing data was read-only for this task; nothing under `~/workspace/forex-gold/` was modified.

Existing stores inventoried:
- `~/workspace/forex-gold/forexsb/` — 42 files (6 symbols x M1/M5/M15/M30/H1/H2/H4), 5,861,172 rows, ends 2026-11-27 13:59 UTC (M1).
- `~/workspace/forex-gold/spot-max/` — 19 XAUUSD CSVs + Kaggle M1 zip, 2,107,094 CSV rows, ends 2026-12-02 13:59 UTC (M1).
- `~/workspace/forex-gold/multi-asset/data/` — 40 files for these 9 symbols (5 forex + 3 crypto x W1/D1/H4/H1/M15), 2,843,697 rows;
  forex ends 2026-12-02 13:45 UTC (M15), crypto ends 2026-12-01 23:45 UTC (M15). Other symbols in that folder (USDCHF, NZDUSD, ADA/BNB/DOGE/XRP) are out of scope and not inventoried.

## Best / longest primary series per symbol x timeframe

"Existing last" is the cutoff in the existing file; "After refresh" is the last bar in the matching
`~/workspace/trading-platform/data/*_refresh_2026-12-10.csv` gap file (see Refresh). Combined usable range = first -> after-refresh,
appending the refresh file (for forex/gold the first refresh bar has the same timestamp as the existing last bar and **replaces** that partial bar — dedupe keep-last).

| Symbol | TF | First (UTC) | Existing last (UTC) | After refresh last (UTC) | Existing rows | Primary existing file |
|---|---|---|---|---|---:|---|
| EURUSD | W1 | 1980-12-26 00:00 | 2026-11-27 00:00 | 2026-12-04 00:00 | 2,397 | `~/workspace/forex-gold/multi-asset/data/EURUSD_W1.csv` |
| EURUSD | D1 | 1980-12-26 00:00 | 2026-12-02 00:00 | 2026-12-09 00:00 | 12,106 | `~/workspace/forex-gold/multi-asset/data/EURUSD_D1.csv` |
| EURUSD | H4 | 2010-11-15 16:00 | 2026-12-02 12:00 | 2026-12-10 08:00 | 25,869 | `~/workspace/forex-gold/multi-asset/data/EURUSD_H4.csv` |
| EURUSD | H1 | 2010-11-15 17:00 | 2026-12-02 13:00 | 2026-12-10 13:00 | 100,079 | `~/workspace/forex-gold/multi-asset/data/EURUSD_H1.csv` |
| EURUSD | M15 | 2018-11-20 09:00 | 2026-12-02 13:45 | 2026-12-10 13:45 | 200,288 | `~/workspace/forex-gold/multi-asset/data/EURUSD_M15.csv` |
| USDJPY | W1 | 1987-11-13 00:00 | 2026-11-27 00:00 | 2026-12-04 00:00 | 2,038 | `~/workspace/forex-gold/multi-asset/data/USDJPY_W1.csv` |
| USDJPY | D1 | 1987-11-13 00:00 | 2026-12-02 00:00 | 2026-12-09 00:00 | 10,361 | `~/workspace/forex-gold/multi-asset/data/USDJPY_D1.csv` |
| USDJPY | H4 | 2010-11-12 16:00 | 2026-12-02 12:00 | 2026-12-10 08:00 | 25,873 | `~/workspace/forex-gold/multi-asset/data/USDJPY_H4.csv` |
| USDJPY | H1 | 2010-11-12 19:00 | 2026-12-02 13:00 | 2026-12-10 13:00 | 100,079 | `~/workspace/forex-gold/multi-asset/data/USDJPY_H1.csv` |
| USDJPY | M15 | 2018-11-20 09:15 | 2026-12-02 13:45 | 2026-12-10 13:45 | 200,288 | `~/workspace/forex-gold/multi-asset/data/USDJPY_M15.csv` |
| GBPUSD | W1 | 1994-04-29 00:00 | 2026-11-27 00:00 | 2026-12-04 00:00 | 1,701 | `~/workspace/forex-gold/multi-asset/data/GBPUSD_W1.csv` |
| GBPUSD | D1 | 1994-04-26 00:00 | 2026-12-02 00:00 | 2026-12-09 00:00 | 8,701 | `~/workspace/forex-gold/multi-asset/data/GBPUSD_D1.csv` |
| GBPUSD | H4 | 2010-11-15 04:00 | 2026-12-02 12:00 | 2026-12-10 08:00 | 25,869 | `~/workspace/forex-gold/multi-asset/data/GBPUSD_H4.csv` |
| GBPUSD | H1 | 2010-11-15 04:00 | 2026-12-02 13:00 | 2026-12-10 13:00 | 100,078 | `~/workspace/forex-gold/multi-asset/data/GBPUSD_H1.csv` |
| GBPUSD | M15 | 2018-11-20 02:00 | 2026-12-02 13:45 | 2026-12-10 13:45 | 200,288 | `~/workspace/forex-gold/multi-asset/data/GBPUSD_M15.csv` |
| AUDUSD | W1 | 1994-04-15 00:00 | 2026-11-27 00:00 | 2026-12-04 00:00 | 1,703 | `~/workspace/forex-gold/multi-asset/data/AUDUSD_W1.csv` |
| AUDUSD | D1 | 1994-04-11 00:00 | 2026-12-02 00:00 | 2026-12-09 00:00 | 8,715 | `~/workspace/forex-gold/multi-asset/data/AUDUSD_D1.csv` |
| AUDUSD | H4 | 2010-11-12 12:00 | 2026-12-02 12:00 | 2026-12-10 08:00 | 25,873 | `~/workspace/forex-gold/multi-asset/data/AUDUSD_H4.csv` |
| AUDUSD | H1 | 2010-11-12 12:00 | 2026-12-02 13:00 | 2026-12-10 13:00 | 100,081 | `~/workspace/forex-gold/multi-asset/data/AUDUSD_H1.csv` |
| AUDUSD | M15 | 2018-11-20 06:45 | 2026-12-02 13:45 | 2026-12-10 13:45 | 200,288 | `~/workspace/forex-gold/multi-asset/data/AUDUSD_M15.csv` |
| USDCAD | W1 | 1994-04-15 00:00 | 2026-11-27 00:00 | 2026-12-04 00:00 | 1,703 | `~/workspace/forex-gold/multi-asset/data/USDCAD_W1.csv` |
| USDCAD | D1 | 1994-04-12 00:00 | 2026-12-02 00:00 | 2026-12-09 00:00 | 8,694 | `~/workspace/forex-gold/multi-asset/data/USDCAD_D1.csv` |
| USDCAD | H4 | 2010-11-15 00:00 | 2026-12-02 12:00 | 2026-12-10 08:00 | 25,870 | `~/workspace/forex-gold/multi-asset/data/USDCAD_H4.csv` |
| USDCAD | H1 | 2010-11-15 03:00 | 2026-12-02 13:00 | 2026-12-10 13:00 | 100,081 | `~/workspace/forex-gold/multi-asset/data/USDCAD_H1.csv` |
| USDCAD | M15 | 2018-11-20 02:15 | 2026-12-02 13:45 | 2026-12-10 13:45 | 200,288 | `~/workspace/forex-gold/multi-asset/data/USDCAD_M15.csv` |
| XAUUSD | W1 | 2004-06-11 00:00 | 2026-11-27 00:00 | 2026-12-04 00:00 | 1,169 | `~/workspace/forex-gold/spot-max/XAUUSD_W1_from_D1.csv` |
| XAUUSD | D1 | 2004-06-11 00:00 | 2026-12-02 00:00 | 2026-12-09 00:00 | 5,795 | `~/workspace/forex-gold/spot-max/XAUUSD_D1_long.csv` |
| XAUUSD | H4 | 2010-02-16 20:00 | 2026-12-02 12:00 | 2026-12-10 08:00 | 26,879 | `~/workspace/forex-gold/spot-max/XAUUSD_H4_merged.csv` |
| XAUUSD | H1 | 2010-02-16 20:00 | 2026-12-02 13:00 | 2026-12-10 13:00 | 100,419 | `~/workspace/forex-gold/spot-max/XAUUSD_H1_merged.csv` |
| XAUUSD | M15 | 2018-06-13 20:45 | 2026-12-02 13:45 | 2026-12-10 13:45 | 200,267 | `~/workspace/forex-gold/spot-max/XAUUSD_M15_merged.csv` |
| BTC | W1 | 2017-08-18 00:00 | 2026-11-27 00:00 | 2026-12-04 00:00 | 485 | `~/workspace/forex-gold/multi-asset/data/BTCUSDT_W1.csv` |
| BTC | D1 | 2017-08-17 00:00 | 2026-12-01 00:00 | 2026-12-09 00:00 | 3,394 | `~/workspace/forex-gold/multi-asset/data/BTCUSDT_D1.csv` |
| BTC | H4 | 2017-08-17 04:00 | 2026-12-01 20:00 | 2026-12-09 20:00 | 20,346 | `~/workspace/forex-gold/multi-asset/data/BTCUSDT_H4.csv` |
| BTC | H1 | 2017-08-17 04:00 | 2026-12-01 23:00 | 2026-12-09 23:00 | 81,325 | `~/workspace/forex-gold/multi-asset/data/BTCUSDT_H1.csv` |
| BTC | M15 | 2017-08-17 04:00 | 2026-12-01 23:45 | 2026-12-09 23:45 | 325,246 | `~/workspace/forex-gold/multi-asset/data/BTCUSDT_M15.csv` |
| ETH | W1 | 2017-08-18 00:00 | 2026-11-27 00:00 | 2026-12-04 00:00 | 485 | `~/workspace/forex-gold/multi-asset/data/ETHUSDT_W1.csv` |
| ETH | D1 | 2017-08-17 00:00 | 2026-12-01 00:00 | 2026-12-09 00:00 | 3,394 | `~/workspace/forex-gold/multi-asset/data/ETHUSDT_D1.csv` |
| ETH | H4 | 2017-08-17 04:00 | 2026-12-01 20:00 | 2026-12-09 20:00 | 20,346 | `~/workspace/forex-gold/multi-asset/data/ETHUSDT_H4.csv` |
| ETH | H1 | 2017-08-17 04:00 | 2026-12-01 23:00 | 2026-12-09 23:00 | 81,325 | `~/workspace/forex-gold/multi-asset/data/ETHUSDT_H1.csv` |
| ETH | M15 | 2017-08-17 04:00 | 2026-12-01 23:45 | 2026-12-09 23:45 | 325,246 | `~/workspace/forex-gold/multi-asset/data/ETHUSDT_M15.csv` |
| SOL | W1 | 2020-08-14 00:00 | 2026-11-27 00:00 | 2026-12-04 00:00 | 329 | `~/workspace/forex-gold/multi-asset/data/SOLUSDT_W1.csv` |
| SOL | D1 | 2020-08-11 00:00 | 2026-12-01 00:00 | 2026-12-09 00:00 | 2,304 | `~/workspace/forex-gold/multi-asset/data/SOLUSDT_D1.csv` |
| SOL | H4 | 2020-08-11 04:00 | 2026-12-01 20:00 | 2026-12-09 20:00 | 13,823 | `~/workspace/forex-gold/multi-asset/data/SOLUSDT_H4.csv` |
| SOL | H1 | 2020-08-11 06:00 | 2026-12-01 23:00 | 2026-12-09 23:00 | 55,271 | `~/workspace/forex-gold/multi-asset/data/SOLUSDT_H1.csv` |
| SOL | M15 | 2020-08-11 06:00 | 2026-12-01 23:45 | 2026-12-09 23:45 | 221,067 | `~/workspace/forex-gold/multi-asset/data/SOLUSDT_M15.csv` |

Notes on "best": for XAUUSD H1, `spot-max/kaggle_XAUUSD_H1.csv` is longer (2004-06-11 -> 2026-02-27, 125,793 rows) but is MT4 broker-server time (timezone unstated) and stale; the ForexSB UTC merged file above is the primary. XAUUSD D1_long has a hole (see Quality).

## Other timeframes on disk (forex + gold only; no crypto M1/M5/M30/H2)

- M30: forexsb 200,000 rows/symbol from 2010-11 (XAUUSD 2010-02-16) -> 2026-11-27 13:30; XAUUSD merged 200,134 rows -> 2026-12-02 13:30. Not refreshed (out of priority scope).
- H2: aggregated from M30 (not native); ~50,551-51,933 rows, 2010 -> 2026-11-27 (XAUUSD merged -> 2026-12-02). Not refreshed.
- M5: 200,000-row cap, only from 2024-03-26 (XAUUSD 2024-02-04) -> 2026-11-27 (XAUUSD merged 200,801 -> 2026-12-02). Not refreshed.
- M1: 200,000-row cap, only ~6.5 months: forex 2026-05-15..18 -> 2026-11-27 13:59; XAUUSD merged 204,005 rows 2026-05-07 -> 2026-12-02 13:59.
  Plus `spot-max/kaggle_XAUUSD_M1_2004_2026.zip` (74 MB zip, 6,822,714 M1 bars 2004-06-11 07:18 -> 2026-02-27 05:41, MT4 broker time) — not extracted/inventoried row-wise; counts from spot-max README.

## Refresh (2026-12-10) — succeeded on both routes

New gap-only files in `~/workspace/trading-platform/data/` (45 files, ~447 KB; details in `data/SOURCE_NOTES.md`):
- Forex + XAUUSD spot: ForexSB/Dukascopy route already used by existing scripts (M15+M30 native; H1/H4/D1 aggregated UTC buckets; W1 = W-FRI from D1).
  Downloaded 2026-12-10 ~15:00 UTC; source's latest bar was M15 2026-12-10 13:45 UTC (source lag ~1h), so intraday cutoffs are
  M15 2026-12-10 13:45, H1 13:00, H4 08:00 (last complete), D1 2026-12-09, W1 2026-12-04. Only complete bars kept.
  First refresh bar duplicates the existing last timestamp (2026-12-02 partial bucket) with completed values — merge keep-last.
- BTC/ETH/SOL: Binance public archive `data.binance.vision` daily klines 2026-12-02..2026-12-09 (1d/1h/15m native; H4 from H1; W1 W-FRI from D1).
  Cutoffs: D1 2026-12-09, H1 2026-12-09 23:00, H4 20:00, M15 23:45, W1 2026-12-04. No overlap with existing (ended 2026-12-01 complete).
- No API keys, no login, no retries; both routes returned data on first attempt per file.

| Symbol | TF | Rows | First (UTC) | Last (UTC) | Refresh file (in data/) |
|---|---|---:|---|---|---|
| AUDUSD | D1 | 7 | 2026-12-02 00:00 | 2026-12-09 00:00 | `AUDUSD_D1_refresh_2026-12-10.csv` |
| AUDUSD | H1 | 145 | 2026-12-02 13:00 | 2026-12-10 13:00 | `AUDUSD_H1_refresh_2026-12-10.csv` |
| AUDUSD | H4 | 37 | 2026-12-02 12:00 | 2026-12-10 08:00 | `AUDUSD_H4_refresh_2026-12-10.csv` |
| AUDUSD | M15 | 577 | 2026-12-02 13:45 | 2026-12-10 13:45 | `AUDUSD_M15_refresh_2026-12-10.csv` |
| AUDUSD | W1 | 1 | 2026-12-04 00:00 | 2026-12-04 00:00 | `AUDUSD_W1_refresh_2026-12-10.csv` |
| BTC | D1 | 8 | 2026-12-02 00:00 | 2026-12-09 00:00 | `BTCUSDT_D1_refresh_2026-12-10.csv` |
| BTC | H1 | 192 | 2026-12-02 00:00 | 2026-12-09 23:00 | `BTCUSDT_H1_refresh_2026-12-10.csv` |
| BTC | H4 | 48 | 2026-12-02 00:00 | 2026-12-09 20:00 | `BTCUSDT_H4_refresh_2026-12-10.csv` |
| BTC | M15 | 768 | 2026-12-02 00:00 | 2026-12-09 23:45 | `BTCUSDT_M15_refresh_2026-12-10.csv` |
| BTC | W1 | 1 | 2026-12-04 00:00 | 2026-12-04 00:00 | `BTCUSDT_W1_refresh_2026-12-10.csv` |
| ETH | D1 | 8 | 2026-12-02 00:00 | 2026-12-09 00:00 | `ETHUSDT_D1_refresh_2026-12-10.csv` |
| ETH | H1 | 192 | 2026-12-02 00:00 | 2026-12-09 23:00 | `ETHUSDT_H1_refresh_2026-12-10.csv` |
| ETH | H4 | 48 | 2026-12-02 00:00 | 2026-12-09 20:00 | `ETHUSDT_H4_refresh_2026-12-10.csv` |
| ETH | M15 | 768 | 2026-12-02 00:00 | 2026-12-09 23:45 | `ETHUSDT_M15_refresh_2026-12-10.csv` |
| ETH | W1 | 1 | 2026-12-04 00:00 | 2026-12-04 00:00 | `ETHUSDT_W1_refresh_2026-12-10.csv` |
| EURUSD | D1 | 7 | 2026-12-02 00:00 | 2026-12-09 00:00 | `EURUSD_D1_refresh_2026-12-10.csv` |
| EURUSD | H1 | 145 | 2026-12-02 13:00 | 2026-12-10 13:00 | `EURUSD_H1_refresh_2026-12-10.csv` |
| EURUSD | H4 | 37 | 2026-12-02 12:00 | 2026-12-10 08:00 | `EURUSD_H4_refresh_2026-12-10.csv` |
| EURUSD | M15 | 577 | 2026-12-02 13:45 | 2026-12-10 13:45 | `EURUSD_M15_refresh_2026-12-10.csv` |
| EURUSD | W1 | 1 | 2026-12-04 00:00 | 2026-12-04 00:00 | `EURUSD_W1_refresh_2026-12-10.csv` |
| GBPUSD | D1 | 7 | 2026-12-02 00:00 | 2026-12-09 00:00 | `GBPUSD_D1_refresh_2026-12-10.csv` |
| GBPUSD | H1 | 145 | 2026-12-02 13:00 | 2026-12-10 13:00 | `GBPUSD_H1_refresh_2026-12-10.csv` |
| GBPUSD | H4 | 37 | 2026-12-02 12:00 | 2026-12-10 08:00 | `GBPUSD_H4_refresh_2026-12-10.csv` |
| GBPUSD | M15 | 577 | 2026-12-02 13:45 | 2026-12-10 13:45 | `GBPUSD_M15_refresh_2026-12-10.csv` |
| GBPUSD | W1 | 1 | 2026-12-04 00:00 | 2026-12-04 00:00 | `GBPUSD_W1_refresh_2026-12-10.csv` |
| SOL | D1 | 8 | 2026-12-02 00:00 | 2026-12-09 00:00 | `SOLUSDT_D1_refresh_2026-12-10.csv` |
| SOL | H1 | 192 | 2026-12-02 00:00 | 2026-12-09 23:00 | `SOLUSDT_H1_refresh_2026-12-10.csv` |
| SOL | H4 | 48 | 2026-12-02 00:00 | 2026-12-09 20:00 | `SOLUSDT_H4_refresh_2026-12-10.csv` |
| SOL | M15 | 768 | 2026-12-02 00:00 | 2026-12-09 23:45 | `SOLUSDT_M15_refresh_2026-12-10.csv` |
| SOL | W1 | 1 | 2026-12-04 00:00 | 2026-12-04 00:00 | `SOLUSDT_W1_refresh_2026-12-10.csv` |
| USDCAD | D1 | 7 | 2026-12-02 00:00 | 2026-12-09 00:00 | `USDCAD_D1_refresh_2026-12-10.csv` |
| USDCAD | H1 | 145 | 2026-12-02 13:00 | 2026-12-10 13:00 | `USDCAD_H1_refresh_2026-12-10.csv` |
| USDCAD | H4 | 37 | 2026-12-02 12:00 | 2026-12-10 08:00 | `USDCAD_H4_refresh_2026-12-10.csv` |
| USDCAD | M15 | 577 | 2026-12-02 13:45 | 2026-12-10 13:45 | `USDCAD_M15_refresh_2026-12-10.csv` |
| USDCAD | W1 | 1 | 2026-12-04 00:00 | 2026-12-04 00:00 | `USDCAD_W1_refresh_2026-12-10.csv` |
| USDJPY | D1 | 7 | 2026-12-02 00:00 | 2026-12-09 00:00 | `USDJPY_D1_refresh_2026-12-10.csv` |
| USDJPY | H1 | 145 | 2026-12-02 13:00 | 2026-12-10 13:00 | `USDJPY_H1_refresh_2026-12-10.csv` |
| USDJPY | H4 | 37 | 2026-12-02 12:00 | 2026-12-10 08:00 | `USDJPY_H4_refresh_2026-12-10.csv` |
| USDJPY | M15 | 577 | 2026-12-02 13:45 | 2026-12-10 13:45 | `USDJPY_M15_refresh_2026-12-10.csv` |
| USDJPY | W1 | 1 | 2026-12-04 00:00 | 2026-12-04 00:00 | `USDJPY_W1_refresh_2026-12-10.csv` |
| XAUUSD | D1 | 7 | 2026-12-02 00:00 | 2026-12-09 00:00 | `XAUUSD_D1_refresh_2026-12-10.csv` |
| XAUUSD | H1 | 139 | 2026-12-02 13:00 | 2026-12-10 13:00 | `XAUUSD_H1_refresh_2026-12-10.csv` |
| XAUUSD | H4 | 37 | 2026-12-02 12:00 | 2026-12-10 08:00 | `XAUUSD_H4_refresh_2026-12-10.csv` |
| XAUUSD | M15 | 553 | 2026-12-02 13:45 | 2026-12-10 13:45 | `XAUUSD_M15_refresh_2026-12-10.csv` |
| XAUUSD | W1 | 1 | 2026-12-04 00:00 | 2026-12-04 00:00 | `XAUUSD_W1_refresh_2026-12-10.csv` |

## Sources (from existing READMEs/scripts)

- Forex/gold intraday: ForexSB datafeed (Dukascopy ticks aggregated), `https://data.forexsb.com/datafeed/data/dukascopy/{SYMBOL}{PERIOD}.lb.gz`, PERIOD minutes 1/5/15/30 native; H1/H2/H4 aggregated from M30, UTC-midnight buckets. **200,000-bar cap per native file** — that is why M1 ~6.5 months, M5 ~2.7 years, M15 from ~2018-11 (XAUUSD 2018-06), M30/H1/H4 from 2010. Each fresh download shifts the start forward; merged/union files preserve the earliest start.
- Forex D1 long: Kaggle `stefansiegler/forex-daily-1980-2023` (MT5 daily) spliced with ForexSB H1-aggregated D1 after 2023-01-10; early flat-fixing era trimmed. W1 = W-FRI aggregation of D1, incomplete final week dropped (W1 label = Friday week-end).
- XAUUSD D1 long: Kaggle MT4 M1 aggregated to D1 (2004-06-11 -> 2026-02-27) spliced with ForexSB H1-aggregated D1 after 2026-02-27. Overlap close diff median -0.003% (spot-max crosscheck).
- Crypto: Binance spot archive `data.binance.vision` monthly klines (1d/1h/15m; H4/W1 derived), USDT pairs, from listing (BTC/ETH 2017-08-17, SOL 2020-08-11). `api.binance.com` returns HTTP 451 from this VM — archive only.
- Volume: forex/gold volume is a tick-count proxy, not traded volume (XAUUSD especially tiny). Crypto volume is Binance base-asset volume.

## Data quality findings (quick check, all 101 existing CSVs)

- **Zero duplicate timestamps, zero non-monotonic steps, zero unparseable timestamps in every file.** Median interval matches nominal timeframe everywhere.
- Gap counts in the CSV (`intervals_gt_1p5x_expected`) are dominated by normal market closures for forex/gold (weekends/holidays; max intraday gap ~3 days, D1 max 4 days). XAUUSD intraday has many >1.5x intervals from the daily gold trading break (e.g. H1: 3,380 such intervals) — expected, not missing data per se.
- **XAUUSD D1_long hole: no bars 2025-09-13 -> 2025-10-14** (gap 2025-09-12 -> 2025-10-15, 33 days; W1_from_D1 likewise jumps 35 days, ~4 missing weeks). This is in the Kaggle segment. `spot-max/forexsb_XAUUSD_D1_from_H1.csv` (2010-02-16 -> 2026-12-02, 5,226 rows) covers that period — use/patch from it for 2025-09/10 daily work.
- BTC/ETH intraday: Binance outage gaps (28 H1 intervals >1.5x; largest 2018-02-08 00:00 -> 2018-02-09 09:28:14) and **off-grid timestamps** after that outage (43 H1 bars at :28:14, 81 M15 bars off the quarter-hour, Feb 2018). D1/W1 unaffected (no gaps). SOL: 10 small H1 gaps (max 5h, 2021-08-13), on-grid.
- Forex/gold D1 derived from ForexSB includes Sunday-evening stub bars (e.g. refresh D1 has 2026-12-06 with tiny volume, no Saturday) — consistent with existing files (EURUSD D1 has 202 Sunday bars in the ForexSB segment). Kaggle-era D1 may include weekend/partial MT4 bars. Decide a Sunday-bar policy before backtesting D1/W1.
- Existing forex/gold last bars on 2026-12-02 are **partial** (downloaded mid-session ~13:45 UTC): D1 2026-12-02, H4 12:00, H1 13:00, M15 13:45. The refresh files replace exactly those buckets with completed values. Crypto existing last day 2026-12-01 is complete.
- First H1/H2/H4 bucket per forex/gold file can be partial (M30 series starts mid-bucket).
- **Spot vs futures warning:** XAUUSD here is spot throughout. COMEX GC=F futures (e.g. in `~/workspace/forex-gold/gold_futures_GC_F.csv`, out of scope) is a different series (~62 gap on 2026-11-27) — never mix/splice.
- Splice/timezone seams: forex D1 Kaggle(MT5)->ForexSB(UTC) at 2023-01-10; XAUUSD D1 Kaggle(MT4, TZ unstated)->ForexSB(UTC) at 2026-02-27/28; kaggle_XAUUSD_H1/D1 are broker-time throughout.
