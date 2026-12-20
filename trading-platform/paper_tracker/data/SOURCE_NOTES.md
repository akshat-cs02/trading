# Paper tracker refresh data — source notes

Own copies only; canonical data (`~/workspace/forex-gold/`,
`../data/*_refresh_2026-12-10.csv`) is never modified. Files:
`{SYM}_D1_paper_refresh.csv`, columns
`datetime_utc,open,high,low,close,volume` (UTC, bar-open date).
Only complete D1 bars (date < today UTC) are stored; existing rows
are never revised by later refreshes.

## Setup refresh, 2026-12-11

Added one bar per symbol: **2026-12-10 D1** for EURUSD, USDJPY,
GBPUSD, AUDUSD, USDCAD, XAUUSD (spot), BTC, ETH, SOL. Tracker cutoff
after setup: D1 2026-12-10, W1 2026-12-04 (week labelled 2026-12-11
incomplete at setup; derived later from D1 once its Friday bar lands).

- Forex + XAUUSD spot: ForexSB/Dukascopy datafeed M30
  (`https://data.forexsb.com/datafeed/data/dukascopy/{SYMBOL}30.lb.gz`,
  header `X-Client: data-app`), aggregated to UTC D1 — same route as
  `../../data/SOURCE_NOTES.md`. Validation: aggregated 2026-12-08 and
  2026-12-09 bars reproduced canonical OHLC **exactly** for all 6
  symbols; 2026-12-10 had 48 M30 bars (XAUUSD 46, its normal count).
  Source latest M30 bar at fetch: 2026-12-11 09:30 UTC (incomplete
  day excluded).
- Crypto: Binance public archive daily klines
  (`https://data.binance.vision/data/spot/daily/klines/{PAIR}/1d/{PAIR}-1d-{date}.zip`,
  BTCUSDT/ETHUSDT/SOLUSDT spot). Validation: 2026-12-09 zip reproduced
  canonical OHLC exactly for all 3; 2026-12-10 zip then taken.
- One fetch per file, no retries, no API keys/login. Future
  `--refresh` runs follow the same routes and abort on overlap
  mismatch or HTTP 429 with no writes.

## Correction 2026-12-17 — 15 Dec bars were captured incomplete

The 16 Dec morning refresh aborted on an EURUSD overlap mismatch.
Root cause: the 15 Dec D1 bars for all 6 ForexSB symbols had been
captured before the feed's M30 tail was final (feed lagged ~2h), so
they are missing their last M30 bars. Overlap days 13/14 Dec matched
exactly for every symbol; only 15 Dec differed (close/volume, plus
AUDUSD low and XAUUSD close). The 15 Dec rows were replaced with the
complete aggregated bars (48 M30 bars each, XAUUSD 46) and the
refresh then added 16 Dec for all 9 symbols. Open positions were
unaffected (AUDUSD W1 SHORT stop/TP unchanged; USDJPY D1 LONG stop
unchanged). Guard added to `refresh()`: a new ForexSB D1 date is
only taken once a later date exists in the feed, so an incomplete
tail bar is deferred one run instead of being frozen in. Crypto
(Binance daily archives) is exact and unchanged.
