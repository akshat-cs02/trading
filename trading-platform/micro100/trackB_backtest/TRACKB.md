# Track B — micro-account ($100, fixed 0.01 lot) intraday backtests

**Headline verdict: the $5–6/week target is NOT reached by any ~1-trade/day
config.** Best OOS combined first-1/day config averages **$1.78/week**
(gold_ny_mom_h1_atr1.5_rr2), and it *ruined in-sample* with gold ATR risk of $9 median /
up to $151 per trade — not a usable $100-account config. The best config that
was also IS-positive, **or_london_m15_fix30_rr3**, averages
**$1.10/week OOS** (29.3% of weeks >= +$5,
median week $0.19, worst week $-15.00,
max DD $91.27 on $100 start). Only trading ~4.4x/day across all
symbols (combined_all_max3, asian_h1_atr1.5_rr2) approaches the target at
$4.69/week OOS — with IS ruin, worst day -$135 and max DD $509. That is not
the ~1/day intraday frame and not survivable sizing. **Demo/paper only;
nothing here is proven. All P&L is gross — charges/swap NOT calculated
(user instruction), so real results would be worse.**

## Setup / conventions (exact)

- Capital $100 fresh at each window start; fixed 0.01 lot; long+short;
  RR>=1 always; no martingale/grid/averaging-down. Crypto skipped.
  Symbols EURUSD USDJPY GBPUSD AUDUSD USDCAD XAUUSD **spot** (never GC=F),
  canonical loader `research/engine.py:load_canonical`.
- $ P&L at 0.01 lot: EUR/GBP/AUD `1000*(exit-entry)*dir` ($0.10/pip);
  USDJPY/USDCAD `1000*(exit-entry)*dir/exit_price`
  (USDJPY pip = 10/price ≈ $0.062 at 161; USDCAD pip = 0.1/price ≈ $0.069 at 1.44);
  XAUUSD `$1 per $1 move` (1 oz). Fixed-SL tiers: forex 20/30/50 pips =
  gold $2/$3/$5 SL distance.
- Intraday headline: signal on bar close, entry next bar open, SL/TP checked
  intrabar on same-TF bars, **both-hit = SL first** (conservative), gap
  through SL/TP fills at open, one position/symbol/config, **forced exit at
  close of last bar starting before 21:00 UTC same day** (M15 20:45 / H1 20:00
  bar), no overnight. Signal hours restricted per family (below), Mon–Fri only.
  Fixed UTC session hours, **no DST adjustment** (London/NY clock shifts not modelled).
- Windows: IS <= 2020-12-31, OOS 2021-01-01 → 2026-12-10. IS start 2011-01-01
  for H1 (data from 2010-11) but **2019-01-01 for M15** (data from 2018-11) —
  M15 IS is only 2 years, H1 IS 10 years; IS comparisons across TF are not
  like-for-like. OOS is identical for all (311 ISO weeks, 1,550 weekdays).
- Weekly/daily stats: P&L assigned by **exit date**; denominators are **all**
  calendar ISO weeks / all Mon–Fri weekdays in the window (zero-trade weeks
  and days included) — avg $/week, median week, %weeks>=+$5, %weeks>0,
  avg $/day, %days>=+$1, worst day/week all on that basis.
- Max DD: realized-equity curve stepped daily by exit date (open-position MTM
  not included — intraday positions are flat by 21:00 UTC, so this is exact
  at day granularity for intraday configs; reference D1/W1 DD is realized-only).
- Ruin: if realized equity < $20 before an entry, no further trades in that
  window (flagged). Combined: max 3 concurrent, one/symbol; margin otherwise
  ignored. Note raw per-symbol trade lists assume one position/symbol; a trade
  skipped by combined concurrency/ruin does not resurrect later signals that
  were blocked by it in the raw list (conservative approximation).
