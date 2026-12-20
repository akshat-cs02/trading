# FinSight v2 — clean reimplementation + intraday backtest + addon ablation

Date: 13 Dec 2026. Work dir: `~/workspace/trading-platform/finsight_v2/`
Files: `strategy.py` (standalone, pandas/numpy only, CLI), `backtest.py`
(harness; sklearn only for ML addon), `ablation.csv`, `trades_final.csv`,
`weekly_final.csv`, this report.

## Security / fidelity

FinSight repo code was **only read** (`signal_service.py`,
`indicators_service.py`, `prediction_service.py`, `REPORT.md`,
`CLASSIFIER_TEST.md`) — never executed/imported/installed. All logic here is
clean-room Python.

What `signal_service.py` actually contains, reimplemented faithfully:
- Per-asset strategy: EURUSD/GBPUSD/USDJPY/USDCAD → `MSS_OrderBlock`,
  AUDUSD + gold → `RSI_OTE` (repo uses GC=F futures; here XAUUSD **spot**).
- Kill zones UTC: London 07–10, NY 13–16 — in repo they only add confidence.
- HTF daily bias: close vs EMA20/EMA50 — in repo confidence only, no filter.
- Confidence = 50 +20 HTF-aligned +15 kill-zone +10 RSI-in-zone
  (BUY 40–65 / SELL 35–60) +5 ATR>1.2×20-bar-mean, cap 98 (verbatim formula).
- Levels SL 1.5×ATR; TP 2.5×ATR in signal/prediction service (RR 1.67),
  TP 2R in repo ICT backtests. Baseline here TP=2R, RR variants tested.
- Repo's RSI/HTF HOLD-fallback (confidence 35, dashboard-only, not persisted)
  is **not** traded.

**Simplification note (important):** `signal_service.py` delegates ICT
detection to `backtesting_service.get_live_signal()`, outside the allowed
read set. Per REPORT.md §5 the repo rules are simplified (OTE = EMA-band
proxy, order block ≈ candle-colour pattern). Detectors here are a documented
reconstruction of the named concepts: 5-bar fractal swings (confirmed, no
lookahead), BOS = close crossing last confirmed swing, MSS = BOS against
prior BOS direction, OB = last opposite-colour candle in prior 5 bars with
retrace-touch entry within 20 bars, FVG = 3-candle gap, liquidity sweep =
wick beyond prior 30-bar extreme closing back inside, RSI_OTE = EMA21/55
trend + dip to EMA21 band + RSI 40–65/35–60 turning. Exact internal
thresholds of `get_live_signal` could not be verified.

## Method

- Data: forex M15/H1/H4/D1 `forex-gold/multi-asset/data/`, gold spot
  `forex-gold/spot-max/*_merged.csv` (+D1_long), M5 path `forex-gold/forexsb/`
  (2024+). Signals from 2018-01-01; IS ≤2020, OOS 2021-01-01→2026-12-02.
- Entry next bar open; SL 1.5×ATR, TP = RR×SL; flat by 21:00 UTC same day;
  SL-first if both hit in one bar, except M15 trades use M5 sub-bar order
  when M5 data exists (2024+).
- $100 capital, 0.01 lot: EUR/GBP/AUD $0.10/pip ($1000 per 1.0 move),
  USDJPY/USDCAD 1000/price USD per unit, gold $1 per $1 move (1 oz).
  No charges/swap (user rule). Fixed lot — equity can go below zero in
  backtest; DD/ruin reported instead of a margin stop.
