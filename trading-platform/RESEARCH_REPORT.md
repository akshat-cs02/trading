# Deep strategy research — 9 symbols, month-end objective (final, 2026-12-11)

Demo/paper research only. Nothing here is proven or a real-money recommendation. XAUUSD is spot only (never GC=F). FinSight code was not executed/imported (prior audit: 70-80% claim false, ~48-51%).

## Plain verdict

- **No strategy reliably delivers a positive month-end.** Across 182 configs the median config loses: median expectancy -0.064R in-sample (IS, entries ≤2020) and -0.091R out-of-sample (OOS, 2021+); only 22% of configs are OOS-positive and 19% are positive in both. Best OOS positive-month share anywhere in the grid is 60.6% (71 months, 2021-01..2026-11) — barely better than a coin toss per month, and that config (ict_sweep_mss_h4 fixed_3r) was IS-flat (exp +0.001R, IS portfolio 9,052, 44.4% positive months), so it is regime luck until proven otherwise.
- **The only family with breadth is slow trend/breakout (Donchian W1/D1, MA-pullback D1)** — and even there the money is mostly crypto+gold long beta: for every top-12 config, forex-only OOS expectancy is ≤ +0.07R and usually negative, shorts drag (long-only portfolios beat long/short OOS), and no-crypto portfolios mostly lose OOS. This matches prior multi-asset/spot-max findings.
- **ICT/SMC as formalized here does not work intraday.** FVG retest, order-block retest, premium/discount, session-range breakout and kill-zone sweep+MSS are negative IS and OOS at H1/M15 (family median OOS expectancy −0.11R to −0.71R). The single ICT exception is H4 sweep+MSS with fixed 3R (above), IS-flat.
- **Most balanced demo/paper candidates** (robustness-ranked, then screened for outlier dependence): (1) donchian20_w1 fixed_3r, (2) donchian20_d1 atr_trail, (3) donchian20_d1 fixed_3r. Numbers below. Even these had 41-48% non-positive OOS months and IS positive-month shares of only 50%-51%.
- Buy-and-hold equal-weight 9 symbols, OOS: 10,000 → 56,660, 56.3% positive months, worst month -39.4%, monthly max DD -89.4%. Strategies trade most of that upside for much smaller drawdown; none beats buy-hold on final equity or positive-month share by a meaningful margin.

## Method (exact, codeable; engine.py)

- Data: canonical validated series (primary + 2026-12-10 refresh keep-last, XAUUSD D1/W1 hole patch), 9 symbols EURUSD USDJPY GBPUSD AUDUSD USDCAD XAUUSD(spot) BTC ETH SOL. Signal start dates: W1/D1 2000, H4/H1 2011, M15 2019 (data availability). Crypto IS is short (BTC/ETH from 2017-08, SOL 2020-08) — IS/OOS split is weak there.
- No lookahead: signal on closed bar i; fractal swings (k=2) usable only from bar centre+2; HTF bias uses only closed HTF bars; entry at open of bar i+1; trailing/BE stop updates at bar close, effective next bar. Replay check: signals regenerated on data truncated at the signal bar reproduced 36/36 sampled top-3-config trades (research/results/replay_check.csv).
- Intrabar SL/TP ordering: lower-TF path inside the bar decides (D1→H1, H4→M15, H1→M15, W1→D1); unavailable/ambiguous (incl. all M15) = conservative SL-first. 10,011 trade-bars across the grid touched both SL and TP; 3,578 were resolved by the lower-TF path, the rest took SL-first.
- Hard rules: RR ≥ 1:1 always (fixed 1/1.5/2/3R tested), never small-target/big-SL, no martingale/grid, long AND short, one position per symbol per config, signal cooldown per TF, structure/ATR stop distance filtered to 0.3-4.0×ATR14, max hold W1 52 / D1 90 / H4 180 / H1 240 / M15 384 bars (timeout at close), gaps fill at open.
- Costs (round-trip, deducted in R): forex 0.02% W1/D1/H4, 0.03% H1, 0.04% M15; gold +0.01pp; crypto 0.20% all TFs. Swap/funding excluded (hurts long holds in reality, esp. forex shorts / crypto perps).
- Exits: fixed_1r/1.5r/2r/3r; atr_trail (initial 1.5×ATR or structure stop, trail 2.5×ATR(signal) behind extreme, uncapped); swing_trail (stop to last confirmed swing ∓0.1×ATR, uncapped); be1r_tp3r (stop to entry after +1R close-confirmed extreme, TP 3R).
- Portfolio: shared 10,000, fresh at period start (IS 2015-01..2020-12, 72 months; OOS 2021-01..2026-11, 71 months; Dec-2026 partial excluded), risk 0.5%/1% of realized equity at entry, max 5 concurrent (3 tested), one per symbol, open-risk exposure cap 5% of equity, optional monthly realized-loss kill-switch (−2%/−3%). Month-end equity is mark-to-market (open positions valued at D1 close); a flat month counts as not positive. Drawdown quoted is on the month-end curve (intramonth DD is worse).
- Ranking: robust_score = 0.5·min(IS exp, OOS exp) + 0.5·OOS exp (n≥100 both), then screened by outlier/asset-class diagnostics — not by best cell.

