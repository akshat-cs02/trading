# Refresh source notes — downloaded 2026-12-10

Downloaded 2026-12-10 ~15:00 UTC by a one-off script (not saved; logic mirrors the existing
`~/workspace/forex-gold/forexsb/download_forexsb.py`, `~/workspace/forex-gold/multi-asset/download_data.py`
and `fill_crypto_nov.py`). No API keys, no login, no retries — every file fetched once, both routes OK.
Only gap bars are saved here (not full re-downloads); existing data under `~/workspace/forex-gold/` untouched.
Columns in every file: `datetime_utc,open,high,low,close,volume` (UTC, bar-open). Only complete bars kept.

## Forex + XAUUSD spot (EURUSD, USDJPY, GBPUSD, AUDUSD, USDCAD, XAUUSD)
- Source: ForexSB/Dukascopy datafeed. Info: `https://data.forexsb.com/datafeed/info/dukascopy.json.gz` (header `X-Client: data-app`);
  data: `https://data.forexsb.com/datafeed/data/dukascopy/{SYMBOL}{PERIOD}.lb.gz`, PERIOD=15 and 30 (native, 200,000 bars each).
- Derived: H1/H4 aggregated from M30 (UTC buckets), D1 aggregated from H1 (UTC day; includes Sunday-evening stub bar, no Saturday),
  W1 = W-FRI aggregation of old D1 tail + refresh D1, incomplete final week dropped (only 2026-12-04 bar is new).
- Slice saved: M15 from 2026-12-02 13:45, H1 from 13:00, H4 from 12:00, D1 from 2026-12-02 — i.e. the first refresh bar
  **replaces the partial 2026-12-02 bucket** in the existing files (merge dedupe keep-last).
- Source latest bar at download: M15 2026-12-10 13:45 UTC (M30 13:30) despite ~15:00 UTC download — source lag.
  Cutoffs: M15 2026-12-10 13:45, H1 13:00, H4 08:00, D1 2026-12-09, W1 2026-12-04.
- XAUUSD is spot; no futures data. Volume = tick-count proxy.

## Crypto (BTCUSDT, ETHUSDT, SOLUSDT — Binance USDT spot)
- Source: Binance public archive daily klines:
  `https://data.binance.vision/data/spot/daily/klines/{SYMBOL}/{INTERVAL}/{SYMBOL}-{INTERVAL}-{YYYY-MM-DD}.zip`
  for INTERVAL in 1d/1h/15m and dates 2026-12-02..2026-12-09 (72 zips). H4 aggregated from H1, W1 = W-FRI from old D1 tail + refresh D1.
- No overlap: existing crypto ends 2026-12-01 complete. Cutoffs: D1 2026-12-09, H1 2026-12-09 23:00, H4 20:00, M15 23:45, W1 2026-12-04.

## Files (rows / range per file; also in ../data_manifest.csv)

| Symbol | TF | Rows | First (UTC) | Last (UTC) | File |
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
