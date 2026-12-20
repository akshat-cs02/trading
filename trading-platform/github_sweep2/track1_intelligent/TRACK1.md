# Track 1 — asavinov/intelligent-trading-bot: deep audit + clean reimplementation test

Date: 2026-12-15. Repo read-only clone (commit f9044f41, 2026-12-06), code padha, **execute/import/install bilkul nahi**. Logic apne code me clean reimplement (`reimplement.py`, `run_sweep.py`). Raw calculation only — koi fees/spread/charges nahi. $100 start, lot = 0.01 per $100 equity (scale), long+short, intraday (UTC day-end flat), demo/paper only.

## 1. Repo claim / stars

- GitHub search result (2026-12-15): **1,913 stars**, MIT, created 2021-10-24, 533 commits. Framework claim hai, profit claim nahi: "generic forecasting framework combining ML + feature engineering", offline train / online predict separation, Telegram signal service (score −1..+1, BUY ZONE threshold example 0.08).
- README/docs me **koi accuracy/win-rate/return number claim nahi hai**. Koi hardcoded performance number nahi mila (grep: accuracy/profitable sirf code variables). Ye FinSight-type fake-claim repo nahi hai.
- Sample configs hi asal "strategy" hain: BTCUSDT 1min (LC) aur BTCUSDT/BTCUSD 1h (SVC).

## 2. Core logic (code se)

**Features** (`gen_features.py`, talib): raw close par SMA, LINEARREG_SLOPE, STDDEV.
- 1min config windows [1,5,10,15,60], slope/std [5,10,15,60] → 13 features.
- 1h config windows [1,3,6,12,24,168] (672 generate hota hai, train me nahi) → 16 features.
- Dhyan: features **raw price units** me hain — `close_SMA_1` = close khud. Koi relative/% normalization nahi (config me option hai, sample me off). Non-stationary features; scaler train-only fit hota hai (sahi), lekin price level shift par model extrapolate karta hai.

**Labels** (`gen_labels_highlow.py: highlow2` + `utils.py: first_location_of_crossing_threshold`): triple-barrier jaisa first-cross.
- High label = agle `horizon` bars me high pehle `+threshold%` cross kare, usse pehle low `−tolerance×threshold%` na cross kare. Low label symmetric. Same-bar tie par label True (dono labels ek saath True ho sakte hain; intrabar order unknown hai).
- 1min: threshold 2.0%, tolerance 0.2 (opposite barrier sirf −0.4%, RR 5:1), horizon 120.
- 1h: threshold 3.0%, tolerance 0.05 (opposite barrier −0.15%, RR 20:1), horizon 24.
- Dusre label generators bhi hain: `highlow` (future max/min threshold), `topbot2` (extremum labels, past+future) — sample configs me use nahi hote.

**Models** (`classifier_*.py`): do alag binary classifiers — ek high label, ek low label. LC (LogisticRegression), SVC (probability=True), GB (LightGBM), NN. StandardScaler sirf train data par fit — **scaler leakage nahi**.
**Score** (`gen_signals.py`): `trade_score = p_high − p_low` (combine=difference). Buy agar score ≥ +thr (1min: 0.015, 1h: 0.08), sell agar ≤ −thr.
**Trading** (`backtesting.py`, `notifier_trades.py`): alternating flip — buy signal par long, sell signal par exit/short; close price par execution; **koi SL/TP nahi, koi position sizing/risk limit nahi**; live trader default `percentage_used_for_trade: 99` (poora account ek trade me).

## 3. Leakage / lookahead audit

