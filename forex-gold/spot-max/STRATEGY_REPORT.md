# Gold SPOT strategy research — honest backtest report

Date: 2 Dec 2026. Spot only (XAUUSD), no futures. Demo/paper research only —
nothing here is a real-money recommendation.

## Data inventory (detail in README.md)
- **Daily spot 2004-06-11 → 2026-12-02** (5,795 bars): Kaggle MT4 XAUUSD M1
  aggregated to daily, spliced with ForexSB/Dukascopy daily after 2026-02-27.
  Cross-checked vs ForexSB: median close diff -0.003%, mean |diff| 0.09%
  over 4,102 overlapping days.
- **Weekly spot 2004 → 2026** (1,169 weeks) aggregated from daily.
- **H4/H1 spot 2010-02-16 → 2026-12-02** (ForexSB/Dukascopy, UTC, refreshed
  2 Dec, last close 3659.985); **M15 2018-06-13 → 2026-12-02**.
- Pre-2004 daily and pre-2010 Dukascopy intraday could not be downloaded
  from this VM (Stooq bot-block, FRED timeout, LBMA/Dukascopy-jetta 403);
  Dukascopy tick files prove data exists before 2010-02-16 (2010-01-04 file
  fetched OK) but the true start was not verifiable. Kaggle M1 covers
  intraday back to 2004-06-11 (broker timezone unstated).

## Methodology
- 40 strategy configurations across 18 families (MA crossover, Donchian,
  ADX+MA, RSI reversion, Bollinger fade, BB squeeze breakout, ATR breakout,
  ROC momentum, MACD, stochastic reversion, z-score reversion, London range
  breakout, engulfing/pin-bar at extremes, VWAP deviation, MTF
  trend+pullback, weekly trend/momentum/RSI/Donchian/Bollinger, and
  TP/SL high-win-rate dip-buy constructions).
- No lookahead: signal on bar close, entry/exit next bar open; TP/SL
  intrabar with SL-first if both touched in one bar.
- Costs deducted per trade (round trip): Daily/Weekly/H4 0.02%, H1/M15
  0.03%. Breakeven RT cost reported per strategy.
- IS = entries ≤2020-12-31; OOS = entries ≥2021-01-01. Walk-forward folds
  2011-14 / 2015-18 / 2019-22 / 2023-26 with fixed conventional parameters
  (no per-fold re-optimisation).
- Sharpe = mean/std of trade returns × sqrt(trades/year). Max DD on
  trade-exit equity (intra-trade DD not captured; worst single loss shown).
- **Multiple-testing warning:** 40 configurations were tested. The best
  OOS number is expected to look good by chance alone, and OOS 2021-2026
  is a strong gold bull regime (buy-and-hold +88% OOS, +853% all-period).
  Rankings below are by OOS, but regime luck is a large part of every
  trend-following number here.

## Benchmarks
Buy-and-hold spot: IS (2004-2020) **+393%**, max DD -44.6%; OOS (2021-2026)
**+88%**, max DD -34.7%; all-period **+853%**. No strategy beats buy-and-hold
on raw net over the full period — the trend systems' value is drawdown
reduction, not extra return. Walk-forward buy-and-hold by fold:
2011-14 -16.1%, 2015-18 +7.6%, 2019-22 +42.0%, 2023-26 +99.0%.

