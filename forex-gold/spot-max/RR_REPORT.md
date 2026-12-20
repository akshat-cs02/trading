# Gold SPOT risk-reward (RR) exits — honest backtest report

Date: 2 Dec 2026. Follow-up to STRATEGY_REPORT.md. Spot only (XAUUSD),
no futures, no re-download. Demo/paper research only — nothing here is a
real-money recommendation.

User's instruction implemented exactly: RR 1:1, 1:2, 1:3, 1:4, 1:5 —
not small-target/big-SL. Ladder exits book partial profit at T1=1R, move
SL to entry (breakeven), and let the remainder run to T2/T3/... with the
stop trailing to the previous target level.

## Setup

- Data reused: D1 spot 2004-06-11 → 2026-12-02 (5,795 bars), W1 2004 →
  2026 (1,169 weeks), H4/H1 2010-02-16 → 2026-12-02 (ForexSB/Dukascopy).
- 9 entry families from the prior report, long only: weekly trend
  (close crosses above 10wMA / 20wMA), daily stochastic reversion,
  daily RSI(2) reversion, daily Donchian 20-day breakout, daily dip-buy
  in uptrend (close>200DMA, RSI2<15), daily 50/200 MA cross, H4 MTF
  trend+pullback, H1 dip-buy in uptrend.
- 288 configurations = 9 entries × 4 stop definitions × 8 exits.
  Stops: 1.0× / 1.5× / 2.0× ATR(14) from the signal bar, plus a swing-low
  sensitivity (recent swing low − 0.1×ATR; skipped if risk outside
  0.5×–3.5×ATR, so its sample is filtered and not directly comparable).
  Exits: fixed 1R/2R/3R/4R/5R; ladder 50% at 1R + breakeven + 50% at 2R;
  ladder thirds at 1R/2R/3R (SL→breakeven after T1, SL→1R after T2);
  ladder fifths at 1R/2R/3R/4R/5R (stop trails one level behind).
- No lookahead: signal on close, entry next bar open, ATR from past bars.
  One position at a time; after an RR exit a fresh entry event is needed
  (state strategies must reset and re-trigger — this is why RR trade
  counts differ from the prior position-based report, and why long trend
  moves are capped/missed more often here).
- Intrabar: if a bar touches both stop and target, stop first
  (conservative). Gaps through stop/target fill at the bar open. If a
  ladder partial fills in a bar whose low also reached the newly trailed
  stop, the remainder is assumed stopped in that bar before any higher
  target fills.
- Costs: one round-trip cost on full original notional per trade —
  0.02% W1/D1/H4, 0.03% H1. Partial exits do not multiply the % cost.
- Max holding (timeout exit at close): W1 trend 104 weeks; D1
  reversion/dip 30 days; D1 Donchian/MA 120 days; H4 120 bars; H1 72 bars.
- IS = entries ≤2020, OOS = entries ≥2021, walk-forward folds
  2011-14 / 2015-18 / 2019-22 / 2023-26, fixed parameters.
- Net % compounds full-notional trade returns (same convention as the
  prior report), so wider stops mechanically produce larger net % for
  the same R outcome. **Expectancy in R is the fair comparison**;
  net % is shown for continuity. Buy-and-hold benchmark: IS +393%,
  OOS +88%.
- **Multiple-testing warning:** 288 configurations, heavily correlated,
  and OOS 2021-26 is a strong gold bull regime. The top OOS rows are
  selected after the fact and will look better than any live expectation.

## Breakeven win rates (before costs/timeouts)

| Exit | Breakeven win rate |
|---|---|
| Fixed 1:1 | 50.0% |
| Fixed 1:2 | 33.3% |
| Fixed 1:3 | 25.0% |
| Fixed 1:4 | 20.0% |
| Fixed 1:5 | 16.7% |

With RR ≥1:1 the win rate mechanically falls — that is expected and is
not by itself bad. Ladder win rates are not comparable to fixed: a trade
that books T1 and then stops at breakeven still counts as a (small) win.

## Headline OOS results (2021+, ≥10 trades, ranked by expectancy in R)

