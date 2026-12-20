# Auto chart structure + indicators — definitions, validation, verdicts, platform integration (final, 2026-12-11)

Scope: EURUSD, USDJPY, GBPUSD, AUDUSD, USDCAD, XAUUSD **spot only** (never GC=F), BTC, ETH, SOL;
TFs W1/D1/H4/H1/M15 for code/overlays, D1+H4 (+W1 counts) for validation.
Data: canonical series exactly as `validate_data.load_canonical` (primary CSV + 2026-12-10 refresh
keep-last; XAUUSD D1 hole patch + W1 rebuild), re-implemented read-only in `data_loader.py`.
Prices never altered. Objective context: month-end positive outcome, RR ≥ 1:1, long+short,
**no profit guarantee, demo/paper only**. Prior findings reused (multi-asset/spot-max/RR reports):
trend/breakout ≥ reversion, H1/M15 worst, gold breadth healthiest, forex no proven edge — this
track tests structure/indicator definitions against that backdrop instead of redoing the grid.

**Replay rule (everything below):** an object is knowable only at close of its `knowable_idx` bar.
Replay at bar T may show/use only `knowable_idx ≤ T`, with statistics (strength, touches,
mitigation) computed from bars ≤ T. This is unit-tested by truncation invariance: detecting on
`bars[:T+1]` equals detecting on the full series and filtering to `knowable_idx ≤ T`
(swings, BOS/CHoCH, sweeps, FVG, order blocks, S/R, trendlines, EMA/ATR/RSI).

## 1. Indicators (`structure/indicators.py`, JS port in `platform/overlays.js`)

All causal; warm-up = NaN. Hand-computed unit tests in `structure/tests/test_all.py` (17 tests, all pass);
JS port checked against the same hand values in `test_overlays.js`, and against the Python
implementation object-for-object on the embedded XAUUSD D1 window (401 swings, 28 S/R,
6 trendlines, 126 BOS/CHoCH, 58 sweeps, 283 FVG, 186 OB — identical, incl. top S/R level/strength).

| Indicator | Definition (exact) | Params | Knowable |
|---|---|---|---|
| SMA / EMA | EMA k=2/(n+1), seeded by SMA of first n at idx n−1 | EMA set 9/21/50/200 | close of bar i |
| ATR (Wilder) | TR incl. gaps; seed = mean TR[1..n] at idx n, then Wilder smoothing | 14 | close i |
| RSI (Wilder) | seed mean gain/loss of first n diffs at idx n; 100 if avg loss 0 | 14 | close i |
| MACD | EMA12−EMA26; signal = EMA9 of MACD line over its valid segment (SMA-seeded); hist = line−signal | 12/26/9 | close i |
| Bollinger | SMA20 ± 2·population-std(20), window incl. current | 20, 2 | close i |
| Donchian | **prior-n channel excl. current bar**: upper[i]=max(high[i−20:i]) — a close beyond it is a real breakout at that close (incl-current variant available) | 20 | close i |
| Session VWAP | UTC-calendar-day reset, typical price (H+L+C)/3, volume-weighted | intraday only | close i |
| Relative volume | v[i] / mean(v[i−20:i]) | 20 | close i |

Caveats: forex/gold volume is a tick-count proxy, so VWAP/relative-volume there are activity
proxies, not traded-volume VWAP; VWAP on D1/W1 is degenerate (one bar per session) and is not
exported for those TFs. No indicator here is claimed to have standalone edge — prior work already
showed MACD/MA-cross ≈ trend beta and RSI/Bollinger-fade negative at the median.

## 2. Structure definitions (`structure/structure_detect.py`, ported in `platform/overlays.js`)