## Out-of-sample results (2021+, ranked by net after costs)
| strategy | timeframe | trades | win_rate | net_pct | max_dd_pct | profit_factor | sharpe | avg_win_pct | avg_loss_pct | worst_pct | breakeven_cost_pct |
|---|---|---|---|---|---|---|---|---|---|---|---|
| w_price_vs_20wMA | W1 | 12 | 41.67 | 119.8 | -7.41 | 6.64 | 0.57 | 23.91 | -2.57 | -7.41 | 8.48 |
| w_donchian20_10 | W1 | 3 | 66.67 | 113.41 | 0.0 | 41.05 | 0.72 | 58.08 | -2.83 | -2.83 | 37.8 |
| d_ma_cross_20_100_LS | D1 | 14 | 28.57 | 110.93 | -13.22 | 5.01 | 0.4 | 38.96 | -3.11 | -11.05 | 8.93 |
| w_price_vs_10wMA | W1 | 22 | 31.82 | 106.67 | -4.53 | 6.43 | 0.83 | 13.69 | -0.99 | -3.09 | 3.7 |
| w_momentum26 | W1 | 11 | 36.36 | 98.8 | -6.39 | 8.35 | 0.58 | 30.71 | -2.1 | -6.01 | 9.85 |
| buy_hold_W1 | - | 1 |  | 92.98 | -31.86 |  |  |  |  |  |  |
| d_ma_cross_50_200 | D1 | 5 | 40.0 | 90.4 | -5.86 | 12.29 | 0.58 | 53.61 | -2.91 | -4.86 | 19.72 |
| buy_hold_D1 | - | 1 |  | 88.35 | -34.67 |  |  |  |  |  |  |
| w_ma_cross_10_40 | W1 | 5 | 40.0 | 87.97 | -3.55 | 20.56 | 0.6 | 48.57 | -1.58 | -2.42 | 18.5 |
| h4_ma_cross_30_120 | H4 | 49 | 40.82 | 69.49 | -13.16 | 2.07 | 0.68 | 5.73 | -1.91 | -5.66 | 1.23 |
| h1_ma_cross_50_200 | H1 | 110 | 41.82 | 68.09 | -13.56 | 1.68 | 0.68 | 3.1 | -1.32 | -4.6 | 0.56 |
| d_roc60_momentum | D1 | 40 | 32.5 | 64.54 | -16.41 | 2.72 | 0.58 | 7.04 | -1.25 | -6.06 | 1.47 |
| h4_donchian30_15 | H4 | 92 | 44.57 | 64.44 | -9.95 | 1.79 | 0.81 | 2.95 | -1.32 | -4.12 | 0.6 |
| d_adx_ma_trend | D1 | 25 | 44.0 | 59.32 | -7.93 | 4.14 | 0.59 | 6.36 | -1.21 | -3.46 | 2.14 |
| d_donchian20_10 | D1 | 23 | 47.83 | 55.46 | -8.23 | 2.91 | 0.5 | 7.29 | -2.3 | -5.44 | 2.31 |
| d_atr_breakout | D1 | 22 | 54.55 | 50.28 | -5.6 | 2.69 | 0.74 | 5.83 | -2.6 | -5.6 | 2.02 |
| m15_ma_cross_20_60 | M15 | 1394 | 33.79 | 48.32 | -24.91 | 1.13 | 0.57 | 0.82 | -0.37 | -3.0 | 0.06 |
| d_stoch_reversion | D1 | 19 | 78.95 | 45.8 | -7.43 | 3.79 | 1.19 | 3.56 | -3.52 | -7.43 | 2.09 |
| d_macd_trend | D1 | 64 | 39.06 | 37.38 | -14.08 | 1.55 | 0.49 | 4.1 | -1.7 | -4.97 | 0.59 |
| d_bollinger_fade | D1 | 26 | 69.23 | 20.32 | -3.36 | 2.39 | 0.8 | 1.82 | -1.71 | -3.36 | 0.75 |
| h4_rsi14_reversion | H4 | 63 | 68.25 | 19.65 | -9.88 | 1.5 | 0.45 | 1.37 | -1.97 | -7.54 | 0.33 |
| d_dip_TP1ATR_SL3ATR | D1 | 43 | 69.77 | 17.27 | -14.13 | 1.54 | 0.48 | 1.63 | -2.43 | -8.68 | 0.42 |
| d_dip_hold5d | D1 | 55 | 52.73 | 17.19 | -11.22 | 1.44 | 0.42 | 1.98 | -1.53 | -7.21 | 0.34 |
| d_rsi2_meanrev | D1 | 33 | 66.67 | 9.53 | -13.67 | 1.38 | 0.27 | 1.73 | -2.51 | -9.81 | 0.34 |
| d_dip_TP0.3ATR_SL3ATR | D1 | 70 | 91.43 | 9.34 | -8.68 | 1.44 | 0.35 | 0.49 | -3.63 | -8.68 | 0.16 |
| d_zscore20_reversion | D1 | 13 | 76.92 | 8.89 | -1.82 | 3.73 | 0.8 | 1.18 | -1.05 | -1.82 | 0.68 |
| w_bollinger_fade | W1 | 3 | 100.0 | 8.21 | 0.0 | inf | 1.45 | 2.67 |  | 1.26 | 2.69 |
| w_rsi14_reversion | W1 | 2 | 100.0 | 7.82 | 0.0 | inf |  | 3.84 |  | 2.48 | 3.86 |
| h4_mtf_trend_pullback | H4 | 98 | 48.98 | 0.6 | -10.12 | 1.04 | 0.05 | 1.18 | -1.1 | -4.9 | 0.04 |
| d_bb_squeeze_breakout | D1 | 7 | 28.57 | -1.98 | -3.83 | 0.8 | -0.12 | 3.49 | -1.75 | -3.68 | -0.23 |
| w_dip_TP0.5ATR_SL3ATR | W1 | 7 | 71.43 | -4.21 | -4.24 | 0.64 | -0.19 | 1.42 | -5.51 | -6.77 | -0.54 |
| h1_dip_TP0.5ATR_SL2ATR | H1 | 229 | 81.66 | -4.26 | -6.75 | 0.86 | -0.3 | 0.13 | -0.69 | -3.17 | 0.01 |
| d_3down_TP0.5ATR_SL2ATR | D1 | 42 | 73.81 | -9.29 | -20.32 | 0.74 | -0.29 | 0.81 | -3.09 | -7.13 | -0.19 |
| w_dip_TP0.5ATR_SL2ATR | W1 | 7 | 71.43 | -13.64 | -12.65 | 0.35 | -0.37 | 1.42 | -10.26 | -12.65 | -1.9 |
| w_dip_TP1ATR_SL2ATR | W1 | 6 | 50.0 | -15.97 | -18.21 | 0.34 | -0.48 | 2.81 | -8.16 | -12.65 | -2.65 |
| d_dip_TP0.5ATR_SL2ATR | D1 | 59 | 74.58 | -15.97 | -24.25 | 0.67 | -0.44 | 0.76 | -3.3 | -7.66 | -0.25 |
| h1_stoch_reversion | H1 | 580 | 61.72 | -16.04 | -23.34 | 0.94 | -0.21 | 0.6 | -1.03 | -10.14 | 0.01 |
| h1_engulf_pin_at_low_TPSL | H1 | 654 | 39.91 | -17.85 | -20.24 | 0.85 | -0.8 | 0.4 | -0.32 | -2.25 | 0.0 |
| m15_rsi14_reversion | M15 | 871 | 64.75 | -19.58 | -21.86 | 0.91 | -0.36 | 0.34 | -0.69 | -9.36 | 0.01 |
| h1_bollinger_fade | H1 | 614 | 64.98 | -29.41 | -30.67 | 0.84 | -0.57 | 0.41 | -0.91 | -8.07 | -0.02 |
| h1_london_range_breakout | H1 | 1443 | 48.37 | -35.11 | -40.17 | 0.9 | -0.56 | 0.52 | -0.54 | -4.12 | 0.0 |
| h1_vwap_deviation_fade | H1 | 730 | 53.29 | -49.49 | -49.79 | 0.71 | -1.21 | 0.41 | -0.66 | -9.13 | -0.06 |

