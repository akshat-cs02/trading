#!/usr/bin/env python3
"""Generate README.md + STRATEGY_REPORT.md from results.csv / crosscheck.txt."""
import os
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
r = pd.read_csv(os.path.join(BASE, "results.csv"))


def md(df):
    cols = list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |",
             "|" + "---|" * len(cols)]
    for _, row in df.iterrows():
        lines.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in row) + " |")
    return "\n".join(lines)

def table(window, sort="net_pct", n=None, cols=None):
    sub = r[r.window == window].sort_values(sort, ascending=False)
    if n: sub = sub.head(n)
    cols = cols or ["strategy", "timeframe", "trades", "win_rate", "net_pct",
                    "max_dd_pct", "profit_factor", "sharpe", "avg_win_pct",
                    "avg_loss_pct", "worst_pct", "breakeven_cost_pct"]
    sub = sub[cols].copy()
    for c in sub.columns:
        if sub[c].dtype.kind == "f":
            sub[c] = sub[c].round(2)
    return md(sub)

def pivot(metric):
    p = r[r.window.str.startswith("WF_")].pivot(index="strategy",
                                                columns="window", values=metric)
    return md(p.round(1).reset_index())

cross = open(os.path.join(BASE, "crosscheck.txt")).read()

readme = f"""# Gold SPOT maximum history — spot-max/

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
{cross}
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
"""
open(os.path.join(BASE, "README.md"), "w").write(readme)

oos_top_win = r[(r.window == "OOS_2021+") & (r.trades >= 15) &
                (~r.strategy.str.startswith("buy_hold"))] \
    .sort_values("win_rate", ascending=False).head(10)