- Combined ~1/day ranking rule (ex-ante, no hindsight): **first signal
  chronologically each day**; simultaneous signals tie-broken either by
  pre-set liquidity priority EUR>GBP>JPY>AUD>CAD>gold (`combined_first1_liq`,
  headline) or by strongest |close−level|/ATR known at signal close
  (`combined_first1_strong`). Strongest-tie was *worse* (median OOS
  −$0.26/wk, 123/240 ruin vs liq median −$0.07/wk, 102/240 ruin) — big
  breakouts at the first time slot are not better entries here.

## Grid (240 intraday config definitions + 2 reference)

20 family×TF combos × 12 exit configs. Exit grid per combo: fixed30 × RR
1/1.5/2/3; fixed20 and fixed50 × RR 1.5/2; ATR1.0 and ATR1.5 × RR 1.5/2
(ATR14, ewm). Families (signal bar close → next open):

| family | TF | definition |
|---|---|---|
| asian | H1,M15 | Asian range 00–07 UTC; first close beyond range+0.05ATR 07–16 UTC, 1/day/dir |
| london_ny | H1,M15 | London range 07–13 UTC; first close beyond 13–20 UTC, 1/day/dir |
| or_london | M15 | Opening range 07–08 UTC; breakout close 08–16 UTC, 1/day/dir |
| or_ny | M15 | Opening range 13–14 UTC; breakout close 14–20 UTC, 1/day/dir |
| vwap | H1,M15 | Session VWAP from 00 UTC (typical price × volume); EMA50>EMA200 trend, pullback to VWAP+0.1ATR, close back trend-side above prev high (mirror short), 07–20 UTC |
| ema_pull | H1,M15 | EMA50 vs EMA200 trend, pullback to EMA21+0.3ATR, resume close beyond prev bar extreme, 07–20 UTC |
| donch10 / donch20 | H1,M15 | Close beyond prior 10/20-bar range, 07–20 UTC, cooldown 8/16 bars/dir |
| sr_retest | H1,M15 | Confirmed fractal swing (k=2) close-break, retest within 15 bars holds, 07–20 UTC |
| pdhl | H1,M15 | Close beyond previous weekday high/low, 07–20 UTC, 1/day/dir |
| gold_ny_mom | H1,M15 | XAUUSD only: Donchian10 break 13–20 UTC |
| REF_donch20 | D1,W1 | Reference only: Donchian20, SL1.5ATR, RR2, timeout 60/52 bars, overnight allowed |

VWAP volume caveat: forex volume is tick volume (usable as activity proxy,
with occasional spikes); **gold volume is near-constant (≈15/M15 bar, 60/H1)
so gold VWAP ≈ TWAP** — gold VWAP signals are not volume-based in any real sense.

Rule variants evaluated for every config (rows in CSV): per-symbol
max1/day, max2/day, max2/day+stop-for-day (no new entry after day realized
P&L >= +$2 or <= −$3); combined all-symbols max3 concurrent (max1/day/symbol),
first1/day (liq + strong tie-breaks), first2/day, first2/day+stop-for-day.
CSV: 5174 rows = 240 configs × (per-symbol + combined rule variants) + reference.

## Combined first-1/day (headline, liq tie-break) — top 10 by OOS $/week