| Point | Verdict |
|---|---|
| Feature shift | Features causal rolling hain (current bar include). Signal bar close par, trade bhi usi close par — live me next-bar execution hoga, ye halka optimistic hai, lookahead nahi. |
| Scaler | Train-only fit, predict par transform. Saaf. |
| Future labels train me | `train.py` last `label_horizon` rows drop karta hai. `predict_rolling.py` (walk-forward) `train_end = predict_start − label_horizon − 1` purge karta hai. **Sahi design** — basharte config ka `label_horizon` asal label horizon ke barabar ho (sample configs me hai: 120/120, 24/24). Galat config = leakage, code enforce nahi karta. |
| Train/test split | Koi random/shuffle split nahi. Lekin `predict.py` metrics tab in-sample ho jate hain jab model usi data par trained ho — code warning nahi deta. Asli OOS sirf `predict_rolling` se milta hai. |
| Threshold selection | `simulate.py` signal-threshold grid ko **usi historical data par** optimize karke best %profit/month chunta hai jis par evaluate karta hai — classic selection bias, koi nested/holdout nahi. |
| Interpolation | `df[col].interpolate()` features/merge me — gaps me future value se fill = chhota lookahead (sirf missing bars par). |
| Backtest bug | `backtesting.py:106` `profitable_percent = 100 × profitable / transaction_no` jahan `profitable` pehle se fraction hai — double divide, combined win% galat (bahut chhota) dikhta hai. Long/short alag % sahi hain. Profit % sum-of-percents hai, compounding nahi. |
| Hardcoded numbers | Performance ka koi hardcoded number nahi. Thresholds/windows config me hain. |

**Summary:** framework methodologically zyadatar saaf hai (purge, walk-forward, train-only scaler) — is category me achha. Kamzori strategy layer me hai: raw-price features, koi SL/sizing nahi, threshold grid same-data par select, 99% account sizing default.

## 4. Clean reimplementation test design

- Features/labels/score/flip logic upar wali, apne numpy/sklearn code me (slope/label brute-force se verify kiye; ek label bug — dono barrier miss = True — pakad ke fix kiya).
- Walk-forward OOS: 6-month test chunks, har chunk retrain, train purge = label horizon, train window capped (BTC M5/M15 60k rows step-sampled, forex M15 40k, H1 26,280 = repo 1h length). Scaler train-only.
- Data: BTC M5 2017-08→2026-12 (OOS 2019-08 se), BTC M15/H1 OOS 2019-08 se; forex majors + XAUUSD spot M15 (2018-11→, OOS 2021-11 se), H1 (2010→, OOS 2018-11 se). XAUUSD spot only.
- Label threshold variants: BTC [0.5,1,2,3]% (M5 h=120 tol 0.2; M15 h=48 tol 0.2; H1 h=24 tol 0.05 faithful + tol 0.2 variant), forex [0.1,0.25,0.5]%, gold [0.25,0.5,1.0]% (M15 h=48, H1 h=24, tol 0.2). Signal threshold grid [0, 0.015, 0.03, 0.05, 0.08] har config par. Total **51 model configs × 5 = 255 rows** (`results.csv`).
- Models: LC primary (repo 1min), BTC H1 faithful SVC (chhota train 6k/step4 — full 26k SVC probability calibration bahut slow tha, note karo) aur GB (HistGradientBoosting proxy, LightGBM available nahi).
- Sizing: lot = 0.01 × equity/100. Forex 0.01 lot = 1,000 units (~10-11× notional $100 par), gold 0.01 lot = 1 oz (~37×), BTC 0.01 BTC (price ke saath notional/equity badhta hai). Intraday flat UTC day-end (repo hold karta hai — task scope ke hisaab se deviation).

## 5. Results

### Accuracy (OOS label prediction)
- AUC high/low zyadatar **0.52–0.62**. Sabse zyada BTC H1 thr0.5% tol0.05: AUC 0.687/0.686, GB thr1%: 0.672/0.674 — lekin ye dono labels (up aur down) ek saath predict hote hain = **volatility regime prediction hai, direction nahi**; score = p_high − p_low me ye cancel ho jata hai.
- "Accuracy" 82–96% dikhti hai kyunki base rate hi 4–35% hai (label rare hai) — hamesha-False bolne se hi ~85-95% accuracy. AUC hi asal number hai: direction me coin-toss se halka upar.
- Placebo check (EURUSD M15, shuffled labels): AUC 0.503, final $46.73 — hamari pipeline me leakage nahi hai.

