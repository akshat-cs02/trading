# Multi-asset strategy comparison — $1000 per symbol per config

Generated 2 Dec 2026. 536 configs/symbol (40 prior-exit + 288 original RR grid + 208 expanded RR), 15 symbols. Sizing: risk 1% of current equity per trade, compounding. Ranking/highlight by OOS (2021+) expectancy R, min 10 OOS trades. Costs: forex/gold 0.02% RT (W1/D1/H4), 0.03% (H1/M15); crypto 0.20% RT all TFs. Full grid in `results_multi.csv`; methodology + honest verdict in `REPORT.md`.

**Warning:** 536 configs x 15 symbols = 8,040 config-symbol combos. Best cells WILL look amazing by chance. Read the IS column and REPORT.md before believing any row.

## 1. Best config per symbol (by OOS expectancy) — full-period $1000 table

| Symbol | Best config (OOS-ranked) | TF | Trade period (ALL) | Trades | Win% | Initial | Profit $ | Final $ | Max DD | OOS trades/win/expR | OOS $1000-> | IS expR | Buy-hold ALL $1000-> | Buy-hold OOS $1000-> |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| EURUSD | `h4_ma30_120__atr1.5__fixed_5r` | H4 | 2010-12-17 -> 2026-11-06 | 140 | 17.1% | $1,000 | -94 | $906 | -38.1% | 44/27.3%/+0.52R | $1,241 | -0.31 (96 tr) | $1,078 | $886 |
| GBPUSD | `w_trend20__atr1.0__fixed_1r` | W1 | 1994-09-16 -> 2026-08-21 | 87 | 49.4% | $1,000 | -24 | $976 | -13.2% | 12/83.3%/+0.65R | $1,081 | -0.13 (75 tr) | $865 | $959 |
| USDJPY | `d_ma_cross_20_100_LS` | D1 | 1988-04-04 -> 2026-12-02 | 142 | 34.5% | $1,000 | +1,069 | $2,069 | -32.6% | 17/52.9%/+2.27R | $1,408 | +0.41 (125 tr) | $1,188 | $1,564 |
| USDCHF | `d_donchian__swing__fixed_3r` | D1 | 1988-05-18 -> 2026-12-02 | 74 | 27.0% | $1,000 | -31 | $969 | -19.6% | 15/53.3%/+0.93R | $1,147 | -0.28 (59 tr) | $614 | $966 |
| AUDUSD | `d_stoch_rev__swing__fixed_3r` | D1 | 1995-01-17 -> 2026-05-19 | 46 | 23.9% | $1,000 | -40 | $960 | -15.1% | 10/40.0%/+0.57R | $1,056 | -0.25 (36 tr) | $920 | $865 |
| USDCAD | `d_roc60__atr1.5__fixed_3r` | D1 | 1994-07-06 -> 2026-10-05 | 134 | 29.9% | $1,000 | +215 | $1,215 | -20.2% | 22/59.1%/+1.34R | $1,334 | -0.07 (112 tr) | $1,035 | $1,116 |
| NZDUSD | `d_zscore__atr1.5__fixed_3r` | D1 | 1995-05-15 -> 2026-03-31 | 63 | 27.0% | $1,000 | -43 | $957 | -13.5% | 13/46.2%/+0.66R | $1,087 | -0.24 (50 tr) | $846 | $755 |
| BTCUSDT | `d_adx__atr1.5__fixed_5r` | D1 | 2017-11-25 -> 2026-09-15 | 29 | 44.8% | $1,000 | +560 | $1,560 | -4.1% | 15/46.7%/+1.63R | $1,267 | +1.54 (14 tr) | $13,931 | $2,035 |
| ETHUSDT | `d_ma_cross_20_100_LS` | D1 | 2017-11-25 -> 2026-12-01 | 34 | 55.9% | $1,000 | +1,578 | $2,578 | -8.3% | 23/60.9%/+1.19R | $1,290 | +8.48 (11 tr) | $5,508 | $2,282 |
| SOLUSDT | `w_momentum26` | W1 | 2021-02-19 -> 2026-11-13 | 10 | 30.0% | $1,000 | +578 | $1,578 | -1.7% | 10/30.0%/+5.27R | $1,578 | n/a | $21,977 | $39,352 |
| XRPUSDT | `d_atr_breakout` | D1 | 2018-09-21 -> 2026-10-08 | 36 | 38.9% | $1,000 | +834 | $1,834 | -8.2% | 23/43.5%/+2.49R | $1,614 | +1.08 (13 tr) | $1,065 | $3,990 |
| BNBUSDT | `d_adx_ma_trend` | D1 | 2018-04-27 -> 2026-10-09 | 32 | 43.8% | $1,000 | +1,828 | $2,828 | -6.6% | 25/40.0%/+4.52R | $2,312 | +3.01 (7 tr) | $360,229 | $14,981 |
| ADAUSDT | `h1_ma_cross_50_200` | H1 | 2018-04-25 -> 2026-12-01 | 235 | 31.9% | $1,000 | +12,212 | $13,212 | -44.6% | 157/28.0%/+1.43R | $3,634 | +2.16 (78 tr) | $612 | $848 |
| DOGEUSDT | `h1_ma_cross_50_200` | H1 | 2019-07-20 -> 2026-12-01 | 200 | 31.5% | $1,000 | +44,593 | $45,593 | -42.9% | 161/30.4%/+3.46R | $21,895 | +2.17 (39 tr) | $15,175 | $10,340 |
| XAUUSD | `d_ma_cross_20_100_LS` | D1 | 2004-11-02 -> 2026-12-02 | 78 | 30.8% | $1,000 | +1,241 | $2,241 | -18.5% | 14/28.6%/+4.89R | $1,647 | +0.60 (64 tr) | $9,529 | $1,883 |

