# ForexSB / Dukascopy — Intraday Forex + Gold Data

Downloaded: 27 Nov 2026 (~14:44 IST) via `download_forexsb.py` (same folder, re-runnable for refresh).
AUDUSD + USDCAD added same day (~21:00 IST) via `python3 download_forexsb.py AUDUSD USDCAD` — old 28 files untouched (md5-verified).

## Source

- Provider: ForexSB datafeed, data from **Dukascopy Bank SA** (ticks aggregated to bars).
- Info: `https://data.forexsb.com/datafeed/info/dukascopy.json.gz` (header `X-Client: data-app`) — gives `priceScale` / `volumeScale` per symbol.
- Data: `https://data.forexsb.com/datafeed/data/dukascopy/{SYMBOL}{PERIOD}.lb.gz`, PERIOD = minutes (1, 5, 15, 30). Gzipped binary bars, little-endian int32: `[time_min_since_2000-01-01_UTC, open, high, low, close, volume, (spread)]`; price = int / priceScale, volume = ceil(int / volumeScale) (0 → 1). 24-byte bars, or 28-byte if size % 28 == 0 and times strictly increasing.
- **Timezone: UTC (GMT), no shift.** Datetime format `YYYY-MM-DD HH:MM:SS`.
- Columns in every file: `datetime_utc,open,high,low,close,volume`.
- `volume` here is Dukascopy tick/volume count as published — for XAUUSD it is very small (typically 1 per M1 bar); do not read it as exchange volume.

## Symbols & periods

- Scope: **top-5 forex majors by volume + spot gold** — EURUSD, USDJPY, GBPUSD, AUDUSD, USDCAD, XAUUSD (spot gold). 6 symbols.
- Periods (7 per symbol = 42 files): M1, M5, M15, M30 (native ForexSB files), H1, H2, H4 (aggregated from M30 — see below).
- **USDINR is NOT on ForexSB** and is not here. Its Yahoo daily file is already at `~/workspace/forex-gold/USDINR.csv` (daily, 29 Nov 2021 → 27 Nov 2026, 1300 rows).

## The 200,000-bar limit — read this before claiming "5 years"

ForexSB returns at most **200,000 bars** per native file. So coverage depends on period:

- **M1: only ~6–7 months** (May 2026 → 27 Nov 2026). NOT 5 years.
- **M5: only ~2.7 years** (Mar 2024 / Feb 2024 → 27 Nov 2026). NOT 5 years.
- **M15: ~8 years** (Nov 2018 / Jun 2018 → 27 Nov 2026). 5 years covered.
- **M30 / H1 / H2 / H4: ~16 years** (2010 → 27 Nov 2026). 5 years covered.

## Files — rows, range, last close (verified with `wc -l` + `head`/`tail`)

Last bar in every file is 27 Nov 2026 (M1 13:59 UTC, M5 13:55, M15 13:45, M30 13:30, H1 13:00, H2/H4 12:00 UTC). Total data rows across all 42 files: **5,861,172** (old 28 files: 3,908,345; new AUDUSD + USDCAD: 1,952,827).

### EURUSD (last close 1.09498; Yahoo daily close 27 Nov 2026: 1.0967)

| File | Rows | First (UTC) | Last (UTC) |
|---|---|---|---|
| EURUSD_M1.csv | 200,000 | 2026-05-18 00:59:00 | 2026-11-27 13:59:00 |
| EURUSD_M5.csv | 200,000 | 2024-03-26 15:15:00 | 2026-11-27 13:55:00 |
| EURUSD_M15.csv | 200,000 | 2018-11-20 09:00:00 | 2026-11-27 13:45:00 |
| EURUSD_M30.csv | 200,000 | 2010-11-15 17:30:00 | 2026-11-27 13:30:00 |
| EURUSD_H1.csv | 100,007 | 2010-11-15 17:00:00 | 2026-11-27 13:00:00 |
| EURUSD_H2.csv | 50,551 | 2010-11-15 16:00:00 | 2026-11-27 12:00:00 |
| EURUSD_H4.csv | 25,850 | 2010-11-15 16:00:00 | 2026-11-27 12:00:00 |