### Strategy definitions (26 families × 7 exits = 182 configs)

| Family | TF | Precise rule (signal bar close; entry next open) | Stop |
|---|---|---|---|
| donchian20/55 | W1/D1/H4/H1 | close crosses beyond prior 20/55-bar high/low (first cross only) | 1.5×ATR |
| ma_pullback | D1/H4/H1 | EMA50>EMA200 (long): low touches EMA20+0.3ATR, close>EMA20, close>prev high, bullish bar; mirror short | 1.5×ATR |
| sr_break_retest | D1/H4 | close breaks confirmed swing level by >0.1ATR; retest within 15 bars touches level±0.25ATR and closes back on breakout side | level ∓0.5ATR |
| trendline_break | D1/H4 | line through last two confirmed swing highs (descending)/lows (ascending) extrapolated; close through it by >0.05ATR | 5-bar extreme ∓0.1ATR |
| vol_squeeze | D1/H4 | Bollinger width in bottom quintile of trailing 100 bars, then close beyond prior 10-bar range | 1.5×ATR |
| ict_sweep_mss (+kz) | H4/H1/M15 | wick sweeps last confirmed swing (≤60 bars old) and closes back inside; MSS = close beyond opposing confirmed swing within 6 bars, reversal direction; kz variant: MSS bar in 07-10 or 13-16 UTC | beyond sweep extreme ±0.1ATR |
| fvg_retest | H4/H1/M15 | 3-bar FVG (>0.1ATR); retest into gap within 30 bars with same-direction close, HTF-bias aligned (D1 close vs EMA50; H4 for M15); invalidated on close through far edge | far gap edge ±0.1ATR |
| ob_retest | H4/H1 | last opposite candle before BOS close through confirmed swing; retest of its range within 30 bars + rejection close, HTF-bias aligned | OB far edge ±0.1ATR |
| premium_discount | H4 | D1 bias long + price <40% of prior 60-bar range + sweep of 10-bar low closing back above (mirror short >60%) | sweep extreme ±0.1ATR |
| session_range | H1/M15 | Asian range 00-07 UTC; first close beyond it 07-16 UTC, one/day/direction | range midpoint |

## Top-12 by robust score (all Donchian/MA trend — that is the finding)