Notes: trade period = first entry -> last exit of that config (not full data range). Buy-hold = $1000 in daily closes over the symbol's full D1 range (ALL) / 2021+ (OOS), no costs; periods differ from strategy trade periods, especially M15/H1 configs. Prior-exit (position-state) configs have no hard stop: R uses a 1.5xATR reference risk, so expectancy R is not capped like RR configs and long trend trades can be tens of R.

## 2. Top 3 configs per symbol by OOS expectancy (OOS window $1000)

| Symbol | Rank | Config | TF | OOS trades | OOS win% | OOS expR | Initial | OOS profit $ | OOS final $ | OOS max DD | ALL final $ | IS expR |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EURUSD | 1 | `h4_ma30_120__atr1.5__fixed_5r` | H4 | 44 | 27.3% | +0.524 | $1,000 | +241 | $1,241 | -11.9% | $906 | -0.31 |
| EURUSD | 2 | `h4_ma30_120__atr1.5__fixed_4r` | H4 | 44 | 29.5% | +0.420 | $1,000 | +189 | $1,189 | -11.0% | $775 | -0.43 |
| EURUSD | 3 | `w_trend20__atr1.0__fixed_1r` | W1 | 13 | 69.2% | +0.370 | $1,000 | +49 | $1,049 | -1.1% | $926 | -0.12 |
| GBPUSD | 1 | `w_trend20__atr1.0__fixed_1r` | W1 | 12 | 83.3% | +0.655 | $1,000 | +81 | $1,081 | -2.0% | $976 | -0.13 |
| GBPUSD | 2 | `d_adx__atr1.5__fixed_4r` | D1 | 15 | 33.3% | +0.499 | $1,000 | +74 | $1,074 | -4.3% | $910 | -0.25 |
| GBPUSD | 3 | `d_donchian__atr1.0__fixed_2r` | D1 | 27 | 48.1% | +0.412 | $1,000 | +114 | $1,114 | -4.1% | $972 | -0.12 |
| USDJPY | 1 | `d_ma_cross_20_100_LS` | D1 | 17 | 52.9% | +2.269 | $1,000 | +408 | $1,408 | -4.4% | $2,069 | +0.41 |
| USDJPY | 2 | `h4_ma_cross_30_120` | H4 | 41 | 48.8% | +2.215 | $1,000 | +1,213 | $2,213 | -24.2% | $1,999 | +0.08 |
| USDJPY | 3 | `w_trend10__atr1.0__fixed_5r` | W1 | 11 | 54.5% | +1.877 | $1,000 | +222 | $1,222 | -3.0% | $1,065 | -0.13 |
| USDCHF | 1 | `d_donchian__swing__fixed_3r` | D1 | 15 | 53.3% | +0.934 | $1,000 | +147 | $1,147 | -4.0% | $969 | -0.28 |
| USDCHF | 2 | `d_donchian__swing__fixed_2r` | D1 | 17 | 58.8% | +0.566 | $1,000 | +99 | $1,099 | -4.0% | $918 | -0.29 |
| USDCHF | 3 | `w_trend10__atr1.0__fixed_2r` | W1 | 18 | 50.0% | +0.535 | $1,000 | +99 | $1,099 | -2.1% | $954 | -0.12 |
| AUDUSD | 1 | `d_stoch_rev__swing__fixed_3r` | D1 | 10 | 40.0% | +0.567 | $1,000 | +56 | $1,056 | -3.0% | $960 | -0.25 |
| AUDUSD | 2 | `d_stoch_rev__swing__fixed_2r` | D1 | 10 | 50.0% | +0.467 | $1,000 | +46 | $1,046 | -2.0% | $972 | -0.20 |
| AUDUSD | 3 | `d_atr_breakout__atr1.5__fixed_1r` | D1 | 25 | 72.0% | +0.438 | $1,000 | +114 | $1,114 | -2.0% | $1,082 | -0.03 |
| USDCAD | 1 | `d_roc60__atr1.5__fixed_3r` | D1 | 22 | 59.1% | +1.337 | $1,000 | +334 | $1,334 | -2.1% | $1,215 | -0.07 |
| USDCAD | 2 | `d_roc60__atr1.5__fixed_2r` | D1 | 27 | 66.7% | +0.974 | $1,000 | +296 | $1,296 | -2.2% | $1,421 | +0.08 |
| USDCAD | 3 | `d_bb_squeeze__atr1.5__fixed_4r` | D1 | 11 | 36.4% | +0.792 | $1,000 | +87 | $1,087 | -4.1% | $1,054 | -0.11 |
| NZDUSD | 1 | `d_zscore__atr1.5__fixed_3r` | D1 | 13 | 46.2% | +0.660 | $1,000 | +87 | $1,087 | -3.0% | $957 | -0.24 |
| NZDUSD | 2 | `d_zscore20_reversion` | D1 | 14 | 85.7% | +0.532 | $1,000 | +77 | $1,077 | -1.1% | $926 | -0.29 |
| NZDUSD | 3 | `d_zscore__atr1.5__fixed_2r` | D1 | 13 | 53.8% | +0.492 | $1,000 | +64 | $1,064 | -3.0% | $892 | -0.35 |
| BTCUSDT | 1 | `d_adx__atr1.5__fixed_5r` | D1 | 15 | 46.7% | +1.631 | $1,000 | +267 | $1,267 | -4.1% | $1,560 | +1.54 |
| BTCUSDT | 2 | `d_donchian__swing__fixed_5r` | D1 | 17 | 41.2% | +1.268 | $1,000 | +231 | $1,231 | -4.0% | $1,430 | +2.57 |
| BTCUSDT | 3 | `d_adx__atr1.5__fixed_4r` | D1 | 15 | 46.7% | +1.231 | $1,000 | +196 | $1,196 | -4.1% | $1,431 | +1.16 |
| ETHUSDT | 1 | `d_ma_cross_20_100_LS` | D1 | 23 | 60.9% | +1.186 | $1,000 | +290 | $1,290 | -5.9% | $2,578 | +8.48 |
| ETHUSDT | 2 | `d_donchian__atr1.0__fixed_5r` | D1 | 32 | 34.4% | +1.015 | $1,000 | +364 | $1,364 | -6.1% | $1,566 | +0.96 |
| ETHUSDT | 3 | `h4_ma_cross_30_120` | H4 | 62 | 30.6% | +0.911 | $1,000 | +526 | $1,526 | -21.0% | $5,971 | +4.94 |
| SOLUSDT | 1 | `w_momentum26` | W1 | 10 | 30.0% | +5.275 | $1,000 | +578 | $1,578 | -1.7% | $1,578 | n/a |
| SOLUSDT | 2 | `h4_ma_cross_30_120` | H4 | 64 | 39.1% | +3.752 | $1,000 | +4,882 | $5,882 | -30.9% | $5,543 | -1.95 |
| SOLUSDT | 3 | `d_ma_cross_20_100_LS` | D1 | 32 | 34.4% | +3.568 | $1,000 | +1,362 | $2,362 | -16.8% | $2,280 | -3.44 |
| XRPUSDT | 1 | `d_atr_breakout` | D1 | 23 | 43.5% | +2.494 | $1,000 | +614 | $1,614 | -4.8% | $1,834 | +1.08 |
| XRPUSDT | 2 | `h4_ma_cross_30_120` | H4 | 61 | 34.4% | +2.206 | $1,000 | +1,439 | $2,439 | -23.1% | $3,971 | +1.92 |
| XRPUSDT | 3 | `d_donchian20_10` | D1 | 27 | 37.0% | +1.970 | $1,000 | +505 | $1,505 | -9.9% | $1,604 | +0.66 |
| BNBUSDT | 1 | `d_adx_ma_trend` | D1 | 25 | 40.0% | +4.524 | $1,000 | +1,312 | $2,312 | -6.6% | $2,828 | +3.01 |
| BNBUSDT | 2 | `h4_ma_cross_30_120` | H4 | 65 | 36.9% | +3.569 | $1,000 | +4,577 | $5,577 | -18.7% | $25,792 | +7.31 |
| BNBUSDT | 3 | `h1_ma_cross_50_200` | H1 | 156 | 35.9% | +3.014 | $1,000 | +14,528 | $15,528 | -42.6% | $48,394 | +1.56 |
| ADAUSDT | 1 | `h1_ma_cross_50_200` | H1 | 157 | 28.0% | +1.434 | $1,000 | +2,634 | $3,634 | -38.0% | $13,212 | +2.16 |
| ADAUSDT | 2 | `d_atr_breakout` | D1 | 28 | 35.7% | +1.169 | $1,000 | +347 | $1,347 | -10.9% | $1,708 | +2.24 |
| ADAUSDT | 3 | `h4_ma_cross_30_120` | H4 | 62 | 25.8% | +1.115 | $1,000 | +528 | $1,528 | -33.3% | $5,413 | +6.57 |
| DOGEUSDT | 1 | `h1_ma_cross_50_200` | H1 | 161 | 30.4% | +3.459 | $1,000 | +20,895 | $21,895 | -42.9% | $45,593 | +2.17 |
| DOGEUSDT | 2 | `d_atr_breakout` | D1 | 24 | 50.0% | +3.058 | $1,000 | +909 | $1,909 | -3.7% | $2,233 | +2.38 |
| DOGEUSDT | 3 | `h4_ma_cross_30_120` | H4 | 61 | 37.7% | +2.937 | $1,000 | +2,962 | $3,962 | -18.7% | $5,660 | +2.86 |
| XAUUSD | 1 | `d_ma_cross_20_100_LS` | D1 | 14 | 28.6% | +4.891 | $1,000 | +647 | $1,647 | -8.0% | $2,241 | +0.60 |
| XAUUSD | 2 | `w_momentum26` | W1 | 11 | 36.4% | +2.457 | $1,000 | +265 | $1,265 | -2.8% | $1,770 | +1.15 |
| XAUUSD | 3 | `h4_ma_cross_30_120` | H4 | 49 | 40.8% | +2.199 | $1,000 | +1,543 | $2,543 | -11.7% | $6,196 | +1.18 |

