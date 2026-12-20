# NEW ENTRY FAMILIES — Track Report

Demo/paper research only. RAW calculation (koi fees/spread/swap nahi). Symbols: EURUSD USDJPY GBPUSD AUDUSD USDCAD XAUUSD spot BTC ETH SOL. M15 data (multi-asset + XAUUSD spot-max merged + 2026-12-13 refresh), signals 2019-01 se.

## Method

- IS tune: 2019-01-01..2020-12-31; OOS judge: 2021-01-01..2026-12 (72 months). Walk-forward: har saal 2021-2026 expanding train par config+RR re-select, next year test.
- Entry next bar open (signal bar close ke baad), exit first-touch TP/SL, same-bar dono hit => SL first, forced same-day exit 21:00 UTC. Long+short, 1 trade/day/symbol, portfolio cap max 3 trades/day (best signal score; F10 me top-1/2 by design).
- RR grid 0.5/1/2/3, har family ka IS-best (expectancy R, IS n>=60) headline. Total configs evaluated: **344** (entry config x RR).
- Sizing do tarah: (a) headline risk-normalised **1% equity risk/trade**, lot equity ke saath scale; (b) actual **0.01 lot per $100 equity** scaled (forex 1000 units, XAU 1oz, crypto 0.01 coin). Actual lot me per-trade risk barabar nahi hai: median risk XAU ~5.0%, BTC ~2.6%, forex ~0.9-1.6%, ETH ~0.15%, SOL ~0.01% of $100 — isliye lot-equity gold/BTC stacking se ruin-path dikhata hai, family comparison ke liye 1%-risk column sahi hai.
- Monthly % = arithmetic mean of calendar-month returns (72 OOS months). High frequency (up to ~88 trades/mo) par variance drag bada hai: positive expectancy ke bawjud final equity gir sakti hai.

## Headline: IS-selected config, OOS 2021-2026

| Family | IS-best config | RR | OOS n | Win% | Exp R | t | Monthly% (1% risk) | Worst mo% | DD% | Final $100-> (1% risk) | Final (0.01 lot) | WF exp R | WF monthly% | WF final |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F1_vol_regime | low<0.8_FADE | 3 | 3094 | 27.5 | -0.009 | -0.32 | -0.21 | -27.9 | -82.3 | 49.2 | 3.00 | +0.010 | +0.45 | 92.9 |
| F2_session_symbol | K3:SOL|ASIA,BTC|ASIA,ETH|ASIA | 3 | 6122 | 28.8 | -0.020 | -1.00 | -1.55 | -30.3 | -96.3 | 13.3 | 0.09 | +0.042 | +3.21 | 469.9 |
| F3_dow_time | Mon | 3 | 927 | 34.0 | +0.038 | +0.74 | +0.54 | -11.8 | -36.0 | 127.2 | 35.46 | -0.012 | -0.17 | 74.6 |
| F4_range_trend_day | asian_width<0.3_break_else_fade | 3 | 6351 | 30.4 | +0.001 | +0.05 | +0.40 | -31.9 | -83.7 | 48.5 | 0.01 | -0.008 | -0.16 | 29.3 |
| F5_opening_drive | NY_30m_cont_th0.5 | 3 | 5559 | 32.5 | +0.008 | +0.36 | +0.89 | -24.2 | -67.7 | 79.4 | 2.21 | +0.052 | +2.91 | 411.5 |
| F6_vwap_bands_mr | k2.5_trend | 3 | 4130 | 30.2 | -0.016 | -0.64 | -0.88 | -24.4 | -75.9 | 31.5 | 0.00 | -0.020 | -0.29 | 69.9 |
| F7_rsi_extremes | rsi20_trend_cross | 3 | 662 | 33.8 | -0.065 | -1.22 | -0.59 | -8.9 | -44.9 | 61.0 | 109.39 | -0.029 | -1.11 | 23.8 |
| F8_bb_squeeze | sq0.85_band | 3 | 6291 | 26.5 | -0.009 | -0.42 | -0.47 | -38.7 | -95.5 | 23.6 | 0.85 | -0.016 | -1.04 | 21.1 |
| F9_atr_expansion | event1.5_hh20 | 2 | 3034 | 36.8 | -0.003 | -0.14 | -0.04 | -19.7 | -52.6 | 69.7 | 0.28 | -0.017 | -0.61 | 46.2 |
| F10_portfolio_best | top1_compression | 2 | 2156 | 33.6 | -0.010 | -0.32 | -0.36 | -13.9 | -56.4 | 66.2 | 7.60 | -0.026 | -0.85 | 46.3 |

IS expectancy har family me positive thi (selection), OOS me sirf F3/F4/F5 >= 0 aur teeno statistically zero se alag nahi (t = +0.74/+0.05/+0.36). All-config median OOS expectancy -0.010R, sirf 29% configs OOS-positive, IS->OOS expectancy correlation 0.17 (weak persistence).

## Family-wise verdicts