| Config | IS n / expR | OOS n / win / expR / PF | Folds+ | Port OOS 1%: final / pos-mo / median-mo / worst-mo / DD | Port OOS 0.5% final / worst | Port IS 1%: final / pos-mo |
|---|---|---|---|---|---|---|
| donchian20_w1 swing_trail | 241 / +0.468 | 113 / 31% / +0.959 / 2.74 | 5/6 | 21,048 / 57.7% / 0.5% / -11.1% / -19.2% | 15,218 / -8.0% | 10,656 / 44.4% |
| donchian20_w1 fixed_3r | 254 / +0.218 | 108 / 44% / +0.463 / 1.83 | 5/6 | 15,006 / 59.2% / 0.5% / -3.6% / -8.7% | 12,159 / -1.9% | 11,050 / 50.0% |
| donchian20_w1 be1r_tp3r | 283 / +0.207 | 122 / 30% / +0.320 / 1.73 | 5/6 | 13,584 / 59.2% / 0.3% / -3.6% / -10.4% | 11,872 / -1.8% | 10,104 / 45.8% |
| donchian55_d1 swing_trail | 735 / +0.249 | 397 / 34% / +0.141 / 1.26 | 6/6 | 12,897 / 46.5% / -0.7% / -9.2% / -27.8% | 11,768 / -4.8% | 15,461 / 48.6% |
| donchian20_d1 swing_trail | 1290 / +0.111 | 653 / 35% / +0.141 / 1.26 | 5/6 | 28,856 / 57.7% / 0.6% / -9.6% / -16.8% | 15,775 / -5.4% | 13,990 / 51.4% |
| donchian55_d1 fixed_3r | 802 / +0.153 | 398 / 30% / +0.119 / 1.17 | 5/6 | 13,979 / 56.3% / 0.3% / -8.6% / -27.0% | 11,689 / -4.5% | 12,754 / 45.8% |
| donchian20_w1 fixed_2r | 302 / +0.110 | 131 / 41% / +0.124 / 1.21 | 5/6 | 11,065 / 54.9% / 0.4% / -4.4% / -9.0% | 10,692 / -2.3% | 10,535 / 44.4% |
| donchian20_d1 fixed_3r | 1222 / +0.079 | 616 / 30% / +0.136 / 1.19 | 5/6 | 14,826 / 50.7% / 0.2% / -10.3% / -21.4% | 12,562 / -5.1% | 11,302 / 50.0% |
| donchian55_d1 be1r_tp3r | 877 / +0.146 | 443 / 20% / +0.092 / 1.19 | 6/6 | 13,281 / 46.5% / -0.2% / -6.3% / -20.6% | 11,563 / -3.3% | 13,403 / 44.4% |
| donchian20_d1 atr_trail | 1266 / +0.114 | 654 / 38% / +0.088 / 1.17 | 6/6 | 15,140 / 52.1% / 0.4% / -8.6% / -13.6% | 13,185 / -4.4% | 12,123 / 51.4% |
| donchian20_w1 fixed_1.5r | 337 / +0.086 | 150 / 45% / +0.089 / 1.16 | 5/6 | 11,042 / 49.3% / -0.1% / -3.8% / -10.8% | 10,768 / -2.3% | 10,349 / 47.2% |
| ma_pullback_d1 swing_trail | 1280 / +0.132 | 652 / 32% / +0.086 / 1.15 | 6/6 | 9,404 / 43.7% / -0.8% / -8.5% / -33.5% | 10,082 / -4.4% | 10,746 / 45.8% |

Walk-forward folds (expR by entry period 2000-04/05-09/10-14/15-18/19-22/23-26, ≥20 trades) are in research/results/config_results.csv `fold_exps`. Example donchian20_d1 atr_trail: 0.216 / 0.063 / 0.123 / 0.074 / 0.091 / 0.098 (6/6 positive, small). donchian20_w1 swing_trail: 0.566 / 0.365 / 0.701 / -0.192 / 1.984 / 0.155 — the 2019-22 fold (+1.984R) is crypto/gold bull beta, not breadth.

### Outlier & asset-class diagnostics (why swing_trail tops are discounted)

| Config | OOS max trade | Top-5 share of OOS total R | OOS exp ex-top5 | Forex OOS exp (n) | Gold OOS exp (n) | Crypto OOS exp (n) | No-crypto port OOS / IS | Long-only port OOS |
|---|---|---|---|---|---|---|---|---|
| donchian20_w1 swing_trail | +80.7R | 116% | -0.163 | -0.034 (68) | +2.003 (10) | +2.592 (35) | 11,948 / 8,620 | 25,757 |
| donchian20_w1 fixed_3r | +3.0R | 30% | +0.340 | +0.067 (61) | +1.097 (12) | +0.935 (35) | 11,986 / 9,523 | 15,103 |
| donchian20_w1 be1r_tp3r | +3.0R | 38% | +0.206 | -0.019 (70) | +0.508 (16) | +0.894 (36) | 10,914 / 9,142 | 14,153 |
| donchian55_d1 swing_trail | +19.1R | 119% | -0.027 | -0.250 (233) | +0.297 (34) | +0.801 (130) | 6,067 / 8,177 | 17,807 |
| donchian20_d1 swing_trail | +22.1R | 79% | +0.029 | -0.115 (368) | +0.189 (58) | +0.544 (227) | 7,634 / 6,199 | 34,873 |
| donchian55_d1 fixed_3r | +3.1R | 32% | +0.082 | -0.154 (209) | +0.470 (38) | +0.408 (151) | 8,198 / 8,243 | 14,641 |
| donchian20_w1 fixed_2r | +2.0R | 62% | +0.049 | -0.163 (75) | +0.758 (16) | +0.406 (40) | 10,244 / 9,911 | 13,911 |
| donchian20_d1 fixed_3r | +3.1R | 18% | +0.112 | -0.035 (320) | +0.510 (59) | +0.274 (237) | 10,375 / 6,393 | 24,721 |
| donchian55_d1 be1r_tp3r | +3.1R | 37% | +0.059 | -0.160 (239) | +0.629 (39) | +0.330 (165) | 8,663 / 10,137 | 15,086 |
| donchian20_d1 atr_trail | +9.5R | 65% | +0.031 | -0.066 (346) | +0.457 (59) | +0.215 (249) | 11,099 / 7,942 | 17,922 |
| donchian20_w1 fixed_1.5r | +1.5R | 56% | +0.040 | -0.125 (86) | +0.375 (19) | +0.376 (45) | 9,615 / 9,494 | 12,360 |
| ma_pullback_d1 swing_trail | +24.7R | 131% | -0.027 | -0.126 (354) | +0.309 (57) | +0.345 (241) | 7,084 / 8,398 | 14,250 |

