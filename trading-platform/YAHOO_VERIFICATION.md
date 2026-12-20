# Yahoo Finance verification of canonical chart D1 data — 2026-12-13

**Verdict: no real errors found in canonical D1 data. No data changed, standalone not rebuilt.** Every large deviation traced to a Yahoo-side convention or bad/stale tick (details below). Forex matches Yahoo to a median 0.006–0.020% once Yahoo's FX close convention is aligned correctly; crypto (Binance USDT vs Yahoo composite USD) median 0.054–0.088%; XAUUSD spot vs GC=F futures behaves exactly as a spot–futures basis should.

## Methodology

- Canonical: `validate_data.load_canonical(sym,'D1')` (primary CSV + all `data/*_D1_refresh_*.csv` merged keep-last + XAUUSD hole patch), UTC bar-open date. Canonical ranges at run time: EURUSD 1980-12-26..2026-12-11 (12114); GBPUSD 1994-04-26..2026-12-11 (8709); USDJPY 1987-11-13..2026-12-11 (10369); AUDUSD 1994-04-11..2026-12-11 (8723); USDCAD 1994-04-12..2026-12-11 (8702); BTC 2017-08-17..2026-12-12 (3405); ETH 2017-08-17..2026-12-12 (3405); SOL 2020-08-11..2026-12-12 (2315); XAUUSD 2004-06-11..2026-12-11 (5833).
- Yahoo: `query1.finance.yahoo.com/v8/finance/chart/{sym}?period1=0&period2=1797206400&interval=1d`, sequential with 2 s delays, no 429 encountered. `range=max` was tried first and returns monthly bars despite `interval=1d`, so explicit period1/period2 was used to get true daily bars back to each symbol's first Yahoo date. Symbols: EURUSD=X, GBPUSD=X, USDJPY=X, AUDUSD=X, USDCAD=X, BTC-USD, ETH-USD, SOL-USD, GC=F. **XAUUSD=X returned HTTP 404 ("No data found, symbol may be delisted")** — Yahoo serves no spot-gold FX symbol here, so gold is GC=F futures only. Raw CSVs + `fetch_yahoo.py` + `compare_yahoo.py` + `comparison.json`/`extra.json`/`fetch_meta.json` in `phase4_yahoo/`.
- Yahoo rows fetched (before dropping null-close and partial current bars): EURUSD=X 6010 (2003-12-01..), GBPUSD=X 6011, USDJPY=X 7858 (1996-10-30..), AUDUSD=X 5370 (2006-05-16..), USDCAD=X 6064, BTC-USD 4471 (2014-09-17..), ETH-USD 3322 (2017-11-09..), SOL-USD 2439 (2020-04-10..), GC=F 6680 (2000-08-30..), all to 2026-12-11/13. Partial bars excluded from stats: forex/gold after Fri 2026-12-11 (Yahoo already shows partial Sun 2026-12-13 bars for AUDUSD/USDCAD/GBPUSD), crypto 2026-12-13 (today, incomplete).
- Yahoo bar date = exchange-local date of its timestamp (Europe/London for FX, America/New_York for GC=F, UTC for crypto). Diff % = (canonical close − Yahoo close)/Yahoo close × 100. Return correlation = Pearson on daily % returns computed on the common-date close series in each source.
- **Yahoo is a reference, not ground truth.** Yahoo FX is an indicative composite (no single traded price exists for spot FX); Yahoo crypto is a multi-exchange composite in USD vs our Binance USDT; GC=F is COMEX futures, not spot.

## The day-boundary finding (read before the tables)

Naive same-date forex comparison looks broken: 2021+ median |diff| 0.22–0.38%, daily-return correlation ≈ 0. That is a Yahoo convention, not our error. In the modern era Yahoo's FX daily **close ≈ its open** (2021+: open==close exactly on 62% of EURUSD/USDJPY/USDCAD bars, 47% AUDUSD; median |close−open| ≤0.008% for all five) — i.e. Yahoo's FX "close" is effectively the price at the **start** of the labelled day (around the prior 17:00 New York roll / London midnight), while its high/low cover the labelled day's session. Our canonical D1 close is end-of-UTC-day. So the like-for-like comparison is **canonical close on day D vs Yahoo close on day D+1** ("aligned" below). Aligned, forex median |diff| falls to 0.006–0.020% (2021+) and return correlation rises to 0.990–0.994; for 2023+ (pure ForexSB-UTC canonical segment) median |diff| is 0.004–0.015% and return correlation 0.999. Same-date high/low (which do cover the labelled session) also match: 2021+ median |diff| 0.007–0.020% (high) and 0.011–0.029% (low), p95 ≈0.19–0.31% — the p95 tail is session-boundary (UTC vs NY-roll) placement of extremes, expected.

