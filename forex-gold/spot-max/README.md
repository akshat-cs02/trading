# Gold SPOT maximum history — spot-max/

Built 2 Dec 2026. **Spot only — no futures data anywhere in this folder.**
(GC=F futures in ../gold_futures_GC_F.csv was NOT used.)

## Files

| File | Source | Range | Rows | TZ |
|---|---|---|---|---|
| XAUUSD_D1_long.csv | Kaggle MT4 M1 aggregated to D1, spliced with ForexSB H1-aggregated D1 after 2026-02-27 | 2004-06-11 → 2026-12-02 | 5,795 | MT4 server (naive) / UTC |
| XAUUSD_W1_from_D1.csv | Weekly (W-FRI) aggregation of XAUUSD_D1_long, incomplete final week dropped | 2004-06-11 → 2026-11-27 | 1,169 | as D1 |
| kaggle_XAUUSD_M1_2004_2026.zip | Kaggle dataset novandraanugrah/xauusd-gold-price-historical-data-2004present (MetaTrader 4 XAUUSD M1) | 2004-06-11 07:18 → 2026-02-27 05:41 | 6,822,714 M1 bars in zip | broker server, not stated |
| kaggle_XAUUSD_H1.csv | Aggregated from Kaggle M1 | 2004-06-11 → 2026-02-27 | 125,793 | broker server |
| kaggle_XAUUSD_D1.csv | Aggregated from Kaggle M1 | 2004-06-11 → 2026-02-27 | 5,558 | broker server |
| forexsb_XAUUSD_D1_from_H1.csv | Daily aggregation of merged ForexSB H1 | 2010-02-16 → 2026-12-02 | ~4,300 | UTC |
| XAUUSD_H1_merged.csv | ForexSB/Dukascopy union: 27 Nov download + 2 Dec refresh | 2010-02-16 20:00 → 2026-12-02 13:00 UTC, last close 3659.985 | 100,419 | UTC |
| XAUUSD_H4_merged.csv | same union | 2010-02-16 → 2026-12-02 | 26,879 | UTC |
| XAUUSD_H2_merged.csv | same union | 2010-02-16 → 2026-12-02 | 51,933 | UTC |
| XAUUSD_M30_merged.csv | same union | 2010-02-16 → 2026-12-02 | 200,134 | UTC |
| XAUUSD_M15_merged.csv | same union | 2018-06-13 → 2026-12-02 | 200,267 | UTC |
| XAUUSD_M5_merged.csv | same union | 2024-02-04 → 2026-12-02 | 200,801 | UTC |
| XAUUSD_M1_merged.csv | same union | 2026-05-07 → 2026-12-02 | 204,005 | UTC |
| XAUUSD_*.csv (no _merged) | Fresh ForexSB refresh 2 Dec 2026 (download_forexsb_xauusd.py) | ends 2026-12-02 13:59 UTC | 200k cap each | UTC |
| results.csv | Strategy backtest metrics (strategies.py) | IS/OOS/walk-forward windows | 294 rows, 42 strategies incl. 2 benchmarks | — |
| crosscheck.txt | Overlap comparisons (below) | — | — | — |

Original ../forexsb/ files (27 Nov) were NOT overwritten; the refresh went
into this folder and the union merge keeps the earliest start (the 200k-bar
cap shifts the start forward on each refresh — e.g. fresh M30 starts
2010-02-19, merged keeps 2010-02-16).

## Sources tried for longer daily history (2 Dec 2026)
- **Stooq** xauusd daily CSV: blocked by JS proof-of-work bot check
  ("challenge invalid: ip mismatch" on verify POST). No data obtained.
- **FRED** LBMA series GOLDAMGBD228NLBM / GOLDPMGBD228NLBM: fredgraph.csv
  timed out repeatedly from this VM. No data obtained.