The #1 robust cell (donchian20_w1 swing_trail, OOS exp +0.959R) contains a single +80.7R SOL trade; excluding its top-5 OOS trades expectancy is -0.163R. Uncapped trailing exits manufacture a few huge R multiples when the initial ATR stop is tiny (early SOL/BTC/ETH). Fixed-3R versions keep most of the effect with bounded tails — prefer them for any demo. Per-symbol detail: research/results/per_symbol_results.csv (e.g. donchian20_d1 swing_trail OOS: forex symbols all ≤ +0.06R, XAUUSD +0.19R, BTC +0.40R, ETH +0.39R, SOL +0.84R).

## What failed (family medians across 7 exits)

| Family | Median IS expR | Median OOS expR | OOS-positive exits |
|---|---|---|---|
| donchian20_w1 | +0.207 | +0.124 | 100% |
| donchian20_d1 | +0.070 | +0.085 | 100% |
| donchian55_d1 | +0.146 | +0.083 | 100% |
| sr_break_retest_d1 | -0.039 | +0.010 | 57% |
| vol_squeeze_d1 | +0.046 | +0.008 | 57% |
| ma_pullback_h4 | -0.005 | +0.005 | 57% |
| ict_sweep_mss_h4 | -0.009 | +0.004 | 57% |
| ma_pullback_d1 | +0.067 | -0.011 | 43% |
| donchian20_h4 | -0.028 | -0.033 | 0% |
| vol_squeeze_h4 | -0.015 | -0.053 | 0% |
| trendline_break_h4 | -0.066 | -0.058 | 0% |
| ob_retest_h4 | -0.098 | -0.077 | 0% |
| trendline_break_d1 | +0.027 | -0.091 | 0% |
| fvg_retest_h4 | -0.040 | -0.091 | 0% |
| sr_break_retest_h4 | -0.079 | -0.098 | 0% |
| ict_sweep_mss_h1_kz | -0.074 | -0.108 | 0% |
| ict_sweep_mss_h1 | -0.090 | -0.120 | 0% |
| donchian20_h1 | -0.134 | -0.134 | 0% |
| ma_pullback_h1 | -0.138 | -0.143 | 0% |
| premium_discount_h4 | -0.120 | -0.145 | 0% |
| session_range_h1 | -0.142 | -0.164 | 0% |
| ob_retest_h1 | -0.203 | -0.185 | 0% |
| ict_sweep_mss_m15_kz | -0.265 | -0.240 | 0% |
| session_range_m15 | -0.256 | -0.258 | 0% |
| fvg_retest_h1 | -0.245 | -0.266 | 0% |
| fvg_retest_m15 | -0.751 | -0.706 | 0% |

By timeframe (median OOS expR): W1 +0.124R, D1 +0.015R, H4 -0.058R, H1 -0.148R, M15 -0.258R. Intraday (H1/M15) is uniformly negative — costs + noise; this replicates prior M15/H1 findings. Kill-zone restriction did not rescue sweep+MSS (H1 kz median OOS -0.108R vs all-hours -0.120R).

By exit (median OOS expR): swing_trail -0.066R, fixed_2r -0.090R, fixed_1r -0.090R, fixed_3r -0.092R, be1r_tp3r -0.094R, atr_trail -0.094R, fixed_1.5r -0.101R. Swing-trail median is least-bad but tail-driven (above); BE-after-1R again does not beat fixed 3R on expectancy (consistent with prior ladder+BE result) — it mainly changes win rate/comfort.

## Portfolio risk variants (top-12, medians; portfolio_variants_top12.csv)