### Trading (best-by-final per symbol/TF, selection-inflated — 255 rows me se chuna)
| Pair | TF | Label thr% | Sig thr | Trades | Win% | $100 final | Median mo% | Worst mo% | DD% | Pos mo% |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EURUSD | M15 | 0.1 | 0 | 25,608 | 61.7 | 77,915 | +11.5 | −34.0 | −65.8 | 62.9 |
| GBPUSD | M15 | 0.1 | 0 | 29,122 | 60.9 | 16,230 | +9.7 | −50.6 | −93.9 | 67.7 |
| AUDUSD | M15 | 0.1 | 0 | 21,277 | 62.2 | 13,270 | +8.1 | −20.4 | −51.4 | 69.4 |
| USDCAD | M15 | 0.1 | 0 | 22,475 | 62.4 | 3,300 | +6.2 | −27.1 | −54.9 | 62.9 |
| USDJPY | M15 | 0.25 | 0.015 | 3,266 | 52.0 | 299 | +1.8 | −51.7 | −78.6 | 56.5 |
| AUDUSD | H1 | 0.1 | 0 | 8,496 | 57.6 | 1,360 | +0.7 | −28.5 | −77.8 | 51.0 |
| USDCAD | H1 | 0.5 | 0.015 | 2,059 | 51.3 | 583 | +1.7 | −26.7 | −55.5 | 56.1 |
| EURUSD | H1 | 0.1 | 0.08 | 264 | 53.4 | 215 | −0.1 | −15.8 | −38.6 | 49.2 |
| GBPUSD | H1 | 0.5 | 0.015 | 1,976 | 51.5 | 189 | +0.5 | −46.0 | −93.9 | 51.0 |
| USDJPY | H1 | 0.5 | 0.05 | 816 | 48.2 | 137 | +0.9 | −44.6 | −91.5 | 56.2 |
| BTCUSDT | H1 | 3.0 SVC | 0.05 | 207 | 48.3 | 10.28 | +0.9 | −74.9 | −96.8 | 51.5 |
| BTCUSDT | M15 | 0.5 | 0.05 | 5,032 | 58.6 | 0.07 | −4.7 | −91.7 | −100 | 43.2 |
| BTCUSDT | M5 | 1.0 | 0.08 | 1,446 | 49.8 | ~0 | −3.5 | −82.5 | −100 | 37.2 |
| XAUUSD | M15/H1 | sab | sab | — | 45–56 | ~0 (ruin) | negative | −100 | −100 | <36 |

### BTC faithful config (H1, thr3%, tol0.05, sig0.08 — repo 1h)
LC: 140 trades, win 42.1%, $100 → $0.02, worst month −86.4%, DD −100%. SVC (small-train): 114 trades, win 47.4%, $100 → $4.96, DD −97.3%. Saare BTC configs (M5/M15/H1, har threshold) ruin ya ~$0 — best BTC final hi $10.28 hai. Gold bhi har config me ruin (1 oz/$100 sizing = ~37× leverage, flip churn).

### Forex M15 "huge final" ki asaliyat — zaroor padho
- EURUSD M15 best config: avg trade **+0.30 bp ≈ 0.3 pip**, avg win +5.28 bp, avg loss −7.73 bp, win 61.7%, 25,608 flips/62 months (~13 flips/day). Signed next-bar return +0.058 bp/bar (t=4.05, n=126k) — signal raw prices me statistically real hai, lekin edge per flip **ek pip ke teesre hisse** se bhi kam hai. 1× notional par $100 → $211 (5 saal); $77,915 sirf ~11× lot leverage + compounding ka kamaal hai, DD −65.8% ke saath.
- Raw rule ke hisaab se upar ke numbers bina koi charge kaate hain. Bas itna note: itni chhoti per-flip edge kisi bhi asal execution friction ke saamne tikegi nahi — ye paper par hi rehne wali cheez hai, aur 255-config selection ke baad chuna gaya best hai.
- Signal threshold badhane se (repo ke 0.015/0.08) forex finals bahut gir jate hain (EURUSD M15 thr0.1: sig0 $77,915 → sig0.015 $265 → sig0.08 aur kam; `results.csv`). Edge score ke sign me hai, strength me nahi.

## 6. Plain verdict

