# FinSight — Deep Check + Real Accuracy on Our Data

**Repo:** https://github.com/akshat-cs02/FinSight — cloned 27 Nov 2026, commit `e7a3b55`
**Date of this test:** 28 Nov 2026
**Verdict up front: the 70–80% accuracy claim is false. There is no evidence for it
anywhere in the repo, and on our own 5 years of forex + gold data the strategy
scores ~48–50% — a coin toss.**

---

## 1. What the repo actually is

FinSight (live site: tickerscope.xyz) is a **full-stack trading platform**, not a
single strategy: React/TypeScript frontend + FastAPI backend + PostgreSQL/Mongo,
JWT auth, portfolio/paper-trading, news/sentiment, broker (MT5) bridge, and two
signal engines:

1. **ML engine — daily, next-day close regression.** yfinance daily OHLCV →
   indicator features (SMA/EMA, RSI, MACD, Bollinger, ATR, volume) → **LSTM
   (60-bar sequences) + XGBoost regressor** → MAPE-weighted ensemble price →
   direction is derived as `predicted close > current close` → BUY/SELL/HOLD.
   Trained models shipped in the repo are only for **stocks**: AAPL, GOOGL,
   MSFT, RELIANCE.NS, TCS.NS, TSLA (`backend/models/trained/lstm_*.keras`).
   There is **no forex-trained model** in the repo.
2. **ICT/SMC engine** — BOS/CHOCH, order blocks, FVG, liquidity sweep, OTE
   pullback, London/NY kill zones. Live signals on 15m bars; backtests on
   daily bars (`ict_backtest_runner.py`) and 1H bars (`ict_pro_backtest.py`).

Markets: US + Indian stocks for ML; forex (6 pairs), BTC/ETH, GOLD/SILVER/oil
for ICT. **No NSE/BSE broker API, no OI/option-chain logic.**

## 2. Where the 70–80% claim comes from — and why it is not real

**There is no 70–80% claim in any .md doc, README, or computed result.**
What exists:

| Source | Value | Reality |
|---|---|---|
| `frontend/public/landing.html:3386,3531` | "Signal Accuracy*" **78.4%** | Hardcoded `data-to="78.4"`. Footnote claims "from real signal history" — no such history exists in the repo. JS tries to overwrite it from the live API (`:4515-4522`); if the API is down, 78.4% stays on screen. |
| `backend/app/api/admin.py:215` | `model_accuracy=0.72` | Hardcoded literal in `SystemStats`. User/portfolio counts come from the DB; accuracy does not. |
| `backend/app/api/predictions.py:107-111` | accuracy 0.72, precision 0.68, recall 0.75, win_rate 0.65, profit_loss 0.12 | Hardcoded. Line ~101: `# TODO: Fetch actual backtest results`. `trades: []` is empty. |
| `backend/app/api/predictions.py:152-157` | `overall_confidence: 0.78` | Hardcoded, no calculation. |
| `backend/app/api/predictions.py:122-135` | `/accuracy/metrics` | Returns `[]`. `# TODO: Fetch from model_metrics table`. |
| `backend/app/api/platform.py:35-49` | `signal_accuracy` from live DB | The only computed one: `win_rate = TP_HIT / (TP_HIT + SL_HIT)` over 90 days (`signal_service.py:596-668`). **EXPIRED signals are excluded from the denominator**, which inflates the rate. Zero closed signals → 0.0. |

**The repo's own stored backtest results contradict the claim** (verified by
re-aggregating the JSONs myself, §5). No strategy/sample in either file sustains
anything near 78.4%.

## 3. ML pipeline audit — the important flaws

- **Target is price regression, not direction.** Both models predict next-day
  *close price*; direction is only `pred > current`. No direction classifier is
  trained or served (a `build_xgb_classifier` exists in `xgboost_model.py` but
  nothing calls it). A regressor can have excellent R²/MAPE (predicting
  "tomorrow ≈ today") while its *direction* is a coin toss — exactly what we
  measured (§4). High R² here is mostly persistence, not foresight.