## In-sample results (≤2020, ranked by net after costs)
| strategy | timeframe | trades | win_rate | net_pct | max_dd_pct | profit_factor | sharpe | avg_win_pct | avg_loss_pct | worst_pct | breakeven_cost_pct |
|---|---|---|---|---|---|---|---|---|---|---|---|
| buy_hold_D1 | - | 1 |  | 392.95 | -44.64 |  |  |  |  |  |  |
| buy_hold_W1 | - | 1 |  | 389.27 | -43.78 |  |  |  |  |  |  |
| w_momentum26 | W1 | 31 | 41.94 | 248.16 | -20.76 | 4.1 | 0.43 | 16.18 | -2.85 | -7.26 | 5.15 |
| w_ma_cross_10_40 | W1 | 11 | 45.45 | 232.39 | -27.45 | 5.43 | 0.42 | 40.29 | -6.19 | -9.37 | 14.96 |
| d_macd_trend | D1 | 168 | 40.48 | 225.77 | -20.5 | 1.73 | 0.6 | 4.61 | -1.81 | -5.93 | 0.81 |
| d_ma_cross_50_200 | D1 | 11 | 45.45 | 217.93 | -28.15 | 5.58 | 0.42 | 37.75 | -5.64 | -10.89 | 14.1 |
| d_roc60_momentum | D1 | 119 | 37.82 | 161.98 | -31.85 | 1.96 | 0.42 | 5.35 | -1.66 | -8.07 | 1.01 |
| w_price_vs_10wMA | W1 | 77 | 44.16 | 158.31 | -23.96 | 1.97 | 0.46 | 6.66 | -2.67 | -8.88 | 1.47 |
| w_price_vs_20wMA | W1 | 51 | 33.33 | 139.86 | -27.57 | 2.38 | 0.43 | 10.54 | -2.22 | -5.69 | 2.06 |
| d_stoch_reversion | D1 | 54 | 70.37 | 119.96 | -18.15 | 2.9 | 0.79 | 3.32 | -2.72 | -9.14 | 1.55 |
| d_donchian20_10 | D1 | 66 | 48.48 | 116.01 | -15.68 | 2.09 | 0.51 | 5.13 | -2.31 | -7.72 | 1.32 |
| h1_ma_cross_50_200 | H1 | 186 | 36.56 | 82.59 | -19.09 | 1.52 | 0.56 | 2.86 | -1.08 | -4.98 | 0.39 |
| h4_ma_cross_30_120 | H4 | 93 | 34.41 | 78.9 | -13.37 | 1.72 | 0.5 | 4.91 | -1.49 | -3.93 | 0.73 |
| w_donchian20_10 | W1 | 16 | 50.0 | 68.03 | -28.65 | 2.45 | 0.3 | 13.84 | -5.64 | -10.01 | 4.12 |
| d_atr_breakout | D1 | 68 | 50.0 | 61.42 | -24.39 | 1.68 | 0.38 | 3.93 | -2.33 | -7.18 | 0.82 |
| d_bollinger_fade | D1 | 66 | 69.7 | 58.27 | -17.46 | 1.94 | 0.53 | 2.19 | -2.6 | -7.62 | 0.76 |
| d_rsi2_meanrev | D1 | 101 | 67.33 | 48.2 | -12.85 | 1.67 | 0.45 | 1.55 | -1.92 | -11.64 | 0.44 |
| d_dip_TP0.3ATR_SL3ATR | D1 | 189 | 93.12 | 43.62 | -11.54 | 1.8 | 0.54 | 0.48 | -3.65 | -9.18 | 0.22 |
| w_dip_TP1ATR_SL2ATR | W1 | 17 | 76.47 | 39.92 | -13.23 | 3.16 | 0.57 | 3.96 | -4.08 | -5.77 | 2.09 |
| d_dip_TP1ATR_SL3ATR | D1 | 136 | 72.79 | 36.5 | -20.64 | 1.29 | 0.3 | 1.6 | -3.32 | -8.54 | 0.28 |
| w_dip_TP0.5ATR_SL2ATR | W1 | 21 | 90.48 | 33.93 | -4.49 | 5.63 | 0.97 | 1.9 | -3.21 | -4.49 | 1.44 |
| h4_donchian30_15 | H4 | 175 | 44.0 | 29.77 | -20.32 | 1.25 | 0.27 | 2.09 | -1.32 | -5.64 | 0.2 |
| d_zscore20_reversion | D1 | 28 | 60.71 | 27.41 | -14.94 | 2.04 | 0.33 | 3.05 | -2.31 | -6.36 | 0.97 |
| d_dip_hold5d | D1 | 158 | 55.06 | 25.79 | -15.3 | 1.21 | 0.22 | 1.86 | -1.89 | -9.5 | 0.2 |
| w_dip_TP0.5ATR_SL3ATR | W1 | 21 | 90.48 | 23.38 | -8.28 | 2.47 | 0.43 | 1.95 | -7.5 | -8.28 | 1.07 |
| d_3down_TP0.5ATR_SL2ATR | D1 | 113 | 81.42 | 18.33 | -8.34 | 1.32 | 0.27 | 0.82 | -2.73 | -6.89 | 0.18 |
| m15_ma_cross_20_60 | M15 | 604 | 33.94 | 14.36 | -11.96 | 1.12 | 0.53 | 0.66 | -0.3 | -3.55 | 0.05 |
| h4_mtf_trend_pullback | H4 | 181 | 45.3 | 6.98 | -25.92 | 1.09 | 0.14 | 1.18 | -0.89 | -3.18 | 0.07 |
| h4_rsi14_reversion | H4 | 120 | 60.83 | 6.9 | -22.56 | 1.1 | 0.12 | 1.36 | -1.91 | -7.92 | 0.1 |
| m15_rsi14_reversion | M15 | 361 | 63.16 | 6.63 | -6.18 | 1.11 | 0.4 | 0.3 | -0.46 | -5.23 | 0.05 |
| d_dip_TP0.5ATR_SL2ATR | D1 | 175 | 79.43 | 6.45 | -18.19 | 1.09 | 0.1 | 0.8 | -2.84 | -6.13 | 0.07 |
| d_adx_ma_trend | D1 | 69 | 37.68 | 4.8 | -18.33 | 1.11 | 0.07 | 3.61 | -1.96 | -5.68 | 0.16 |
| w_rsi14_reversion | W1 | 5 | 80.0 | 3.39 | 0.0 | 1.34 | 0.11 | 5.23 | -15.55 | -15.55 | 1.09 |
| d_bb_squeeze_breakout | D1 | 14 | 42.86 | 1.09 | -7.41 | 1.1 | 0.04 | 2.96 | -2.01 | -3.29 | 0.14 |
| d_ma_cross_20_100_LS | D1 | 64 | 31.25 | 0.34 | -32.9 | 1.13 | 0.08 | 9.73 | -3.92 | -15.61 | 0.37 |
| w_bollinger_fade | W1 | 7 | 42.86 | -12.08 | -17.74 | 0.43 | -0.2 | 2.94 | -5.07 | -14.35 | -1.62 |
| h1_dip_TP0.5ATR_SL2ATR | H1 | 416 | 78.12 | -14.71 | -16.46 | 0.69 | -0.78 | 0.11 | -0.57 | -1.49 | -0.01 |
| h1_engulf_pin_at_low_TPSL | H1 | 1185 | 40.34 | -23.04 | -27.33 | 0.87 | -0.68 | 0.35 | -0.27 | -0.88 | 0.01 |
| h1_bollinger_fade | H1 | 1233 | 62.45 | -33.23 | -48.63 | 0.9 | -0.37 | 0.4 | -0.74 | -11.64 | 0.0 |
| h1_london_range_breakout | H1 | 2647 | 45.26 | -39.24 | -48.43 | 0.93 | -0.37 | 0.51 | -0.45 | -5.0 | 0.01 |
| h1_vwap_deviation_fade | H1 | 1208 | 54.47 | -40.11 | -46.71 | 0.85 | -0.57 | 0.43 | -0.6 | -6.24 | -0.01 |
| h1_stoch_reversion | H1 | 1051 | 61.47 | -40.8 | -52.8 | 0.88 | -0.39 | 0.54 | -0.98 | -11.88 | -0.01 |