| Object | Definition (exact, defaults) | Confirmation lag / knowable |
|---|---|---|
| Swing high/low | Fractal k=2: high[i] > k highs left and ≥ k highs right (earliest of equal plateau wins); mirror for lows. Optional ATR prominence filter: range over [i−k, i+k] ≥ `atr_mult`·ATR14[i] (default off, 0.5 sensible) | **i+k** (pivot drawn at i, knowable 2 bars later) |
| S/R zones | At `asof`: confirmed swings in last 500 bars clustered by price, tolerance 0.25·ATR[asof] around cluster median; touches = members ≥5 bars apart, need ≥2; level = recency-weighted mean (half-life 250 bars), zone = [min,max] of touch prices, strength = Σ 0.5^(age/250), side vs close[asof]. Highs+lows clustered together (flipped levels count) | asof (recompute per replay bar) |
| Trendlines | Pairs of confirmed same-side swings (lookback 300, ≥10 bars apart, \|slope\| ≤ 0.20 ATR/bar); valid iff no close i1..asof violates line by >0.25 ATR and ≥2 swing touches within 0.25 ATR; score = touches + recency bonus; top 3/side, de-duplicated | confirm of 2nd anchor |
| BOS / CHoCH | Alternating confirmed swings (consecutive same-kind collapsed to most extreme); close through most recent protected swing high/low = BOS if with prevailing trend (or first), CHoCH if against; trend flips, level consumed. Both levels crossed in one bar → only bar-direction event (intrabar order unknowable) | close of break bar |
| Liquidity sweep | Wick beyond a swing confirmed **strictly before** the bar, close back inside; depth recorded in ATR; each swing swept once | close of sweep bar |
| FVG | Bullish low[i] > high[i−2], zone [high[i−2], low[i]] (mirror bearish), size ≥ 0.10·ATR[i]; status open/touched/filled as of a given bar | close i |
| Order block | Last opposite-close candle within 3 bars before a displacement close through its extreme with displacement ≥ 1.5·ATR; zone = full candle range; status open/touched/invalidated (close through far side) | close of displacement bar |

These are drawing/testing conventions. "Order block"/"liquidity" names do not imply evidence of
institutional orders — §4–5 test whether the geometry predicts anything.

Density sanity (`structure/results/structure_counts.csv`, 27 symbol×TF): swings ≈ 24–29 per 100 bars at
k=2 on every TF (so k=2 structure is *frequent*, not selective); e.g. XAUUSD D1 (5,831 bars):
1,555 swings, 249 BOS, 236 CHoCH, 234 sweeps, 1,111 FVGs, 722 order blocks. EURUSD D1
(12,112 bars): 3,206 swings, 560 BOS, 494 CHoCH, 482 sweeps, 3,360 FVGs. FVGs are common:
within 30 D1 bars, 75.0% IS / 73.9% OOS are fully filled, ~11–12% touched-only, ~13–15% still
open (`structure/results/fvg_descriptive.csv`) — an unfilled FVG is the exception, not a magnet by default.

## 3. S/R validation vs random levels — the headline negative

Method: every 60 bars (D1 and H4, all 9 symbols), compute auto S/R as of that bar; keep levels
0.5–6 ATR from price; follow 60 bars. Touch = price reaches within 0.25 ATR of level. After
touch, resolved within 30 bars as **bounce** (moves 1.0 ATR away before a close 0.5 ATR through)
or **break** (close through first). Baseline: same level shifted by a random 1–4 ATR (seed 42),
same evaluation. Note bounce≫break even for random levels (~60/40) because the bounce test uses
intraday extremes and the break test uses closes — that asymmetry is exactly why the random
baseline matters and why raw "bounce rate" claims for S/R are meaningless without it.

`structure/results/sr_validation_summary.csv`:

| TF | Split | Real levels | Touch rate real / random | Resolved | Bounce real | Bounce random | Δ |
|---|---|---:|---|---:|---:|---:|---:|
| D1 | IS (≤2020) | 8,243 | 55.4% / 59.6% | 4,567 | 59.3% | 60.2% | **−0.9pp** |
| D1 | OOS (2021+) | 3,217 | 57.2% / 60.3% | 1,840 | 61.8% | 59.6% | +2.2pp |
| H4 | IS | 22,918 | 60.6% / 63.2% | 13,896 | 58.5% | 59.1% | −0.6pp |
| H4 | OOS | 19,213 | 59.5% / 61.7% | 11,432 | 60.5% | 60.2% | +0.3pp |

Real levels are touched *less* often than shifted ones (they sit at prior extremes, mean distance
≈3.05–3.09 ATR vs ≈2.89–2.92 for random — a confound that, if anything, should flatter bounce
rates). Parameter sensitivity on D1 (`structure/results/sr_sensitivity.csv`, k ∈ {2,3,5} × tol ∈
{0.15,0.25,0.40} ATR): real−random bounce Δ ranges −5.8pp to +2.0pp across the 18 IS/OOS parameter cells and **flips sign
across parameters** (e.g. k=2/tol=0.15 OOS −2.4pp; k=3/tol=0.40 OOS +1.7pp; k=5 OOS negative at
all tolerances, worst k=5/tol=0.40 OOS −5.8pp). (Range corrected at final integration:
recomputed cell-by-cell from `structure/results/sr_sensitivity.csv`.) No parameter choice is robustly better than random.