| config | IS $/wk | OOS $/wk | OOS $/day | %days>=+$1 | %wk>=+$5 | %wk>0 | med wk $ | worst day $ | worst wk $ | maxDD $ | tr/day | win% | avg win $ | avg loss $ | exp $/tr | final $ | ruin |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gold_ny_mom_h1_atr1.5_rr2 | -0.1546 | 1.7793 | 0.357 | 25.42 | 36.01 | 47.27 | -0.47 | -110.46 | -176.88 | 258.87 | 0.614 | 46.58 | 11.04 | -8.54 | 0.582 | 653.37 | False |
| gold_ny_mom_h1_atr1.5_rr1.5 | -0.1537 | 1.3826 | 0.2774 | 25.74 | 36.33 | 47.91 | -0.43 | -110.46 | -176.88 | 258.87 | 0.614 | 47.0 | 10.58 | -8.53 | 0.452 | 529.99 | False |
| ema_pull_h1_atr1.5_rr2 | -0.1581 | 1.1767 | 0.2361 | 33.94 | 25.72 | 47.59 | -0.43 | -35.84 | -46.4 | 222.48 | 0.986 | 40.94 | 4.37 | -2.63 | 0.239 | 465.96 | False |
| ema_pull_h1_atr1.5_rr1.5 | -0.157 | 1.1226 | 0.2252 | 37.48 | 24.12 | 49.2 | -0.19 | -35.84 | -38.35 | 150.15 | 0.986 | 43.49 | 3.91 | -2.6 | 0.228 | 449.13 | False |
| or_london_m15_fix30_rr3 | 1.0305 | 1.0959 | 0.2199 | 35.74 | 29.26 | 51.13 | 0.19 | -3.0 | -15.0 | 91.27 | 0.995 | 43.88 | 3.54 | -2.38 | 0.221 | 440.84 | False |
| vwap_h1_atr1.5_rr2 | -0.1549 | 1.0773 | 0.2161 | 34.19 | 24.12 | 49.2 | -0.19 | -40.11 | -46.46 | 133.37 | 0.992 | 40.4 | 4.42 | -2.63 | 0.218 | 435.03 | False |
| or_london_m15_fix50_rr1.5 | 0.623 | 1.0417 | 0.209 | 41.1 | 32.8 | 54.66 | 1.6 | -7.4 | -23.83 | 130.34 | 0.995 | 50.68 | 3.41 | -3.08 | 0.21 | 423.98 | False |
| london_ny_h1_atr1.5_rr2 | 0.4476 | 1.034 | 0.2075 | 31.03 | 22.19 | 48.23 | -0.16 | -39.15 | -40.65 | 161.28 | 0.986 | 46.11 | 3.45 | -2.57 | 0.21 | 421.59 | False |
| donch20_h1_atr1.5_rr2 | -0.1534 | 0.9844 | 0.1975 | 32.45 | 25.4 | 46.95 | -0.43 | -43.97 | -39.56 | 149.03 | 0.989 | 39.79 | 4.51 | -2.65 | 0.2 | 406.15 | False |
| london_ny_h1_atr1.5_rr1.5 | -0.1577 | 0.939 | 0.1884 | 33.1 | 21.22 | 49.2 | -0.08 | -39.15 | -41.18 | 169.79 | 0.986 | 47.09 | 3.29 | -2.57 | 0.191 | 392.04 | False |

**Selection-bias flag:** ranking 240 configs by OOS $/week inflates the top.
106/240 configs are OOS-positive, only 51/240 positive in both IS and OOS,
median config −$0.07/week OOS and 102/240 ruin OOS. The top row ruined IS
in 55 trades (2011) and its OOS is concentrated in 2026 (+$360 of +$553);
its median risk is $9.20/trade (9% of capital) with single-trade losses of
−$110/−$93 — on a real $100 account that sizing is the story, not the average.

## Best IS-positive combined first-1/day — top 10