| config | trades | win% | exp R | net% | max DD% | PF | avg win/loss R | T1/T2/T3 hit% | IS exp R / net% |
|---|---|---|---|---|---|---|---|---|---|
| d_donchian atr1.5 fixed_5r | 19 | 47.4 | +2.043 | +86.9 | -5.1 | 4.20 | +5.44 / -1.01 | 68 / 63 / 58 | +0.892 / +127.9 |
| w_trend10 atr1.0 fixed_5r | 14 | 42.9 | +1.666 | +89.5 | -7.9 | 3.72 | +5.23 / -1.01 | 64 / 50 / 43 | +0.575 / +72.4 |
| d_donchian atr2.0 fixed_5r | 15 | 40.0 | +1.607 | +88.1 | -6.7 | 4.02 | +5.53 / -1.01 | 67 / 53 / 47 | +0.772 / +141.5 |
| w_trend10 atr1.5 fixed_3r | 10 | 60.0 | +1.523 | +92.1 | -8.7 | 4.37 | +3.21 / -1.00 | 60 / 60 / 60 | +0.440 / +61.5 |
| d_donchian atr1.5 fixed_4r | 20 | 50.0 | +1.500 | +67.8 | -5.1 | 3.64 | +4.01 / -1.01 | 68 / 58 / 53 | +0.547 / +66.8 |
| d_donchian atr2.0 fixed_4r | 19 | 47.4 | +1.492 | +80.9 | -6.7 | 3.31 | +4.27 / -1.01 | 68 / 58 / 53 | +0.825 / +175.8 |
| d_donchian atr1.0 fixed_5r | 20 | 40.0 | +1.384 | +38.3 | -3.4 | 3.04 | +4.98 / -1.02 | 65 / 55 / 45 | +0.688 / +47.1 |
| w_trend10 atr1.0 fixed_4r | 16 | 43.8 | +1.332 | +78.2 | -7.9 | 3.21 | +4.34 / -1.01 | 63 / 50 / 44 | +0.320 / +27.6 |
| d_donchian atr1.5 fixed_3r | 21 | 57.1 | +1.275 | +71.1 | -5.1 | 4.18 | +2.99 / -1.01 | 67 / 62 / 57 | +0.345 / +30.0 |
| d_donchian atr1.0 fixed_4r | 22 | 45.5 | +1.257 | +47.3 | -3.4 | 3.56 | +3.99 / -1.02 | 64 / 55 / 45 | +0.600 / +52.9 |

Yes — several RR configs are genuinely net-positive OOS after costs, and
the leaders (daily Donchian breakout, weekly trend) were also positive
IS. But samples are small (10-22 OOS trades), avg win above the nominal
target reflects gap fills, and OOS is a bull regime: treat the exact
expectancies as inflated. 140 of 207 configs with ≥10 OOS trades had
positive expectancy; that breadth is mostly long-only gold beta plus
trend entries, not 140 independent edges.

## Best ladder configs OOS (≥10 trades)

| config | trades | win% | exp R | net% | max DD% | T1/T2/T3 hit% | BE-stop% | IS exp R / net% |
|---|---|---|---|---|---|---|---|---|
| w_trend10 atr2.0 ladder_1_to_5 | 10 | 70.0 | +0.985 | +68.5 | -11.6 | 70 / 60 / 40 | 10.0 | +0.273 / +45.5 |
| w_trend10 atr2.0 ladder_1_2_3 | 10 | 70.0 | +0.844 | +55.4 | -11.6 | 70 / 60 / 40 | 10.0 | — |
| d_donchian atr2.0 ladder_1_to_5 | 22 | 68.2 | +0.783 | +55.6 | -6.5 | 68 / 55 / 32 | 13.6 | +0.454 / +121.6 |
| w_trend10 atr2.0 ladder_1_2 | 11 | 72.7 | +0.779 | +56.5 | -11.6 | 73 / 64 / — | 9.1 | — |
| w_trend10 atr1.5 ladder_1_to_5 | 14 | 64.3 | +0.693 | +46.8 | -11.6 | 64 / 43 / 36 | 21.4 | — |
| d_donchian atr2.0 ladder_1_2_3 | 22 | 68.2 | +0.660 | +47.1 | -6.5 | 68 / 55 / 32 | 13.6 | +0.386 / +107.4 |
| d_rsi2_rev atr2.0 ladder_1_to_5 | 26 | 65.4 | +0.615 | +54.8 | -12.4 | 54 / 35 / 19 | 3.8 | +0.206 / +47.3 |
| d_donchian atr1.5 ladder_1_2_3 | 23 | 69.6 | +0.584 | +32.3 | -4.9 | 70 / 52 / 22 | 17.4 | +0.226 / +31.9 |

Ladders do produce the comfortable profile the user wants — ~65-73% win
rate with avg win ≈ +1.3R to +1.8R vs avg loss ≈ -1.0R, and only
~10-20% of trades stop at breakeven after T1 in the best cases. The
daily Donchian ladder (atr2.0, 1→5) is the most balanced: IS 62 trades
+0.454R/+121.6%, OOS 22 trades +0.783R/+55.6%, DD -11.9%/-6.5%.
Caveat: d_rsi2 ladder's OOS has 38% timeout exits — part of its result
is the 30-day time stop, not target hits.

