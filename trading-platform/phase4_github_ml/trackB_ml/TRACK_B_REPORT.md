# Track B — FinSight ML deep recheck + proper ML done right

**Date:** 13 Dec 2026 · **Scope:** EURUSD USDJPY GBPUSD AUDUSD USDCAD XAUUSD (spot) BTC ETH SOL
**Rules honoured:** demo/paper only, no guarantee, charges = 0 (gross R), RR ≥ 1:1, long+short,
judged on OOS expectancy + monthly stats, not accuracy alone.
**Security:** no FinSight/third-party repo code was executed, imported or installed — read-only audit
reports (`~/workspace/finsight/REPORT.md`, `CLASSIFIER_TEST.md`) + my own code (`run_track_b.py`,
`ablation.py`, `meta_robust.py`). System python has no sklearn/xgboost; the already-installed
`~/workspace/finsight/.venv` libraries were used (sklearn 1.9.1, xgboost 3.4.1, pandas 3.1.1).
No TensorFlow present → no LSTM (same limitation as prior audit; sequence model on the same
features has no plausible path from ~50% to 70–80%).

## Verdict up front

1. **FinSight's ML idea, done properly, still does not produce 70–80% directional accuracy.**
   At RR 1:1 (the only setting where "accuracy" means what a user thinks), OOS accuracy is
   **50.5–51.3%**, AUC 0.506–0.515 — a coin toss with a slight tilt, exactly as the prior audit
   found (48.4% regressor / 48.9% classifier daily). At RR 1:3 the classifier is "82–88%
   accurate" only because TP-first happens just 12–18% of the time: predicting "no TP" is
   usually right and earns nothing. That base-rate trick is the same family of misleading
   metric as FinSight's hardcoded 78.4%.
2. **Primary ML (predict every bar) makes its money from crypto+gold long beta, not direction.**
   Forex expectancy is negative in **all 12** primary configs; forex-only *training* is negative
   in all 5 variants tested; D1 shorts lose. The one intriguing primary cell is H4 RR1
   (crypto-concentrated, see §3) — interesting, not proven.
3. **Meta-labeling is the one genuinely promising result.** An ML take/skip filter on the
   existing Donchian signals roughly **triples D1 expectancy OOS** (logreg +0.113R → +0.414R,
   placebo p < 0.001, every year positive, forex subset turns positive), and the combined
   W1+D1 filtered portfolio beats the unfiltered baseline on final equity, positive months and
   drawdown at the same 0.5% risk. This deserves a **paper shadow test alongside the tracker —
   not a tracker change yet** (caveats in §5).

## 1. Method

**Features (48, all known at signal-bar close, no lookahead):** log returns 1/3/5/10/20/60,
ATR-normalised return, ATR%, ATR ratio (vol regime), RSI14, MACD + histogram (ATR units),
Bollinger %B + width, Donchian 20/55 channel position + distance to channel edges (prior bars
only, shifted), EMA 20/50/200 distances + spreads (ATR units), bar range/body/close-location/
wicks, realised-vol regime (20 vs 100), distance + age to last *confirmed* fractal swing
high/low (usable only from centre+2 — auto S/R), volume z-score, day/hour/month cyclical,
is_crypto/is_gold, and HTF trend (W1 features for D1, D1 features for H4; HTF bar used only
after it has closed). Fixed clipping, no fitted scalers on full data (logreg scaler is inside
the training fold).

**Labels — triple barrier, separate long and short models:** entry next bar open,
SL = 1.5×ATR14(signal bar), TP = 3R (RR3) or 1R (RR1) variant, time barrier 20 bars (D1) /
30 bars (H4), gap fills at open, both-barriers-in-one-bar → SL first (conservative; prior
engine resolved via lower TF, so my R is slightly pessimistic vs baseline replication).
Label = 1 if TP first, else 0 (SL or timeout; timeout R is fractional and counted in expectancy).
Trade taken if max(p_long, p_short) > threshold, side = higher p.