| config | IS $/wk | OOS $/wk | OOS $/day | %days>=+$1 | %wk>=+$5 | %wk>0 | med wk $ | worst day $ | worst wk $ | maxDD $ | tr/day | win% | avg win $ | avg loss $ | exp $/tr | final $ | ruin |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| or_london_m15_fix30_rr3 | 1.0305 | 1.0959 | 0.2199 | 35.74 | 29.26 | 51.13 | 0.19 | -3.0 | -15.0 | 91.27 | 0.995 | 43.88 | 3.54 | -2.38 | 0.221 | 440.84 | False |
| or_london_m15_fix50_rr1.5 | 0.623 | 1.0417 | 0.209 | 41.1 | 32.8 | 54.66 | 1.6 | -7.4 | -23.83 | 130.34 | 0.995 | 50.68 | 3.41 | -3.08 | 0.21 | 423.98 | False |
| london_ny_h1_atr1.5_rr2 | 0.4476 | 1.034 | 0.2075 | 31.03 | 22.19 | 48.23 | -0.16 | -39.15 | -40.65 | 161.28 | 0.986 | 46.11 | 3.45 | -2.57 | 0.21 | 421.59 | False |
| or_london_m15_fix50_rr2 | 0.8477 | 0.8902 | 0.1786 | 39.94 | 33.44 | 52.41 | 1.02 | -7.4 | -23.83 | 133.88 | 0.995 | 49.71 | 3.5 | -3.11 | 0.179 | 376.86 | False |
| or_london_m15_fix30_rr2 | 0.755 | 0.8216 | 0.1648 | 37.23 | 25.72 | 52.09 | 0.19 | -3.0 | -15.0 | 96.44 | 0.995 | 45.24 | 3.24 | -2.38 | 0.166 | 355.51 | False |
| or_ny_m15_atr1.5_rr2 | 0.9837 | 0.7988 | 0.1603 | 32.0 | 21.86 | 49.84 | 0.0 | -56.3 | -61.33 | 95.76 | 0.994 | 40.17 | 3.19 | -1.88 | 0.161 | 348.42 | False |
| or_ny_m15_atr1.5_rr1.5 | 0.7402 | 0.7568 | 0.1519 | 36.65 | 22.19 | 53.05 | 0.23 | -56.3 | -57.81 | 91.82 | 0.994 | 43.54 | 2.77 | -1.87 | 0.153 | 335.37 | False |
| or_london_m15_fix20_rr2 | 0.4777 | 0.7488 | 0.1502 | 35.74 | 21.22 | 54.34 | 0.58 | -2.49 | -10.0 | 68.4 | 0.995 | 41.48 | 2.86 | -1.77 | 0.151 | 332.87 | False |
| or_london_m15_atr1.0_rr2 | 0.0118 | 0.7432 | 0.1491 | 26.19 | 11.58 | 48.55 | -0.03 | -14.53 | -17.54 | 40.66 | 0.995 | 34.15 | 2.24 | -0.94 | 0.15 | 331.12 | False |
| london_ny_h1_atr1.0_rr2 | 0.2143 | 0.6518 | 0.1308 | 29.74 | 19.61 | 46.3 | -0.46 | -26.1 | -34.04 | 153.84 | 0.986 | 40.22 | 3.33 | -2.03 | 0.133 | 302.72 | False |

Opening-range families are the standouts: **or_london and or_ny M15 both have
all 12 exit configs OOS-positive with median IS-positive** under first1_liq
(or_london median +$0.74/wk OOS, or_ny +$0.40/wk). Even so: ~$1.0–1.1/week average,
only ~29–33% of weeks reach +$5, median week ≈ $0–1.60, max DD $91–130
(≈ starting capital), and IS is just 2019–2020. Gross of all charges.

## Family medians (combined first1_liq, 12 exit configs each)

| family | tf | configs | median_oos_wk | best_oos_wk | oos_pos | oos_ruin | median_is_wk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| or_london | M15 | 12 | 0.742 | 1.096 | 12 | 0 | 0.55 |
| or_ny | M15 | 12 | 0.403 | 0.799 | 12 | 0 | 1.082 |
| ema_pull | H1 | 12 | 0.338 | 1.177 | 10 | 1 | -0.156 |
| vwap | H1 | 12 | 0.31 | 1.077 | 9 | 3 | -0.155 |
| asian | H1 | 12 | 0.286 | 0.788 | 9 | 3 | -0.155 |
| donch10 | H1 | 12 | 0.081 | 0.538 | 8 | 2 | -0.154 |
| london_ny | H1 | 12 | 0.042 | 1.034 | 6 | 4 | 0.216 |
| pdhl | H1 | 12 | 0.017 | 0.35 | 6 | 3 | 0.066 |
| donch10 | M15 | 12 | 0.002 | 0.236 | 6 | 0 | -0.023 |
| ema_pull | M15 | 12 | -0.053 | 0.197 | 6 | 5 | 0.657 |
| pdhl | M15 | 12 | -0.175 | 0.697 | 4 | 4 | -0.187 |
| vwap | M15 | 12 | -0.201 | 0.279 | 3 | 6 | 0.477 |
| asian | M15 | 12 | -0.258 | 0.893 | 2 | 10 | 0.457 |
| london_ny | M15 | 12 | -0.258 | 0.137 | 1 | 7 | -0.268 |
| sr_retest | M15 | 12 | -0.258 | 0.467 | 5 | 7 | 0.27 |
| donch20 | H1 | 12 | -0.259 | 0.984 | 2 | 8 | -0.154 |
| donch20 | M15 | 12 | -0.26 | -0.04 | 0 | 8 | 0.181 |
| gold_ny_mom | H1 | 12 | -0.26 | 1.779 | 2 | 10 | -0.155 |
| sr_retest | H1 | 12 | -0.26 | 0.378 | 3 | 9 | -0.155 |
| gold_ny_mom | M15 | 12 | -0.262 | -0.258 | 0 | 12 | 0.184 |