## Ladder + breakeven vs fixed RR (paired, same entry + stop)

| Comparison | Window | Pairs | Median Δexp R | Exp improved | Median Δnet | Median Δwin | Median ΔDD |
|---|---|---|---|---|---|---|---|
| ladder_1_2 vs fixed_2r | OOS | 26 | -0.155R | 3/26 | -11.9pp | +10.8pp | 0.0pp |
| ladder_1_2_3 vs fixed_3r | OOS | 25 | -0.274R | 1/25 | -14.8pp | +15.0pp | +0.1pp |
| ladder_1_to_5 vs fixed_5r | OOS | 24 | -0.377R | 0/24 | -16.4pp | +18.2pp | -0.2pp |
| ladder_1_2 vs fixed_1r | OOS | 27 | -0.022R | 9/27 | -2.1pp | 0.0pp | 0.0pp |
| ladder_1_2 vs fixed_2r | IS | 35 | -0.096R | 3/35 | -13.9pp | +14.5pp | +0.8pp |
| ladder_1_2_3 vs fixed_3r | IS | 35 | -0.200R | 3/35 | -19.2pp | +22.6pp | +0.2pp |
| ladder_1_to_5 vs fixed_5r | IS | 35 | -0.318R | 4/35 | -52.9pp | +26.1pp | +0.5pp |

Plain answer: **ladder + breakeven hurts expectancy and net versus the
same-max-target fixed RR, in both IS and OOS.** It buys a much higher
win rate (+11 to +26pp) and psychological comfort, but booking early and
moving SL to breakeven cuts the big winners that pay for everything in
gold trend/breakout entries, and drawdown barely improves (median ΔDD
≈ 0). Versus fixed 1R it is roughly a wash on expectancy (-0.02R median
OOS) — i.e. the ladder behaves economically like a ~1R exit with extra
steps. If the goal is maximum expectancy, fixed 3R-5R on trend/breakout
entries wins; if the goal is a smoother ride and frequent booked
profits, the ladder delivers that at a measurable cost.

## Exit-type medians (configs with ≥10 trades)

| Exit | IS win% | IS exp R | IS net% | OOS win% | OOS exp R | OOS net% | OOS DD% |
|---|---|---|---|---|---|---|---|
| fixed_1r | 56.3 | +0.107 | +18.5 | 56.3 | +0.115 | +7.0 | -9.4 |
| fixed_2r | 42.9 | +0.166 | +27.0 | 41.9 | +0.189 | +14.5 | -10.2 |
| fixed_3r | 34.5 | +0.219 | +38.9 | 38.5 | +0.322 | +18.9 | -10.1 |
| fixed_4r | 32.2 | +0.320 | +52.5 | 38.2 | +0.399 | +20.9 | -10.1 |
| fixed_5r | 29.0 | +0.328 | +72.0 | 37.7 | +0.398 | +20.3 | -10.1 |
| ladder_1_2 | 55.8 | +0.055 | +10.4 | 56.7 | +0.093 | +4.3 | -10.5 |
| ladder_1_2_3 | 56.1 | -0.005 | +15.1 | 56.7 | +0.023 | +1.8 | -11.4 |
| ladder_1_to_5 | 56.0 | -0.048 | +9.6 | 56.7 | -0.007 | -0.7 | -11.6 |

Higher fixed RR (3R-5R) has the best median expectancy in both windows
— gold's right tail is fat in this sample. Stop width: 2.0×ATR had the
best median expectancy IS (+0.178R) and OOS (+0.350R), 1.0×ATR the worst
(+0.048R / +0.054R) — tight stops get shaken out. Swing stops were
mediocre OOS (median -0.080R) despite a decent IS (+0.137R).

## Entry-family medians

OOS (configs ≥10 trades): weekly trend10 median +0.693R (17/19 configs
positive), daily Donchian +0.670R (31/32), daily RSI2 +0.271R (25/32),
daily stochastic +0.249R (23/24), daily dip +0.158R (24/32), H1 dip
-0.011R (15/32, median 188 trades — the largest sample, ~breakeven),
H4 MTF pullback -0.156R (only 1/32 positive — RR exits do not rescue it).
Weekly trend20 has only 4 configs with ≥10 OOS trades (median +0.138R);
its RR trade counts are tiny because entries need a fresh cross.
IS medians tell the same story with more trades: Donchian +0.417R,
weekly trend20 +0.377R, weekly trend10 +0.245R, reversion/dip
+0.13R to +0.15R, H1 dip -0.141R (1/32 positive), H4 pullback -0.203R,
daily MA50/200 -0.264R (only 11 median trades; OOS ≤5 trades/config —
too small to judge).

