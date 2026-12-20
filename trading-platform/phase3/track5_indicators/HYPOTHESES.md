# Phase 3 Track 5 — hypotheses & pre-declared test designs (written BEFORE running tests)

Date: 2026-12-13. Scope: EURUSD, USDJPY, GBPUSD, AUDUSD, USDCAD, XAUUSD **spot only**,
BTC, ETH, SOL. Long+short everywhere. RR ≥ 1:1 everywhere. Demo/paper only, no guarantee.
**Charges NOT calculated** (user instruction): all R below is gross, zero spread/slippage/
swap/funding/fees. This differs from INDICATORS.md / RESEARCH_REPORT.md numbers, which
deducted a round-trip cost — base reruns here will read slightly higher; the difference
will be stated, not hidden. Paper tracker is read-only and untouched. Inputs frozen by
copy at start (`inputs/`, hashes in `inputs/MANIFEST.csv`) because a parallel track may
refresh shared data. Shared files / platform overlays not modified; structure/ and
research/ logic reused by copy/import from `inputs/code/`.

Common protocol unless stated: signal on closed bar t, entry at open t+1, non-overlapping
per symbol per variant, gap through SL/TP fills at open, SL-first if SL+TP in one bar
(Task 3 instead reuses research/engine.py lower-TF ambiguity resolution, to stay
comparable to the base candidates). IS = entry/eval ≤ 2020-12-31, OOS = ≥ 2021-01-01.
Walk-forward folds (entry/eval period): 2000–04 / 2005–09 / 2010–14 / 2015–18 /
2019–22 / 2023–26 (Task 2 uses coarser folds, below, because level counts per fold are
smaller). t-stats are descriptive (pooled, correlated observations), not strict inference.

---

## Task 1 — Vol-compression Donchian (Phase B weak candidate)

**Prior result to beat/confirm:** D1 compressed (ATR14/close ≤ 33rd pct of trailing 252)
OOS +0.067R (376 trades, t=0.90) vs expanded −0.031R, but mid-tercile +0.102R beat
compressed, H4 showed nothing, and D1 OOS compressed was gold-driven (XAUUSD +0.756R/34
trades; ex-XAUUSD ≈ −0.001R, forex-only −0.123R, crypto +0.177R, 4/9 symbols positive).

**Hypothesis H1:** A Donchian-20 D1 breakout taken after volatility compression
follow-throughs better than the same breakout in expanded volatility, and this is a
breadth effect (not only gold/crypto long beta): compressed expectancy > expanded
expectancy in IS and OOS, compressed OOS expectancy > 0 **ex-gold**, and the sign
survives small changes to the compression threshold/lookback and across walk-forward folds.

**Exact primary definition (identical to Phase B idea 1, except zero charges):**
D1 only. Donchian-20 prior-bar channel (excl. current); first close beyond it
(prev close inside) = signal, direction = breakout side. ATR14 Wilder (structure/
indicators.py). Compression percentile = rank of ATR14/close at t within trailing
252 bars incl. t (causal). Compressed ≤ 33rd pct, mid 33–67, expanded ≥ 67.
SL = close[t] ∓ 1.5·ATR14[t] (risk = |entry − SL|), TP = 2R, timeout 60 bars.
Each group simulated separately (non-overlapping within group), as in Phase B.

**Pre-declared sensitivity set (small, fixed now):** threshold ∈ {20, 33, 50}th pct ×
lookback ∈ {126, 252, 504} bars = 9 compressed cells (primary = 33/252). Expanded
contrast = ≥ (100 − threshold) at the same lookback. No other thresholds will be tried.

**Pre-declared cuts:** pooled; per-symbol; ex-XAUUSD; forex-only (5 pairs); crypto-only;
long vs short; 6 walk-forward folds; portfolio level (shared 10,000, 0.5% risk/trade,
max 5 concurrent, one/symbol, 5% open-risk cap, month-end MTM at D1 close; OOS
2021-01..2026-11 = 71 months, IS portfolio 2015-01..2020-12 = 72 months) for
compressed vs all-Donchian vs expanded: % positive months, worst month, final, DD.

