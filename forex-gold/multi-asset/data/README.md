# Multi-asset data inventory

Downloaded 2 Dec 2026 by `../download_data.py` + `../fill_crypto_nov.py`. All timestamps UTC, bar-open time. Columns: datetime_utc, open, high, low, close. Spot only; no futures anywhere.

## Sources

- **Forex intraday (M15/M30 native, H1/H4 aggregated from M30, UTC buckets):** ForexSB/Dukascopy history API (same pattern as spot-max gold). Top-5 pairs union-merged with existing `../../forexsb/` files (fresh wins on duplicates); USDCHF + NZDUSD newly downloaded. M15 capped at 200,000 bars by source (~2018-11 start).
- **Forex daily long history:** Kaggle `stefansiegler/forex-daily-1980-2023` (MT5 daily OHLC) spliced with ForexSB H1-aggregated daily after 2023-01-10. Early flat-fixing era trimmed (series starts when trailing-250d flat-bar share first <10%). Overlap cross-check Kaggle vs ForexSB daily closes: median diff -0.004% to -0.012%, mean |diff| 0.047-0.115% per pair (see `../download.log`). W1 = W-FRI aggregation of D1, incomplete final week dropped.
- **Crypto (USDT spot):** Binance public archive `data.binance.vision` monthly klines (1d/1h/15m native; H4 from H1, W1 W-FRI from D1). `api.binance.com` returned HTTP 451 from this VM. Monthly archive ended 2026-10; 2026-11-01..2026-12-01 filled from daily archive by `fill_crypto_nov.py`. Last complete day 2026-12-01; partial 2 Dec skipped.
- **Gold XAUUSD:** reused from `../../spot-max/` (not copied here): D1 2004-06-11->2026-12-02 spot, H1/H4 from 2010-02-16, M15 from 2018-06-13. See spot-max README.
- **Not integrated:** Kaggle `amin233/forex-top-currency-pairs-20002020` M15 2000-2020 for 5 pairs (saved in `raw_kaggle/amin233.zip`): missing GBPUSD/NZDUSD, timezone unstated; consistent ForexSB intraday from ~2010 preferred over splicing inconsistent pre-2010 intraday for only 5 of 7 pairs.
- Forex D1 final bar 2026-12-02 is a partial day (downloaded ~13:45 UTC). Crypto ends 2026-12-01 complete. W1 ends 2026-11-27 (last complete Fri-labelled week).

## Files