Era note: before ~2011 Yahoo FX close behaved like a normal end-of-day close (same-date median |diff| 0.03–0.09% in 2004–09, return corr 0.67–0.98), and the start-of-day convention phases in during 2010–2011 (EURUSD same-date median |diff|: 2009 0.048%, 2010 0.084%, 2011 0.446%; aligned: 0.464%, 0.219%, 0.047%). Canonical forex source is unchanged Kaggle MT5 across that break, so the change is Yahoo-side. Aligned all-history forex stats are therefore dragged by the pre-2011 era (median |diff| 0.042–0.092%, max 3.7–8.9% in Oct 2008–Jan 2009 crisis bars); the 2021+ and 2023+ windows are the meaningful verification. Pre-2023 canonical forex (Kaggle MT5, broker-server day) aligned median |diff| is 0.063–0.135% vs 0.004–0.015% for the 2023+ ForexSB-UTC segment — consistent with a few-hours day-boundary offset in the Kaggle segment, not wrong prices.

Weekends/holidays: canonical forex/gold D1 has Sunday-evening stub bars (EURUSD 2021+: 203 Sundays, no Saturdays) that Yahoo lacks — that accounts for nearly all of the ~224–252 canonical-only dates per FX pair in the Yahoo window; Yahoo-only dates are ~23–29 per pair over the full history (e.g. EURUSD 2021-01-01). Crypto has zero canonical-only/Yahoo-only dates in overlap (both UTC, 7-day). Gold canonical-only 195 (Sunday stubs), Yahoo-only 18.

## Per-symbol numbers — 2021-01-01 to 2026-12-11/12 (primary verification window)

| Symbol | n overlap | median diff % | median \|diff\| % | mean diff % | p95 \|diff\| % | max \|diff\| % (canonical date) | corr closes | corr daily % returns |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| EURUSD (aligned*) | 1438 | -0.0072 | 0.0091 | -0.0164 | 0.0908 | 0.331 (2022-10-05) | 0.999971 | 0.9937 |
| GBPUSD (aligned*) | 1437 | -0.0099 | 0.0116 | -0.0194 | 0.1070 | 0.848 (2022-09-26) | 0.999951 | 0.9912 |
| USDJPY (aligned*) | 1438 | +0.0007 | 0.0095 | -0.0064 | 0.1389 | 0.547 (2022-11-10) | 0.999989 | 0.9909 |
| AUDUSD (aligned*) | 1438 | -0.0154 | 0.0195 | -0.0274 | 0.1720 | 0.420 (2022-06-23) | 0.999928 | 0.9897 |
| USDCAD (aligned*) | 1438 | +0.0000 | 0.0059 | -0.0045 | 0.0850 | 0.333 (2022-07-13) | 0.999967 | 0.9924 |
| BTC | 2172 | -0.0096 | 0.0544 | -0.0142 | 0.2473 | 3.713 (2021-12-14) | 0.999995 | 0.9977 |
| ETH | 2172 | -0.0066 | 0.0584 | -0.0089 | 0.2891 | 5.851 (2021-11-25) | 0.999966 | 0.9975 |
| SOL | 2172 | -0.0052 | 0.0882 | -0.0096 | 0.3933 | 5.164 (2021-12-14) | 0.999988 | 0.9974 |
| XAUUSD | 1496 | -0.2768 | 0.3591 | -0.3785 | 1.4611 | 3.280 (2026-03-24) | 0.999815 | 0.8810 |

\* Forex aligned: canonical close D vs Yahoo close D+1 (see above). Crypto/gold same-date. XAUUSD row is spot (canonical) vs GC=F futures (Yahoo) — a basis, not an error metric.

## Per-symbol numbers — full overlap & 2023+