## Rule variants (combined, all 240 configs)

| rule | configs | median_oos_wk | best_oos_wk | oos_pos | oos_ruin | median_tr_day |
| --- | --- | --- | --- | --- | --- | --- |
| combined_all_max3 | 240 | -0.261 | 4.689 | 26 | 211 | 0.606 |
| combined_first1_liq | 240 | -0.072 | 1.779 | 106 | 102 | 0.984 |
| combined_first1_strong | 240 | -0.258 | 1.779 | 93 | 123 | 0.93 |
| combined_first2_day | 240 | -0.259 | 3.22 | 57 | 178 | 0.628 |
| combined_first2_stopday | 240 | -0.259 | 3.177 | 53 | 184 | 0.614 |
| reference_max3 | 2 | -0.325 | -0.296 | 0 | 2 | 0.014 |

More trades/day raises the best OOS $/week mechanically (first2 best
$3.22/wk, all-max3 best $4.69/wk) but the *median* config gets worse and
ruin counts rise (178–211/240) — extra same-day trades are mostly extra
exposure to a negative-median signal set, and stop-for-day (+$2/−$3) does
not rescue the median. Per-symbol max2/stop-day medians are likewise worse
than max1 (CSV).

## Per-symbol max1/day — top 10 by OOS $/week (selection bias worse: 1,320 rows)

