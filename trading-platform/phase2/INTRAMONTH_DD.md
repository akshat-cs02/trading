# True intramonth drawdown — daily-close MTM (Phase 2 Track 3, 2026-12-11)

Demo/paper research only; nothing proven, no real-money recommendation.
Exactly the 3 existing candidates, no new configs, no parameter changes,
no re-ranking. Swap/funding sensitivity cancelled by user — not done.
XAUUSD spot only.

## Headline (OOS 2021-01..2026-11, fresh 10,000)

Daily-close max drawdown is materially worse than the month-end-curve DD
quoted in RESEARCH_REPORT.md, most for donchian20_d1 atr_trail at 1% risk
(-19.13% daily vs -13.65% month-end). donchian20_w1 fixed_3r remains the
shallowest: -10.11% daily vs -8.66% month-end at 1%, -4.68% vs -3.76% at
0.5%. Halving risk roughly halves drawdown but not exactly, because taken
trades differ (5% open-risk cap binds differently).
| Candidate | Risk | Taken | Final equity | Pos. months | Month-end DD (peak→trough) | **Daily DD (peak→trough)** | Worst intramonth dip | Worst month (ret; intramonth low vs prev month-end / vs month-end) |
|---|---:|---:|---:|---:|---|---|---|---|
| donchian20_w1__fixed_3r | 0.5% | 80 | 12,159 | 59.15% | -3.76% (2022-09-30→2023-09-30) | **-4.68%** (2024-04-16 11,508 → 2024-11-11 10,970) | -2.35% in 2023-02 (2023-02-01 10,840 → 2023-02-24 10,585) | 2022-11 (-1.87%; low 2022-11-30 10,806, -1.87% / 0.00%) |
| donchian20_w1__fixed_3r | 1.0% | 77 | 15,006 | 59.15% | -8.66% (2022-09-30→2023-09-30) | **-10.11%** (2022-10-15 12,573 → 2023-10-02 11,302) | -4.46% in 2022-11 (2022-11-03 12,499 → 2022-11-30 11,941) | 2022-11 (-3.63%; low 2022-11-30 11,941, -3.63% / 0.00%) |
| donchian20_d1__atr_trail | 0.5% | 522 | 13,185 | 52.11% | -7.81% (2024-11-30→2025-08-31) | **-10.74%** (2023-01-16 10,782 → 2023-06-08 9,624) | -5.48% in 2021-09 (2021-09-06 10,682 → 2021-09-23 10,097) | 2025-08 (-4.40%; low 2025-08-28 10,971, -4.75% / -0.36%) |
| donchian20_d1__atr_trail | 1.0% | 459 | 15,140 | 52.11% | -13.65% (2024-11-30→2025-08-31) | **-19.13%** (2021-09-06 10,953 → 2022-09-19 8,857) | -10.47% in 2021-09 (2021-09-06 10,953 → 2021-09-23 9,806) | 2025-08 (-8.65%; low 2025-08-28 10,400, -9.30% / -0.72%) |
| donchian20_d1__fixed_3r | 0.5% | 478 | 12,562 | 53.52% | -10.66% (2021-05-31→2022-05-31) | **-13.49%** (2021-02-19 10,384 → 2022-09-12 8,983) | -6.11% in 2026-04 (2026-04-03 12,082 → 2026-04-30 11,343) | 2026-04 (-5.12%; low 2026-04-30 11,343, -5.12% / 0.00%) |
| donchian20_d1__fixed_3r | 1.0% | 419 | 14,826 | 50.70% | -21.44% (2021-05-31→2023-05-31) | **-23.18%** (2021-02-19 10,759 → 2023-05-21 8,265) | -12.18% in 2026-04 (2026-04-03 14,001 → 2026-04-30 12,296) | 2026-04 (-10.35%; low 2026-04-30 12,296, -10.35% / 0.00%) |

Reading the worst-month column: for donchian20_w1 fixed_3r and
donchian20_d1 fixed_3r the worst month's intramonth low *is* its month-end
(low vs month-end = 0.00%) — that month fell into month-end. The extra
intramonth pain shows up in other months (worst-dip column) and in the
multi-month daily peak-to-trough. For donchian20_d1 atr_trail the worst
month (2025-08) dipped only slightly below its month-end
(-0.36% at 0.5% risk, -0.72% at 1%).

## Optional IS daily DD (2015-01..2020-12, same rules, fresh 10,000)

| Candidate | Risk | Taken | Final equity | Pos. months | Month-end DD | Daily DD (peak→trough) | Worst intramonth dip |
|---|---:|---:|---:|---:|---:|---|---|
| donchian20_w1__fixed_3r | 0.5% | 76 | 10,431 | 47.22% | -8.33% | **-9.03%** (2016-08-18→2020-03-04) | -2.58% in 2015-04 |
| donchian20_w1__fixed_3r | 1.0% | 72 | 11,050 | 50.00% | -14.10% | **-15.06%** (2016-08-15→2020-03-04) | -5.06% in 2015-04 |
| donchian20_d1__atr_trail | 0.5% | 398 | 12,152 | 54.17% | -13.92% | **-15.20%** (2016-05-02→2017-06-21) | -5.17% in 2016-06 |
| donchian20_d1__atr_trail | 1.0% | 361 | 12,123 | 51.39% | -23.90% | **-26.45%** (2015-03-13→2017-06-09) | -10.12% in 2016-06 |
| donchian20_d1__fixed_3r | 0.5% | 392 | 10,100 | 47.22% | -21.03% | **-22.62%** (2015-01-30→2019-11-19) | -5.14% in 2020-09 |
| donchian20_d1__fixed_3r | 1.0% | 355 | 11,302 | 50.00% | -30.50% | **-32.84%** (2015-01-30→2019-11-14) | -8.76% in 2020-09 |