**Verdict rules (fixed now):**
- **Real (keep as candidate filter):** primary compressed OOS exp > 0 AND ex-gold OOS
  exp > +0.02R AND compressed > expanded in both IS and OOS AND ≥ 4/6 folds positive
  (folds with ≥ 20 trades) AND ≥ 6/9 sensitivity cells OOS-positive.
- **Gold-beta artifact:** pooled OOS > 0 but ex-gold OOS ≤ +0.02R, or gold contributes
  > 50% of OOS total R. (Crypto-driven-but-ex-gold-positive is reported as such, not "real".)
- **Killed:** primary OOS exp ≤ 0, or compressed ≤ expanded OOS, or sensitivity sign flips
  (≤ 4/9 cells positive). Anything in between = weak/inconclusive, stated plainly.

## Task 2 — Level freshness (Phase B inconclusive/killed) — one deeper test, then stop

**Prior result:** bounce rate by age of last touch tilted up with age (OOS 59.8% ≤50 bars
→ 61.6% >150) but with no distance-matched/random baseline (older levels sit farther
away — a mechanical confound), and by touch count it reversed OOS (2 touches 62.5% >
4+ 59.6%). INDICATORS.md §3 also showed real S/R levels overall do not beat randomly
shifted levels reliably.

**Hypothesis H2:** Long-untouched ("stale/old", age of last touch > 150 D1 bars) auto
S/R levels bounce more on first touch than recently touched levels (age ≤ 50 bars),
**beyond** what distance/side mechanics and randomly shifted levels show — i.e. resting
liquidity at old levels is genuinely less consumed. Secondary (descriptive only):
touch-count 2 vs 4+; breakout follow-through after a break.

**Exact primary design (fixes the Phase B confound):** D1 only (H4 already showed no
structure edge; not re-fished). Every 60 bars per symbol, auto S/R as of that bar
(structure_detect.sr_levels, k=2, tol 0.25·ATR, lookback 500, ≥2 touches — unchanged).
Keep levels 0.5–6 ATR from price. Follow 60 bars; touch = within 0.25·ATR[eval];
resolved within 30 bars of touch as bounce (1.0 ATR away first, intraday extreme) or
break (close 0.5 ATR through first) — same eval_level as Phase B. For every real level,
one matched random level = same level shifted by uniform 1–4 ATR either way (seed 42),
inheriting the real level's age/touches, evaluated identically, kept only if also
0.5–6 ATR away.
**Primary estimand:** difference-in-differences of bounce rate,
DiD = (old − recent | real) − (old − recent | random), with each of the four rates
directly standardised to the pooled distance-bin (0.5–1 / 1–2 / 2–3 / 3–4.5 / 4.5–6 ATR)
× side (support/resistance) distribution of resolved real levels in that split.
OOS is primary; IS must agree in sign. Uncertainty: cluster bootstrap (2,000 resamples,
seed 42) resampling (symbol, eval_idx) clusters, percentile 95% CI for OOS DiD.
**Folds:** eval period 2000–09 / 2010–14 / 2015–20 / 2021–23 / 2024–26, DiD per fold.
**Pre-declared sensitivity (fixed now, no more):** age cutoffs (≤30 vs >100),
(≤50 vs >150 = primary), (≤100 vs >250); and swing k=3 at primary cutoffs.
Secondary descriptive: touches 2 vs 4+ (same DiD machinery); after a break, signed
20-bar forward move from break close in ATR units (through-level direction), old vs recent.
**Verdict rules (fixed now):** Keep only if OOS DiD ≥ +3pp with 95% CI excluding 0,
IS DiD same sign, ≥ 3/5 folds positive, and all sensitivity DiDs same sign as primary.
Otherwise **killed** — including "positive but CI includes 0" and any sign flip.
No re-fishing after this test; a kill here closes level-freshness.

## Task 3 — NEW concept: Peak-R Giveback Guard (PRG), motivated by Phase C error analysis