## Walk-forward net % by fold (fixed parameters)
| strategy | WF_2011-2014 | WF_2015-2018 | WF_2019-2022 | WF_2023-2026 |
|---|---|---|---|---|
| buy_hold_D1 | -16.1 | 7.6 | 42.0 | 99.0 |
| buy_hold_W1 | -12.7 | 7.7 | 42.0 | 95.8 |
| d_3down_TP0.5ATR_SL2ATR | -3.4 | 1.4 | 10.4 | -7.7 |
| d_adx_ma_trend | -5.1 | -1.6 | 16.2 | 48.9 |
| d_atr_breakout | 17.8 | 9.9 | 23.0 | 36.9 |
| d_bb_squeeze_breakout | 6.5 | -6.4 | -4.0 | 1.1 |
| d_bollinger_fade | 3.5 | -6.0 | 22.1 | 15.6 |
| d_dip_TP0.3ATR_SL3ATR | 8.7 | -1.3 | 8.5 | 15.6 |
| d_dip_TP0.5ATR_SL2ATR | -11.7 | 3.9 | -2.0 | -8.0 |
| d_dip_TP1ATR_SL3ATR | -10.9 | 3.7 | 11.0 | 29.3 |
| d_dip_hold5d | -3.5 | 5.3 | 0.9 | 30.2 |
| d_donchian20_10 | 14.4 | 0.7 | 23.6 | 47.1 |
| d_ma_cross_20_100_LS | -2.2 | -9.9 | 14.3 | 119.8 |
| d_ma_cross_50_200 | -27.8 | 0.4 | 29.3 | 104.2 |
| d_macd_trend | 2.6 | 17.4 | 14.2 | 34.0 |
| d_roc60_momentum | -6.9 | 7.7 | 36.0 | 62.4 |
| d_rsi2_meanrev | 5.7 | -3.0 | 3.1 | 19.3 |
| d_stoch_reversion | -15.5 | 0.1 | 21.8 | 53.9 |
| d_zscore20_reversion | -2.1 | -7.9 | 8.7 | 8.2 |
| h1_bollinger_fade | -41.0 | -6.6 | -6.6 | -20.2 |
| h1_dip_TP0.5ATR_SL2ATR | -6.6 | -3.5 | -5.8 | -3.0 |
| h1_engulf_pin_at_low_TPSL | -3.4 | -20.8 | -9.5 | -9.3 |
| h1_london_range_breakout | -4.1 | -24.5 | -2.3 | -29.3 |
| h1_ma_cross_50_200 | 32.8 | 26.6 | 7.2 | 51.0 |
| h1_stoch_reversion | -44.9 | 4.5 | -15.5 | -8.7 |
| h1_vwap_deviation_fade | -41.2 | 1.8 | -21.1 | -39.6 |
| h4_donchian30_15 | 7.1 | 11.9 | 8.8 | 61.7 |
| h4_ma_cross_30_120 | 15.2 | 13.7 | 29.3 | 55.1 |
| h4_mtf_trend_pullback | -10.8 | -4.5 | 6.7 | 11.2 |
| h4_rsi14_reversion | -5.3 | -8.6 | 9.1 | 22.8 |
| m15_ma_cross_20_60 | 0.0 | -4.2 | 3.4 | 71.2 |
| m15_rsi14_reversion | 0.0 | -4.4 | 7.6 | -16.6 |
| w_bollinger_fade | -14.7 | -3.6 | 3.7 | 6.9 |
| w_dip_TP0.5ATR_SL2ATR | 6.4 | -2.3 | -1.4 | -9.0 |
| w_dip_TP0.5ATR_SL3ATR | 0.4 | -4.5 | -0.3 | -0.3 |
| w_dip_TP1ATR_SL2ATR | -3.6 | -2.1 | 1.6 | -12.4 |
| w_donchian20_10 | -11.7 | -17.5 | -2.2 | 119.6 |
| w_ma_cross_10_40 | -26.7 | -0.8 | 39.5 | 94.9 |
| w_momentum26 | -17.4 | 4.5 | 17.4 | 125.9 |
| w_price_vs_10wMA | 4.0 | -0.4 | 30.6 | 90.5 |
| w_price_vs_20wMA | -6.2 | 0.1 | 30.3 | 115.3 |
| w_rsi14_reversion | -11.2 | 16.4 | 5.2 | 2.5 |