| Symbol | full n | full median \|diff\| % | full corr ret | 2023+ n | 2023+ median \|diff\| % | 2023+ p95 \|diff\| % | 2023+ corr ret | naive same-date 2021+ median \|diff\| % / corr ret |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| EURUSD (aligned) | 4965 | 0.0448 | 0.5879 | 1022 | 0.0064 | 0.0294 | 0.9991 | 0.2596 / 0.0129 |
| GBPUSD (aligned) | 4972 | 0.0450 | 0.6889 | 1021 | 0.0087 | 0.0250 | 0.9994 | 0.2841 / 0.0244 |
| USDJPY (aligned) | 6429 | 0.0917 | 0.4877 | 1022 | 0.0057 | 0.0305 | 0.9987 | 0.2941 / 0.0210 |
| AUDUSD (aligned) | 4466 | 0.0616 | 0.5897 | 1022 | 0.0145 | 0.0505 | 0.9987 | 0.3751 / -0.0353 |
| USDCAD (aligned) | 5020 | 0.0421 | 0.5551 | 1022 | 0.0036 | 0.0188 | 0.9992 | 0.2179 / -0.0004 |
| BTC | 3405 | 0.0887 | 0.9910 | 1442 | 0.0435 | 0.1652 | 0.9994 | — (same-date is correct) |
| ETH | 3321 | 0.0938 | 0.9936 | 1442 | 0.0469 | 0.1778 | 0.9996 | — (same-date is correct) |
| SOL | 2315 | 0.0911 | 0.9975 | 1442 | 0.0717 | 0.2659 | 0.9992 | — (same-date is correct) |
| XAUUSD | 5638 | 0.1814 | 0.8876 | 993 | 0.5181 | 1.6210 | 0.8739 | — (same-date is correct) |

## Largest deviations — all traced to Yahoo, none to canonical

- **AUDUSD high 2022-10-10:** Yahoo high 0.7365 vs canonical 0.63796 (+13.4% same-date high diff); Yahoo's own open/close/low that day are ~0.628–0.637. Yahoo bad tick.
- **USDJPY low / GBPUSD high 2024-12-25 (Christmas):** Yahoo low 146.202 vs canonical 156.929; Yahoo GBPUSD high 1.281306 vs canonical 1.25559. Holiday bad ticks on Yahoo; canonical ranges are normal thin-holiday ranges.
- **Crypto stale Yahoo closes:** BTC 2021-12-14 canonical close 48343.28 vs Yahoo 46612.63 (+3.71%), ETH 2021-11-25 4524.85 vs 4274.74 (+5.85%), SOL 2021-12-14 161.26 vs 153.34 (+5.16%). In each case Yahoo's high/low and next-day open agree with canonical — Yahoo's close that day is stale (≈ its open), canonical (Binance) is right. Same pattern drives most >1% crypto diffs, concentrated in 2021 (BTC 4, ETH 9, SOL 13 days >1% since 2021, nearly all 2021). Full-history crypto max is 2017-12-23 (BTC +9.52%, ETH +10.99%), the illiquid early-composite era.
- **Forex aligned max 2021+** is only 0.33–0.85% (GBPUSD 2022-09-26, the mini-budget crash day; USDJPY 2022-11-10 US CPI day) — intraday-boundary placement on violent days, not errors.
- **Gold max 2021+** +3.28% on 2026-03-24 (spot close 4546.375 vs GC=F settle 4402.00; next day GC=F 4552.30 vs spot 4497.875) — futures settlement (~13:30 NY) vs UTC-midnight spot close on a ±3% whipsaw day, plus basis. Not an error.

## Gold: spot vs GC=F basis

Same-date median basis (spot − futures) by year: 2015–19 ≈ +0.04…+0.06% (spot marginally above the Yahoo GC=F continuous settle), 2020 −0.16%, 2021 −0.04%, 2022 −0.15%, 2023 −0.50% (median −$9.76), 2024 −0.51% (−$12.24), 2025 −0.46% (−$14.71), 2026 −0.38% (−$16.96). The widening negative basis from 2023 is the expected futures contango/carry at higher rates and higher gold price, compounded by settlement-time vs UTC-close timing (daily-return corr 0.87–0.89, close corr 0.9998+). Levels must never be spliced — consistent with the existing spot-only rule. XAUUSD=X does not exist on Yahoo (404), so no direct spot cross-check is available from Yahoo; the GC=F comparison verifies shape/moves, and spot levels rest on the ForexSB/Kaggle splice already cross-checked in spot-max (median −0.003%).

## Spot-check candles (canonical OHLC vs Yahoo OHLC, same labelled date)

Forex reminder: Yahoo open≈close=start-of-day price, so Yahoo close should be compared with canonical **previous** day close / same-day open; high/low compare same-date. Crypto/gold compare directly (gold = futures, expect basis).

### EURUSD

| Date | Source | Open | High | Low | Close |
|---|---|---:|---:|---:|---:|
| 2026-12-09 (recent) | canonical | 1.08650 | 1.08976 | 1.08137 | 1.08898 |
| 2026-12-09 (recent) | Yahoo | 1.08652 | 1.08944 | 1.08520 | 1.08660 |
| 2023-06-15 (mid) | canonical | 1.08427 | 1.09525 | 1.08036 | 1.09455 |
| 2023-06-15 (mid) | Yahoo | 1.08430 | 1.09385 | 1.08043 | 1.08430 |
| 2015-06-15 (old) | canonical | 1.12163 | 1.12938 | 1.11884 | 1.12820 |
| 2015-06-15 (old) | Yahoo | 1.12179 | 1.12581 | 1.11915 | 1.12199 |