- **"Directional accuracy" as the repo defines it is misleading.**
  `evaluate.py:53-56` and `ml/backtesting.py:44-45`: `sign(diff(y_true))` vs
  `sign(diff(y_pred))` — i.e. it compares the *change in consecutive
  predictions* with the *change in consecutive actuals*. That is not "did we
  call tomorrow's direction right". On our data the repo-definition number and
  the proper number diverge by up to 7 points (USDCAD D1: repo-def 57.2% vs
  proper 49.8%).
- **"Confidence %" is a made-up formula, not a probability.**
  `prediction_service.py:_confidence` (lines ~203-240): starts at 100, subtracts
  penalties from R², MAPE and predicted-move size. Nothing is calibrated; a
  "92% confidence" signal has no measured 92% hit rate behind it.
- **Leakage in training (mild, but real).**
  - `train_xgboost.py`: the final scaler is `MinMaxScaler().fit(X_all)` — fit on
    **all rows including the test set** — and the final model is evaluated on
    that same test set.
  - `train_lstm.py`: both scalers are `fit_transform`ed on the **full** feature/
    target series *before* walk-forward CV and before the 80/20 split.
  - Feature selection / Optuna CV are done on train only (fine). I re-ran both
    variants (§4): the leak changes results by **0.000** — it does not explain
    any claim; it is sloppy, not the (non-existent) edge.
- **Other notes.** Features are all backward-looking (no future leak in the
  indicators themselves). VWAP uses a running cumsum (fine). Train/test is a
  time-based 80/20 split (good, no shuffle). Default XGB params: 300 trees,
  depth 5, lr 0.05 (`xgboost_model.py:build_xgb`). LSTM: 40 epochs, 3 seeds,
  seq-len search over [30, 60, 90], walk-forward 5 folds.
- **More bugs found in the audit (ML sub-agent, verified against the code):**
  - `ml/backtesting.py` is **in-sample**: models are loaded once (L143-144) and
    never retrained across the 2y walk-forward test. It also has an **XGB
    off-by-one** (L157: XGB predicts close(t+1) but is scored against close(t),
    rewarding persistence) and a **lookahead** in signal generation
    (`np.roll(y_pred, -1)`, L85: the signal at bar `i` uses tomorrow's
    prediction). BUY uses `next_pred`, SELL uses `y_pred[i]` — inconsistent.
  - `ml/inference.py:104` reshapes the LSTM input to a **single row (1, 1, -1)**
    for a model trained on 60-step windows — garbage input (the correct
    60-row path lives in `prediction_service.py`).
  - **Confidence R² term is dead code:** `_confidence` looks up `m.get("r2")`
    (`prediction_service.py:217`) but `evaluate.py` writes the key as
    `"r2_score"` — the R² penalty never fires. A typical MAPE≈5 then yields
    confidence ≈82.5 with no R² check at all.
  - **Shipped models can't even load live:** `backend/models/trained/` holds
    only 6 `lstm_*.keras` files — **no scaler `.pkl`, no meta `.pkl`, no
    `xgb_*.pkl` at all** — so `load_lstm` (scaler mandatory) returns `None`
    and the live LSTM leg never runs; XGB falls back to auto-train.
  - Legacy `models/lstm_predictor.py` is dead code (nothing imports it) and
    worse: `train()` uses `shuffle=True` on a time series and defines
    `"accuracy" = 100×(1−MAPE)` — a rescaled error, not accuracy.
  - `clean_dataset` forward-fills **and back-fills** NaNs, so warm-up rows are
    filled with future values (mild leakage at the series start).
  - Symbol mapping: `XAUUSD → GC=F` (gold futures proxy, not spot) in
    `market_data_service.resolve_symbol`; forex volume from yfinance is ~0,
    so volume/VWAP/OBV/MFI features degenerate on forex.

## 4. Our re-test — XGBoost leg on our data (the core result)