- **LBMA** prices.lbma.org.uk JSON: HTTP 403. No data obtained.
- **Dukascopy** jetta API (via dukascopy-node 1.51.1): HTTP 403 for
  day/hour candles (1999/2005/2003/2008 probes). Old datafeed .bi5 tick
  files: intermittent — 2010-01-04 12h tick file returned 200 (17,658 B)
  and 2010-02-16 20h returned 200, proving Dukascopy XAUUSD ticks exist
  BEFORE the ForexSB 2010-02-16 start; 2005/2009/2026 probes timed out,
  so the true Dukascopy start could not be verified from this VM
  (a third-party page claims ticks from 2003-05-05 and daily candles from
  1999-06-03 — unverified here).
- **Kaggle MT4 XAUUSD M1 (2004-06-11 →)**: downloaded successfully,
  anonymous API. This is the longest spot series actually obtained and
  also covers pre-2010 intraday (broker feed, timezone unstated).

## Cross-checks
```
XAUUSD_M1_merged.csv: 204005 rows 2026-05-07 22:59:00 -> 2026-12-02 13:59:00 last close 3659.985
XAUUSD_M5_merged.csv: 200801 rows 2024-02-04 23:35:00 -> 2026-12-02 13:55:00 last close 3659.985
XAUUSD_M15_merged.csv: 200267 rows 2018-06-13 20:45:00 -> 2026-12-02 13:45:00 last close 3659.985
XAUUSD_M30_merged.csv: 200134 rows 2010-02-16 20:30:00 -> 2026-12-02 13:30:00 last close 3659.985
XAUUSD_H1_merged.csv: 100419 rows 2010-02-16 20:00:00 -> 2026-12-02 13:00:00 last close 3659.985
XAUUSD_H2_merged.csv: 51933 rows 2010-02-16 20:00:00 -> 2026-12-02 12:00:00 last close 3659.985
XAUUSD_H4_merged.csv: 26879 rows 2010-02-16 20:00:00 -> 2026-12-02 12:00:00 last close 3659.985
Kaggle M1: 6822714 rows 2004-06-11 07:18:00 -> 2026-02-27 05:41:00 first close 384.0 last close 5192.795
kaggle_XAUUSD_H1.csv: 125793 rows 2004-06-11 07:00:00 -> 2026-02-27 05:00:00
kaggle_XAUUSD_D1.csv: 5558 rows 2004-06-11 00:00:00 -> 2026-02-27 00:00:00
XAUUSD_D1_long.csv: 5795 rows 2004-06-11 00:00:00 -> 2026-12-02 00:00:00 (Kaggle to 2026-02-27, then ForexSB)

CROSS-CHECKS:
Daily close Kaggle(MT4) vs ForexSB(H1-agg UTC), 4102 days 2010-03..2026-02: median diff -0.003%, mean -0.014%, p5 -0.217%, p95 +0.165%, max|diff| 2.423%
  (forexsb shifted -1d: median -0.072%, mean|diff| 0.710%)
  (forexsb shifted +1d: median +0.022%, mean|diff| 0.696%)
  same-day mean|diff| 0.090%
H1 close Kaggle vs ForexSB 2020, 5556 matched hours: median diff -0.013%, mean|diff| 0.254%
anchor 2004-06-11: D1 close 384.10
anchor 2010-02-16: D1 close 1118.94
anchor 2020-08-06: D1 close 2063.25
anchor 2026-01-29: D1 close 5377.59
anchor 2026-02-27: D1 close 5192.80
last ForexSB H1 close 3659.985 at 2026-12-02 13:00:00 UTC

```
Daily Kaggle vs ForexSB closes agree to median -0.003% (mean |diff| 0.09%)
over 4,102 overlapping days — the MT4 daily series is consistent with
Dukascopy spot. H1 alignment is worse (mean |diff| 0.25% in 2020),
consistent with a broker-server timezone offset, so Kaggle H1 is kept for
reference/pre-2010 context but H1 strategies use ForexSB UTC data.

## Quirks
- Kaggle D1 includes some weekend/partial bars (MT4 server days).
- ForexSB volume is a tick-count proxy, not traded volume.
- XAUUSD_D1_long splice at 2026-02-27/28 (Kaggle → ForexSB); overlap diff
  is ~0.09% typical, so the splice jump is negligible vs daily moves.
- Last spot close here: 3659.985 (2 Dec 2026 13:00 UTC H1). Futures GC=F
  (3705.80 on 27 Nov) is a different series — never mix.