## Walk-forward win rate % by fold
| strategy | WF_2011-2014 | WF_2015-2018 | WF_2019-2022 | WF_2023-2026 |
|---|---|---|---|---|
| buy_hold_D1 |  |  |  |  |
| buy_hold_W1 |  |  |  |  |
| d_3down_TP0.5ATR_SL2ATR | 80.0 | 80.0 | 82.1 | 75.7 |
| d_adx_ma_trend | 41.7 | 27.8 | 53.8 | 40.0 |
| d_atr_breakout | 50.0 | 50.0 | 64.3 | 56.2 |
| d_bb_squeeze_breakout | 66.7 | 0.0 | 20.0 | 50.0 |
| d_bollinger_fade | 54.5 | 62.5 | 76.5 | 75.0 |
| d_dip_TP0.3ATR_SL3ATR | 91.4 | 87.5 | 90.7 | 93.5 |
| d_dip_TP0.5ATR_SL2ATR | 65.6 | 81.2 | 76.7 | 80.0 |
| d_dip_TP1ATR_SL3ATR | 65.4 | 62.5 | 71.4 | 77.8 |
| d_dip_hold5d | 36.7 | 56.7 | 59.5 | 58.7 |
| d_donchian20_10 | 53.8 | 38.9 | 53.8 | 50.0 |
| d_ma_cross_20_100_LS | 23.5 | 46.2 | 35.7 | 40.0 |
| d_ma_cross_50_200 | 0.0 | 50.0 | 50.0 | 50.0 |
| d_macd_trend | 30.8 | 35.7 | 32.4 | 40.4 |
| d_roc60_momentum | 32.1 | 37.0 | 30.4 | 37.0 |
| d_rsi2_meanrev | 59.1 | 52.9 | 63.6 | 71.4 |
| d_stoch_reversion | 22.2 | 60.0 | 90.0 | 82.4 |
| d_zscore20_reversion | 41.7 | 62.5 | 71.4 | 87.5 |
| h1_bollinger_fade | 61.2 | 60.4 | 66.6 | 64.4 |
| h1_dip_TP0.5ATR_SL2ATR | 77.2 | 79.1 | 78.2 | 82.4 |
| h1_engulf_pin_at_low_TPSL | 41.7 | 37.5 | 41.4 | 40.5 |
| h1_london_range_breakout | 45.5 | 45.2 | 47.2 | 48.2 |
| h1_ma_cross_50_200 | 36.2 | 37.1 | 36.0 | 40.5 |
| h1_stoch_reversion | 58.2 | 63.0 | 60.3 | 62.8 |
| h1_vwap_deviation_fade | 55.2 | 52.8 | 51.4 | 55.3 |
| h4_donchian30_15 | 43.5 | 47.5 | 37.7 | 48.3 |
| h4_ma_cross_30_120 | 32.4 | 35.3 | 37.5 | 40.0 |
| h4_mtf_trend_pullback | 39.2 | 39.7 | 54.0 | 51.4 |
| h4_rsi14_reversion | 55.8 | 58.5 | 61.0 | 75.0 |
| m15_ma_cross_20_60 |  | 30.5 | 33.8 | 34.3 |
| m15_rsi14_reversion |  | 57.3 | 64.9 | 64.7 |
| w_bollinger_fade | 0.0 | 33.3 | 100.0 | 100.0 |
| w_dip_TP0.5ATR_SL2ATR | 83.3 | 66.7 | 83.3 | 75.0 |
| w_dip_TP0.5ATR_SL3ATR | 83.3 | 66.7 | 83.3 | 75.0 |
| w_dip_TP1ATR_SL2ATR | 40.0 | 66.7 | 75.0 | 50.0 |
| w_donchian20_10 | 0.0 | 40.0 | 50.0 | 100.0 |
| w_ma_cross_10_40 | 0.0 | 50.0 | 50.0 | 50.0 |
| w_momentum26 | 30.0 | 27.3 | 40.0 | 66.7 |
| w_price_vs_10wMA | 33.3 | 43.5 | 35.3 | 38.5 |
| w_price_vs_20wMA | 16.7 | 35.7 | 41.7 | 75.0 |
| w_rsi14_reversion | 50.0 | 100.0 | 100.0 | 100.0 |