### GBPUSD (last close 1.31198; Yahoo daily close 27 Nov 2026: 1.3135)

| File | Rows | First (UTC) | Last (UTC) |
|---|---|---|---|
| GBPUSD_M1.csv | 200,000 | 2026-05-17 23:51:00 | 2026-11-27 13:59:00 |
| GBPUSD_M5.csv | 200,000 | 2024-03-26 12:15:00 | 2026-11-27 13:55:00 |
| GBPUSD_M15.csv | 200,000 | 2018-11-20 02:00:00 | 2026-11-27 13:45:00 |
| GBPUSD_M30.csv | 200,000 | 2010-11-15 04:30:00 | 2026-11-27 13:30:00 |
| GBPUSD_H1.csv | 100,006 | 2010-11-15 04:00:00 | 2026-11-27 13:00:00 |
| GBPUSD_H2.csv | 50,551 | 2010-11-15 04:00:00 | 2026-11-27 12:00:00 |
| GBPUSD_H4.csv | 25,850 | 2010-11-15 04:00:00 | 2026-11-27 12:00:00 |

### USDJPY (last close 159.557; Yahoo daily close 27 Nov 2026: 159.48)

| File | Rows | First (UTC) | Last (UTC) |
|---|---|---|---|
| USDJPY_M1.csv | 200,000 | 2026-05-18 03:19:00 | 2026-11-27 13:59:00 |
| USDJPY_M5.csv | 200,000 | 2024-03-26 15:55:00 | 2026-11-27 13:55:00 |
| USDJPY_M15.csv | 200,000 | 2018-11-20 09:15:00 | 2026-11-27 13:45:00 |
| USDJPY_M30.csv | 200,000 | 2010-11-12 19:00:00 | 2026-11-27 13:30:00 |
| USDJPY_H1.csv | 100,007 | 2010-11-12 19:00:00 | 2026-11-27 13:00:00 |
| USDJPY_H2.csv | 50,558 | 2010-11-12 18:00:00 | 2026-11-27 12:00:00 |
| USDJPY_H4.csv | 25,854 | 2010-11-12 16:00:00 | 2026-11-27 12:00:00 |

### AUDUSD (last close 0.66598; Yahoo daily close 27 Nov 2026: 0.66458)

| File | Rows | First (UTC) | Last (UTC) |
|---|---|---|---|
| AUDUSD_M1.csv | 200,000 | 2026-05-15 20:09:00 | 2026-11-27 13:59:00 |
| AUDUSD_M5.csv | 200,000 | 2024-03-26 11:50:00 | 2026-11-27 13:55:00 |
| AUDUSD_M15.csv | 200,000 | 2018-11-20 06:45:00 | 2026-11-27 13:45:00 |
| AUDUSD_M30.csv | 200,000 | 2010-11-12 12:30:00 | 2026-11-27 13:30:00 |
| AUDUSD_H1.csv | 100,009 | 2010-11-12 12:00:00 | 2026-11-27 13:00:00 |
| AUDUSD_H2.csv | 50,552 | 2010-11-12 12:00:00 | 2026-11-27 12:00:00 |
| AUDUSD_H4.csv | 25,854 | 2010-11-12 12:00:00 | 2026-11-27 12:00:00 |

### USDCAD (last close 1.42407; Yahoo daily close 27 Nov 2026: 1.42517)