## 3. Per-symbol summary

| Symbol | Best config | ALL $1000-> | Buy-hold ALL $1000-> | OOS $1000-> (best) | Buy-hold OOS $1000-> | Verdict shorthand |
|---|---|---:|---:|---:|---:|---|
| EURUSD | `h4_ma30_120__atr1.5__fixed_5r` | $906 | $1,078 | $1,241 | $886 | OOS winner IS-negative, ALL losing: overfit/regime |
| GBPUSD | `w_trend20__atr1.0__fixed_1r` | $976 | $865 | $1,081 | $959 | OOS winner IS-negative, ALL losing: overfit/regime |
| USDJPY | `d_ma_cross_20_100_LS` | $2,069 | $1,188 | $1,408 | $1,564 | Trend long USDJPY worked IS+OOS (yen downtrend beta) |
| USDCHF | `d_donchian__swing__fixed_3r` | $969 | $614 | $1,147 | $966 | OOS winner IS-negative, ALL losing: overfit/regime |
| AUDUSD | `d_stoch_rev__swing__fixed_3r` | $960 | $920 | $1,056 | $865 | OOS winner IS-negative, ALL losing: overfit/regime |
| USDCAD | `d_roc60__atr1.5__fixed_3r` | $1,215 | $1,035 | $1,334 | $1,116 | Mild IS~0/OOS+; some IS+OOS-consistent trend configs |
| NZDUSD | `d_zscore__atr1.5__fixed_3r` | $957 | $846 | $1,087 | $755 | OOS winner IS-negative, ALL losing: overfit/regime |
| BTCUSDT | `d_adx__atr1.5__fixed_5r` | $1,560 | $13,931 | $1,267 | $2,035 | Trend RR positive IS+OOS but far below buy-hold |
| ETHUSDT | `d_ma_cross_20_100_LS` | $2,578 | $5,508 | $1,290 | $2,282 | Trend positive; below buy-hold |
| SOLUSDT | `w_momentum26` | $1,578 | $21,977 | $1,578 | $39,352 | Tiny sample (10 tr), no IS; buy-hold dwarfs it |
| XRPUSDT | `d_atr_breakout` | $1,834 | $1,065 | $1,614 | $3,990 | Trend positive IS+OOS; below buy-hold OOS |
| BNBUSDT | `d_adx_ma_trend` | $2,828 | $360,229 | $2,312 | $14,981 | Trend strongly positive; buy-hold dwarfs it |
| ADAUSDT | `h1_ma_cross_50_200` | $13,212 | $612 | $3,634 | $848 | Trend positive while buy-hold lost: DD control value |
| DOGEUSDT | `h1_ma_cross_50_200` | $45,593 | $15,175 | $21,895 | $10,340 | Trend strongly positive, -43% DD; buy-hold lower ALL |
| XAUUSD | `d_ma_cross_20_100_LS` | $2,241 | $9,529 | $1,647 | $1,883 | Trend positive IS+OOS; below buy-hold ALL |

Yearly breakdown for the best config per symbol: `YEARLY.md` / `yearly.csv`.