## 70-80% accuracy — kya mila
User specifically asked to try for 70-80% accuracy, weekly basis acceptable.
Best OOS win rates (≥15 trades):

| strategy | timeframe | trades | win_rate | net_pct | avg_win_pct | avg_loss_pct | worst_pct | max_dd_pct |
|---|---|---|---|---|---|---|---|---|
| d_dip_TP0.3ATR_SL3ATR | D1 | 70 | 91.43 | 9.34 | 0.49 | -3.63 | -8.68 | -8.68 |
| h1_dip_TP0.5ATR_SL2ATR | H1 | 229 | 81.66 | -4.26 | 0.13 | -0.69 | -3.17 | -6.75 |
| d_stoch_reversion | D1 | 19 | 78.95 | 45.8 | 3.56 | -3.52 | -7.43 | -7.43 |
| d_dip_TP0.5ATR_SL2ATR | D1 | 59 | 74.58 | -15.97 | 0.76 | -3.3 | -7.66 | -24.25 |
| d_3down_TP0.5ATR_SL2ATR | D1 | 42 | 73.81 | -9.29 | 0.81 | -3.09 | -7.13 | -20.32 |
| d_dip_TP1ATR_SL3ATR | D1 | 43 | 69.77 | 17.27 | 1.63 | -2.43 | -8.68 | -14.13 |
| d_bollinger_fade | D1 | 26 | 69.23 | 20.32 | 1.82 | -1.71 | -3.36 | -3.36 |
| h4_rsi14_reversion | H4 | 63 | 68.25 | 19.65 | 1.37 | -1.97 | -7.54 | -9.88 |
| d_rsi2_meanrev | D1 | 33 | 66.67 | 9.53 | 1.73 | -2.51 | -9.81 | -13.67 |
| h1_bollinger_fade | H1 | 614 | 64.98 | -29.41 | 0.41 | -0.91 | -8.07 | -30.67 |