**Verdict: auto S/R zones as defined are a legitimate drawing aid (they mark where price turned
before) but show no reliable bounce edge over random levels. Do not trade bounces off them on
this evidence; strength/touch counts should not be presented to the user as predictive.**

### Idea 4 — level freshness (hypothesis: long-untouched / rarely-tested levels bounce more,
because resting liquidity there is unconsumed) — **killed**
`structure/results/sr_freshness.csv` (real levels, D1+H4 pooled, resolved only): bounce by age of last
touch IS 58.1% (≤50 bars) / 59.1% (51–150) / 59.7% (>150); OOS 59.8% / 61.6% / 61.6% — a small
monotone tilt, but there is no matching random-level split to show it exceeds the mechanical
distance effect (older levels are farther away), and by touch count it reverses OOS (2 touches
62.5% > 3 touches 60.6% > 4+ 59.6%). Not usable as a filter without a distance-matched baseline;
reported as negative/inconclusive, not pursued.

## 4. Three new-idea tests (hypothesis stated first, then result)

Common protocol: signal at close t, enter open t+1, non-overlapping per symbol/variant,
SL-first if SL+TP in one bar, gap fills at open, costs = prior convention (forex/gold 0.02% RT
D1/H4, crypto 0.20% RT; no slippage/swap/funding — optimistic). IS ≤2020, OOS 2021+, 9 symbols
pooled. Full trades in `structure/results/idea_trades.csv`, summary `structure/results/idea_summary.csv`,
t-stats `structure/results/idea_tstats.csv`, forward returns `structure/results/idea_forward_returns.csv`,
breadth `structure/results/idea_breadth_oos_d1.csv`, decomposition `structure/results/idea_decomposition_oos_d1.csv`.

### Idea 1 — Volatility-compression breakout quality
*Hypothesis:* prior work shows breakout/trend is the only family ≥0 and chasing expanded moves
hurts. A Donchian-20 break after volatility compression (ATR14/close in bottom tercile of its
trailing-252-bar causal distribution) should follow through better than a break when volatility
is already expanded (top tercile). Exit: SL 1.5 ATR, TP 2R, timeout 60 bars.

| Group | TF | IS trades / expR | OOS trades / expR | OOS win% |
|---|---|---|---|---:|
| Donchian all (baseline) | D1 | 2,028 / +0.061 | 786 / +0.008 | 34.9% |
| Compressed (≤33rd pct) | D1 | 915 / **+0.112** | 376 / **+0.067** | 36.7% |
| Mid | D1 | 684 / +0.020 | 252 / +0.102 | 37.7% |
| Expanded (≥67th pct) | D1 | 755 / +0.020 | 252 / −0.031 | 33.7% |
| Compressed | H4 | 2,073 / −0.053 | 1,633 / −0.012 | 35.2% |
| Expanded | H4 | 2,127 / −0.047 | 1,756 / −0.002 | 35.1% |

Forward-10-bar signed return (ATR units) agrees on D1 IS (compressed +0.326 vs expanded +0.059)
but not OOS (compressed +0.057, mid +0.218, expanded −0.026) and not on H4.
**Verdict: weak/partial.** Compression > expansion on D1 in both splits (the hypothesised
contrast), but mid-tercile beats compressed OOS, H4 shows nothing, and D1 OOS compressed is
gold-driven: XAUUSD +0.756R over 34 trades; ex-XAUUSD expectancy ≈ −0.001R, forex-only −0.123R,
crypto +0.177R, only 4/9 symbols positive. Keep only as a *candidate filter for D1 breakout
research / paper watch*, not as an edge. t-stat OOS D1 compressed = 0.90 — not significant.

### Idea 2 — Liquidity-sweep reclaim reversal
*Hypothesis:* ICT-style claim — a wick through a swing high/low that closes back inside marks
exhaustion/stop-hunt, so fading the sweep (SL beyond sweep extreme +0.25 ATR, TP 1.5R,
timeout 30) should beat continuing with structure (BOS entry, same exit).