## Versus the prior report's exits (OOS)

| Entry | Prior exit OOS | RR representative (atr1.5) OOS |
|---|---|---|
| Weekly price vs 20wMA | +119.8%, 12 trades, win 41.7%, DD -7.4% | fixed_2r +5.3% (8 trades, +0.496R); ladder_1_2 -1.0% (9) |
| Weekly price vs 10wMA | +106.7%, 22 trades, win 31.8% | fixed_3r +92.1% (10, +1.523R); ladder_1_to_5 +46.8% (14, +0.693R) |
| Daily Donchian | +55.5%, 23 trades, win 47.8% | fixed_5r +86.9% (19, +2.043R); ladder_1_2_3 +32.3% (23, +0.584R) |
| Daily stochastic rev | +45.8%, 19 trades, win 78.9% | fixed_2r +20.6% (16, +0.430R); ladder_1_2 +12.1% (19, +0.202R, win 63.2%) |
| Daily RSI2 rev | +9.5%, 33 trades, win 66.7% | fixed_2r +29.5% (30, +0.289R); ladder_1_2 +12.7% (30, +0.095R) |
| Daily dip-buy | +17.3% (TP1/SL3) / +17.2% (hold 5d) | fixed_5r +44.1% (36, +0.632R); ladder_1_2 +14.9% (45, +0.134R) |
| H4 MTF pullback | +0.6%, 98 trades | ladder_1_2 -14.9% (87, -0.201R) — worse |
| H1 dip-buy | -4.3%, 229 trades, win 81.7% | ladder_1_2 -1.3% (202, -0.016R, win 54.5%); fixed_5r atr2.0 +28.3% (153) but IS -6.1% |

RR exits help breakout/dip entries (letting winners run to 3R-5R beats
the old small-TP constructions) and hurt pure trend-state entries
(weekly 20wMA, stochastic) where the prior exit rode the whole move and
RR caps it / blocks re-entry. Note the comparison is not pure-exit:
RR trade counts and re-entry rules differ from the position-based prior.

## Walk-forward / regime check

- d_donchian atr1.5 fixed_5r expectancy by fold: 2011-14 +0.447R,
  2015-18 +0.075R, 2019-22 +0.989R, 2023-26 +2.824R — positive in all
  four folds (net -4.3% in 2015-18 despite +R, because loss trades had
  larger % risk). This is the most regime-consistent headline config.
- d_donchian atr2.0 ladder_1_to_5: +0.347R / +0.044R / +0.530R / +0.953R
  — also positive expectancy in all folds, smaller magnitude.
- Weekly trend10 fixed_5r (atr1.0): -0.338R / -0.641R / +1.516R / +1.817R
  — early folds negative; its OOS shine is regime luck to a large degree.
- Daily stochastic ladder_1_2: -0.398R / -0.066R / +0.479R / +0.257R —
  bear-regime fragility remains, as in the prior report.
- H4 pullback ladder: negative in every fold. H1 dip ladder: negative
  until 2023-26. Intraday RR does not fix weak entries.

## Honest verdict

1. Proper RR exits work better than the small-target/big-SL scene on
   gold spot: fixed 3R-5R on daily Donchian breakout and weekly trend
   entries is net-positive IS and OOS after costs, with win rates of
   only ~40-57% — exactly the mechanical trade-off expected.
2. The user's ladder (partial at T1, SL to breakeven, T2/T3 open) is
   viable and gives ~65-73% win rates on the best entries, but paired
   testing shows it consistently earns less than fixed RR to the same
   final target (median -0.16R to -0.38R per trade OOS) with no real
   drawdown benefit. It is a comfort/smoothness choice, not an edge.
3. Nothing here is proven: 288 correlated configs, small OOS samples on
   the leaders, bull-regime OOS, full-notional compounding. If anything
   is worth demo/paper testing, it is daily Donchian breakout with
   1.5×ATR stop and fixed 3R-5R (expectancy-first) or the atr2.0
   1→5 ladder (win-rate-first) — sized by fixed risk per trade, with
   the expectation that live expectancy will be far below OOS numbers.
4. H4 pullback and H1 dip entries should be dropped; RR exits cannot
   rescue entries with no edge.

Script: rr_strategies.py. Full metrics: results_rr.csv (2,016 rows,
288 configs × 7 windows).