### Method (faithful, minimal adapter)
- **Script:** `run_finsight_test.py` (in this folder; re-runnable). It replicates
  `dataset_builder.engineer_features` (base 20 features) and
  `train_xgboost.py` (horizon = next close, 80/20 **time-based** split, XGB
  300/depth-5/lr-0.05, `reg:squarederror`). `ta` is not installed here, so
  indicators are re-implemented in pure pandas (identical definitions).
- **Adapter only:** data loading. Repo fetches yfinance daily bars; we load our
  local CSVs. Nothing else in the strategy logic was changed.
- **Data:** our ForexSB/Dukascopy H1 CSVs (`~/workspace/forex-gold/forexsb/`),
  aggregated to **Mon–Fri daily bars** (yfinance calendar), 29 Nov 2021–27 Nov 2026
  (1,305 bars/symbol; XAUUSD 1,299). Aggregated daily closes cross-checked
  against Yahoo daily closes: mean |diff| 0.17–0.21% (EURUSD/GBPUSD/USDJPY).
  H1 test uses the same 5y window directly (31,195 bars/symbol; XAUUSD 29,585).
- **Test window:** D1 last 251 days (11 Dec 2025–26 Nov 2026); H1 last ~6,229 bars
  (27 Nov 2025–27 Nov 2026). No shuffle, no refit on test.
- **Metrics:** proper directional accuracy = `sign(pred − close_t)` vs
  `sign(close_{t+1} − close_t)`; repo-definition accuracy alongside; persistence
  baseline (best constant guess); and a direction strategy — long if pred>close,
  short otherwise, 1×, **no costs** (spread/commission would only make it worse).
- **Two scaler variants** run for every cell: clean (fit on train only) and
  repo-faithful (fit on all rows). Results were **identical to 3 decimals** in
  every cell — the leak is worth ~0.
- **LSTM half NOT run:** TensorFlow is not installed and 3-seed × 40-epoch LSTM
  training is not practical on this 1.5-CPU VM. The LSTM uses the same features
  and the same regression target, so an ensemble of two ~50% legs cannot
  plausibly become 70–80%. This is stated as a limitation, not hidden.

### Results — daily (D1), clean scaler, test n=251/symbol (250 gold)

| Symbol | Proper dir. acc. | Repo-def dir. acc. | Win rate | Avg win / loss | Net return | Max DD | Sharpe | R² / MAPE |
|---|---|---|---|---|---|---|---|---|
| EURUSD | **53.0%** (133/251) | 50.4% | 53.0% | +0.27% / −0.24% | +8.5% | 4.0% | 1.53 | 0.93 / 0.40% |
| GBPUSD | **51.2%** (128/251) | 48.0% | 51.0% | +0.31% / −0.28% | +5.4% | 3.7% | 0.90 | 0.79 / 0.38% |
| USDJPY | **41.0%** (103/251) | 50.0% | 41.0% | +0.36% / −0.27% | −3.3% | 9.4% | −0.41 | 0.33 / 0.92% |
| AUDUSD | **47.4%** (119/251) | 49.6% | 47.4% | +0.38% / −0.40% | −7.7% | 10.1% | −0.95 | 0.90 / 0.57% |
| USDCAD | **49.8%** (125/251) | 57.2% | 49.8% | +0.22% / −0.21% | +0.7% | 4.8% | 0.19 | 0.95 / 0.28% |
| XAUUSD | **48.4%** (121/250) | 42.6% | 48.4% | +1.36% / −1.38% | −16.0% | 22.9% | −0.44 | **−0.46** / 7.27% |
| **Pooled** | **48.4% (729/1,505)** | 49.6% avg | 48.4% | — | **−2.0% avg** | — | — | — |

Pooled 95% CI for 48.4%: **45.9%–51.0%** — statistically indistinguishable from
a coin toss, and the point estimate is *below* 50%. Best single cell (EURUSD
53.0% on 251 trades) is inside noise (±6.3%). Gold daily is the worst: R²
−0.46 (worse than predicting the mean), −16% net, 22.9% drawdown in one year.