IS daily DDs are as bad or worse than OOS for every candidate — the OOS
drawdowns are not unusually kind by this measure either (worst:
donchian20_d1 fixed_3r IS -32.84% daily at 1% risk).

## Verification vs existing files

Taken-trade selection, sizing, max-5-concurrent / one-per-symbol /
5% open-risk cap are not re-derived: `intramonth_dd.py` calls
`research/engine.py:portfolio()` on the existing
`research/results/trades_*.csv` files. Month-end rows of the daily curves
reproduce the existing monthly files at 1% risk to float precision:
max abs difference 1.3e-11 currency units across all 71 OOS months
(and 72 IS months) for all 3 candidates
(`intramonth_dd_verification.csv`). Positive-month shares at 1% OOS match
RESEARCH_REPORT.md exactly: donchian20_w1 fixed_3r 59.15% (report 59.2%),
donchian20_d1 atr_trail 52.11% (52.1%), donchian20_d1 fixed_3r 50.70%
(50.7%); finals 15,006 / 15,140 / 14,826 match. At 0.5% OOS, final equity,
month-end DD and positive-month share match `config_results.csv`
`port_oos05_*` to float precision (finals 12,159 / 13,185 / 12,562).

## Method / conventions (exact)

- Portfolio: shared fresh 10,000 at period start (OOS 2021-01-01,
  IS 2015-01-01), entries in [start, end) with end 2026-12-01 / 2021-01-01
  (Dec-2026 partial excluded, as in the report), risk 0.5%/1% of realized
  equity at entry, max 5 concurrent, one per symbol, 5% open-risk cap.
  Positions still open at period end are marked, not force-closed
  (e.g. W1 trades with Dec-2026 timeout exits are MTM at 2026-11-30).
- Daily equity for every calendar day D (2,160 OOS days, 2,192 IS days):
  10,000 + realized P&L of taken trades with exit_time <= D + unrealized
  P&L of trades with entry_time <= D < exit_time, unrealized =
  risk_amt * (direction*(px-entry)/risk_dist - cost_r), px = last D1 close
  with bar date <= D (canonical D1 series via engine.load_canonical,
  XAUUSD spot). This is the engine's month-end MTM formula applied daily,
  which is why month-ends reproduce exactly.
- Entry day: position open, marked at that day's D1 close. Exit day:
  realized r_net credited, no longer marked.
- Weekends/holidays: per-symbol D1 calendar, forward-filled. Crypto D1
  bars exist every calendar day; forex/gold D1 bars are Sun-Fri (Sunday
  stub bars where present), so Saturday marks carry Friday's forex/gold
  close while crypto still moves — peak/trough dates can fall on weekends
  for that reason (e.g. W1 1% daily-DD peak 2022-10-15, a Saturday).
- W1 positions are marked daily via D1 closes, but dates are engine
  bar-date stamps: W1 entry/exit stamps are the Friday bar date. So a W1
  position first appears on its entry Friday (Mon-Thu of entry week are
  not marked) and is marked through the Thursday before its exit Friday
  with realized P&L credited on that Friday. D1 stamps are the bar date
  itself (entry at that bar's open, exit inside that bar).
- Max DD includes the starting 10,000 (dated the day before period start)
  as a possible peak, same as the engine's month-end DD. Peak date is the
  first date the peak value was attained.
- Worst intramonth dip = largest peak-to-trough decline within one
  calendar month, where the window starts at the previous month-end equity
  (so a fall from where the month started counts) followed by that month's
  daily equities. Worst month = lowest month-end return; its intramonth
  low is the minimum daily equity inside it, quoted vs previous month-end
  and vs its own month-end.

## Caveats

- **Daily-close MTM still misses intraday extremes, so these drawdowns are
  a lower bound** on true intramonth drawdown (for the D1 candidates
  cleanly so; a position can be far underwater intraday and recover by the
  close, and gaps are only seen at the next close).
- W1 marking has two offsetting artifacts from the Friday bar-date stamp
  (kept deliberately, for exact month-end reproduction): entry-week
  Mon-Thu moves are invisible (understates), while exit-week marks are
  uncapped vs SL/TP — a position whose stop/target was hit midweek keeps
  marking at D1 closes until Friday. OOS 1% W1: 14 of 74 marked taken
  positions marked below -1.05R (worst -1.65R) before realizing about
  -1.01R, and 8 marked above +3.05R (best +5.98R) before realizing about
  +2.99R. So the W1 daily DD can be locally overstated in exit weeks and
  understated in entry weeks; treat -10.11% / -4.68% as approximate, not a
  strict bound.
- Same selection-inflation / regime caveats as RESEARCH_REPORT.md: top
  candidates chosen after seeing OOS, money mostly crypto+gold long beta,
  forex-only weak. Drawdown figures inherit that.
- Costs as in engine (round-trip % in R); no swap/funding (cancelled by
  user for this track — long holds would look worse with it, esp. forex
  shorts / crypto perps).
- Taken counts differ by risk level (exposure cap), so 0.5% vs 1% is not a
  pure rescaling of one equity curve.

## Files

- `intramonth_dd.py` — script (re-runnable, asserts verification).
- `daily_equity_<candidate>_<oos|is>_<0.5pct|1pct>.csv` — 12 daily curves
  (date, equity, realized_equity, unrealized_pnl, open_positions,
  running_peak, drawdown).
- `intramonth_dd_summary.csv` — all numbers above, unrounded.
- `intramonth_dd_verification.csv` — diffs vs monthly files / config_results.