### GBPUSD

| Date | Source | Open | High | Low | Close |
|---|---|---:|---:|---:|---:|
| 2026-12-09 (recent) | canonical | 1.30154 | 1.30626 | 1.29709 | 1.30488 |
| 2026-12-09 (recent) | Yahoo | 1.30142 | 1.30617 | 1.30019 | 1.30164 |
| 2023-06-15 (mid) | canonical | 1.26706 | 1.27901 | 1.26292 | 1.27844 |
| 2023-06-15 (mid) | Yahoo | 1.26715 | 1.27654 | 1.26310 | 1.26709 |
| 2015-06-15 (old) | canonical | 1.55470 | 1.56132 | 1.54866 | 1.56000 |
| 2015-06-15 (old) | Yahoo | 1.55611 | 1.55666 | 1.54895 | 1.55615 |

### USDJPY

| Date | Source | Open | High | Low | Close |
|---|---|---:|---:|---:|---:|
| 2026-12-09 (recent) | canonical | 160.740 | 161.680 | 160.733 | 161.091 |
| 2026-12-09 (recent) | Yahoo | 160.780 | 161.313 | 160.751 | 160.734 |
| 2023-06-15 (mid) | canonical | 139.968 | 141.503 | 139.940 | 140.265 |
| 2023-06-15 (mid) | Yahoo | 139.977 | 141.476 | 139.960 | 139.977 |
| 2015-06-15 (old) | canonical | 123.136 | 123.653 | 123.136 | 123.404 |
| 2015-06-15 (old) | Yahoo | 123.345 | 123.647 | 123.302 | 123.290 |

### AUDUSD

| Date | Source | Open | High | Low | Close |
|---|---|---:|---:|---:|---:|
| 2026-12-09 (recent) | canonical | 0.65764 | 0.66119 | 0.65500 | 0.65982 |
| 2026-12-09 (recent) | Yahoo | 0.65761 | 0.66130 | 0.65738 | 0.65770 |
| 2023-06-15 (mid) | canonical | 0.67959 | 0.68923 | 0.67649 | 0.68790 |
| 2023-06-15 (mid) | Yahoo | 0.67969 | 0.68738 | 0.67691 | 0.67969 |
| 2015-06-15 (old) | canonical | 0.77388 | 0.77764 | 0.77034 | 0.77647 |
| 2015-06-15 (old) | Yahoo | 0.77268 | 0.77773 | 0.77059 | 0.77304 |

### USDCAD

| Date | Source | Open | High | Low | Close |
|---|---|---:|---:|---:|---:|
| 2026-12-09 (recent) | canonical | 1.42473 | 1.43539 | 1.42143 | 1.42904 |
| 2026-12-09 (recent) | Yahoo | 1.42489 | 1.43058 | 1.42155 | 1.42473 |
| 2023-06-15 (mid) | canonical | 1.33270 | 1.33541 | 1.32094 | 1.32228 |
| 2023-06-15 (mid) | Yahoo | 1.33264 | 1.33539 | 1.32283 | 1.33264 |
| 2015-06-15 (old) | canonical | 1.23059 | 1.23599 | 1.22964 | 1.23225 |
| 2015-06-15 (old) | Yahoo | 1.23140 | 1.23582 | 1.23120 | 1.23147 |

### BTC

| Date | Source | Open | High | Low | Close |
|---|---|---:|---:|---:|---:|
| 2026-12-09 (recent) | canonical | 47,328.09 | 51,100.24 | 46,830.64 | 50,433.05 |
| 2026-12-09 (recent) | Yahoo | 47,297.52 | 51,023.45 | 46,805.16 | 50,420.13 |
| 2023-06-15 (mid) | canonical | 25,128.60 | 25,759.01 | 24,800.00 | 25,598.49 |
| 2023-06-15 (mid) | Yahoo | 25,121.67 | 25,735.31 | 24,797.17 | 25,576.39 |
| 2021-06-15 (old) | canonical | 40,516.28 | 41,330.00 | 39,506.40 | 40,144.04 |
| 2021-06-15 (old) | Yahoo | 40,427.17 | 41,295.27 | 39,609.47 | 40,406.27 |

### ETH