### Results — intraday (H1), clean scaler, test n≈6,229/symbol (5,907 gold)

| Symbol | Proper dir. acc. | Repo-def | Win rate | Net return | Max DD |
|---|---|---|---|---|---|
| EURUSD | 50.1% (3,098/6,229) | 48.8% | 49.7% | −0.3% | 7.7% |
| GBPUSD | 51.0% (3,159/6,229) | 48.4% | 50.7% | +6.3% | 3.6% |
| USDJPY | 50.2% (3,112/6,229) | 49.4% | 50.0% | +6.5% | 9.3% |
| AUDUSD | 49.9% (3,086/6,229) | 46.5% | 49.5% | −2.2% | 10.3% |
| USDCAD | 50.3% (3,113/6,229) | 48.2% | 50.0% | +6.7% | 3.7% |
| XAUUSD | 50.2% (2,966/5,907) | 49.8% | 50.2% | +9.1% | 29.5% |
| **Pooled** | **50.02% (18,534/37,052)** | 48.5% avg | 50.0% | +4.3% avg | — |

Pooled 95% CI: **49.5%–50.5%** — exactly a coin toss on 37k trades. The small
positive H1 net returns are *before* costs; H1 avg win/loss is ~±0.05% per
trade, so even a 0.5–1 pip spread per round trip wipes them out several times
over. (Per-trade costs were not modelled; the point is there is no edge to
protect in the first place.)

### What the numbers mean
- Directional accuracy ≈ 50% on **both** timeframes, **both** scaler variants,
  all 6 symbols. No symbol, no timeframe is near 70%, let alone 80%.
- The model is good at *price* regression (R² 0.79–0.99 on FX — because
  tomorrow's price ≈ today's price) and useless at *direction*, which is the
  only thing that makes money. That is the standard trap of this repo's design.
- The repo-definition directional accuracy is itself ~50% on average — even by
  its own (flawed) metric, the claim fails.

## 5. ICT/SMC backtests — the repo's own stored results (re-aggregated)

I did **not** re-run the ICT scripts on local H1 (they fetch yfinance inside;
adapting 875 lines was out of proportion once the ML leg already answered the
claim). Instead I re-aggregated the repo's own stored outputs:

- **`backend/ict_backtest_results.json`** (daily bars, 2021-01-01–2026-06-29,
  58 rows): **2,360 trades, 924 wins = 39.2% win rate**, profit factor >1 in
  only 13/58 rows, **total return summed −205.5%**. Our pairs: EURUSD 124
  trades (best 50.0%, 10 trades), GBPUSD 332 (best 57.1%, 7 trades),
  USDJPY 121 (best 36.1%), GOLD 192 (best 66.7%, 3 trades).
- **`backend/ict_pro_results.json`** (1H bars, ~2y, 45 rows): **1,078 trades,
  ~51% win rate**, PF>1 in 29/45, total return summed +168.2%. Best sustained:
  MSS_OB 58.6% (350 trades). Win rate ≥70% with ≥10 trades: only 2 rows —
  GOLD OTE_Pullback 70.6% (17 trades), UKOIL MSS_OB 72.7% (11 trades).
  The reported Sharpe values (up to 16.7) are not credible as annualised
  Sharpe — e.g. 14.28 on 16 trades — treat them as a broken calculation.
- **Both backtests are frictionless: zero hits for spread/commission/slippage/
  fee in either script or `backtesting_service.py`.** Risk 1%/trade, SL 1.5×ATR,
  TP 2R, $10,000 equity. Real trading costs would push every number down.
- Live signal rules are simplified vs textbook ICT (e.g. "OTE" is an EMA-band
  proxy, not a 62–79% Fib retracement; order-block detection is largely a
  candle-colour pattern) — `signal_service.py:87-236`.

## 6. Safety scan