Plain answer:
- **70-80%+ win rates ARE constructible** — small take-profit + wide stop
  does it mechanically. The extreme case: daily dip-buy TP 0.3×ATR /
  SL 3×ATR won **91.4% OOS (64/70 trades)** and 93.1% IS (189 trades).
  But avg win is only **+0.49%** vs avg loss **-3.63%** (worst -8.68%):
  one loss wipes out ~7 wins. Net OOS is +9.3% over ~6 years with
  expectancy +0.14%/trade and breakeven cost 0.16% RT — positive, but
  thin, tail-heavy, and far below buy-and-hold (+88% OOS).
- **Several 70%+ win-rate constructions LOSE money OOS** and are labelled
  as such: daily dip TP0.5/SL2 (74.6% win, 59 trades, net **-16.0%**),
  3-down-days TP0.5/SL2 (73.8%, net -9.3%), H1 dip TP0.5/SL2 (81.7% win,
  229 trades, net -4.3%), weekly dip TP0.5/SL2 (71.4% win but only
  7 trades, net -13.6%, avg loss -10.26% vs avg win +1.42%).
- **Weekly 70%+ with a real sample: nahi mila.** Weekly reversion/dip
  strategies trigger rarely (2-7 OOS trades) — 100% win on 2-3 trades is
  noise, not accuracy. Weekly trend systems win only 32-42% of trades
  but make the money (avg win +14% to +24% vs avg loss ~-2.5%).