1. **Repo jhootha claim nahi karta** — koi accuracy/return claim hi nahi, koi hardcoded number nahi, walk-forward + purge + train-only scaler sahi bana hai. Framework ke roop me saaf-suthra hai.
2. **Strategy ke roop me BTC/gold par ruin hai**: repo ke apne faithful BTC H1 config par $100 → $0.02 (LC) / $4.96 (SVC), har BTC/gold variant DD −97 to −100%. AUC 0.69 tak jata hai lekin wo volatility hai, direction nahi.
3. **Forex M15 raw numbers bade hain lekin edge 0.3 pip/flip hai** — 13 flips/day, DD −51 to −94%, selection-inflated. Demo/paper se aage kuch proven nahi; real money bilkul nahi.
4. Upar se repo defaults khatarnak hain: koi SL/TP nahi, 99% account per trade, threshold grid same-data par optimize.

## 7. Best config pair/month table (EURUSD M15, label thr 0.1%, tol 0.2, h=48, LC, sig thr 0 — selection-inflated)

| Pair | Month | Trades | Win% | Starting | Profit | Ending |
|---|---|---:|---:|---:|---:|---:|
| EURUSD M15 | 2021-11 | 146 | 57.5 | 100.00 | -5.79 | 94.21 |
| EURUSD M15 | 2021-12 | 358 | 54.5 | 94.21 | -26.83 | 67.38 |
| EURUSD M15 | 2022-01 | 395 | 63.3 | 67.38 | 19.72 | 87.10 |
| EURUSD M15 | 2022-02 | 439 | 58.5 | 87.10 | 24.42 | 111.53 |
| EURUSD M15 | 2022-03 | 520 | 61.0 | 111.53 | 22.10 | 133.62 |
| EURUSD M15 | 2022-04 | 284 | 59.2 | 133.62 | 133.35 | 266.98 |
| EURUSD M15 | 2022-05 | 252 | 63.1 | 266.98 | 86.23 | 353.21 |
| EURUSD M15 | 2022-06 | 272 | 62.9 | 353.21 | 173.62 | 526.83 |
| EURUSD M15 | 2022-07 | 196 | 53.1 | 526.83 | -7.18 | 519.65 |
| EURUSD M15 | 2022-08 | 162 | 54.3 | 519.65 | -45.90 | 473.75 |
| EURUSD M15 | 2022-09 | 180 | 62.8 | 473.75 | 235.01 | 708.76 |
| EURUSD M15 | 2022-10 | 155 | 56.1 | 708.76 | -61.37 | 647.39 |
| EURUSD M15 | 2022-11 | 368 | 59.5 | 647.39 | -220.32 | 427.07 |
| EURUSD M15 | 2022-12 | 487 | 57.3 | 427.07 | -72.79 | 354.28 |
| EURUSD M15 | 2023-01 | 471 | 60.3 | 354.28 | -14.50 | 339.78 |
| EURUSD M15 | 2023-02 | 449 | 60.8 | 339.78 | 176.05 | 515.83 |
| EURUSD M15 | 2023-03 | 481 | 60.5 | 515.83 | 256.33 | 772.16 |
| EURUSD M15 | 2023-04 | 412 | 60.9 | 772.16 | 70.97 | 843.13 |
| EURUSD M15 | 2023-05 | 530 | 59.6 | 843.13 | 323.77 | 1,166.90 |
| EURUSD M15 | 2023-06 | 474 | 55.7 | 1,166.90 | -266.81 | 900.09 |
| EURUSD M15 | 2023-07 | 480 | 60.2 | 900.09 | -232.60 | 667.49 |
| EURUSD M15 | 2023-08 | 571 | 57.6 | 667.49 | -126.41 | 541.07 |
| EURUSD M15 | 2023-09 | 552 | 62.5 | 541.07 | 297.96 | 839.03 |
| EURUSD M15 | 2023-10 | 556 | 58.5 | 839.03 | -194.05 | 644.98 |
| EURUSD M15 | 2023-11 | 568 | 61.4 | 644.98 | 115.86 | 760.84 |
| EURUSD M15 | 2023-12 | 505 | 60.6 | 760.84 | 75.85 | 836.69 |
| EURUSD M15 | 2024-01 | 579 | 60.8 | 836.69 | 158.68 | 995.37 |
| EURUSD M15 | 2024-02 | 495 | 59.4 | 995.37 | -11.45 | 983.92 |
| EURUSD M15 | 2024-03 | 462 | 59.3 | 983.92 | -130.57 | 853.35 |
| EURUSD M15 | 2024-04 | 556 | 63.5 | 853.35 | 50.00 | 903.35 |
| EURUSD M15 | 2024-05 | 498 | 56.8 | 903.35 | -112.97 | 790.39 |
| EURUSD M15 | 2024-06 | 545 | 64.2 | 790.39 | 185.81 | 976.19 |
| EURUSD M15 | 2024-07 | 585 | 63.1 | 976.19 | 141.08 | 1,117.28 |
| EURUSD M15 | 2024-08 | 535 | 58.5 | 1,117.28 | -66.63 | 1,050.65 |
| EURUSD M15 | 2024-09 | 531 | 61.2 | 1,050.65 | -216.02 | 834.63 |
| EURUSD M15 | 2024-10 | 578 | 63.3 | 834.63 | 500.55 | 1,335.18 |
| EURUSD M15 | 2024-11 | 499 | 61.5 | 1,335.18 | 93.44 | 1,428.63 |
| EURUSD M15 | 2024-12 | 520 | 65.6 | 1,428.63 | 671.54 | 2,100.17 |
| EURUSD M15 | 2025-01 | 517 | 64.6 | 2,100.17 | -132.21 | 1,967.96 |
| EURUSD M15 | 2025-02 | 466 | 64.2 | 1,967.96 | 359.04 | 2,327.00 |
| EURUSD M15 | 2025-03 | 513 | 63.9 | 2,327.00 | 520.82 | 2,847.82 |
| EURUSD M15 | 2025-04 | 602 | 64.1 | 2,847.82 | 3,635.93 | 6,483.75 |
| EURUSD M15 | 2025-05 | 570 | 68.6 | 6,483.75 | 1,612.08 | 8,095.82 |
| EURUSD M15 | 2025-06 | 499 | 67.3 | 8,095.82 | 2,008.44 | 10,104.26 |
| EURUSD M15 | 2025-07 | 542 | 64.6 | 10,104.26 | -1,088.13 | 9,016.13 |
| EURUSD M15 | 2025-08 | 481 | 61.1 | 9,016.13 | 1,376.15 | 10,392.29 |
| EURUSD M15 | 2025-09 | 511 | 65.2 | 10,392.29 | -66.61 | 10,325.68 |
| EURUSD M15 | 2025-10 | 547 | 65.4 | 10,325.68 | 1,352.35 | 11,678.03 |
| EURUSD M15 | 2025-11 | 341 | 60.1 | 11,678.03 | 538.69 | 12,216.72 |
| EURUSD M15 | 2025-12 | 141 | 49.6 | 12,216.72 | -1,509.64 | 10,707.08 |
| EURUSD M15 | 2026-01 | 220 | 63.2 | 10,707.08 | -332.06 | 10,375.02 |
| EURUSD M15 | 2026-02 | 178 | 65.2 | 10,375.02 | 3,394.75 | 13,769.77 |
| EURUSD M15 | 2026-03 | 439 | 64.2 | 13,769.77 | 2,335.88 | 16,105.65 |
| EURUSD M15 | 2026-04 | 219 | 63.5 | 16,105.65 | 1,300.83 | 17,406.48 |
| EURUSD M15 | 2026-05 | 182 | 64.8 | 17,406.48 | 6,186.61 | 23,593.10 |
| EURUSD M15 | 2026-06 | 259 | 64.5 | 23,593.10 | 4,720.71 | 28,313.80 |
| EURUSD M15 | 2026-07 | 309 | 67.0 | 28,313.80 | 7,922.81 | 36,236.61 |
| EURUSD M15 | 2026-08 | 97 | 57.7 | 36,236.61 | -832.46 | 35,404.15 |
| EURUSD M15 | 2026-09 | 228 | 64.9 | 35,404.15 | 12,899.01 | 48,303.17 |
| EURUSD M15 | 2026-10 | 452 | 64.4 | 48,303.17 | 18,799.55 | 67,102.72 |
| EURUSD M15 | 2026-11 | 436 | 62.8 | 67,102.72 | 5,370.23 | 72,472.95 |
| EURUSD M15 | 2026-12 | 213 | 66.2 | 72,472.95 | 5,442.31 | 77,915.26 |

Files: reimplement.py, run_sweep.py, results.csv (255 rows), scores/ (cached OOS scores), repo_readonly/ (read-only clone, kabhi execute nahi hua).