| symbol | config | IS $/wk | OOS $/wk | OOS $/day | %days>=+$1 | %wk>=+$5 | %wk>0 | med wk $ | worst day $ | worst wk $ | maxDD $ | tr/day | win% | avg win $ | avg loss $ | exp $/tr | final $ | ruin |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| XAUUSD | donch10_h1_atr1.5_rr2 | -0.1604 | 3.4135 | 0.6849 | 35.23 | 42.12 | 49.52 | -0.06 | -171.44 | -134.25 | 387.77 | 0.88 | 42.38 | 16.0 | -10.41 | 0.778 | 1161.6 | False |
| XAUUSD | asian_h1_atr1.5_rr1.5 | -0.1538 | 2.8965 | 0.5812 | 36.52 | 42.77 | 48.55 | -0.44 | -126.56 | -143.65 | 367.62 | 0.86 | 44.11 | 14.37 | -10.14 | 0.676 | 1000.82 | False |
| XAUUSD | donch10_h1_atr1.5_rr1.5 | -0.1547 | 2.8089 | 0.5636 | 37.87 | 41.16 | 50.48 | 0.37 | -171.44 | -134.25 | 421.39 | 0.88 | 45.01 | 14.3 | -10.54 | 0.64 | 973.57 | False |
| XAUUSD | gold_ny_mom_h1_atr1.5_rr2 | -0.1546 | 1.7793 | 0.357 | 25.42 | 36.01 | 47.27 | -0.47 | -110.46 | -176.88 | 258.87 | 0.614 | 46.58 | 11.04 | -8.54 | 0.582 | 653.37 | False |
| USDJPY | or_london_m15_fix50_rr1.5 | 0.1266 | 1.3972 | 0.2803 | 37.68 | 28.3 | 55.63 | 0.87 | -4.72 | -18.24 | 47.73 | 0.982 | 50.66 | 2.84 | -2.35 | 0.285 | 534.52 | False |
| XAUUSD | gold_ny_mom_h1_atr1.5_rr1.5 | -0.1537 | 1.3826 | 0.2774 | 25.74 | 36.33 | 47.91 | -0.43 | -110.46 | -176.88 | 258.87 | 0.614 | 47.0 | 10.58 | -8.53 | 0.452 | 529.99 | False |
| USDJPY | or_london_m15_fix50_rr2 | 0.2093 | 1.2547 | 0.2517 | 36.32 | 27.97 | 54.02 | 0.78 | -4.72 | -18.24 | 58.19 | 0.982 | 49.54 | 2.9 | -2.35 | 0.256 | 490.2 | False |
| XAUUSD | london_ny_m15_atr1.0_rr2 | 0.1344 | 1.0566 | 0.212 | 29.35 | 30.55 | 50.16 | 0.05 | -41.39 | -55.88 | 329.32 | 0.853 | 35.55 | 9.48 | -4.84 | 0.249 | 428.61 | False |
| XAUUSD | london_ny_m15_atr1.5_rr2 | 0.1699 | 1.0434 | 0.2094 | 30.19 | 35.37 | 51.13 | 0.18 | -62.08 | -82.75 | 365.05 | 0.853 | 37.97 | 12.05 | -6.98 | 0.245 | 424.51 | False |
| USDJPY | or_london_m15_fix30_rr3 | -0.227 | 1.0077 | 0.2022 | 31.74 | 25.08 | 52.09 | 0.17 | -2.91 | -11.43 | 44.12 | 0.982 | 42.71 | 2.92 | -1.82 | 0.206 | 413.39 | False |

Gold H1 ATR configs dominate per-symbol OOS for the same reason as combined:
ATR-scaled gold risk in 2025–26 is $10–50+/trade, so $/week is mostly a
volatility-sizing artifact. The best IS-positive per-symbol row is
USDJPY or_london_m15_fix50_rr1.5 ($1.40/wk OOS, IS +$0.13/wk, worst day −$4.72).

## Yearly walk-forward (fixed params, first1_liq; P&L $ by exit year)

| config | is_2011 | is_2012 | is_2019 | is_2020 | oos_2021 | oos_2022 | oos_2023 | oos_2024 | oos_2025 | oos_2026 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ema_pull_h1_atr1.5_rr2 | -22.26 | -60.43 | nan | nan | -33.18 | 142.97 | 54.5 | 160.89 | 114.49 | -73.71 |
| gold_ny_mom_h1_atr1.5_rr2 | -80.85 | nan | nan | nan | -51.18 | 30.51 | 148.57 | 92.31 | -26.67 | 359.84 |
| or_london_m15_fix30_rr3 | nan | nan | 55.41 | 52.8 | 83.1 | 136.24 | -19.38 | 103.45 | 62.65 | -25.23 |
| or_london_m15_fix50_rr1.5 | nan | nan | 57.39 | 8.02 | 110.83 | 126.78 | -58.97 | 144.39 | 27.1 | -26.15 |

OR-London configs: positive 4 of 6 OOS years, negative 2023 and 2026 —
regime-dependent, not steady $5/week. Gold NY momentum: negative 2021 and
2025, +$360 in 2026 alone.

## Lot step-up vs fixed 0.01

Step-up rule: lot = 0.01 × max(1, floor(realized equity/100)) — 0.02 at
>=$200, 0.03 at >=$300, uncapped; below $100 stays 0.01 (min lot, no
step-down possible). Sizing on realized equity only.