**Motivation (RESEARCH_REPORT.md error analysis + PHASE2_REPORT.md):** worst months of
the top candidates are mostly mark-to-market giveback of open trend longs after vertical
runs (e.g. Dec-2021/Jan-2022; realised P&L that month was positive), so realised-loss
kill-switches fire late/never and did not improve positive-month share; the levers that
did shrink worst months were smaller risk and capped targets (fixed 3R worst OOS month
−3.6% vs swing-trail −11.1% at 1%). Daily DD is materially worse than month-end DD
(donchian20_d1 atr_trail 1%: −19.1% daily vs −13.6% month-end). The atr_trail exit
(2.5·ATR behind extreme ≈ 1.67R of giveback at 1.5·ATR initial risk) and fixed_3r
(no protection at all until 3R) both leave large peak-to-exit giveback on the table.

**Hypothesis H3:** A stop ratchet that caps peak-to-exit giveback once a trade is
well in profit will improve worst month and daily DD OOS **without** materially
hurting expectancy or % positive months — because it only binds on trades that have
already run ≥ +2R and then reverse hard, which is exactly the worst-month population,
while leaving ordinary trend continuation (reversals < 1R from peak) untouched.
Counter-risk, stated now: it may instead amputate the right tail that pays for trend
systems (prior ladder+BE evidence: expectancy fell, win rate rose) — if so, it dies.

**Exact definition (primary):** overlay on the unchanged base entries/stops.
Track peak favourable excursion in R from bar extremes, updated at bar close,
effective next bar (no intrabar lookahead; same convention as engine trailing stops).
Once peak_R ≥ A = 2.0R, candidate stop = entry + dir·(peak_R − G)·risk with
G = 1.0R giveback allowance; stop only tightens (max for long / min for short vs
existing stop, incl. atr_trail's own trail and fixed_3r's TP unchanged).
Long+short symmetric. RR of the base trade unchanged (guard only moves stop up;
it never widens risk, never adds a small target).
**Pre-declared sensitivity (fixed now):** G ∈ {0.75, 1.0, 1.5}R at A=2.0, plus
A ∈ {1.5, 2.5}R at G=1.0 → 5 variants per base; primary = A2.0/G1.0, verdict on primary.
**Bases (both, verdict per base, no cherry-picking the better one):**
(a) donchian20_d1 atr_trail — primary base (uncapped, worst giveback);
(b) donchian20_w1 fixed_3r — secondary (already capped; guard may be redundant/harmful).
Base rerun uses research/engine.py logic from the frozen copy with charges set to zero
(cost_mult=0); differences vs RESEARCH_REPORT/PHASE2 numbers will be tabulated.
Note: earlier guard exits free the symbol sooner, so taken-trade sets can differ from
base (signals while in a trade are skipped) — that is part of the overlay's real effect.
**Evaluation:** trade expectancy/win/folds (6 folds) IS+OOS; portfolio 0.5% risk
primary (1% secondary), max 5 concurrent, one/symbol, 5% cap; OOS 2021-01..2026-11
and IS 2015-01..2020-12: % positive months, worst month, month-end DD, **daily-close
MTM DD** (phase2 method), final equity.
**Verdict rules (fixed now), per base, primary variant:** Keep only if OOS worst month
improves ≥ 0.5pp AND OOS daily DD improves ≥ 1.0pp AND OOS expectancy drops ≤ 0.02R
(or improves) AND OOS % positive months drops ≤ 2.8pp (≈2 months) AND IS worst month
and daily DD do not both worsen. If worst-month/DD improve but expectancy or
positive-months breach the limits → "comfort/risk trade-off, not an edge", not adopted
as-is. If worst month/DD do not improve OOS → killed. Sensitivity must not flip the
sign of the worst-month improvement for a "keep".

## What would change my mind / anti-overfit notes

- All thresholds, folds, sensitivities and kill rules above are fixed before any run.
  Anything noticed outside them is labelled exploratory and does not rescue a kill.
- Zero charges flatter every number vs the prior reports, most where stops are tight;
  conclusions must survive that caveat (a marginal gross edge is not an edge).
- OOS 2021–26 is gold+crypto bull-heavy; ex-gold / forex-only / long-vs-short cuts are
  the honesty check, pooled numbers alone prove nothing.