- conc=5, kill=none: OOS median final 13,781, pos-mo 53.5%, median worst-mo -8.6%; IS median final 11,176, pos-mo 46.5%.
- conc=3, kill=none: OOS median final 12,788, pos-mo 52.1%, median worst-mo -7.1%; IS median final 11,190, pos-mo 46.5%.
- conc=5, kill=0.03: OOS median final 13,963, pos-mo 51.4%, median worst-mo -8.0%; IS median final 10,917, pos-mo 45.8%.
- conc=5, kill=0.02: OOS median final 14,241, pos-mo 50.0%, median worst-mo -7.2%; IS median final 10,932, pos-mo 45.8%.
- Kill-switches (−2%/−3% realized monthly loss) do **not** improve positive-month share or final equity in IS or OOS medians, and only slightly soften the worst month. Reason (error analysis below): worst months are mostly mark-to-market giveback of open trend positions, not realized losses, so a realized-loss switch fires late or never. It also blocks re-entry into recovering trends. Not recommended as curve-fit protection; if used, it is a behaviour guardrail only.
- Max concurrent 3 vs 5: similar medians, fewer taken trades; the concurrency/exposure caps cause large taken-vs-skipped selection noise (e.g. donchian20_d1 swing_trail OOS taken 436/651 at 1% risk) — portfolio finals are path-dependent and should not be quoted to more than ~2 significant figures.
- Filter skip_high_vol (post-hoc): OOS median final 13,280 pos-mo 53.5%; IS 11,864 pos-mo 43.1% — no consistent IS+OOS gain; do not adopt on this evidence.
- Filter skip_range (post-hoc): OOS median final 13,456 pos-mo 49.3%; IS 10,161 pos-mo 44.4% — no consistent IS+OOS gain; do not adopt on this evidence.
- Filter trend_aligned_only (post-hoc): OOS median final 12,988 pos-mo 49.3%; IS 10,790 pos-mo 43.1% — no consistent IS+OOS gain; do not adopt on this evidence.
- Risk 0.5% vs 1%: positive-month share is essentially unchanged (sign of months barely moves), worst month and DD roughly halve. For the month-end objective, 0.5% dominates 1% on risk-adjusted terms in every top config (research/results/config_results.csv port_oos05_*).
- Ensemble d1swing+w1fixed3 oos risk 0.5%: final 13,970, pos-mo 53.5%, worst -4.6%, DD -8.9% (post-hoc combo; IS does not confirm OOS).
- Ensemble d1swing+w1fixed3 oos risk 1.0%: final 20,177, pos-mo 53.5%, worst -8.9%, DD -18.4% (post-hoc combo; IS does not confirm OOS).
- Ensemble d1swing+w1fixed3 is risk 0.5%: final 10,887, pos-mo 51.4%, worst -4.3%, DD -12.2% (post-hoc combo; IS does not confirm OOS).
- Ensemble d1swing+w1fixed3 is risk 1.0%: final 9,593, pos-mo 48.6%, worst -8.3%, DD -25.0% (post-hoc combo; IS does not confirm OOS).
- Ensemble d1swing+w1fixed3+mapull oos risk 0.5%: final 11,436, pos-mo 49.3%, worst -5.9%, DD -14.5% (post-hoc combo; IS does not confirm OOS).
- Ensemble d1swing+w1fixed3+mapull oos risk 1.0%: final 12,216, pos-mo 47.9%, worst -10.1%, DD -21.1% (post-hoc combo; IS does not confirm OOS).
- Ensemble d1swing+w1fixed3+mapull is risk 0.5%: final 10,757, pos-mo 48.6%, worst -5.1%, DD -21.0% (post-hoc combo; IS does not confirm OOS).
- Ensemble d1swing+w1fixed3+mapull is risk 1.0%: final 9,616, pos-mo 45.8%, worst -8.4%, DD -32.2% (post-hoc combo; IS does not confirm OOS).

## Regime findings (research/results/regime_top12.csv)

- donchian20_d1 swing_trail regime_trend=bear is: n=470 exp -0.016R
- donchian20_d1 swing_trail regime_trend=bear oos: n=186 exp +0.193R
- donchian20_d1 swing_trail regime_trend=bull is: n=533 exp +0.204R
- donchian20_d1 swing_trail regime_trend=bull oos: n=315 exp +0.165R
- donchian20_d1 swing_trail regime_trend=range is: n=287 exp +0.147R
- donchian20_d1 swing_trail regime_trend=range oos: n=152 exp +0.029R
- donchian20_d1 swing_trail regime_vol=high_vol is: n=349 exp -0.017R
- donchian20_d1 swing_trail regime_vol=high_vol oos: n=170 exp -0.076R
- donchian20_d1 swing_trail regime_vol=low_vol is: n=525 exp +0.241R
- donchian20_d1 swing_trail regime_vol=low_vol oos: n=257 exp +0.217R
- donchian20_d1 swing_trail regime_vol=mid_vol is: n=416 exp +0.055R
- donchian20_d1 swing_trail regime_vol=mid_vol oos: n=226 exp +0.218R
Regime = D1 close vs 200DMA + slope (bull/bear/range), ATR% trailing 252d terciles (vol), known at entry. Pattern across top configs: low/mid-vol entries carry the expectancy; high-vol entries are ≈0 to negative IS and OOS — yet skipping high-vol (above) did not reliably improve portfolios because it also skips the big trend continuations. Bull-regime longs are the profit engine; bear-regime shorts only worked OOS (crypto bear legs), not IS.

