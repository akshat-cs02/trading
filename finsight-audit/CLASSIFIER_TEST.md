# FinSight follow-up — Direction classifier test (repo's unused leg)

**Date:** 28 Nov 2026 (evening) · **Script:** `run_classifier_test.py` ·
**Results:** `results/xgb_classifier_results.json`
**Verdict up front: training directly on direction does NOT fix it. Still a coin toss —
D1 pooled 48.9% (736/1,505), H1 pooled 50.8% (18,805/37,052). Gold daily is the
worst cell in the whole FinSight check: 44.0%, net −40.8%, max drawdown 45.4%.**

## Why this test

REPORT.md §8(a) named the honest next step: the repo ships `build_xgb_classifier`
(`backend/app/ml/xgboost_model.py:59`, binary:logistic, P(next close > current close),
300 trees / depth 5 / lr 0.05) but **nothing calls it**. The tested leg was a price
regressor with direction derived as `pred > close`. This run asks whether the
classifier leg — the repo's own unused code, same features, same params — does better.
It does not.

## Method (comparable to the regressor test)

- Same 20 features (`engineer_features`), same 6 symbols, same 5y window
  (29 Nov 2021–27 Nov 2026), same 80/20 **time-based** split, same test window
  (D1: 11 Dec 2025–26 Nov 2026, 251 days/symbol; H1: ~6,229 bars/symbol).
- Repo classifier defaults verbatim; MinMaxScaler fit on train only (clean).
- Signal: long if P(up) > 0.5, else short, 1×, **no costs** (same as before).
- Extra check: accuracy on high-confidence predictions (|P−0.5| ≥ 0.1 / ≥ 0.2) —
  does filtering by confidence rescue an edge? No.
- Breakeven cost/trade = mean return per trade: pay more than this per round
  trip and the strategy is net-negative.

## Results — daily (D1), test n=251/symbol (250 gold)

| Symbol | Accuracy | Win rate | Net return | Max DD | Mean/trade |
|---|---|---|---|---|---|
| EURUSD | 51.4% | 51.4% | −0.5% | 4.8% | −0.001% |
| GBPUSD | 50.6% | 50.2% | +0.9% | 5.0% | +0.004% |
| USDJPY | 46.6% | 46.6% | −5.8% | 10.5% | −0.023% |
| AUDUSD | 49.8% | 49.8% | −7.2% | 10.8% | −0.028% |
| USDCAD | 51.4% | 51.4% | +4.5% | 4.4% | +0.018% |
| **XAUUSD** | **44.0%** | **44.0%** | **−40.8%** | **45.4%** | **−0.192%** |
| **Pooled** | **48.9% (736/1,505)** | — | — | — | — |

Best single cell (EURUSD/USDCAD 51.4% on 251 trades) is inside noise (±6.3%).
Gold's model is confident *and* wrong: mean P(up) = 0.68 (long-biased) while the
high-confidence subset (|P−0.5| ≥ 0.2, 221 of 250 trades) scores only 44.3%.

## Results — intraday (H1), test n≈6,229/symbol (5,907 gold)

| Symbol | Accuracy | Net return | Max DD | Mean/trade |
|---|---|---|---|---|
| EURUSD | 52.4% | +12.7% | 4.6% | +0.002% |
| GBPUSD | 50.9% | +0.9% | 5.7% | +0.000% |
| USDJPY | 50.9% | +12.9% | 5.2% | +0.002% |
| AUDUSD | 50.3% | −4.5% | 10.7% | −0.001% |
| USDCAD | 50.9% | +11.5% | 4.7% | +0.002% |
| **XAUUSD** | **50.9%** | **+88.2%** | **23.3%** | **+0.011%** |
| **Pooled** | **50.8% (18,805/37,052)** | — | — | — |

Gold H1's +88.2% looks good until you read it: accuracy is still 50.9%, and the
gain comes from return asymmetry (avg win +0.244% vs avg loss −0.230%) on a
19.6%-vol asset, not from calling direction. Breakeven cost is only +0.011%
per trade — any realistic spread wipes it out — and it rides a 23.3% drawdown.
High-confidence subset: 50.9% on 2,468 trades, 52.0% on the top 500. No edge.

## What this closes

- Regressor leg (REPORT.md): D1 48.4%, H1 50.0%. **Classifier leg: D1 48.9%,
  H1 50.8%.** Two different models, same features, same ~50% answer. The
  problem is not the model head — lagging-indicator features carry no
  directional signal on these pairs and gold in this window.
- Confidence filtering does not help on any symbol/timeframe (best sustained:
  EURUSD H1 |P−0.5| ≥ 0.2 at 60.0% on only 140 trades — too small to trust).
- Gold daily is the clearest "do not trade this" cell: both legs lose,
  classifier worse (−40.8% vs regressor −16.0% in the same test year).

## Limitations (same as REPORT.md §9)

- LSTM leg still not run (no TensorFlow; same reasoning — two ~50% legs cannot
  ensemble into 70–80%).
- No Optuna tuning, no walk-forward folds here — single 80/20 split, same as
  the regressor test for comparability. A different window moves single cells
  ±5 points, not the pooled ~49–51% conclusion.
- Costs not modelled in headline nets; breakeven cost per trade is reported
  instead (H1: ±0.002% on FX, +0.011% on gold — both below any real spread).
- Data untouched: `~/workspace/forex-gold/` and `~/workspace/trading-bot/`
  read-only; only new files are this script, this note, and the results JSON.