- **F1_vol_regime**: ATR-ratio regime filter (ORB vehicle) + high/low-vol fade. IS-best low-vol fade OOS -0.009R. Regime on/off se koi edge nahi bana; WF +0.010R bhi noise range me.
- **F2_session_symbol**: IS top-3 cells SOL/BTC/ETH ASIA (IS +0.195R!) OOS -0.020R — classic selection overfit. Lekin yearly re-selection (WF) +0.042R, 2022-2025 positive, 2026 -0.040R. Adaptive rotation ka result hai, fixed cells ka nahi; t~1.6 approx, proven nahi.
- **F3_dow_time**: Monday-only ORB OOS +0.038R (win 34%, RR3) headline best, lekin WF -0.012R, profit SOL/XAU aur 2025 (+0.353R) me concentrated, 2024 -0.184R. Survive nahi karta robustness par.
- **F4_range_trend_day**: Asian-width classifier (narrow=breakout, wide=fade) OOS +0.001R, family median -0.001R, 47% configs positive — sabse 'least bad' breadth F5 ke baad, lekin edge zero ke barabar, WF -0.008R.
- **F5_opening_drive**: **Ekmatra lead.** London opening-drive continuation: median OOS +0.040R, 14/16 configs positive (RR>=1 par sab), fade ulta negative — direction real lagta hai. IS-selected NY config OOS sirf +0.008R, lekin WF (NY 15m cont th1.0 RR3 mostly) +0.052R, 2021-2025 har saal positive, 2026 -0.104R crash. IS period me London cont ~0 tha, isliye regime-dependence ka risk hai. DD 1%/trade x3/day par -66..-86%: paper-shadow layak, proven bilkul nahi.
- **F6_vwap_bands_mr**: VWAP band fade + trend filter OOS -0.016R, WF -0.020R. Ek config (k2.0 vwap_slope RR2) OOS +0.085R dikha lekin IS -0.068R tha — OOS-mining, ignore.
- **F7_rsi_extremes**: RSI extreme trend-aligned OOS -0.065R, family median -0.028R, sirf 5% configs positive. Sabse kharab family. Kill.
- **F8_bb_squeeze**: BB squeeze breakout IS-best hi negative tha (-0.010R), OOS -0.009R, WF -0.016R. Squeeze se direction edge nahi. Kill.
- **F9_atr_expansion**: ATR expansion breakout OOS -0.003R, WF -0.017R. Expansion state/event dono ~zero/negative. Kill.
- **F10_portfolio_best**: Top-1 signal/day (compression score) OOS -0.010R, WF -0.026R. Best-signal selection ne ORB vehicle ko improve nahi kiya — score me predictive power nahi.

## Walk-forward yearly expectancy (R)

| Family | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|
| F1_vol_regime | -0.011 | +0.116 | +0.082 | -0.118 | -0.033 | +0.005 |
| F2_session_symbol | -0.003 | +0.034 | +0.055 | +0.066 | +0.145 | -0.040 |
| F3_dow_time | +0.070 | +0.027 | +0.036 | -0.184 | +0.012 | -0.080 |
| F4_range_trend_day | -0.011 | -0.000 | +0.002 | +0.062 | -0.140 | +0.043 |
| F5_opening_drive | +0.022 | +0.116 | +0.097 | +0.068 | +0.131 | -0.104 |
| F6_vwap_bands_mr | -0.021 | -0.178 | +0.127 | +0.003 | -0.151 | -0.118 |
| F7_rsi_extremes | -0.005 | -0.193 | +0.004 | +0.024 | +0.014 | -0.136 |
| F8_bb_squeeze | +0.022 | -0.104 | -0.105 | +0.070 | +0.004 | +0.026 |
| F9_atr_expansion | -0.004 | -0.024 | -0.036 | +0.034 | -0.007 | -0.060 |
| F10_portfolio_best | +0.004 | -0.041 | -0.060 | +0.059 | -0.064 | -0.055 |

## RR note

- RR 0.5: median OOS exp -0.016R, 12% configs positive, median win 65.4%
- RR 1: median OOS exp -0.011R, 26% configs positive, median win 49.5%
- RR 2: median OOS exp -0.010R, 30% configs positive, median win 35.3%
- RR 3: median OOS exp -0.004R, 48% configs positive, median win 30.7%
RR 0.5 (win ~65%) sabse kharab median — high win rate chhote target par expectancy nahi deta, purani finding repeat. RR3 least-bad, win ~31%.

## Survive kiya?

**Koi family clean IS->OOS selection par survive nahi karti.** Sirf ek lead paper-shadow ke layak hai: **F5 opening-drive continuation** (London 15/30m + NY 15m strong drive, RR2-3, strongest-3 symbols/day), WF +0.052R lekin 2026 negative aur DD bahut bada — risk 0.25%/trade se upar nahi, pehle shadow me 2026-style regime check. F2 adaptive session-symbol rotation dusra watch-item hai, fixed-cell version dead hai. Baaki 8 families kill / no-edge. Achha win rate + achha return ek saath is round me bhi nahi mila: win 65% wale RR0.5 configs negative, positive-leaning configs win ~27-34% (RR3).

## Files

- `run_all.py` — full engine (data load, signals, exit, IS/OOS/WF)
- `results_all_configs.csv` — 344 configs IS/OOS stats
- `selected_oos.csv` — headline table source
- `walkforward_yearly.csv`, `selected_yearly_oos.csv` — yearly breakdowns
- `trades_selected_oos.csv` — OOS trades of IS-selected configs
- `run.log` — run output