| config | window | variant | trades | avg_per_week | final | ruin | worst_day | max_dd | max_lot |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gold_ny_mom_h1_atr1.5_rr2 | is | fixed0.01 | 55 | -0.1546 | 19.15 | True | -7.42 | 94.48 | 0.01 |
| gold_ny_mom_h1_atr1.5_rr2 | is | stepup | 55 | -0.1546 | 19.15 | True | -7.42 | 94.48 | 0.01 |
| gold_ny_mom_h1_atr1.5_rr2 | oos | fixed0.01 | 951 | 1.7793 | 653.37 | False | -110.46 | 258.87 | 0.01 |
| gold_ny_mom_h1_atr1.5_rr2 | oos | stepup | 733 | -0.3123 | 2.87 | True | -34.05 | 418.13 | 0.04 |
| or_london_m15_fix30_rr3 | is | fixed0.01 | 519 | 1.0305 | 208.21 | False | -3.0 | 41.38 | 0.01 |
| or_london_m15_fix30_rr3 | is | stepup | 519 | 0.8315 | 187.31 | False | -6.0 | 66.22 | 0.02 |
| or_london_m15_fix30_rr3 | oos | fixed0.01 | 1543 | 1.0959 | 440.84 | False | -3.0 | 91.27 | 0.01 |
| or_london_m15_fix30_rr3 | oos | stepup | 1543 | 2.7854 | 966.26 | False | -51.0 | 1056.34 | 0.17 |

Step-up **ruins the best-OOS config OOS** (equity $2.87 vs $653 fixed):
scaling into gold ATR risk after wins makes the −$110-class loss fatal.
On the IS-positive OR-London config it lifts OOS to $2.79/week but with
worst day −$51 and max DD $1,056 at 0.17 lot — still below the $5–6/week
target and with drawdown ~10x starting capital. Step-up is leverage on an
unproven edge, not a fix.

## Reference rows (D1/W1 Donchian20, overnight — not headline)

| config | IS $/wk | OOS $/wk | OOS $/day | %days>=+$1 | %wk>=+$5 | %wk>0 | med wk $ | worst day $ | worst wk $ | maxDD $ | tr/day | win% | avg win $ | avg loss $ | exp $/tr | final $ | ruin |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REF_donch20_d1_atr1.5_rr2 | -0.1503 | -0.2959 | -0.0594 | 0.58 | 1.61 | 1.61 | 0.0 | -46.69 | -46.69 | 137.11 | 0.023 | 28.57 | 26.3 | -14.2 | -2.629 | 7.98 | True |
| REF_donch20_w1_atr1.5_rr2 | -0.3614 | -0.3543 | -0.0711 | 0.13 | 0.64 | 0.64 | 0.0 | -76.12 | -76.12 | 145.64 | 0.005 | 28.57 | 39.05 | -37.66 | -15.743 | -10.2 | True |

Fixed 0.01 lot with 1.5×ATR daily/weekly stops risks $10–50+/trade on $100:
both reference combined rows ruin IS and OOS. Overnight Donchian at this
lot size is simply oversized for $100.

## Files

- `results_all_configs.csv` — all 5174 rows (config × scope × rule, IS+OOS stats).
- `top5_trades.csv` — trades (IS+OOS) for top-5 combined first1_liq configs
  and top-5 per-symbol max1 rows, with entry/exit/SL/TP/$ P&L/risk/reason.
- `trackB.py` — engine + grid; `make_report.py` — this report + trades CSV.

## Caveats

Gross P&L only (no spread/slippage/swap, per instruction) — at ~1 trade/day
with expectancy ≈ +$0.22/trade on the best IS-positive config, realistic
execution costs could erase most or all of it. Both-hit=SL-first is
conservative and penalises tight fixed SLs on H1 (gold $2–5 SL vs H1 range).
Fixed-UTC sessions ignore DST. M15 IS is 2 years. 240-config OOS ranking is
selection-biased; family-median and IS+OOS-positive counts are the honest
summary: **median intraday config loses money and ~42% ruin OOS at fixed
0.01 lot on $100; the least-bad family (London opening-range breakout,
M15) makes ~$1/week gross, not $5–6.** Demo/paper only.