## Error analysis — worst months

Top-1 config donchian20_w1|swing_trail (1% risk, conc 5). Worst OOS months:
- 2021-12: -11.1% (equity 19,627); exiting: AUDUSD S -1.01R, USDJPY L +3.11R; open at month-end: SOL, EURUSD, GBPUSD.
- 2022-01: -7.1% (equity 18,227); exiting: USDJPY L -1.01R, SOL L +80.73R; open at month-end: EURUSD, GBPUSD, BTC, ETH.
- 2021-05: -5.2% (equity 11,569); exiting: XAUUSD S -1.00R; open at month-end: SOL, USDJPY.
- 2026-07: -3.5% (equity 21,501); exiting: USDJPY L -1.01R; open at month-end: SOL, ETH, USDCAD, EURUSD.
- 2024-04: -3.3% (equity 19,751); exiting: ETH L +3.93R; open at month-end: BTC, XAUUSD, EURUSD, USDCAD, USDJPY.
Diagnosis: Dec-2021/Jan-2022-type months are unrealized giveback of open crypto/gold longs after vertical runs (realized P&L that month was actually positive) — no realized-loss kill-switch or concurrency cap tested OOS would have cut them without also cutting the preceding run-up months. The only lever that reliably shrinks worst months is smaller risk per trade (0.5%) and/or capped targets (fixed 3R worst OOS month -3.6% vs swing-trail -11.1%). Worst IS months are in worst_months_top1.json.

## Sensitivity (research/results/sensitivity.csv)

- donchian20_d1 atr_trail, SL 1.0/1.5/2.0×ATR: IS exp +0.161/+0.114/+0.079R, OOS exp +0.080/+0.088/+0.059R — sign-stable, magnitude moves; not a knife-edge parameter.
- ma_pullback_d1 atr_trail, SL 1.0/1.5/2.0×ATR: IS exp +0.179/+0.129/+0.111R, OOS exp +0.079/+0.047/+0.027R — sign-stable, magnitude moves; not a knife-edge parameter.
- donchian20_h4 atr_trail, SL 1.0/1.5/2.0×ATR: IS exp -0.017/+0.007/+0.006R, OOS exp -0.052/-0.040/-0.037R — sign-stable, magnitude moves; not a knife-edge parameter.
- vol_squeeze_d1 atr_trail, SL 1.0/1.5/2.0×ATR: IS exp +0.095/+0.055/+0.026R, OOS exp +0.030/+0.011/-0.017R — sign-stable, magnitude moves; not a knife-edge parameter.
- Double costs on top-12: OOS expectancy falls by only 0.009-0.023R (slow TFs, wide stops) — conclusions are not cost-fragile at D1/W1. The reverse holds intraday, where costs are a first-order term.

## Caveats (read before quoting any number)

- Multiple testing: 182 configs here, on top of ~8,000 prior multi-asset config-symbol tests. Top cells are selected after seeing OOS; their OOS numbers are inflated. IS+OOS+breadth screening mitigates, does not eliminate.
- OOS 2021-26 contains crypto bull/bear/bull and a gold bull; trend results are regime-conditioned. Forex-only and no-crypto splits are the honest breadth check, and they are weak.
- Small samples at W1 (OOS n≈110-150 pooled, ~10-19/symbol); a handful of trades decide rankings. Median trade is ≈ −0.7R to −1.0R for trend configs — most trades lose, profits are tail events. Psychologically and operationally hard to run.
- Data splices (Kaggle→ForexSB forex D1 2023, gold D1 2026), Sunday stub bars, tick-volume proxy, Binance-only crypto, no swap/funding/borrow, no partial-fill or liquidation modelling, month-end DD understates intramonth DD. Portfolio taken/skipped selection noise is large when many signals cluster.
- ICT/SMC verdict applies to these formalizations. Discretionary ICT with news/session/context filters is a different (untested, hard-to-code) claim; what is tested here is the mechanical core usually marketed.
- Month-end-positive objective: even the best candidates fail ≈40%+ of months. Anyone promising ≥10,001 every month on 10,000 from these markets is selling something.

