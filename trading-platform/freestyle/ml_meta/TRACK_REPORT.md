# ML Meta-Labeling Deep — Intraday Entry Families par Take/Skip Classifier

**Verdict: Meta-labeling kaam karta hai lekin chhota hai. Sabse strong survivor ICT sweep+FVG (M15) + HistGB, RR2/3: OOS +0.125/+0.135R, win 46/45%, AUC 0.57, placebo p≈0.000–0.016 — lekin sirf ~0.3 trades/day aur 2022 aadha profit deta hai. MA-retest M15 RR1 HistGB (+0.027R, p≈0.000) aur London ORB RR1/2 HistGB (+0.027/+0.046R) halke survive karte hain. S/R bounce meta SOL-par-dependent hai (SOL hatao to negative). RR<1 + meta se win rate 64–71% ho jata hai lekin expectancy ~0 ya negative — win rate badhta hai, paisa nahi. Koi combo ~10%/month average ke paas nahi hai; best median month ~+1% hai (1% risk/trade, aggressive sizing par). RAW only, demo/paper.**

## Method

- Symbols: EURUSD USDJPY GBPUSD AUDUSD USDCAD XAUUSD spot BTC ETH SOL. M15 history 2018–2026 (crypto 2017/2020–), M5 sirf forex/gold 2024+ (isliye M5 OOS = 2025–26 hi).
- Entry families (signal bar close par known, entry next-bar open, SL-first same bar, same-UTC-day exit 21:00 forex/gold / 23:45 crypto):
  - **london_orb**: 07:00–08:00 UTC range, pehla breakout close 08–16h, SL = range width clip [0.5, 2]×ATR.
  - **ma_retest** (M15 sab 9 + M5 forex/gold): EMA9 retest, full 9>50>200 alignment, rejection + confirm candle, SL EMA9 ∓ 0.25ATR.
  - **sr_bounce**: prior ~24h swing support/resistance touch + rejection candle, SL level ke paar 0.25ATR.
  - **ict_sweep_fvg**: 20-bar liquidity sweep (wick paar, close wapas andar) + agle bar FVG/displacement, SL sweep extreme ke paar. Strict definition — sirf 1,673 signals total.
- Exit RR ∈ {0.5, 1, 2, 3} × SL distance; timeout par day-end close (partial R). Win rate me timeout-wins bhi hain.
- Meta: har family × RR par alag logreg + HistGB classifier, label = R>0. Features (no-lookahead, signal close par): ATR rank/%, RSI aligned, EMA20/50/200 distances, EMA spreads, HTF slope, day return, 20-bar range/ATR, volume z (gold volume junk hai → 0), bar range/body, ret 4/16/day, distance to 20-bar high/low, hour sin/cos, day-of-week, session flags, direction, family-extra (range width / SL dist / FVG size), symbol one-hot.
- **Purged expanding walk-forward**: test year 2021…2026, train usse pehle minus 5-day embargo. Threshold sirf IS par (train ke andar 80/20 time split, expectancy-max, keep 8–75%).
- Placebo: (1) OOS take-set permutation, 1000 draws; (2) label-shuffle retrain, 5 shuffles, best combos par.
- Portfolio: $100 start, risk 1% equity/trade (lot equity ke saath scale), max 3 concurrent, max 6 entries/day, chronological. **Caveat**: chronological cap khud ek selection hai (din ke pehle signals) — portfolio numbers signal-level expectancy se alag ho sakte hain; judge pehle exp_R + placebo se karo. 1%×6/day aggressive hai, isliye DD bade hain. Avg month compounding se distort hota hai — median month zyada sach hai.
- Multiple testing: 40 meta combos test hue; p<0.05 akele kaafi nahi, isliye decomposition + label-shuffle bhi dekha.

## Headline (OOS 2021–2026; M5 = 2025–26)

| Combo | n take / keep% | Win% | exp_R | AUC | placebo p | trades/day (port) | Final eq ($100, 1% risk) | Max DD% | Median month% | %months ≥10% | Worst month% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **ICT sweep+FVG RR2 HistGB** | 562 / 53.8 | 45.9 | **+0.125** | 0.572 | 0.000 | 0.31 | 182.8 | −16.3 | +1.01 | 5.2 | −7.8 |
| **ICT sweep+FVG RR3 HistGB** | 502 / 48.1 | 45.0 | **+0.135** | 0.574 | 0.016 | 0.28 | 182.7 | −14.7 | +0.74 | 5.2 | −7.4 |
| ICT RR2 logreg | 602 / 57.7 | 45.5 | +0.114 | 0.568 | 0.001 | 0.33 | 186.6 | −13.7 | +0.48 | 0.0 | −9.6 |
| London ORB RR2 HistGB | 1,869 / 12.0 | 36.7 | +0.046 | 0.514 | 0.058 | 0.84 | 187.2 | −35.2 | +0.54 | 11.3 | −12.3 |
| London ORB RR1 HistGB | 3,115 / 20.0 | 51.4 | +0.027 | 0.514 | 0.017 | 1.28 | 170.5 | −47.7 | +0.93 | 8.5 | −12.3 |
| MA-retest M15 RR1 HistGB | 4,400 / 7.9 | 51.3 | +0.027 | 0.521 | 0.000 | 1.66 | 182.0 | −27.4 | +0.38 | 14.1 | −13.2 |
| S/R bounce RR1 logreg | 1,137 / 7.9 | 52.3 | +0.041 | 0.520 | 0.046 | 0.53 | 149.3 | −22.9 | +0.99 | 0.0 | −6.9 |
| S/R bounce RR0.5 logreg (win-rate combo) | 976 / 6.8 | 67.4 | +0.013 | 0.524 | 0.009 | 0.45 | 110.9 | −15.9 | +0.07 | 0.0 | −5.3 |
| ICT RR0.5 logreg | 207 / 19.8 | 71.0 | +0.069 | 0.524 | 0.033 | 0.12 | 114.7 | −11.0 | +0.50 | 0.0 | −3.5 |
| MA-retest M5 best (RR2 logreg) | 6,323 / 19.2 | 34.5 | −0.008 | 0.512 | 0.094 | 3.41 | 146.5* | −56.5 | −0.67 | 26.1 | −14.6 |

