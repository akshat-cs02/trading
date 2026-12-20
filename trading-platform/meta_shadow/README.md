# ML meta-labeling paper-SHADOW tracker (demo/paper log only)

Parallel shadow log for the ML take/skip filter from
`../phase4_github_ml/PHASE4_REPORT.md` Track B. **The real
`../paper_tracker/` (rules, state, schedule) is untouched** — this
shadow only reads its data-refresh outputs and writes in this folder.
No real money, no orders, nothing proven, no profit guarantee.
Charges are NOT calculated (user instruction, small accounts); both
shadow and unfiltered comparison portfolios are gross. (The real
tracker deducts a small cost_r, so shadow equity differs slightly
from tracker equity even before filtering.)

## Pre-registered spec (frozen 2026-12-13, do not tweak mid-run)

- Signals: the tracker's two Donchian strategies, eligible from
  2026-12-11 — `donchian20_w1_fixed_3r`, `donchian20_d1_atr_trail`,
  9 symbols (EURUSD USDJPY GBPUSD AUDUSD USDCAD XAUUSD spot only,
  BTC ETH SOL), long+short, RR ≥ 1.
- Filter: logistic regression P(R > 0) per leg, 54 features exactly
  as phase4 code (`run_track_b.features` 48 + `breakout_atr` +
  `direction` + 4 direction-aware terms), StandardScaler inside the
  pipeline, `LogisticRegression(C=0.1)`.
- Thresholds: **take if p > 0.40 (D1) / p > 0.50 (W1)**, else skip.
  (W1 0.50 was the phase4 default — IS sample too small to choose;
  disclosed in Track B report.)
- Training: Donchian trades from phase4 code, pooled 9 symbols,
  `signal_time < 2026-11-11` (30-day embargo as in phase4 `meta_wf`)
  AND `exit_time < 2026-12-11` (label fully known before start; no
  lookahead). W1: n=356, signals 2000-01-28..2026-10-02, exits
  ≤2026-11-27, base rate 0.351. D1: n=1912, signals
  2000-01-03..2026-11-10, exits ≤2026-11-27, base rate 0.354.
  Coefficients/scaler frozen in `model_frozen.json`; **never
  retrained during the shadow run** (`--train` only reproduces the
  frozen file from the same pre-start data).
- Shadow portfolio: 10,000 capital, 0.5% risk/trade of realized
  equity, max 5 concurrent, one position per symbol, 5% exposure
  cap, same entry/exit mechanics as the tracker (next-open entry,
  D1 monitoring, SL-first on both-touch, ATR trail, timeouts).
  Unfiltered comparison portfolio: identical mechanics, every
  eligible signal taken (subject to the same blocking rules).
- Deterministic replay from 2026-12-11: rerunning with unchanged
  data rewrites byte-identical outputs (verified by md5 rerun).

## Daily run

After the paper tracker's daily `--refresh` (shadow reads its data):

```bash
cd ~/workspace/trading-platform/meta_shadow
~/workspace/finsight/.venv/bin/python meta_shadow.py
```

(sklearn lives in that venv; prediction is a manual sigmoid from the
frozen JSON.) `--dry-run` prints without writing. Report-worthy
events: a new eligible signal's take/skip decision, a shadow
entry/exit, month-end, or kill criteria firing.

## Judging (pre-registered)

Judge only after **≥6 full calendar months AND ≥30 closed shadow
trades**, on: positive-month share, worst month, expectancy (R),
and final equity — shadow vs unfiltered, same window. Not win rate.
Phase4 OOS context (selection-inflated, not a promise): combined
filtered +0.491R / 67.6% pos months / DD −3.4% vs unfiltered
+0.167R / 56.3% / −8.9% at 0.5% risk.

## Kill criteria (pre-registered, checked every run)

Stop the shadow and report if either fires (same thresholds as the
tracker, applied to the shadow portfolio):

1. 3 consecutive full calendar months each below **−2.0874%**, OR
2. shadow expectancy (mean R of closed shadow trades) **< 0 after
   ≥30 closed shadow trades**.

Killing the shadow does not change the real tracker; promoting the
filter into the tracker would be a separate user decision after the
judging window, never automatic.

## Files

- `meta_shadow.py` — script (train/freeze, signals, replay, outputs)
- `model_frozen.json` — frozen coefficients/scaler/thresholds/training window
- `signals_log.csv` — every eligible signal: p, threshold, decision,
  shadow + unfiltered status
- `trades_shadow.csv` / `trades_unfiltered.csv` — closed + open trades
- `monthly_shadow.csv` / `monthly_unfiltered.csv` — month-end MTM equity
- `state.json` — machine-readable current state + kill status
- `CURRENT.md` — human-readable current state

## Caveats

- Phase4 result is promising, not proven: 3 models × 2 legs multiple
  testing, W1 leg tiny (19–24 kept OOS trades, mostly crypto-long
  selection), gold biggest contributor, OOS 2021+ was a
  crypto/gold-friendly regime. Primary ML direction prediction was a
  coin toss (~51% at 1:1) — this filter is not a signal source.
- Training trades come from phase4's data load (canonical + refresh
  to 2026-12-13); live signal features use tracker data (canonical +
  paper refresh). Same underlying bars; tiny refresh-route diffs
  possible, stated here.
- Gross accounting (no charges/swap/funding) per user instruction;
  paper fills at bar opens/stops are conventions, not executable
  prices.