| Date | Source | Open | High | Low | Close |
|---|---|---:|---:|---:|---:|
| 2026-12-09 (recent) | canonical | 1,429.18 | 1,541.74 | 1,402.65 | 1,510.15 |
| 2026-12-09 (recent) | Yahoo | 1,428.83 | 1,539.90 | 1,402.73 | 1,509.61 |
| 2023-06-15 (mid) | canonical | 1,650.95 | 1,680.91 | 1,626.01 | 1,666.96 |
| 2023-06-15 (mid) | Yahoo | 1,650.50 | 1,676.41 | 1,624.14 | 1,665.52 |
| 2021-06-15 (old) | canonical | 2,580.58 | 2,640.00 | 2,507.70 | 2,543.54 |
| 2021-06-15 (old) | Yahoo | 2,587.76 | 2,639.23 | 2,515.15 | 2,610.94 |

### SOL

| Date | Source | Open | High | Low | Close |
|---|---|---:|---:|---:|---:|
| 2026-12-09 (recent) | canonical | 59.710 | 63.270 | 58.880 | 62.360 |
| 2026-12-09 (recent) | Yahoo | 59.650 | 63.203 | 58.895 | 62.384 |
| 2023-06-15 (mid) | canonical | 14.490 | 15.080 | 14.180 | 14.770 |
| 2023-06-15 (mid) | Yahoo | 14.486 | 15.010 | 14.214 | 14.759 |
| 2021-06-15 (old) | canonical | 39.700 | 41.741 | 39.154 | 39.536 |
| 2021-06-15 (old) | Yahoo | 40.536 | 41.759 | 39.436 | 41.154 |

### XAUUSD vs GC=F

| Date | Source | Open | High | Low | Close |
|---|---|---:|---:|---:|---:|
| 2026-12-09 (recent) | canonical | 3,752.46 | 3,854.09 | 3,717.70 | 3,823.05 |
| 2026-12-09 (recent) | Yahoo | 3,784.10 | 3,881.20 | 3,740.00 | 3,801.80 |
| 2023-06-15 (mid) | canonical | 1,942.55 | 1,960.26 | 1,924.70 | 1,957.96 |
| 2023-06-15 (mid) | Yahoo | 1,955.70 | 1,972.80 | 1,936.10 | 1,970.70 |
| 2015-06-15 (old) | canonical | 1,182.17 | 1,190.37 | 1,172.73 | 1,186.11 |
| 2015-06-15 (old) | Yahoo | 1,179.90 | 1,188.50 | 1,172.70 | 1,185.30 |

## Verdict per symbol

- **EURUSD:** Correct. Aligned median |diff| 0.0091% (2021+), 0.0064% (2023+), return corr 0.999 (2023+).
- **GBPUSD:** Correct. Aligned 0.0116% / 0.0087%, return corr 0.999 (2023+); worst aligned day is the 2022-09-26 crash, boundary effect.
- **USDJPY:** Correct. Aligned 0.0095% / 0.0057%, return corr 0.999 (2023+). Yahoo Christmas-2024 low is a bad tick.
- **AUDUSD:** Correct. Aligned 0.0195% / 0.0145% (widest of the five, still ~2 bp), return corr 0.999 (2023+). Yahoo 2022-10-10 high is a bad tick.
- **USDCAD:** Correct. Aligned 0.0059% / 0.0036% (tightest), return corr 0.999 (2023+).
- **BTC:** Correct. Same-date UTC median |diff| 0.0544% (2021+), 0.0435% (2023+), return corr 0.9977/0.9994; residual is Binance-USDT vs Yahoo-composite-USD. Yahoo stale closes in 2021 explain the tail.
- **ETH:** Correct. Median |diff| 0.0584% / 0.0469%, return corr 0.9975/0.9996; same Yahoo-stale-close tail (2021-11-25).
- **SOL:** Correct. Median |diff| 0.0882% / 0.0717%, return corr 0.9974/0.9992; widest crypto gap, consistent with thinner composite vs Binance.
- **XAUUSD:** Correct as spot. Vs GC=F futures: close corr 0.9998, return corr 0.88, median basis −0.28% (2021+) widening to ≈−0.4…−0.5% in 2023–26 — expected contango + settlement timing. No Yahoo spot symbol exists to check levels directly (XAUUSD=X 404).

No canonical rows were changed; `platform/standalone.html` was not rebuilt. Paper tracker untouched. Caveats: Yahoo FX/crypto are indicative composites, not traded prices; pre-2011 Yahoo FX and pre-2023 canonical Kaggle segments carry day-boundary offsets of a few hours (levels right, daily attribution shifted); this verifies D1 closes/OHLC against an independent source, not tick-level correctness of intraday timeframes.