**Models:** XGBoost (300 trees, depth 3, lr 0.05, subsample/colsample 0.8, λ=2 — deliberately
more regularised than FinSight's depth 5), HistGradientBoosting, LogisticRegression. Pooled
across 9 symbols (no symbol ID; asset-class flags only).

**Validation — purged walk-forward:** IS folds test 2016–18 and 2019–20 (train on past only,
**purge** any train sample whose label exit reaches the fold start, plus embargo of one label
horizon). Probability threshold chosen on IS folds only. Final OOS 2021+ untouched during
selection, evaluated in 2-year blocks (2021–22, 2023–24, 2025–26) with retraining on past only
(same purge). H4 training rows strided ×2 (overlap/compute). Portfolio: 10,000 capital, 0.5%
risk/trade, max 5 concurrent, 1 per symbol, month-end mark-to-market. Signal-level expectancy
counts overlapping signals (effective independent n is smaller — treat CIs as optimistic);
portfolio numbers are path-dependent (first-come concurrency) — both are reported.

**Data:** canonical primary CSVs + refresh to 2026-12-13 merged keep-last, XAUUSD spot hole
patched from ForexSB D1 (per DATA_MANIFEST). D1 from 2000, H4 from 2011. H1 not run: ~1.6M
pooled side-samples with 48-bar overlapping labels on this VM, and H4 already covers intraday;
prior H1 tests (ML 50.0–50.8%, ICT) were coin toss. Stated as a limitation, not hidden.

**Baseline replication check:** my own Donchian implementation reproduces the known candidates
OOS — W1 Donchian20 fixed-3R **+0.477R** (n=110, quoted +0.471R), D1 Donchian20 ATR-trail
**+0.115R** (n=656, quoted +0.111R), combined final 12,747, 56.3% positive months, worst
−3.2%, DD −8.9% at 0.5% risk. Small diffs = data refresh + SL-first ambiguity rule.

## 2. Primary ML results (OOS 2021+, threshold from IS only)

| TF/RR | Model | thr | IS expR (n) | OOS n | OOS expR | win% | AUC | acc@0.5 | forex expR (n) | Port final | pos-mo | worst mo | DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 3R | xgb | .20 | +0.038 (2226) | 4282 | **+0.138** | 35.9 | .573 | .873* | −0.009 (1450) | 11,173 | 40.8% | −7.3% | −22.3% |
| D1 3R | hgb | .20 | +0.007 (2221) | 4303 | +0.057 | 34.0 | .558 | .871* | −0.011 (1672) | 9,818 | 49.3% | −8.6% | −23.5% |
| D1 3R | logreg | .25 | +0.189 (1054) | 2392 | +0.158 | 36.9 | .576 | .877* | −0.623 (20!) | 17,756 | 43.7% | −5.3% | −12.4% |
| D1 1R | xgb | .42 | −0.045 (10319) | 16737 | +0.005 | 50.3 | .515 | .513 | −0.023 (8757) | 10,733 | 59.2% | −7.6% | −18.8% |
| D1 1R | hgb | .46 | −0.035 (10047) | 15763 | −0.008 | 49.6 | .506 | .505 | −0.029 (8576) | 8,789 | 52.1% | −8.3% | −29.5% |
| D1 1R | logreg | .46 | −0.023 (10264) | 16308 | +0.005 | 50.3 | .514 | .511 | +0.003 (8751) | 15,212 | 57.7% | −8.6% | −14.5% |
| H4 3R | xgb | .35 | +0.157 (3013) | 1647 | **−0.093** | 26.4 | .545 | .824* | −0.732 (179) | 7,459 | 31.0% | −4.4% | −28.1% |
| H4 3R | hgb | .30 | +0.080 (9002) | 6784 | +0.023 | 29.2 | .546 | .824* | −0.178 (1617) | 9,343 | 39.4% | −16.2% | −49.8% |
| H4 3R | logreg | .20 | −0.030 (30343) | 42356 | +0.024 | 30.2 | .549 | .825* | −0.084 (14638) | 7,697 | 42.3% | −19.6% | −40.5% |
| H4 1R | xgb | .58 | +0.044 (9047) | 5474 | **+0.094** | 54.8 | .513 | .510 | −0.068 (1129) | 30,274 | 59.2% | −7.8% | −10.6% |
| H4 1R | hgb | .58 | +0.017 (12380) | 7848 | **+0.094** | 54.7 | .513 | .508 | −0.019 (1940) | 42,906 | 66.2% | −9.6% | −10.1% |
| H4 1R | logreg | .54 | −0.022 (17304) | 6292 | +0.043 | 52.2 | .506 | .505 | −0.002 (1872) | 26,820 | 60.6% | −8.4% | −20.2% |

\* RR3 "accuracy" is the base-rate artifact (TP-first base rate 12.3% D1 / 17.5% H4) — not
directional skill. Portfolio finals for H4 1R are inflated by concurrency path selection among
thousands of overlapping signals; do not quote them as expected outcomes.

Reading: IS expectancy is near zero or negative in most cells (threshold selection had little
to work with), H4 3R xgb flips +0.157 IS → −0.093 OOS (classic overfit/regime), and every
positive pooled number sits next to a negative forex number.

## 3. Is it just long beta? Yes — mostly.

- **Splits (xgb):** D1 3R longs +0.248R (n=2993) vs shorts **−0.118R** (n=1289); gold +0.673R,
  crypto +0.135R, forex −0.009R. Per-symbol D1 3R: XAUUSD +0.673, SOL +0.343, ETH +0.215,
  BTC −0.084, forex mixed around zero. H4 1R: crypto +0.153R, forex −0.068R, gold −0.055R
  (but H4 1R shorts are positive +0.074R — the one cell that is not pure long beta).
- **Dumb baselines, same barriers, OOS:** long-every-bar D1 3R = **+0.098R** (ML xgb +0.138R —
  barely above beta); EMA50>200 trend-side rule D1 3R +0.008R, D1 1R −0.033R, H4 1R +0.008R.
  ML beats the trend rule but not by enough, outside crypto, to call it direction skill.
- **Forex-only training** (same protocol): D1 3R xgb −0.047R, logreg −0.272R; D1 1R xgb
  −0.022R (AUC 0.485), logreg −0.009R; H4 1R xgb −0.021R (AUC 0.498). **No forex edge.**
- **No-asset-id ablation** (drop atr_pct/is_crypto/is_gold/vol_z): D1 3R logreg +0.333R but
  forex subset −0.309R and 2026 −0.515R; H4 1R xgb +0.124R, every year positive
  (+0.063…+0.169), long +0.138/short +0.116, yet forex −0.027R. The model re-identifies
  crypto through volatility/return features. Within-symbol AUCs (0.51–0.55) are well below
  pooled AUCs (0.55–0.58) — much of the pooled "skill" is *which asset*, not *which direction*.
- **Permutation importance OOS (primary):** D1 top = atr_pct (AUC drop 0.038), atr_ratio,
  is_crypto, is_gold, then ret60/HTF Donchian position. H4 top = atr_ratio, atr_pct, HTF
  Donchian position, ret60/20/10. Volatility/asset identity first, momentum second.
- **Calibration:** monotone but weak — top p-decile TP rate 19.1% vs bottom 8.2% (D1 3R xgb);
  H4 1R top decile win 51.5% vs bottom 46.2%. Real ranking signal, small magnitude.
- **Cost sensitivity (context only; charges = 0 per user rule):** H4 1R xgb gross edge =
  0.44% of price per trade — a realistic crypto round-trip fee/spread would consume a large
  share. D1 3R xgb = 0.92%/trade. Meta-filtered trades = 2.1–3.5%/trade (cost-robust).

**H4 1R crypto timing** is the only primary result I'd not kill outright: two model families
agree (+0.094R both), yearly expectancy positive all 6 years, both sides positive, IS also
positive. Against it: AUC only 0.513, forex/gold negative, overlapping-signal inflation,
portfolio path noise, and fee sensitivity. Verdict: **paper-shadow candidate at most, crypto
only, not a proven edge.**

## 4. Meta-labeling: ML take/skip filter on Donchian signals

Same features + direction-aware terms (dir×HTF-EMA, dir×EMA50-200, dir×ret20, dir×Donchian
position, breakout strength). Label P(R>0). Same purged walk-forward; threshold from IS
(keep ≥25% of IS signals). W1 IS sample was too small to satisfy the keep constraint, so W1
used the default thr = 0.50 — disclosed, not IS-chosen. Placebo = 500 random filters keeping
the same count.

| Leg | Model | thr | keep | OOS n | expR filtered (unfiltered) | win% | AUC | placebo p | forex expR (n) | Port final | pos-mo | worst | DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W1 fixed3R | xgb | .50* | 17% | 19 | +0.641 (+0.477) | 47.4 | .616 | .338 | +0.026 (7) | 10,589 | 31%† | −1.3% | −2.4% |
| W1 fixed3R | hgb | .50* | 18% | 20 | +1.285 (+0.477) | 60.0 | .643 | .012 | −0.435 (3) | 11,322 | 30%† | −1.3% | −2.3% |
| W1 fixed3R | logreg | .50* | 22% | 24 | +1.309 (+0.477) | 58.3 | .551 | .004 | +3.000 (1) | 11,673 | 39%† | −1.3% | −1.8% |
| D1 atr-trail | xgb | .40 | 31% | 206 | **+0.328 (+0.113)** | 44.7 | .543 | .006 | +0.187 (87) | 13,793 | 54.9% | −2.1% | −4.7% |
| D1 atr-trail | hgb | .40 | 35% | 232 | +0.238 (+0.113) | 40.9 | .536 | .070 | +0.053 (100) | 13,035 | 49.3% | −2.7% | −5.7% |
| D1 atr-trail | logreg | .40 | 39% | 253 | **+0.414 (+0.113)** | 45.8 | .566 | <.001 | +0.270 (73) | **16,552** | **63.4%** | −3.3% | −3.4% |
| **Combined W1+D1** | xgb | — | — | 225 | +0.354 (+0.167) | 44.9 | — | — | +0.175 (94) | 13,874 | 53.5% | −2.4% | −5.0% |
| **Combined W1+D1** | logreg | — | — | 277 | **+0.491 (+0.167)** | 48.0 | — | — | — | **18,262** | **67.6%** | −3.3% | −3.4% |
| Baseline combined | — | — | 100% | 766 | +0.167 | 39.4 | — | — | −0.018 (409) | 12,747 | 56.3% | −3.2% | −8.9% |

\* default, not IS-chosen (IS n too small). † W1 pos-mo counts flat months as non-positive;
active-month positive share is 61–81%. All portfolios 0.5% risk, 10,000 start, max 5 concurrent.

Robustness of the D1 filter: IS kept expectancy was already positive (xgb +0.188R n=127,
logreg +0.632R n=126 — IS alone would have picked logreg, so the OOS model ranking is not
pure OOS selection); OOS yearly expectancy positive **every year 2021–2026** for both xgb
(+0.10…+0.57) and logreg (+0.05…+0.66); logreg longs +0.479R/shorts +0.255R; per-symbol
logreg positive on 8/9 symbols (only USDCAD −0.216R, n=10); gold +1.243R (n=31) is the biggest
contributor — some gold-beta remains. Risk-scaling to equal aggregate risk (0.5%/keep-frac):
D1 logreg at 1.29% risk → final 34,796, worst month −8.2%, DD −8.7% (vs baseline DD −8.9% at
0.5%) — i.e. the filter buys either higher return at similar DD or similar return at ~⅓ DD.
Meta permutation importance (D1): distance to swing low, ret5/ret10, dir×Donchian position,
MACD, HTF alignment — a momentum/trend-quality filter, which is economically sensible:
it keeps breakouts that already have follow-through and HTF agreement.

Caveats: W1 leg is tiny (19–24 kept trades, logreg kept 23/24 crypto — that leg is mostly a
crypto-long selector); 3 models × 2 legs were tried (multiple testing; placebo p-values are
per-model); OOS 2021+ is a gold/crypto-friendly regime; charges = 0 (though breakeven cost
2.1%/trade makes this moot for the D1 leg).

## 5. Final verdict on the ML idea

- **FinSight as shipped: claim false, logic weak** (prior audit stands). **FinSight's idea done
  right** (triple-barrier classifier, purged walk-forward, IS-only threshold): directional
  accuracy ~51% at 1:1, no forex edge, pooled profits = crypto/gold beta + volatility-based
  asset selection. **Kill primary ML as a signal source** for the 9-symbol universe; H4 1R
  crypto-only timing may be paper-shadowed if desired, with fees watched.
- **ML as a filter on a real signal (meta-labeling) works OOS in this test** — the strongest
  ML result across all our tests, and the first where forex subset, shorts, and every OOS
  year are simultaneously positive. Recommendation: **pre-register and paper-shadow** the
  logreg meta filter (D1 Donchian ATR-trail thr 0.40; W1 fixed-3R thr 0.50) alongside the
  running tracker for ≥6 months / ≥30 closed filtered trades, judging on positive-month share
  + worst month vs the unfiltered tracker. Do not change the live paper tracker or risk yet.
  Nothing here is proven; nothing is a guarantee; demo/paper only.

## 6. Files

Code: `run_track_b.py` (primary + meta + importance), `ablation.py` (forex-only / no-asset-id /
trend baselines), `meta_robust.py` (splits, yearly, risk-scaling, meta importance).
Results: `ml_primary_results.csv`, `ml_primary_splits.csv`, `ml_threshold_is.csv`,
`ml_calibration_oos.csv`, `feature_importance.csv`, `meta_labeling_results.csv`,
`meta_robustness.csv`, `meta_feature_importance.csv`, `ablation_results.csv`, `yearly_*.csv`,
`monthly_*.csv`, `trades_*.csv` (OOS taken trades per config), `summary.json`, `run.log`,
`ablation.log`, `meta_robust.log`.