\* M5 portfolio final equity cap-selection se inflated hai; signal exp_R negative hai — usi ko sach mano.

Baselines (bina meta, OOS exp_R): ORB −0.017…−0.001 (RR par nirbhar), MA M15 −0.086…+0.002, MA M5 −0.093…−0.029, S/R −0.035…−0.009, ICT −0.013…+0.019. Meta har family me baseline se behtar hai — filter asli hai, lekin zyadatar jagah sirf "kam negative" banata hai.

## RR<1 + meta (win-rate angle)

RR0.5 par win rate har jagah 63–71% hai, lekin breakeven 66.7% hai. Meta ke baad bhi exp_R: ORB −0.004, MA M15 −0.030, MA M5 −0.023, S/R +0.013 (SOL-dependent, neeche dekho), ICT logreg +0.069 lekin n=207. **High win rate ≠ profit; RR0.5 meta combo survive nahi karta.** Asli edge RR2–3 par hai jahan win 36–46% par expectancy positive hai.

## Decomposition (best contributor hata kar)

- **ICT RR3 HistGB**: sab symbols positive (gold ~0), ex-BTC exp_R +0.125 (vs +0.135). Lekin saal: 2022 +0.487R (n=70, aadha total profit), 2023 +0.076, 2024 +0.119, 2025 +0.036, 2026 +0.084 — 2022 hatao to bhi ~+0.078R bachta hai. Chhota n sabse bada risk hai.
- **ORB RR2 HistGB**: ex-BTC +0.034R; saal mixed (2021 +0.109, 2024 +0.118, 2023/25/26 halke negative). EURUSD −0.162R drag hai. Marginal survivor.
- **MA M15 RR1 HistGB**: ex-ETH +0.018R; crypto (ETH/SOL/BTC) zyada deta hai, forex halka. Saal: 2023/2025 negative. Keep sirf 7.9% — filter bahut selective hai, threshold stability risk.
- **S/R RR1 logreg**: SOL akela +62R of +47R total; **ex-SOL exp_R −0.034 — survive nahi karta.** S/R RR0.5 bhi ex-SOL −0.004.
- S/R RR2 logreg +0.179R dikhta hai lekin keep 1.6%, n=225 — threshold collapse, bharosa nahi.

## Placebo

- Take-set permutation p: ICT RR2 HistGB 0.000, ICT RR3 0.016, MA M15 RR1 0.000, ORB RR1 0.017, ORB RR2 0.058, S/R RR1 logreg 0.046.
- Label-shuffle retrain (5 shuffles, exp_R mean / max): ICT RR2 +0.030/+0.068 (real +0.125), ICT RR3 +0.023/+0.078 (real +0.135), MA M15 RR1 −0.052/−0.030 (real +0.027), ORB RR2 +0.022/+0.038 (real +0.046 — marginal), S/R RR1 −0.031/+0.022 (real logreg +0.041).
- Note: MA RR0.5 meta placebo p≈0.000 hai lekin exp_R phir bhi negative — filter signal ko rank karta hai, profitable nahi banata.

## Feature importance (permutation, last fold, RR1 HistGB)

- Sab families me **atr_rank** top par hai — volatility regime hi sabse bada take/skip signal hai.
- ICT: dist to 20-bar high/low, atr_rank, day-of-week, EMA9-50 spread.
- ORB: atr_rank, bar_range/ATR, dist_ema50, body_ratio, volume z.
- MA: SL distance/ATR (fam_extra), dist_ll20, atr_pct, ret_16.
- S/R: atr_rank, RSI aligned, distance-to-level, sym_SOL (SOL-dependence yahin dikhta hai).
- Importance values chhote hain (AUC drop 0.002–0.02) — koi single magic feature nahi.

## Bugs pakde gaye (audit trail)

1. Pehle run me short trades ke fav/adv sign inverted the — shorts magic profit dikha rahe the (equity 10^8). Fix karke pura regen kiya.
2. ICT ka 2021 fold train<500 ki wajah se skip hua aur thresholds ek saal shift ho gaye the — dict-alignment fix ke baad ICT OOS 2022–2026 hai (2021 ICT ke liye OOS nahi hai).

## Files

- `run_all.py` — pura pipeline (signal gen + WF meta + portfolio + placebo + importance)
- `label_shuffle.py` — label-shuffle retrain placebo
- `results.csv` — 60 rows (5 family-TF × 4 RR × baseline/logreg/HistGB), saare metrics
- `placebo.csv`, `decomposition.csv` (symbol/year/ex-best), `feature_importance.csv`
- `all_signals.pkl` — 166k signals with features + R per RR (cache; REGEN=1 se rebuild)

## Agla step agar aage badhana ho

ICT meta ko paper-shadow me daalna sabse sahi candidate hai (RR2, HistGB, frozen threshold), lekin 0.3 trades/day par judge karne me mahine lagenge. ORB+MA meta ko combine karke ek pooled model bhi test ho sakta hai. Kuch bhi proven nahi hai — demo/paper only.
