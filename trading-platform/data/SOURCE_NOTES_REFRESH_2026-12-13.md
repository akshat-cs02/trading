# Refresh source notes — downloaded 2026-12-13

Downloaded 2026-12-13 ~08:23–08:27 UTC (Sun 13:53 IST) by
`../phase3/track4_platform/refresh_data.py`. No API keys, no login, no
retries, no HTTP 429. Only gap bars saved here (69 files,
`*_refresh_2026-12-13.csv`); existing data under `~/workspace/forex-gold/`
and the 2026-12-10 refresh files untouched. Columns in every file:
`datetime_utc,open,high,low,close,volume` (UTC, bar-open). Only complete
bars kept. Platform loaders (`validate_data.py`, `platform/server.py`,
`build_standalone.py`) merge all `*_refresh_*.csv` in date order,
dedupe keep-last. Full overlap/validation numbers:
`../phase3/track4_platform/TRACK4.md`.

## Forex + XAUUSD spot (EURUSD, USDJPY, GBPUSD, AUDUSD, USDCAD, XAUUSD)
- Source: ForexSB/Dukascopy datafeed (same route as 2026-12-10):
  `https://data.forexsb.com/datafeed/data/dukascopy/{SYMBOL}{PERIOD}.lb.gz`,
  PERIOD 1/5/15/30 native (200,000 bars each), header `X-Client: data-app`.
- Derived: H1/H4 from M30 (UTC buckets), D1 from H1 (UTC day, Sunday-evening
  stub kept), W1 = W-FRI from old canonical D1 tail + refresh D1.
- Source last bars = Fri 2026-12-11 close: M1 21:59, M5 21:55, M15 21:45,
  M30 21:30 UTC (all 6 symbols). Cutoffs: W1/D1 2026-12-11, H4 12-11 20:00,
  H1 21:00, M15 21:45, M30 21:30, M5 21:55, M1 21:59 UTC.
- Chart-TF slices start at the previous canonical last timestamp inclusive
  (merge replaces it; overlap validated exact). Sub-bar M30/M5/M1 gap files
  start at the old sub-bar last bar inclusive (forex 2026-11-27, XAUUSD
  2026-12-02) — this brings M15 live-forming replay current again.
- One pre-existing partial bar fixed: forex H4 2026-11-27 12:00 was a
  partial bucket in the primary file (downloaded 13:45 UTC that day, never
  replaced); corrected complete values (H1 aggregation, verified exact vs
  fresh ForexSB M30 aggregation) prepended to each forex
  `*_H4_refresh_2026-12-13.csv`.
- XAUUSD is spot; no futures data. Volume = tick-count proxy.

## Crypto (BTCUSDT, ETHUSDT, SOLUSDT — Binance USDT spot)
- Source: Binance public archive daily klines
  `https://data.binance.vision/data/spot/daily/klines/{SYMBOL}/{INTERVAL}/{SYMBOL}-{INTERVAL}-{YYYY-MM-DD}.zip`
  for INTERVAL 1d/1h/15m/5m/1m, dates 2026-12-09..12 (Dec 9 fetched only
  for overlap validation; saved gap starts Dec 10). Raw zips cached in
  `binance_raw/`. H4 from H1, W1 = W-FRI from D1 (complete weeks only).
- Cutoffs (complete Sat UTC day): D1 2026-12-12, H4 12-12 20:00,
  H1 23:00, M15 23:45, M5 23:55, M1 23:59, W1 2026-12-11 UTC.
- M5/M1 saved as gap refresh files (base full-history CSVs
  `{BTC,ETH,SOL}USDT_{M5,M1}.csv` untouched; loaders merge).