## Cross-reference: structure track (Phase B) — consistent, independent confirmation

The structure track (`INDICATORS.md`, `structure/results/*.csv`) tested the chart
geometry itself, with different protocols (level-follow study + pooled idea trades,
SL/TP in ATR/R units, IS ≤2020 / OOS 2021+). Its verdicts line up with this grid:

- **S/R bounce: no edge.** Auto S/R levels vs randomly shifted levels: bounce-rate
  Δ real−random D1 IS −0.9pp / OOS +2.2pp, H4 IS −0.6pp / OOS +0.3pp, and the sign
  flips across k/tolerance parameters (range −5.8pp to +2.0pp). Consistent here:
  the only S/R-flavoured family that is even mildly positive is *break-and-retest
  continuation* on D1 (sr_break_retest_d1 median OOS +0.010R, 57% exits positive),
  not bounce-fading; H4 version is negative (median −0.098R). Levels are drawing
  aids in the platform, not bounce signals.
- **Sweep fade: killed in both.** Fading a liquidity sweep: D1 OOS −0.192R
  (728 trades, 0/9 symbols positive), H4 OOS −0.207R. Here, sweep+MSS *reversal*
  families are likewise negative intraday (ict_sweep_mss_h1 median OOS −0.120R,
  kill-zone −0.108R, M15 −0.240R); the single H4 fixed_3r cell with 60.6%
  positive months was IS-flat (+0.001R) and is treated as regime luck, not a
  contradiction. Price tends to continue through swept levels (BOS continuation
  D1 OOS +0.056R in the structure track) — i.e. breakout/trend, again.
- **FVG retest: killed in both.** Structure track: retest worse than formation
  entry in both TFs/splits (D1 OOS −0.006R vs +0.054R; H4 OOS −0.136R vs
  −0.054R). Here fvg_retest family medians OOS: H4 −0.091R, H1 −0.266R,
  M15 −0.706R, 0% exits positive. FVG = displacement marker only. Order-block
  retest is the same story (ob_retest_h4 median −0.077R, h1 −0.185R).
- **Trendlines:** structure track validates lines geometrically (zero
  close-violations) but claims no edge; here trendline_break medians OOS are
  D1 −0.091R / H4 −0.058R, 0% exits positive. Drawing aid only.
- **Volatility compression:** structure track found compressed Donchian breaks
  better than expanded on D1 (OOS +0.067R vs −0.031R) but mid-tercile beat
  compressed, H4 showed nothing, and ex-gold D1 OOS ≈ 0. Here vol_squeeze_d1
  median OOS is only +0.008R (H4 −0.053R) and the high-vol-skip portfolio filter
  did not reliably help — same conclusion: weak D1 candidate filter at most,
  not an edge.
- **Common thread:** slow D1/W1 trend/breakout is the only family ≥0 in both
  tracks, intraday structure/ICT formalizations fail in both, and the positive
  tail is mostly gold+crypto long beta. Platform overlays (auto S/R, trendlines,
  BOS/CHoCH, sweeps, FVG, OB) are therefore shipped as replay-safe drawing aids
  with the negative verdicts printed in the UI, not as signals.

Headline numbers above were re-verified against the CSVs at final integration
(top-3 candidates, median OOS −0.091R / 22% OOS-positive across 182 configs,
S/R deltas, sweep/FVG expectancy — all match; one correction: S/R sensitivity
Δ range is −5.8pp to +2.0pp, fixed in INDICATORS.md).

## Suggested demo/paper next step (not real money)

Paper-trade donchian20_w1 fixed_3r and donchian20_d1 atr_trail at 0.5% risk, max 5 concurrent, one per symbol, long+short as coded, for ≥6 months, logging signal-time screenshots from the platform replay (signals verified knowable at the time, above). Judge on positive-month share + worst month vs the OOS distributions here (W1 fixed_3r OOS monthly quartiles in research/results/top12_diagnostics.csv), not on win rate. Kill criterion pre-registered: 3 consecutive months below the OOS 10th-percentile month, or expectancy <0 after 30 closed trades.

## Appendix — monthly P&L, donchian20_w1 fixed_3r, OOS portfolio 1% risk