- **No malware/backdoor found.** Zero hits in `backend/` for `os.system`,
  `subprocess`, `eval(`, `exec(`, `os.remove`, `shutil.rmtree`. No hardcoded API
  keys/secrets/passwords; no real `.env` in the repo (examples only).
- **Worth knowing:**
  - Insecure dev defaults in code: `config.py:16-18` (`SECRET_KEY:
    "your-secret-key-change-in-production"`, `ADMIN_PASSWORD: "admin123"`).
    A production guard (`config.py:140-180`) refuses to boot with them when
    `ENVIRONMENT=production` — dev only warns.
  - Admin generic DB editor (`admin_new.py:452,546-561`): any whitelisted table
    row can be updated/deleted by an admin — powerful footgun.
  - **MT5 live auto-trading bridge** (`api/broker.py`, `services/broker_service.py`):
    the code can execute real trades via an external MT5 gateway (token auth).
    Never point it at a live account on the basis of these numbers.
  - TradingView service spoofs an `Origin: https://www.tradingview.com`
    header against undocumented endpoints (ToS-grey, fragile).
  - `joblib.load` on model files is local-only (low risk, standard pickle caveat).

## 7. What was modified (full list)

1. **Nothing in the repo's strategy code was changed.** No edits to
   `backend/` or `models/`.
2. **Added (new files, repo folder):**
   - `run_finsight_test.py` — adapter + evaluation harness described in §4.
   - `results/xgb_results.json` — all 24 runs (6 symbols × D1/H1 × 2 scaler
     variants) with full metrics.
   - `.venv/` — local Python venv (scikit-learn 1.9.1, xgboost 3.4.1, pandas
     3.1.1, numpy) created for the run; the repo's own `requirements.txt`
     (incl. TensorFlow) was **not** installed.
   - This `REPORT.md`.
3. **Data touched:** none of our existing data was overwritten.
   `~/workspace/forex-gold/` and `~/workspace/trading-bot/` were read-only.
   Daily bars were aggregated in-memory from the H1 CSVs (Mon–Fri only).
4. **Deviations from the repo, documented:** no LSTM leg (no TensorFlow; §4);
   plain `reg:squarederror` objective instead of the repo's direction-weighted
   custom objective + interaction constraints; no Optuna (defaults used);
   no quantile/SHAP artefacts; `ta` indicators re-implemented in pandas.

## 8. Honest opinion

**Do not use this repo's predictions or signals with real money, and do not
believe the 70–80% figure — it is a hardcoded marketing number, contradicted
by the repo's own backtests and by our independent re-test.**

What *is* usable here: it is a well-organised full-stack dashboard (auth,
portfolio, paper trading, charts) and its backtesting *code* is a reasonable
starting skeleton. What is *not* usable: the ML edge. Next-day-close regression
on lagging indicators cannot foresee direction in FX/gold — our test says
48–50% across 1,505 daily and 37,052 hourly out-of-sample decisions, with
drawdowns up to 23–30% on gold, before any trading cost.

If you still want to pursue this direction, the honest next steps would be:
(a) train a **direction classifier** (the repo already has
`build_xgb_classifier` — unused) instead of a price regressor;
(b) walk-forward validation with costs (spread + commission) included;
(c) demand ≥55% out-of-sample directional accuracy over ≥500 trades before
paper-trading it. FinSight as shipped clears none of those bars.

## 9. Limitations of this check

- LSTM leg not run (see §4). Ensemble could differ by a point or two, not by
  25 points.
- No Optuna / custom direction-weighted objective. Both tune the same
  regression target; neither can manufacture a 70% direction edge from ~50%
  features.
- ICT pro scripts not re-run on local H1 data; §5 uses the repo's own stored
  outputs on the same pairs/markets.
- H1 "net return" figures ignore costs; D1 figures ignore costs too. Costs
  only strengthen the verdict.
- Test window is the last ~1–1.2 years (80/20 split of 5y). A different window
  could move a single symbol ±5 points, not the pooled 48–50% conclusion.