| File | Rows | First (UTC) | Last (UTC) |
|---|---|---|---|
| USDCAD_M1.csv | 200,000 | 2026-05-15 17:50:00 | 2026-11-27 13:59:00 |
| USDCAD_M5.csv | 200,000 | 2024-03-26 13:10:00 | 2026-11-27 13:55:00 |
| USDCAD_M15.csv | 200,000 | 2018-11-20 02:15:00 | 2026-11-27 13:45:00 |
| USDCAD_M30.csv | 200,000 | 2010-11-15 03:30:00 | 2026-11-27 13:30:00 |
| USDCAD_H1.csv | 100,009 | 2010-11-15 03:00:00 | 2026-11-27 13:00:00 |
| USDCAD_H2.csv | 50,552 | 2010-11-15 02:00:00 | 2026-11-27 12:00:00 |
| USDCAD_H4.csv | 25,851 | 2010-11-15 00:00:00 | 2026-11-27 12:00:00 |

### XAUUSD — spot gold (last close 3643.935; COMEX gold futures GC=F daily close 27 Nov 2026: 3705.80)

| File | Rows | First (UTC) | Last (UTC) |
|---|---|---|---|
| XAUUSD_M1.csv | 200,000 | 2026-05-07 22:59:00 | 2026-11-27 13:59:00 |
| XAUUSD_M5.csv | 200,000 | 2024-02-04 23:35:00 | 2026-11-27 13:55:00 |
| XAUUSD_M15.csv | 200,000 | 2018-06-13 20:45:00 | 2026-11-27 13:45:00 |
| XAUUSD_M30.csv | 200,000 | 2010-02-16 20:30:00 | 2026-11-27 13:30:00 |
| XAUUSD_H1.csv | 100,352 | 2010-02-16 20:00:00 | 2026-11-27 13:00:00 |
| XAUUSD_H2.csv | 51,898 | 2010-02-16 20:00:00 | 2026-11-27 12:00:00 |
| XAUUSD_H4.csv | 26,861 | 2010-02-16 20:00:00 | 2026-11-27 12:00:00 |

## H1 / H2 / H4 — aggregated, not native

- ForexSB has **no direct H1/H2/H4 files**. They were built here from the M30 file: H1 = 60 min (2× M30), H2 = 120 min (4× M30), H4 = 240 min (8× M30).
- Buckets aligned to **UTC midnight**; open = first M30 open, high = max high, low = min low, close = last M30 close, volume = sum.
- **H2 is NOT a native ForexSB period** — it is custom-aggregated in this folder.
- The very first H1/H2/H4 bucket can be partial (the first M30 bar falls mid-bucket, e.g. EURUSD H1 starts 17:00 but its first M30 bar is 17:30).
- Aggregation was independently re-checked: re-aggregating M30 from the CSVs reproduces EURUSD and XAUUSD H1/H2/H4 exactly, row for row — and the same check passed for AUDUSD and USDCAD (all 6 H1/H2/H4 files exact).

## Caveats

- **Gold spot vs futures:** XAUUSD spot last close 3643.935 vs COMEX futures (GC=F) daily close 3705.80 on 27 Nov 2026 — a ~62 gap. Different instruments (spot vs futures) and different close times; do not mix the two series.
- **XAUUSD M1 range:** closes run 3430.815 – 4772.675 over May–Nov 2026 (first bar 4685.358 on 7 May 2026) — gold fell sharply across that window in this data. **Cross-checked Sat 28 Nov 2026 against Yahoo GC=F futures (`~/workspace/forex-gold/gold_futures_GC_F.csv`): May max close 4730.70 / max high 4783.40 vs ForexSB spot May max close 4772.68 (M1) / 4767.22 (H4) — agreement within ~1%, so the May level is real, not a ForexSB error. Fall: spot 4685 → 3643.94 by 27 Nov (-22.2%); futures Jan peak close 5318.40 (29 Jan 2026) → 3705.80 (-30.3%). Spot-vs-futures gap on 27 Nov (~62) is the usual instrument/timing difference — do not mix the two series.**
- **Last bar 27 Nov 2026 may be partial** (download ran mid-session, last M1 bar 13:59 UTC).
- **No failures:** all 42 files downloaded, parsed and verified — 0 failed, no retries needed beyond the script's built-in retry. The AUDUSD/USDCAD run (14 files) also finished 14/14 OK.
- Yahoo daily files in `~/workspace/forex-gold/*.csv` were not touched.