- Baseline selection: max 1 trade/day across 6 symbols, best confluence
  score (confidence + 5×ICT components) first. **This is mild hindsight
  selection** (day's best known only after the day); chronological-first
  variant reported alongside everywhere it matters.
- Weeks = ISO calendar weeks in period (zero-trade weeks included);
  %days ≥$1 over weekdays. Ruin = Monte Carlo bootstrap of OOS trade P&L
  (20k paths), P(equity ever <$50).

## Faithful baseline (M15, RR2, cap 1/day best-score)

| Period | Trades | Win% | Exp R | Exp $ | Total $ | $/day | $/week | %wk≥$5 | %day≥$1 | Worst wk | MaxDD $ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| IS ≤2020 | 664 | 32.5 | −0.127 | −0.116 | −77.16 | −0.098 | −0.491 | 11.5 | 22.2 | −17.77 | −116.55 |
| OOS 2021+ | 1540 | 34.9 | −0.050 | +0.037 | +56.48 | +0.037 | +0.182 | 17.4 | 28.0 | −28.74 | −138.98 |

Verdict: **no edge.** OOS expectancy is negative in R; the small positive $
is entirely gold (XAUUSD +$136.03 on 193 trades, avg risk $6.57/trade vs
~$1 forex; forex-only OOS −$39.12, exp −0.041R). MaxDD $139 > $100 capital,
ruin P(equity<$50) = 65.6%. Chronological-first selection OOS: exp −0.059R,
+$1.91 total — the best-score selection was flattering it.
H1 baseline OOS: 1540 trades, win 40.6%, exp −0.015R, +$243.21 (again
gold-risk-driven), MaxDD −$222.73. Unlimited (all signals, ~19/day) OOS
exp −0.010R; per-symbol cap exp +0.001R, −$65.20. RR variants OOS exp R:
1.0 → −0.031, 1.5 → −0.049, 1.67 → −0.055, 2 → −0.050, 3 → −0.042.
No RR rescues a negative-expectancy signal.

## Addon ablation (M15 RR2 cap1-best; delta vs baseline OOS exp −0.050R / +$56.48)

| Addon | OOS trades | Win% | Exp R | ΔExpR | Total $ | $/week | Chrono expR | Verdict |
|---|---|---|---|---|---|---|---|---|
| (a) HTF H4+D1 EMA filter | 1409 | 34.2 | −0.085 | −0.035 | −39.91 | −0.129 | +0.002 | **KILL** |
| (b) Kill-zone only | 1536 | 36.5 | −0.011 | +0.039 | +154.20 | +0.497 | −0.069 | **KILL** (chrono flips negative — selection artifact) |
| (c) Vol band ATR pct 30–80 | 1536 | 33.7 | −0.062 | −0.012 | −10.45 | −0.034 | −0.066 | **KILL** (IS was +0.056R — regime flip) |
| (d) Confidence ≥75 | 1540 | 34.9 | −0.050 | 0.000 | +56.48 | +0.182 | — | **KILL** (no-op under cap) |
| (d) Confidence ≥85 | 1321 | 35.4 | −0.039 | +0.011 | +82.71 | +0.267 | −0.052 | **KILL** (chrono expR worse) |
| (e) Cap 1/day vs unlimited | 1540 vs 29130 | — | −0.050 vs −0.010 | — | +56 vs +1721 | — | — | Cap kept per user frame (~1/day); unlimited is 19 trades/day, DD −$458, not the frame |
| (f) ML agree p>0.50 | 1539 | 38.0 | +0.025 | +0.075 | +281.63 | +0.908 | −0.000 | Weak keep |
| (f) ML agree p≥0.55 | 865 | 44.9 | +0.103 | +0.153 | +694.65 | +2.241 | +0.094 | **KEEP** |

ML addon: logistic regression (own code), trained IS ≤2020 only (n=13,809
candidates), features = RSI, ATR percentile, confidence, components,
EMA21 distance, trailing returns 1/4/16, H4 trend, HTF bias, hour, symbol;
label = sign(move entry→21:00 same day). OOS candidate direction accuracy
52.0% (n=37,374) — but ranking is monotone: OOS candidate expR by
P(direction) bucket ≤0.45: −0.068, 0.45–0.50: −0.013, 0.50–0.55: +0.011,
0.55–0.60: +0.083. Combos with ML55 (killzone/conf85/HTF/volband) all
**hurt** vs ML55 alone (expR +0.040…+0.214 but far fewer trades and lower
$/week; killzone+ML55 chrono expR +0.042, −$79.30). Final = ML55 only.

Caveats on ML55: threshold 0.55 was one of two tried (multiple testing);
85% of selected trades are shorts and symbol/direction are near-collinear
(forex longs ≈ USDJPY only) — it is partly a regime filter; IS expR
+0.089R but IS total −$25.61 (gold risk then vs now).

## Final config: baseline + ML p≥0.55 (M15, RR2, cap 1/day)

| Period | Trades | Win% | Exp R | Total $ | $/day | $/week | %wk≥$5 | %day≥$1 | Worst wk | MaxDD |
|---|---|---|---|---|---|---|---|---|---|---|
| IS | 304 | 47.0 | +0.089 | −25.61 | −0.033 | −0.163 | 1.9 | 10.8 | −13.68 | −75.68 |
| OOS | 865 | 44.9 | +0.103 | +694.65 | +0.450 | +2.241 | 8.4 | 15.7 | −59.23 | −60.14 |

Folds expR: 2018–20 +0.089, 2021–22 +0.125, 2023–24 +0.069, 2025–26 +0.115
(all positive in R). Ruin MC OOS: P(equity<$50)=13.3%, P(final<$100)=0.14%.
**But $/week is gold-2026 in disguise:** XAUUSD = 38 trades, +$610.43 of the
+$694.65, avg risk **$21.78/trade = 22% of the $100 account**, and 2026
alone is +$655.01. Chrono selection: +$591.81, exp +0.094R, MaxDD −$238.20.
This is not a sane $100 config as-is.

**Forex-only variant (gold excluded, same ML55 rule) — the credible one:**
OOS 831 trades, win 44.4%, exp +0.088R, +$89.91, **+$0.29/week**,
+$0.058/day, %weeks≥$5 = 4.2%, %days≥$1 = 14.4%, worst week −$7.99,
MaxDD −$31.98, ruin P(<$50)=0.75%. Folds expR all positive
(IS +0.106, 2021–22 +0.130, 2023–24 +0.077, 2025–26 +0.054); yearly $
positive 4/6 (2024 −$23.77). GBPUSD carries it (+$71.71, +0.225R, 210
trades); USDJPY −$28.50, AUDUSD −$4.82 (19 trades).

## Plain verdict

- Faithful FinSight ICT intraday: **negative expectancy** (−0.050R OOS),
  consistent with prior ICT H1/M15 verdicts. Kill-zone/HTF/vol/confluence
  addons do not survive chronological selection.
- ML direction-agreement filter is the only surviving addon and the effect
  is real-looking in R (monotone buckets, all folds positive, chrono-robust)
  — same family as the Phase-4 meta-labeling result. It is a filter on a
  weak signal, not proof of edge; threshold/symbol-regime caveats above.
- Even final config does **not** reach $1/day or $5–6/week credibly:
  forex-only +$0.29/week; headline +$2.24/week needs 22%-risk gold trades
  and one exceptional year. Demo/paper only; if paper-traded, forex-only
  ML55 variant, gold excluded or risk-capped separately.
- Charges/spread not calculated per user rule — forex exp $0.108/trade
  would be materially eaten by real spread; treat $ numbers as upper bound.

## Reproduce

```
~/workspace/finsight/.venv/bin/python backtest.py            # uses /tmp cache if present
~/workspace/finsight/.venv/bin/python backtest.py --refresh  # full rebuild (~3-5 min)
python3 strategy.py --data-dir <SYM_M15.csv dir> --tf M15 --out signals.csv
```