| Group | TF | IS trades / expR | OOS trades / expR | OOS win% |
|---|---|---|---|---:|
| Sweep reversal | D1 | 1,760 / −0.141 | 728 / **−0.192** | 34.3% |
| Sweep reversal | H4 | 4,547 / −0.211 | 4,062 / **−0.207** | 36.4% |
| BOS continuation (baseline) | D1 | 2,703 / +0.033 | 981 / +0.056 | 43.9% |
| BOS continuation | H4 | 6,811 / −0.010 | 5,644 / −0.036 | 41.3% |

Sweep reversal is negative in **all 9 symbols** D1 OOS (0/9 positive), t = −4.4 D1 OOS and
−11.0 H4 OOS; signed forward-10 return after a sweep, in the fade direction, is −0.243 ATR
D1 OOS — i.e. price tends to *continue* through the swept level, the opposite of the claim.
**Verdict: killed.** On this data a sweep is closer to a breakout tell than a reversal signal.
(Trading the continuation directly is just BOS with a worse entry; BOS D1 itself is only
+0.056R OOS, t=1.45, 5/9 symbols positive, H4 negative — consistent with prior "trend ≈ beta,
no proven edge".) Sweeps remain a chart marker, not a fade signal.

### Idea 3 — FVG first-retest entry
*Hypothesis:* displacement leaves an FVG; waiting for the first retest of the zone (within 30
bars, close still on origin side) gives a better entry than chasing at formation, with SL beyond
the far side of the zone +0.25 ATR, TP 1.5R, timeout 30. Baseline: enter at formation, same exit.

| Group | TF | IS trades / expR | OOS trades / expR | OOS win% |
|---|---|---|---|---:|
| FVG retest | D1 | 4,099 / −0.031 | 1,477 / −0.006 | 41.7% |
| FVG formation (baseline) | D1 | 4,026 / +0.032 | 1,418 / +0.054 | 44.2% |
| FVG retest | H4 | 9,283 / −0.076 | 7,772 / −0.136 | 39.3% |
| FVG formation | H4 | 9,037 / −0.046 | 7,612 / −0.054 | 41.5% |

Retest is worse than formation in both TFs and both splits (H4 OOS t = −9.9); waiting for the
retest systematically selects the displacements that are already failing. Formation entry on D1
(+0.054R OOS, t=1.70, 6/9 symbols positive, ex-XAU +0.046R) is really just a displacement/
momentum entry — same family as BOS/Donchian, same "mild D1 trend effect, H4 negative" pattern,
not evidence FVG geometry adds anything. **Verdict: retest idea killed; FVG = displacement
marker only.**

## 5. Platform integration (both versions, 2026-12-11)

Shared pure module `platform/overlays.js` (UMD, no DOM — same pattern as `scale_math.js`):
loaded by `platform/index.html` before `app.js`, served by `platform/server.py` at
`/overlays.js`, and inlined into `platform/standalone.html` by `build_standalone.py`
(`__OVERLAYS__` placeholder). It is a faithful port of `structure/indicators.py` +
`structure/structure_detect.py` (verified object-for-object vs Python, §1).
`structure/overlay.py` + `structure/OVERLAY_SCHEMA.json` + sample JSON in
`structure/overlays/` remain as the export format; the platform computes live in JS
instead of consuming pre-generated JSON, because S/R levels, trendlines and FVG/OB
*status* are as-of computations that must be recomputed at the replay bar.

Controls (both versions, "ƒx Indicators" button opens a wrapping toggle bar with
40–44px tap targets; choices persist in browser localStorage):

| Toggle | Default | Drawing |
|---|---|---|
| EMA 9/21/50/200 | **on** | 4 overlay lines + legend values |
| Bollinger 20,2 | off | upper/lower dashed + mid dotted |
| Donchian 20 | off | prior-20 channel (excl. current bar) dashed |
| RSI 14 | off | sub-panel strip at plot bottom (30/70 guides) + legend |
| MACD 12/26/9 | off | sub-panel strip (line/signal/histogram) + legend |
| Auto S/R | **on** | top-8 zones by strength, level line, `S/R price ×touches str` label |
| Auto trendlines | off | validated lines extended to cutoff, `TL ×touches` |
| BOS/CHoCH + sweeps | off | last 15 events (dashed level + label), last 10 sweep markers |
| FVG zones | off | last 8 zones to cutoff, alpha by open/touched/filled status |
| Order blocks | off | last 6 zones to cutoff, alpha by open/touched/invalidated |

ATR14 is always in the legend. RSI/MACD use an overlay strip inside the plot
(layout/scale unchanged; candles behind the strip are covered while it is on).
Price auto-scale remains candle-based; indicator lines are clipped, not scaled to.

**Replay safety (critical):** overlays/indicators are computed only from display
bars `0..cutoff`, with the forming bar's aggregate-so-far OHLC as the current bar —
never the canonical final bar, never future bars (`computeOverlays` also slices to
`asof` defensively). Recomputed on symbol/TF switch and every replay step
(cache key: symbol|TF|window|cutoff|forming-OHLC|toggles, so pan/zoom/hover reuse).
Truncation invariance is unit-tested (`test_overlays.js`: identical objects at
T=60/150/200/317/399 with vs without future bars; FVG status open as-of formation)
and interaction-tested in both apps (`test_interactions.js`: all toggles render,
`knowable_idx ≤ cutoff` for every object, Skip advances overlay as-of).

Simplifications vs the Python track (honest list):
- Computed on the loaded/embedded window only (server latest 3000 / date-jump 5000
  bars; standalone embedded W1 800 / D1 1500 / H4,H1,M15 2000). Indicator seeding
  starts at the window edge, so warm-up/early-window values (esp. EMA200) differ
  from a full-history computation; S/R (500) and trendline (300) lookbacks are
  inside the window except near its left edge.
- Session VWAP and relative volume are not ported (tick-volume proxy on
  forex/gold; degenerate on D1/W1 — §1 caveats).
- Drawing caps (top-8 S/R, last-8 FVG, last-6 OB, last-15 events, last-10 sweeps)
  are display-only; computation returns all objects.
- All-on compute on a 1500–2000-bar window measured ~35–64ms in Node; only
  enabled groups are computed, so defaults (EMA+S/R) are a few ms per replay step.

The toggle bar itself carries the verdict note ("drawing aids, not signals —
S/R bounce edge vs random: none reliable; sweep-fade + FVG-retest killed") so the
drawings are never presented as predictive. Visual browser check is still pending
(no headless browser in this environment; DOM-stub tests only — see `QA_REPORT.md`).

## 6. Limitations

- Costs optimistic (no slippage/swap/funding/spread widening); H4 results would worsen further.
  Crypto cost 0.20% RT dominates its H4 expectancy (avg cost ≈0.05–0.11R/trade in pooled rows).
- Pooled expectancy mixes asset classes with very different drift (gold/crypto bull beta in OOS);
  decomposition table must be read alongside pooled numbers. IS for crypto is short (SOL ~5 months).
- S/R random baseline is shift-based, not distance-matched; real levels sit ~0.17 ATR farther on
  average. A distance-matched baseline is the right follow-up before any S/R claim either way.
- Overlapping evaluation windows (step 60 = horizon 60) and pooled symbols ⇒ observations are
  correlated; t-stats are descriptive, not strict inference. Multiple ideas were tested; the one
  mildly positive D1 pattern (compression/displacement) is exactly the kind of thing selection
  inflates. Nothing here is proven; demo/paper only.
- Sunday stub bars, splice seams and tick-volume proxies are inherited from canonical data
  (see DATA_MANIFEST.md); D1 structure near seams should be eyeballed before trusting a drawing.
- Intrabar path is unknowable from OHLC: SL-first assumption is pessimistic; sweep/BOS same-bar
  ordering follows the documented convention.

## 7. Files / reproduce

Code: `structure/{data_loader,indicators,structure_detect,overlay,run_research}.py`,
`structure/structure.js` (early subset port), `platform/overlays.js` (full port used by
both platform versions). Tests: `structure/tests/test_all.py` (17), `test_overlays.js`,
overlay blocks in `test_interactions.js`.
Results: `structure/results/{structure_counts,fvg_descriptive,sr_validation_levels,sr_validation_summary,
sr_sensitivity,sr_freshness,idea_trades,idea_summary,idea_tstats,idea_forward_returns,
idea_breadth_oos_d1,idea_decomposition_oos_d1}.csv`, `structure/results/run_meta.json`,
`structure/results/run_log.txt`.
Overlays: `structure/overlays/{XAUUSD_D1,EURUSD_H4,BTC_D1,USDJPY_W1,GBPUSD_D1}_overlay.json`,
schema `structure/OVERLAY_SCHEMA.json`.

```bash
cd ~/workspace/trading-platform/structure
python3 -m unittest discover -s tests -v   # 17 tests
python3 run_research.py                    # regenerates structure/results/ + overlays/ (~2 min)
cd ~/workspace/trading-platform && node test_overlays.js   # JS port tests
```