- The most balanced high-win-rate result is **daily stochastic reversion**
  (buy Stoch<20 in uptrend, exit >80): IS 70.4% win (54 trades, net
  +120%), OOS **78.9% win (15/19 trades, net +45.8%**, avg win +3.56%,
  avg loss -3.52%). Caveats: only 19 OOS trades, and its 2011-14
  walk-forward fold lost -15.5% (win rate 22% in that bear regime) —
  regime-dependent, not a proven 80% machine.
- Daily Bollinger fade (69.2% OOS, 26 trades, net +20.3%) and z-score
  reversion (76.9%, 13 trades, net +8.9%) are similar smaller-sample
  reversion results. Base rate context: gold rose on 52.6% of days and
  55.8% of weeks (2004-2026), so long-only win rates start with a tailwind.
- Seasonality: January is the strongest month on average (weekly mean
  +0.72%, daily +0.18%/day), May/June weakest — but with ~100 weekly
  observations per month this is not strong enough to trade standalone.

## What actually worked / didn't
- **Trend following (weekly/daily/H4/H1 MA, Donchian, momentum)** made
  money IS and OOS with 32-48% win rates and much smaller drawdowns than
  buy-and-hold (e.g. weekly price-vs-20wMA: OOS +119.8%, DD -7.4% vs
  buy-hold +88%, DD -34.7%; IS +139.9% vs buy-hold +393%). This is mostly
  gold beta with bear-market avoidance — in the 2011-14 fold most trend
  systems were flat-to-negative while buy-hold lost -16%.
- **Intraday reversion/breakout (H1/M15)** failed after costs despite
  62-65% win rates: breakeven costs ~0.00-0.01% RT vs 0.03% assumed cost.
  London range breakout: 48.4% win over 1,443 OOS trades, net -35.1%.
  VWAP fade, engulfing/pin-bar: net negative IS and OOS.
- **MTF trend+pullback (H4)**: ~breakeven OOS (+0.6%, 98 trades) — no edge.
- Cost sensitivity: daily/weekly trend and reversion expectancies survive
  3× costs easily (breakeven costs 0.3-2%+ RT); M15 MA-cross expectancy
  (+0.032%/trade OOS) dies at ~2× cost.

## Honest verdict
1. Nothing here is a proven 70-80% accuracy money-maker. High win rates
   were manufactured exactly as expected (small TP / wide SL) and mostly
   lose or barely break even after costs — accuracy without expectancy
   is the FinSight trap again.
2. The only families positive IS **and** OOS with meaningful samples are
   (a) trend following on weekly/daily/H4 (low win rate, big winners,
   drawdown control vs buy-hold) and (b) daily mean-reversion in an
   uptrend (stochastic/Bollinger/RSI2, ~67-79% win, moderate nets,
   bear-regime fragility).
3. OOS 2021-2026 flatters everything long. Judge by IS + walk-forward:
   in 2011-14 (gold bear) almost every long strategy lost or went flat.
4. If anything is worth demo/paper testing further, it is weekly trend
   (price vs 20-week MA) for drawdown control and daily stochastic
   reversion for win rate — with the explicit expectation that neither
   will repeat its OOS numbers, and neither is 80% accurate in any
   economically meaningful sense.

Scripts: build_data.py, strategies.py, make_report.py. Full metrics:
results.csv (294 rows).