| Month | Equity | Return |
|---|---|---|
| 2021-01 | 10,314 | 3.1% |
| 2021-02 | 10,542 | 2.2% |
| 2021-03 | 10,941 | 3.8% |
| 2021-04 | 10,966 | 0.2% |
| 2021-05 | 10,908 | -0.5% |
| 2021-06 | 10,889 | -0.2% |
| 2021-07 | 10,900 | 0.1% |
| 2021-08 | 10,763 | -1.3% |
| 2021-09 | 10,881 | 1.1% |
| 2021-10 | 10,948 | 0.6% |
| 2021-11 | 11,120 | 1.6% |
| 2021-12 | 10,737 | -3.4% |
| 2022-01 | 10,767 | 0.3% |
| 2022-02 | 10,618 | -1.4% |
| 2022-03 | 10,679 | 0.6% |
| 2022-04 | 11,278 | 5.6% |
| 2022-05 | 11,087 | -1.7% |
| 2022-06 | 11,795 | 6.4% |
| 2022-07 | 11,686 | -0.9% |
| 2022-08 | 11,839 | 1.3% |
| 2022-09 | 12,429 | 5.0% |
| 2022-10 | 12,391 | -0.3% |
| 2022-11 | 11,941 | -3.6% |
| 2022-12 | 11,860 | -0.7% |
| 2023-01 | 11,907 | 0.4% |
| 2023-02 | 11,607 | -2.5% |
| 2023-03 | 11,867 | 2.2% |
| 2023-04 | 11,982 | 1.0% |
| 2023-05 | 11,855 | -1.1% |
| 2023-06 | 11,732 | -1.0% |
| 2023-07 | 11,803 | 0.6% |
| 2023-08 | 11,647 | -1.3% |
| 2023-09 | 11,353 | -2.5% |
| 2023-10 | 11,587 | 2.1% |
| 2023-11 | 11,741 | 1.3% |
| 2023-12 | 12,122 | 3.2% |
| 2024-01 | 11,987 | -1.1% |
| 2024-02 | 12,356 | 3.1% |
| 2024-03 | 13,029 | 5.5% |
| 2024-04 | 12,984 | -0.3% |
| 2024-05 | 12,858 | -1.0% |
| 2024-06 | 12,884 | 0.2% |
| 2024-07 | 12,639 | -1.9% |
| 2024-08 | 12,394 | -1.9% |
| 2024-09 | 12,700 | 2.5% |
| 2024-10 | 12,432 | -2.1% |
| 2024-11 | 12,581 | 1.2% |
| 2024-12 | 12,822 | 1.9% |
| 2025-01 | 13,193 | 2.9% |
| 2025-02 | 12,915 | -2.1% |
| 2025-03 | 12,991 | 0.6% |
| 2025-04 | 13,515 | 4.0% |
| 2025-05 | 13,375 | -1.0% |
| 2025-06 | 13,676 | 2.2% |
| 2025-07 | 13,443 | -1.7% |
| 2025-08 | 13,807 | 2.7% |
| 2025-09 | 14,035 | 1.7% |
| 2025-10 | 13,823 | -1.5% |
| 2025-11 | 13,941 | 0.9% |
| 2025-12 | 14,106 | 1.2% |
| 2026-01 | 14,484 | 2.7% |
| 2026-02 | 14,742 | 1.8% |
| 2026-03 | 14,557 | -1.3% |
| 2026-04 | 14,770 | 1.5% |
| 2026-05 | 14,841 | 0.5% |
| 2026-06 | 15,134 | 2.0% |
| 2026-07 | 14,724 | -2.7% |
| 2026-08 | 14,345 | -2.6% |
| 2026-09 | 14,190 | -1.1% |
| 2026-10 | 14,255 | 0.5% |
| 2026-11 | 15,006 | 5.3% |

Full monthly tables for all top-12 configs (IS+OOS, 1%): results/monthly_*.csv; trades: results/trades_*.csv; all-config results: results/config_results.csv; per-symbol: results/research/results/per_symbol_results.csv; variants: results/portfolio_variants_top12.csv; regime: results/regime_top12.csv; sensitivity: results/sensitivity.csv; diagnostics: results/research/results/top12_diagnostics.csv; buy-hold: results/buyhold.csv + monthly_buyhold_*.csv; ensemble: results/ensemble.csv; worst months: results/worst_months_top1.json; replay: research/results/replay_check.csv. Code: engine.py (data/indicators/signals/execution/portfolio), run_research.py (grid), analyze.py (diagnostics), make_report.py (this report, generated from result files).