report = f"""# Gold SPOT strategy research — honest backtest report

Date: 2 Dec 2026. Spot only (XAUUSD), no futures. Demo/paper research only —
nothing here is a real-money recommendation.

## Data inventory (detail in README.md)
- **Daily spot 2004-06-11 → 2026-12-02** (5,795 bars): Kaggle MT4 XAUUSD M1
  aggregated to daily, spliced with ForexSB/Dukascopy daily after 2026-02-27.
  Cross-checked vs ForexSB: median close diff -0.003%, mean |diff| 0.09%
  over 4,102 overlapping days.
- **Weekly spot 2004 → 2026** (1,169 weeks) aggregated from daily.
- **H4/H1 spot 2010-02-16 → 2026-12-02** (ForexSB/Dukascopy, UTC, refreshed
  2 Dec, last close 3659.985); **M15 2018-06-13 → 2026-12-02**.
- Pre-2004 daily and pre-2010 Dukascopy intraday could not be downloaded
  from this VM (Stooq bot-block, FRED timeout, LBMA/Dukascopy-jetta 403);
  Dukascopy tick files prove data exists before 2010-02-16 (2010-01-04 file
  fetched OK) but the true start was not verifiable. Kaggle M1 covers
  intraday back to 2004-06-11 (broker timezone unstated).

## Methodology
- 40 strategy configurations across 18 families (MA crossover, Donchian,
  ADX+MA, RSI reversion, Bollinger fade, BB squeeze breakout, ATR breakout,
  ROC momentum, MACD, stochastic reversion, z-score reversion, London range
  breakout, engulfing/pin-bar at extremes, VWAP deviation, MTF
  trend+pullback, weekly trend/momentum/RSI/Donchian/Bollinger, and
  TP/SL high-win-rate dip-buy constructions).
- No lookahead: signal on bar close, entry/exit next bar open; TP/SL
  intrabar with SL-first if both touched in one bar.
- Costs deducted per trade (round trip): Daily/Weekly/H4 0.02%, H1/M15
  0.03%. Breakeven RT cost reported per strategy.
- IS = entries ≤2020-12-31; OOS = entries ≥2021-01-01. Walk-forward folds
  2011-14 / 2015-18 / 2019-22 / 2023-26 with fixed conventional parameters
  (no per-fold re-optimisation).
- Sharpe = mean/std of trade returns × sqrt(trades/year). Max DD on
  trade-exit equity (intra-trade DD not captured; worst single loss shown).
- **Multiple-testing warning:** 40 configurations were tested. The best
  OOS number is expected to look good by chance alone, and OOS 2021-2026
  is a strong gold bull regime (buy-and-hold +88% OOS, +853% all-period).
  Rankings below are by OOS, but regime luck is a large part of every
  trend-following number here.

## Benchmarks
Buy-and-hold spot: IS (2004-2020) **+393%**, max DD -44.6%; OOS (2021-2026)
**+88%**, max DD -34.7%; all-period **+853%**. No strategy beats buy-and-hold
on raw net over the full period — the trend systems' value is drawdown
reduction, not extra return. Walk-forward buy-and-hold by fold:
2011-14 -16.1%, 2015-18 +7.6%, 2019-22 +42.0%, 2023-26 +99.0%.

## Out-of-sample results (2021+, ranked by net after costs)
{table("OOS_2021+")}

## In-sample results (≤2020, ranked by net after costs)
{table("IS_<=2020")}

## Walk-forward net % by fold (fixed parameters)
{pivot("net_pct")}

## Walk-forward win rate % by fold
{pivot("win_rate")}

## 70-80% accuracy — kya mila
User specifically asked to try for 70-80% accuracy, weekly basis acceptable.
Best OOS win rates (≥15 trades):

{md(oos_top_win[["strategy","timeframe","trades","win_rate","net_pct","avg_win_pct","avg_loss_pct","worst_pct","max_dd_pct"]].round(2))}

Plain answer:
- **70-80%+ win rates ARE constructible** — small take-profit + wide stop
  does it mechanically. The extreme case: daily dip-buy TP 0.3×ATR /
  SL 3×ATR won **91.4% OOS (64/70 trades)** and 93.1% IS (189 trades).
  But avg win is only **+0.49%** vs avg loss **-3.63%** (worst -8.68%):
  one loss wipes out ~7 wins. Net OOS is +9.3% over ~6 years with
  expectancy +0.14%/trade and breakeven cost 0.16% RT — positive, but
  thin, tail-heavy, and far below buy-and-hold (+88% OOS).
- **Several 70%+ win-rate constructions LOSE money OOS** and are labelled
  as such: daily dip TP0.5/SL2 (74.6% win, 59 trades, net **-16.0%**),
  3-down-days TP0.5/SL2 (73.8%, net -9.3%), H1 dip TP0.5/SL2 (81.7% win,
  229 trades, net -4.3%), weekly dip TP0.5/SL2 (71.4% win but only
  7 trades, net -13.6%, avg loss -10.26% vs avg win +1.42%).
- **Weekly 70%+ with a real sample: nahi mila.** Weekly reversion/dip
  strategies trigger rarely (2-7 OOS trades) — 100% win on 2-3 trades is
  noise, not accuracy. Weekly trend systems win only 32-42% of trades
  but make the money (avg win +14% to +24% vs avg loss ~-2.5%).
- The most balanced high-win-rate result is **daily stochastic reversion**
  (buy Stoch<20 in uptrend, exit >80): IS 70.4% win (54 trades, net
  +120%), OOS **78.9% win (15/19 trades, net +45.8%**, avg win +3.56%,
  avg loss -3.52%). Caveats: only 19 OOS trades, and its 2011-14
  walk-forward fold lost -15.5% (win rate 22% in that bear regime) —
  regime-dependent, not a proven 80% machine.
- Daily Bollinger fade (69.2% OOS, 26 trades, net +20.3%) and z-score
  reversion (76.9%, 13 trades, net +8.9%) are similar smaller-sample
  reversion results. Base rate context: gold rose on 52.6% of days and
  55.8% of weeks (2004-2026), so long-only win rates start with a tailwind.
- Seasonality: January is the strongest month on average (weekly mean
  +0.72%, daily +0.18%/day), May/June weakest — but with ~100 weekly
  observations per month this is not strong enough to trade standalone.

## What actually worked / didn't
- **Trend following (weekly/daily/H4/H1 MA, Donchian, momentum)** made
  money IS and OOS with 32-48% win rates and much smaller drawdowns than
  buy-and-hold (e.g. weekly price-vs-20wMA: OOS +119.8%, DD -7.4% vs
  buy-hold +88%, DD -34.7%; IS +139.9% vs buy-hold +393%). This is mostly
  gold beta with bear-market avoidance — in the 2011-14 fold most trend
  systems were flat-to-negative while buy-hold lost -16%.
- **Intraday reversion/breakout (H1/M15)** failed after costs despite
  62-65% win rates: breakeven costs ~0.00-0.01% RT vs 0.03% assumed cost.
  London range breakout: 48.4% win over 1,443 OOS trades, net -35.1%.
  VWAP fade, engulfing/pin-bar: net negative IS and OOS.
- **MTF trend+pullback (H4)**: ~breakeven OOS (+0.6%, 98 trades) — no edge.
- Cost sensitivity: daily/weekly trend and reversion expectancies survive
  3× costs easily (breakeven costs 0.3-2%+ RT); M15 MA-cross expectancy
  (+0.032%/trade OOS) dies at ~2× cost.

## Honest verdict
1. Nothing here is a proven 70-80% accuracy money-maker. High win rates
   were manufactured exactly as expected (small TP / wide SL) and mostly
   lose or barely break even after costs — accuracy without expectancy
   is the FinSight trap again.
2. The only families positive IS **and** OOS with meaningful samples are
   (a) trend following on weekly/daily/H4 (low win rate, big winners,
   drawdown control vs buy-hold) and (b) daily mean-reversion in an
   uptrend (stochastic/Bollinger/RSI2, ~67-79% win, moderate nets,
   bear-regime fragility).
3. OOS 2021-2026 flatters everything long. Judge by IS + walk-forward:
   in 2011-14 (gold bear) almost every long strategy lost or went flat.
4. If anything is worth demo/paper testing further, it is weekly trend
   (price vs 20-week MA) for drawdown control and daily stochastic
   reversion for win rate — with the explicit expectation that neither
   will repeat its OOS numbers, and neither is 80% accurate in any
   economically meaningful sense.

Scripts: build_data.py, strategies.py, make_report.py. Full metrics:
results.csv (294 rows).
"""
open(os.path.join(BASE, "STRATEGY_REPORT.md"), "w").write(report)
print("README.md + STRATEGY_REPORT.md written")