| File | Rows | Start (UTC) | End (UTC) | Last close |
|---|---:|---|---|---:|
| ADAUSDT_D1.csv | 3,151 | 2018-04-17 00:00 | 2026-12-01 00:00 | 0.1484 |
| ADAUSDT_H1.csv | 75,533 | 2018-04-17 04:00 | 2026-12-01 23:00 | 0.1484 |
| ADAUSDT_H4.csv | 18,896 | 2018-04-17 04:00 | 2026-12-01 20:00 | 0.1484 |
| ADAUSDT_M15.csv | 302,092 | 2018-04-17 04:00 | 2026-12-01 23:45 | 0.1484 |
| ADAUSDT_W1.csv | 450 | 2018-04-20 00:00 | 2026-11-27 00:00 | 0.1485 |
| AUDUSD_D1.csv | 8,715 | 1994-04-11 00:00 | 2026-12-02 00:00 | 0.66249 |
| AUDUSD_H1.csv | 100,081 | 2010-11-12 12:00 | 2026-12-02 13:00 | 0.66249 |
| AUDUSD_H4.csv | 25,873 | 2010-11-12 12:00 | 2026-12-02 12:00 | 0.66249 |
| AUDUSD_M15.csv | 200,288 | 2018-11-20 06:45 | 2026-12-02 13:45 | 0.66249 |
| AUDUSD_W1.csv | 1,703 | 1994-04-15 00:00 | 2026-11-27 00:00 | 0.66467 |
| BNBUSDT_D1.csv | 3,313 | 2017-11-06 00:00 | 2026-12-01 00:00 | 565.92 |
| BNBUSDT_H1.csv | 79,389 | 2017-11-06 03:00 | 2026-12-01 23:00 | 565.92 |
| BNBUSDT_H4.csv | 19,862 | 2017-11-06 00:00 | 2026-12-01 20:00 | 565.92 |
| BNBUSDT_M15.csv | 317,499 | 2017-11-06 03:45 | 2026-12-01 23:45 | 565.92 |
| BNBUSDT_W1.csv | 473 | 2017-11-10 00:00 | 2026-11-27 00:00 | 554.72 |
| BTCUSDT_D1.csv | 3,394 | 2017-08-17 00:00 | 2026-12-01 00:00 | 59696.3 |
| BTCUSDT_H1.csv | 81,325 | 2017-08-17 04:00 | 2026-12-01 23:00 | 59696.3 |
| BTCUSDT_H4.csv | 20,346 | 2017-08-17 04:00 | 2026-12-01 20:00 | 59696.3 |
| BTCUSDT_M15.csv | 325,246 | 2017-08-17 04:00 | 2026-12-01 23:45 | 59696.3 |
| BTCUSDT_W1.csv | 485 | 2017-08-18 00:00 | 2026-11-27 00:00 | 59923.1 |
| DOGEUSDT_D1.csv | 2,707 | 2019-07-05 00:00 | 2026-12-01 00:00 | 0.05873 |
| DOGEUSDT_H1.csv | 64,913 | 2019-07-05 12:00 | 2026-12-01 23:00 | 0.05873 |
| DOGEUSDT_H4.csv | 16,237 | 2019-07-05 12:00 | 2026-12-01 20:00 | 0.05873 |
| DOGEUSDT_M15.csv | 259,623 | 2019-07-05 12:00 | 2026-12-01 23:45 | 0.05873 |
| DOGEUSDT_W1.csv | 387 | 2019-07-05 00:00 | 2026-11-27 00:00 | 0.05775 |
| ETHUSDT_D1.csv | 3,394 | 2017-08-17 00:00 | 2026-12-01 00:00 | 1663.52 |
| ETHUSDT_H1.csv | 81,325 | 2017-08-17 04:00 | 2026-12-01 23:00 | 1663.52 |
| ETHUSDT_H4.csv | 20,346 | 2017-08-17 04:00 | 2026-12-01 20:00 | 1663.52 |
| ETHUSDT_M15.csv | 325,246 | 2017-08-17 04:00 | 2026-12-01 23:45 | 1663.52 |
| ETHUSDT_W1.csv | 485 | 2017-08-18 00:00 | 2026-11-27 00:00 | 1662.48 |
| EURUSD_D1.csv | 12,106 | 1980-12-26 00:00 | 2026-12-02 00:00 | 1.08446 |
| EURUSD_H1.csv | 100,079 | 2010-11-15 17:00 | 2026-12-02 13:00 | 1.08446 |
| EURUSD_H4.csv | 25,869 | 2010-11-15 16:00 | 2026-12-02 12:00 | 1.08446 |
| EURUSD_M15.csv | 200,288 | 2018-11-20 09:00 | 2026-12-02 13:45 | 1.08446 |
| EURUSD_W1.csv | 2,397 | 1980-12-26 00:00 | 2026-11-27 00:00 | 1.09372 |
| GBPUSD_D1.csv | 8,701 | 1994-04-26 00:00 | 2026-12-02 00:00 | 1.30112 |
| GBPUSD_H1.csv | 100,078 | 2010-11-15 04:00 | 2026-12-02 13:00 | 1.30112 |
| GBPUSD_H4.csv | 25,869 | 2010-11-15 04:00 | 2026-12-02 12:00 | 1.30112 |
| GBPUSD_M15.csv | 200,288 | 2018-11-20 02:00 | 2026-12-02 13:45 | 1.30112 |
| GBPUSD_W1.csv | 1,701 | 1994-04-29 00:00 | 2026-11-27 00:00 | 1.30924 |
| NZDUSD_D1.csv | 8,493 | 1995-01-16 00:00 | 2026-12-02 00:00 | 0.54161 |
| NZDUSD_H1.csv | 100,012 | 2010-11-17 09:00 | 2026-12-02 13:00 | 0.54161 |
| NZDUSD_H4.csv | 25,852 | 2010-11-17 08:00 | 2026-12-02 12:00 | 0.54161 |
| NZDUSD_M15.csv | 200,000 | 2018-11-22 14:45 | 2026-12-02 13:45 | 0.54161 |
| NZDUSD_W1.csv | 1,663 | 1995-01-20 00:00 | 2026-11-27 00:00 | 0.54635 |
| SOLUSDT_D1.csv | 2,304 | 2020-08-11 00:00 | 2026-12-01 00:00 | 72.49 |
| SOLUSDT_H1.csv | 55,271 | 2020-08-11 06:00 | 2026-12-01 23:00 | 72.49 |
| SOLUSDT_H4.csv | 13,823 | 2020-08-11 04:00 | 2026-12-01 20:00 | 72.49 |
| SOLUSDT_M15.csv | 221,067 | 2020-08-11 06:00 | 2026-12-01 23:45 | 72.49 |
| SOLUSDT_W1.csv | 329 | 2020-08-14 00:00 | 2026-11-27 00:00 | 71.66 |
| USDCAD_D1.csv | 8,694 | 1994-04-12 00:00 | 2026-12-02 00:00 | 1.42568 |
| USDCAD_H1.csv | 100,081 | 2010-11-15 03:00 | 2026-12-02 13:00 | 1.42568 |
| USDCAD_H4.csv | 25,870 | 2010-11-15 00:00 | 2026-12-02 12:00 | 1.42568 |
| USDCAD_M15.csv | 200,288 | 2018-11-20 02:15 | 2026-12-02 13:45 | 1.42568 |
| USDCAD_W1.csv | 1,703 | 1994-04-15 00:00 | 2026-11-27 00:00 | 1.4247 |
| USDCHF_D1.csv | 10,345 | 1987-11-17 00:00 | 2026-12-02 00:00 | 0.8509 |
| USDCHF_H1.csv | 100,013 | 2010-11-18 02:00 | 2026-12-02 13:00 | 0.8509 |
| USDCHF_H4.csv | 25,853 | 2010-11-18 00:00 | 2026-12-02 12:00 | 0.8509 |
| USDCHF_M15.csv | 200,000 | 2018-11-22 14:00 | 2026-12-02 13:45 | 0.8509 |
| USDCHF_W1.csv | 2,036 | 1987-11-20 00:00 | 2026-11-27 00:00 | 0.83563 |
| USDJPY_D1.csv | 10,361 | 1987-11-13 00:00 | 2026-12-02 00:00 | 161.286 |
| USDJPY_H1.csv | 100,079 | 2010-11-12 19:00 | 2026-12-02 13:00 | 161.286 |
| USDJPY_H4.csv | 25,873 | 2010-11-12 16:00 | 2026-12-02 12:00 | 161.286 |
| USDJPY_M15.csv | 200,288 | 2018-11-20 09:15 | 2026-12-02 13:45 | 161.286 |
| USDJPY_W1.csv | 2,038 | 1987-11-13 00:00 | 2026-11-27 00:00 | 159.534 |
| XRPUSDT_D1.csv | 3,134 | 2018-05-04 00:00 | 2026-12-01 00:00 | 0.9474 |
| XRPUSDT_H1.csv | 75,121 | 2018-05-04 08:00 | 2026-12-01 23:00 | 0.9474 |
| XRPUSDT_H4.csv | 18,793 | 2018-05-04 08:00 | 2026-12-01 20:00 | 0.9474 |
| XRPUSDT_M15.csv | 300,444 | 2018-05-04 08:00 | 2026-12-01 23:45 | 0.9474 |
| XRPUSDT_W1.csv | 448 | 2018-05-04 00:00 | 2026-11-27 00:00 | 0.9489 |

Raw Kaggle zips in `raw_kaggle/` (stefan.zip used for forex D1; amin233.zip unused, see above).
