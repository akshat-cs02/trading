# Exit Frontier — win rate vs return, exit engineering grid (RAW, $100 scaling lot)

**Frame:** RAW calculation only — koi fees/brokerage/spread/swap nahi kata, $1 profit = $1. $100 start, lot = max(0.01, floor(equity/100) x 0.01) (equity ke saath scale). Demo/paper only, kuch proven nahi. Signal closed bar par, entry next bar open, first-touch exit, same-bar SL+TP = SL first, trailing/BE stop same-bar conservative (bar ka favourable extreme pehle aaya maan kar raised stop usi bar me hit).

**Entry families (entry fixed, sirf exit vary):**
- `london_orb` M15: 07-08 UTC opening range, breakout close 08-12, SL 30 pip / gold $3, portfolio pehla signal 1/day, flat 21:00 UTC. 6 symbols (forex+gold spot).
- `m5_scalp` M5: EMA9 retest, full alignment 9>50>200 (mirror short), SL EMA9 -/+ 0.25ATR, cap 5/day, flat 21:00. **M5 data sirf 2024-02+ hai, isliye IS=2024, OOS=2025+** (2021 split possible nahi).
- `sr_bounce` M15: 24h support/resistance level touch + confirmation candle, swing SL (risk $0.5-5 filter), 1/day portfolio, flat 21:00. TrackE cluster-zone ka simplified version.
- `donchian_d1` D1: Donchian20 breakout, SL 1.5xATR, max hold 90d, 9 symbols (crypto 0.01 coin lot).

**Configs total: 104** (har family {'donchian_d1': 28, 'london_orb': 24, 'm5_scalp': 26, 'sr_bounce': 26}). Exit grid: fixed RR 0.25/0.5/0.75/1/1.5/2/3/5, structure-next (cap 5R), trailing (act/dist 0.5/0.5, 1/1, 1/2, 1/ATR), partial 50% + breakeven (rest RR2/RR3/trail), BE-only, time-exit caps, time-only. IS tune / OOS judge: ORB/SR/Donchian IS<2021, OOS 2021-2026; scalp IS 2024, OOS 2025-2026. Monthly % = month P&L / month-start equity (scaling lot ke saath). Ruin/halve = 12-month bootstrap MC (2000 paths, scaling lot).

## london_orb — OOS frontier (expR se sorted; avg_month_pct_base = 0.01 lot fixed $100 base monthly %, avg_month_pct = scaling-lot month-start-equity %)

| exit | is_expR | oos_n | oos_win | oos_expR | oos_avg_risk | oos_avg_month_pct_base | oos_pct_months_ge10_base | oos_worst_month_base | oos_avg_month_pct | oos_maxdd_pct | oos_final_eq | oos_ruin12 | oos_halve12 | oos_trades_day | folds_pos |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fixed_RR3 | 0.075 | 1543 | 43.487 | 0.084 | 2.748 | 4.736 | 34.722 | -37.955 | 3.915 | -61.366 | 835.687 | 0.600 | 10.050 | 0.997 | 4/6 |
| fixed_RR2 | 0.057 | 1543 | 44.913 | 0.059 | 2.748 | 3.291 | 33.333 | -40.955 | 2.406 | -64.828 | 364.001 | 0.500 | 10.500 | 0.997 | 4/6 |
| fixed_RR5 | 0.065 | 1543 | 41.737 | 0.048 | 2.748 | 2.563 | 29.167 | -45.405 | 1.941 | -52.326 | 235.687 | 2.200 | 21.600 | 0.997 | 5/6 |
| fixed_RR1.5 | 0.044 | 1543 | 46.598 | 0.037 | 2.748 | 2.098 | 31.944 | -37.735 | 1.836 | -63.689 | 245.211 | 0.700 | 13.800 | 0.997 | 4/6 |
| fixed_RR2_time16bars | 0.012 | 1543 | 48.347 | 0.029 | 2.748 | 1.556 | 19.444 | -26.849 | 1.359 | -41.572 | 203.942 | 0.000 | 5.600 | 0.997 | 4/6 |
| fixed_RR1 | 0.039 | 1543 | 51.717 | 0.028 | 2.748 | 1.765 | 26.389 | -38.535 | 1.422 | -48.638 | 206.420 | 0.300 | 10.150 | 0.997 | 4/6 |
| partial50@1R_BE_restRR2 | 0.041 | 1543 | 51.717 | 0.028 | 2.748 | 1.674 | 27.778 | -39.635 | 1.428 | -47.800 | 210.376 | 0.400 | 12.450 | 0.997 | 4/6 |
| struct_next_cap5 | 0.032 | 1543 | 55.412 | 0.022 | 2.748 | 1.279 | 30.556 | -32.274 | 1.468 | -48.423 | 192.079 | 0.800 | 17.200 | 0.997 | 4/6 |
| partial50@1R_BE_restRR3 | 0.042 | 1543 | 51.717 | 0.018 | 2.748 | 1.018 | 22.222 | -38.135 | 1.026 | -49.545 | 159.734 | 0.500 | 15.950 | 0.997 | 4/6 |
| fixed_RR0.5 | -0.018 | 1543 | 66.105 | 0.018 | 2.748 | 1.101 | 13.889 | -26.828 | 0.909 | -29.495 | 170.259 | 0.050 | 4.250 | 0.997 | 4/6 |
| fixed_RR1_time16bars | 0.007 | 1543 | 50.227 | 0.016 | 2.748 | 0.835 | 15.278 | -27.239 | 0.922 | -36.666 | 160.116 | 0.000 | 5.650 | 0.997 | 4/6 |
| trail_act1_distATR | 0.017 | 1543 | 51.134 | 0.015 | 2.748 | 0.951 | 23.611 | -39.638 | 1.280 | -62.229 | 168.491 | 0.600 | 17.050 | 0.997 | 2/6 |
| fixed_RR2_time8bars | -0.008 | 1543 | 47.959 | 0.012 | 2.748 | 0.684 | 11.111 | -27.975 | 0.959 | -59.723 | 149.223 | 0.000 | 4.000 | 0.997 | 3/6 |
| fixed_RR0.75 | -0.002 | 1543 | 56.643 | 0.010 | 2.748 | 0.734 | 19.444 | -37.280 | 0.877 | -36.103 | 152.851 | 0.350 | 11.450 | 0.997 | 4/6 |
| time_only_16bars_SLonly | 0.017 | 1543 | 47.181 | 0.009 | 2.748 | 0.353 | 25.000 | -26.849 | 1.013 | -60.691 | 125.388 | 0.400 | 15.650 | 0.997 | 4/6 |
| partial50@1R_BE_restTrail1R | 0.026 | 1543 | 51.717 | 0.009 | 2.748 | 0.619 | 19.444 | -41.436 | 1.071 | -61.930 | 144.573 | 0.700 | 18.750 | 0.997 | 3/6 |
| trail_act1_dist2R | 0.068 | 1543 | 42.968 | 0.006 | 2.748 | 0.282 | 26.389 | -44.405 | 1.036 | -66.055 | 120.332 | 3.600 | 31.550 | 0.997 | 3/6 |
| BE@1R_RR2 | 0.034 | 1543 | 36.487 | 0.004 | 2.748 | 0.164 | 19.444 | -40.735 | 0.678 | -60.606 | 111.776 | 1.850 | 25.350 | 0.997 | 4/6 |
| fixed_RR1_time8bars | -0.003 | 1543 | 49.125 | 0.003 | 2.748 | 0.146 | 6.944 | -28.125 | 0.488 | -52.416 | 110.497 | 0.000 | 4.400 | 0.997 | 2/6 |
| BE@1R_RR3 | 0.045 | 1543 | 34.219 | -0.002 | 2.748 | -0.282 | 25.000 | -37.735 | 0.458 | -78.784 | 75.190 | 3.350 | 31.600 | 0.997 | 3/6 |
| fixed_RR0.25 | -0.028 | 1543 | 78.095 | -0.007 | 2.748 | -0.460 | 1.389 | -16.371 | -0.340 | -54.311 | 66.901 | 0.000 | 3.350 | 0.997 | 4/6 |
| partial50@0.5R_BE_restRR2 | -0.033 | 1543 | 66.105 | -0.008 | 2.748 | -0.339 | 8.333 | -28.246 | 0.228 | -68.732 | 75.610 | 0.350 | 15.550 | 0.997 | 3/6 |
| trail_act1_dist1R | 0.012 | 1543 | 51.717 | -0.010 | 2.748 | -0.527 | 18.056 | -44.337 | 2.793 | -99.132 | 62.052 | 3.050 | 32.550 | 0.997 | 2/6 |
| trail_act0.5_dist0.5R | -0.091 | 1543 | 66.105 | -0.034 | 2.748 | -1.730 | 8.333 | -33.076 | -69.342 | -100.391 | -0.455 | 1.700 | 34.700 | 0.997 | 2/6 |

IS-best (expR) config: `fixed_RR3` IS expR +0.075 -> OOS expR +0.084, win 43.5%, avg month +3.91%, final $836.

## m5_scalp — OOS frontier (expR se sorted; avg_month_pct_base = 0.01 lot fixed $100 base monthly %, avg_month_pct = scaling-lot month-start-equity %)

| exit | is_expR | oos_n | oos_win | oos_expR | oos_avg_risk | oos_avg_month_pct_base | oos_pct_months_ge10_base | oos_worst_month_base | oos_avg_month_pct | oos_maxdd_pct | oos_final_eq | oos_ruin12 | oos_halve12 | oos_trades_day | folds_pos |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| time_only_12bars_SLonly | 0.032 | 2526 | 28.187 | 0.098 | 0.918 | 14.035 | 45.833 | -27.825 | 8.835 | -68.512 | 438.232 | 6.950 | 26.700 | 4.995 | 2/2 |
| fixed_RR5 | 0.047 | 2526 | 18.527 | 0.097 | 0.918 | 15.913 | 37.500 | -28.075 | 11.145 | -75.154 | 466.779 | 14.950 | 38.550 | 4.995 | 2/2 |
| fixed_RR3 | -0.004 | 2526 | 26.247 | 0.049 | 0.918 | 8.529 | 37.500 | -24.702 | 3.462 | -63.646 | 172.166 | 16.300 | 41.750 | 4.995 | 2/2 |
| fixed_RR2_time6bars | 0.002 | 2526 | 38.915 | 0.031 | 0.918 | 5.102 | 41.667 | -31.284 | 4.431 | -48.366 | 221.872 | 3.400 | 20.900 | 4.995 | 2/2 |
| trail_act0.5_dist0.5R | -0.009 | 2526 | 60.333 | 0.019 | 0.918 | 2.888 | 25.000 | -19.268 | 2.851 | -41.796 | 169.306 | 1.800 | 17.800 | 4.995 | 2/2 |
| fixed_RR2_time12bars | 0.018 | 2526 | 35.986 | 0.019 | 0.918 | 2.094 | 33.333 | -31.356 | 2.839 | -67.854 | 143.606 | 17.450 | 44.550 | 4.995 | 2/2 |
| fixed_RR2_time24bars | 0.017 | 2526 | 34.165 | 0.012 | 0.918 | -0.135 | 37.500 | -45.752 | -36.522 | -101.803 | -3.159 | 27.550 | 55.350 | 4.995 | 1/2 |
| fixed_RR2 | 0.014 | 2526 | 33.531 | 0.006 | 0.918 | 1.317 | 37.500 | -43.938 | 3.313 | -83.192 | 131.618 | 25.700 | 55.050 | 4.995 | 1/2 |
| fixed_RR1.5 | 0.037 | 2526 | 40.103 | 0.003 | 0.918 | 6.152 | 41.667 | -32.771 | 4.272 | -53.793 | 197.248 | 7.600 | 31.750 | 4.995 | 1/2 |
| struct_next_cap5 | -0.007 | 2353 | 43.179 | -0.008 | 0.907 | 2.493 | 41.667 | -37.658 | 7.199 | -90.723 | 159.826 | 12.250 | 40.650 | 4.653 | 1/2 |
| fixed_RR1_time6bars | -0.038 | 2526 | 48.535 | -0.024 | 0.918 | 3.123 | 37.500 | -18.855 | 3.526 | -54.187 | 174.962 | 4.000 | 23.300 | 4.995 | 0/2 |
| fixed_RR1_time12bars | -0.027 | 2526 | 48.496 | -0.031 | 0.918 | 2.309 | 33.333 | -18.325 | 2.878 | -59.349 | 155.420 | 6.350 | 31.700 | 4.995 | 0/2 |
| fixed_RR1_time24bars | -0.019 | 2526 | 48.258 | -0.034 | 0.918 | 1.453 | 20.833 | -25.284 | 2.973 | -74.830 | 134.880 | 10.400 | 37.250 | 4.995 | 0/2 |
| fixed_RR1 | -0.017 | 2526 | 48.258 | -0.035 | 0.918 | 0.966 | 25.000 | -25.284 | 2.792 | -84.000 | 123.174 | 12.100 | 40.700 | 4.995 | 0/2 |
| partial50@1R_BE_restRR2 | -0.051 | 2526 | 48.258 | -0.061 | 0.918 | -4.546 | 16.667 | -32.376 | -48.893 | -109.586 | -11.585 | 36.950 | 72.100 | 4.995 | 0/2 |
| fixed_RR0.75 | -0.047 | 2526 | 53.603 | -0.062 | 0.918 | -1.009 | 12.500 | -23.600 | 0.310 | -68.358 | 75.775 | 12.250 | 46.600 | 4.995 | 0/2 |
| partial50@1R_BE_restTrail1R | -0.087 | 2526 | 48.258 | -0.089 | 0.918 | -7.013 | 8.333 | -31.801 | -70.254 | -102.307 | -2.861 | 51.200 | 83.700 | 4.995 | 0/2 |
| fixed_RR0.5 | -0.079 | 2526 | 60.333 | -0.095 | 0.918 | -0.637 | 16.667 | -15.037 | 0.297 | -55.973 | 84.702 | 5.050 | 33.050 | 4.995 | 0/2 |
| partial50@1R_BE_restRR3 | -0.101 | 2526 | 48.258 | -0.109 | 0.918 | -8.135 | 4.167 | -35.037 | -53.393 | -100.097 | -0.119 | 62.200 | 87.250 | 4.995 | 0/2 |
| partial50@0.5R_BE_restRR2 | -0.113 | 2526 | 60.333 | -0.120 | 0.918 | -7.634 | 4.167 | -26.284 | -46.718 | -102.657 | -2.657 | 52.400 | 89.550 | 4.995 | 0/2 |
| fixed_RR0.25 | -0.138 | 2526 | 69.161 | -0.135 | 0.918 | -4.370 | 4.167 | -18.240 | -23.530 | -101.361 | -1.381 | 10.600 | 63.250 | 4.995 | 0/2 |
| trail_act1_dist1R | -0.157 | 2526 | 48.258 | -0.143 | 0.918 | -14.992 | 0.000 | -39.182 | -78.446 | -100.085 | -0.104 | 93.300 | 99.200 | 4.995 | 0/2 |
| trail_act1_dist2R | -0.123 | 2526 | 29.295 | -0.157 | 0.918 | -14.115 | 16.667 | -71.181 | -68.458 | -100.179 | -0.268 | 86.850 | 96.550 | 4.995 | 0/2 |
| BE@1R_RR2 | -0.165 | 2526 | 17.063 | -0.176 | 0.918 | -16.584 | 0.000 | -48.767 | -78.364 | -100.258 | -0.276 | 95.200 | 99.300 | 4.995 | 0/2 |
| BE@1R_RR3 | -0.223 | 2526 | 9.620 | -0.229 | 0.918 | -20.246 | 4.167 | -59.483 | -76.144 | -100.986 | -1.156 | 98.450 | 99.800 | 4.995 | 0/2 |
| trail_act1_distATR | -0.234 | 2526 | 38.757 | -0.236 | 0.918 | -19.305 | 0.000 | -53.508 | -84.281 | -101.955 | -1.980 | 98.800 | 99.900 | 4.995 | 0/2 |

IS-best (expR) config: `fixed_RR5` IS expR +0.047 -> OOS expR +0.097, win 18.5%, avg month +11.14%, final $467.

## sr_bounce — OOS frontier (expR se sorted; avg_month_pct_base = 0.01 lot fixed $100 base monthly %, avg_month_pct = scaling-lot month-start-equity %)

| exit | is_expR | oos_n | oos_win | oos_expR | oos_avg_risk | oos_avg_month_pct_base | oos_pct_months_ge10_base | oos_worst_month_base | oos_avg_month_pct | oos_maxdd_pct | oos_final_eq | oos_ruin12 | oos_halve12 | oos_trades_day | folds_pos |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fixed_RR5 | -0.049 | 1506 | 25.100 | 0.026 | 1.313 | 0.071 | 20.833 | -25.227 | -76.673 | -100.308 | -0.350 | 2.300 | 25.150 | 0.974 | 3/6 |
| time_only_16bars_SLonly | -0.050 | 1506 | 33.001 | 0.021 | 1.313 | -0.510 | 9.722 | -21.681 | -81.698 | -101.057 | -1.057 | 1.300 | 27.450 | 0.974 | 3/6 |
| struct_next_cap5 | -0.093 | 1506 | 25.365 | 0.017 | 1.313 | -0.360 | 18.056 | -25.227 | -76.856 | -100.074 | -0.083 | 2.450 | 26.550 | 0.974 | 1/6 |
| fixed_RR3 | -0.082 | 1506 | 29.216 | 0.016 | 1.313 | -0.204 | 19.444 | -23.619 | -76.610 | -101.782 | -1.782 | 0.850 | 19.800 | 0.974 | 3/6 |
| fixed_RR2_time8bars | -0.038 | 1506 | 42.098 | -0.005 | 1.313 | -1.225 | 11.111 | -24.192 | -76.970 | -104.183 | -4.281 | 0.000 | 13.000 | 0.974 | 3/6 |
| fixed_RR2_time32bars | -0.063 | 1506 | 34.529 | -0.012 | 1.313 | -1.194 | 11.111 | -23.516 | -77.004 | -104.253 | -4.253 | 0.750 | 21.650 | 0.974 | 3/6 |
| fixed_RR1_time8bars | -0.039 | 1506 | 49.469 | -0.013 | 1.313 | -1.101 | 5.556 | -17.690 | -44.798 | -100.007 | -0.008 | 0.000 | 6.500 | 0.974 | 2/6 |
| fixed_RR2 | -0.073 | 1506 | 34.396 | -0.016 | 1.313 | -1.449 | 11.111 | -23.480 | -77.496 | -100.806 | -0.806 | 0.950 | 24.500 | 0.974 | 3/6 |
| fixed_RR0.75 | -0.038 | 1506 | 55.910 | -0.018 | 1.313 | -1.188 | 4.167 | -22.006 | -51.591 | -102.514 | -2.545 | 0.000 | 7.600 | 0.974 | 2/6 |
| fixed_RR2_time16bars | -0.034 | 1506 | 37.251 | -0.019 | 1.313 | -1.460 | 11.111 | -24.867 | -76.792 | -100.009 | -0.009 | 0.450 | 20.550 | 0.974 | 2/6 |
| fixed_RR0.5 | -0.033 | 1506 | 64.874 | -0.024 | 1.313 | -0.867 | 2.778 | -16.365 | -0.177 | -83.310 | 37.597 | 0.000 | 2.000 | 0.974 | 3/6 |
| fixed_RR1_time16bars | -0.042 | 1506 | 48.672 | -0.028 | 1.313 | -1.464 | 8.333 | -19.385 | -76.008 | -102.334 | -2.372 | 0.050 | 12.850 | 0.974 | 2/6 |
| fixed_RR1 | -0.042 | 1506 | 48.207 | -0.035 | 1.313 | -1.665 | 9.722 | -19.385 | -62.303 | -100.308 | -0.313 | 0.200 | 16.550 | 0.974 | 2/6 |
| fixed_RR1_time32bars | -0.042 | 1506 | 48.207 | -0.035 | 1.313 | -1.667 | 9.722 | -19.385 | -62.363 | -101.229 | -1.250 | 0.150 | 16.850 | 0.974 | 2/6 |
| fixed_RR0.25 | -0.053 | 1506 | 75.896 | -0.051 | 1.313 | -1.372 | 0.000 | -15.599 | -7.302 | -100.271 | -0.282 | 0.000 | 1.300 | 0.974 | 1/6 |
| fixed_RR1.5 | -0.036 | 1506 | 38.380 | -0.056 | 1.313 | -2.566 | 6.944 | -21.352 | -79.652 | -101.419 | -1.419 | 1.300 | 35.200 | 0.974 | 2/6 |
| trail_act0.5_dist0.5R | -0.113 | 1506 | 64.874 | -0.064 | 1.313 | -2.543 | 2.778 | -16.863 | -76.750 | -100.959 | -0.963 | 0.000 | 19.350 | 0.974 | 0/6 |
| partial50@1R_BE_restRR2 | -0.120 | 1506 | 48.207 | -0.067 | 1.313 | -2.584 | 8.333 | -22.516 | -79.269 | -100.217 | -0.219 | 0.500 | 30.500 | 0.974 | 1/6 |
| partial50@1R_BE_restRR3 | -0.157 | 1506 | 48.207 | -0.079 | 1.313 | -2.835 | 5.556 | -24.627 | -81.998 | -101.960 | -1.976 | 0.750 | 35.500 | 0.974 | 2/6 |
| partial50@1R_BE_restTrail1R | -0.143 | 1506 | 48.207 | -0.104 | 1.313 | -3.500 | 4.167 | -22.529 | -83.178 | -100.427 | -0.432 | 1.100 | 46.000 | 0.974 | 0/6 |
| partial50@0.5R_BE_restRR2 | -0.148 | 1506 | 64.874 | -0.104 | 1.313 | -3.161 | 2.778 | -17.304 | -78.613 | -100.818 | -0.821 | 0.000 | 31.200 | 0.974 | 0/6 |
| BE@1R_RR2 | -0.227 | 1506 | 20.252 | -0.142 | 1.313 | -4.450 | 5.556 | -27.055 | -83.225 | -101.895 | -1.895 | 5.650 | 64.250 | 0.974 | 0/6 |
| trail_act1_dist2R | -0.163 | 1506 | 30.212 | -0.152 | 1.313 | -4.879 | 4.167 | -28.030 | -86.295 | -100.227 | -0.227 | 12.150 | 71.500 | 0.974 | 0/6 |
| BE@1R_RR3 | -0.276 | 1506 | 14.608 | -0.155 | 1.313 | -4.629 | 4.167 | -29.870 | -86.376 | -103.928 | -3.928 | 8.500 | 67.600 | 0.974 | 0/6 |
| trail_act1_distATR | -0.203 | 1506 | 46.082 | -0.164 | 1.313 | -5.196 | 2.778 | -26.142 | -83.447 | -103.686 | -3.734 | 6.600 | 77.450 | 0.974 | 0/6 |
| trail_act1_dist1R | -0.244 | 1506 | 48.207 | -0.174 | 1.313 | -5.335 | 2.778 | -25.673 | -89.427 | -100.206 | -0.208 | 9.000 | 78.000 | 0.974 | 0/6 |

IS-best (expR) config: `fixed_RR0.5` IS expR -0.033 -> OOS expR -0.024, win 64.9%, avg month -0.18%, final $38.

## donchian_d1 — OOS frontier (expR se sorted; avg_month_pct_base = 0.01 lot fixed $100 base monthly %, avg_month_pct = scaling-lot month-start-equity %)

| exit | is_expR | oos_n | oos_win | oos_expR | oos_avg_risk | oos_avg_month_pct_base | oos_pct_months_ge10_base | oos_worst_month_base | oos_avg_month_pct | oos_maxdd_pct | oos_final_eq | oos_ruin12 | oos_halve12 | oos_trades_day | folds_pos |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fixed_RR5 | 0.130 | 817 | 22.644 | 0.115 | 15.896 | 39.388 | 47.222 | -383.059 | -96.311 | -103.342 | -11.651 | 97.350 | 99.000 | 0.529 | 5/6 |
| time_only_20bars_SLonly | 0.097 | 817 | 35.863 | 0.100 | 15.896 | -2.948 | 44.444 | -234.413 | -98.369 | -106.885 | -7.752 | 96.200 | 98.600 | 0.529 | 5/6 |
| struct_next_cap5 | 0.034 | 817 | 32.313 | 0.099 | 15.896 | 21.000 | 54.167 | -301.998 | -97.204 | -101.587 | -2.834 | 93.950 | 97.550 | 0.529 | 5/6 |
| fixed_RR3 | 0.096 | 817 | 28.397 | 0.092 | 15.896 | 28.288 | 56.944 | -300.997 | -96.771 | -100.368 | -0.801 | 93.850 | 97.650 | 0.529 | 5/6 |
| fixed_RR2_time40bars | 0.026 | 817 | 36.475 | 0.063 | 15.896 | 20.854 | 48.611 | -265.482 | -97.399 | -108.441 | -13.942 | 90.150 | 96.000 | 0.529 | 4/6 |
| fixed_RR1.5 | 0.038 | 817 | 42.472 | 0.061 | 15.896 | 16.784 | 54.167 | -252.745 | -98.187 | -102.277 | -2.764 | 86.350 | 94.250 | 0.529 | 3/6 |
| fixed_RR2_time20bars | 0.031 | 817 | 39.780 | 0.058 | 15.896 | 12.697 | 45.833 | -240.584 | -97.541 | -104.201 | -6.461 | 91.000 | 96.450 | 0.529 | 4/6 |
| fixed_RR1_time10bars | 0.005 | 817 | 51.530 | 0.053 | 15.896 | 7.035 | 40.278 | -171.955 | -99.456 | -106.457 | -6.457 | 79.450 | 90.600 | 0.529 | 4/6 |
| fixed_RR2 | 0.030 | 817 | 35.251 | 0.050 | 15.896 | 19.173 | 48.611 | -302.164 | -97.399 | -108.441 | -13.942 | 90.900 | 96.350 | 0.529 | 4/6 |
| fixed_RR2_time10bars | 0.052 | 817 | 43.941 | 0.050 | 15.896 | 11.161 | 47.222 | -228.972 | -99.456 | -110.267 | -10.268 | 87.500 | 94.450 | 0.529 | 3/6 |
| fixed_RR2_time5bars | 0.033 | 817 | 47.001 | 0.049 | 15.896 | 13.673 | 48.611 | -191.358 | -99.388 | -100.349 | -0.350 | 74.250 | 86.650 | 0.529 | 4/6 |
| fixed_RR1_time40bars | 0.017 | 817 | 52.387 | 0.047 | 15.896 | 11.075 | 45.833 | -175.468 | -88.534 | -113.789 | -25.165 | 78.800 | 89.050 | 0.529 | 4/6 |
| fixed_RR1 | 0.016 | 817 | 52.264 | 0.046 | 15.896 | 11.151 | 45.833 | -175.468 | -88.534 | -113.789 | -25.165 | 78.600 | 89.050 | 0.529 | 4/6 |
| fixed_RR1_time20bars | 0.011 | 817 | 52.509 | 0.045 | 15.896 | 8.134 | 43.056 | -175.468 | -88.142 | -102.276 | -4.155 | 79.500 | 90.000 | 0.529 | 4/6 |
| fixed_RR1_time5bars | 0.014 | 817 | 51.040 | 0.040 | 15.896 | 10.741 | 43.056 | -171.257 | -87.168 | -109.259 | -16.450 | 64.400 | 81.050 | 0.529 | 5/6 |
| fixed_RR0.75 | 0.002 | 817 | 59.241 | 0.037 | 15.896 | 3.826 | 47.222 | -213.092 | -85.068 | -110.899 | -16.655 | 76.900 | 88.600 | 0.529 | 4/6 |
| partial50@1R_BE_restRR2 | -0.001 | 817 | 52.264 | 0.005 | 15.896 | 9.087 | 45.833 | -263.672 | -79.879 | -105.157 | -8.561 | 81.150 | 91.250 | 0.529 | 3/6 |
| fixed_RR0.5 | -0.016 | 817 | 66.707 | 0.001 | 15.896 | 0.895 | 45.833 | -270.168 | -84.226 | -101.203 | -1.203 | 66.750 | 81.750 | 0.529 | 3/6 |
| fixed_RR0.25 | 0.003 | 817 | 79.070 | -0.012 | 15.896 | -1.490 | 47.222 | -311.984 | -35.705 | -114.606 | -28.191 | 50.250 | 71.000 | 0.529 | 1/6 |
| partial50@1R_BE_restRR3 | 0.011 | 817 | 52.264 | -0.030 | 15.896 | -0.711 | 40.278 | -270.277 | -98.097 | -108.818 | -8.818 | 85.600 | 93.850 | 0.529 | 2/6 |
| partial50@1R_BE_restTrail1R | -0.049 | 817 | 52.264 | -0.053 | 15.896 | -5.417 | 41.667 | -194.877 | -90.395 | -101.483 | -2.142 | 85.050 | 93.850 | 0.529 | 2/6 |
| BE@1R_RR2 | -0.049 | 817 | 20.563 | -0.071 | 15.896 | -0.677 | 38.889 | -371.438 | -98.234 | -121.260 | -21.260 | 89.850 | 96.150 | 0.529 | 2/6 |
| trail_act0.5_dist0.5R | -0.112 | 817 | 66.707 | -0.079 | 15.896 | -11.281 | 37.500 | -191.640 | -96.968 | -118.714 | -18.714 | 82.050 | 92.350 | 0.529 | 0/6 |
| trail_act1_dist2R | 0.063 | 817 | 31.334 | -0.082 | 15.896 | 0.507 | 37.500 | -256.698 | -96.823 | -101.518 | -2.507 | 95.600 | 98.700 | 0.529 | 1/6 |
| trail_act1_distATR | -0.110 | 817 | 52.264 | -0.089 | 15.896 | -11.893 | 38.889 | -178.447 | -97.616 | -108.728 | -8.749 | 89.100 | 96.050 | 0.529 | 2/6 |
| partial50@0.5R_BE_restRR2 | -0.095 | 817 | 66.707 | -0.091 | 15.896 | -12.136 | 33.333 | -327.371 | -97.795 | -104.398 | -4.399 | 82.650 | 92.150 | 0.529 | 0/6 |
| BE@1R_RR3 | -0.021 | 817 | 12.729 | -0.113 | 15.896 | -13.110 | 33.333 | -384.646 | -99.375 | -109.868 | -9.868 | 95.700 | 98.250 | 0.529 | 2/6 |
| trail_act1_dist1R | -0.114 | 817 | 52.264 | -0.152 | 15.896 | -21.985 | 31.944 | -233.847 | -97.527 | -102.420 | -2.575 | 94.200 | 98.150 | 0.529 | 0/6 |

IS-best (expR) config: `fixed_RR5` IS expR +0.130 -> OOS expR +0.115, win 22.6%, avg month -96.31%, final $-12.

## Fixed-RR frontier sirf (win rate vs return trade-off saaf)

OOS win %:

| family | 0.25 | 0.5 | 0.75 | 1.0 | 1.5 | 2.0 | 3.0 | 5.0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| donchian_d1 | 79.100 | 66.700 | 59.200 | 52.300 | 42.500 | 35.300 | 28.400 | 22.600 |
| london_orb | 78.100 | 66.100 | 56.600 | 51.700 | 46.600 | 44.900 | 43.500 | 41.700 |
| m5_scalp | 69.200 | 60.300 | 53.600 | 48.300 | 40.100 | 33.500 | 26.200 | 18.500 |
| sr_bounce | 75.900 | 64.900 | 55.900 | 48.200 | 38.400 | 34.400 | 29.200 | 25.100 |

OOS expectancy R:

| family | 0.25 | 0.5 | 0.75 | 1.0 | 1.5 | 2.0 | 3.0 | 5.0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| donchian_d1 | -0.012 | 0.001 | 0.037 | 0.046 | 0.061 | 0.050 | 0.092 | 0.115 |
| london_orb | -0.007 | 0.018 | 0.010 | 0.028 | 0.037 | 0.059 | 0.084 | 0.048 |
| m5_scalp | -0.135 | -0.095 | -0.062 | -0.035 | 0.003 | 0.006 | 0.049 | 0.097 |
| sr_bounce | -0.051 | -0.024 | -0.018 | -0.035 | -0.056 | -0.016 | 0.016 | 0.026 |

OOS avg monthly % (0.01 lot, $100 base, non-compounding):

| family | 0.25 | 0.5 | 0.75 | 1.0 | 1.5 | 2.0 | 3.0 | 5.0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| donchian_d1 | -1.490 | 0.890 | 3.830 | 11.150 | 16.780 | 19.170 | 28.290 | 39.390 |
| london_orb | -0.460 | 1.100 | 0.730 | 1.770 | 2.100 | 3.290 | 4.740 | 2.560 |
| m5_scalp | -4.370 | -0.640 | -1.010 | 0.970 | 6.150 | 1.320 | 8.530 | 15.910 |
| sr_bounce | -1.370 | -0.870 | -1.190 | -1.660 | -2.570 | -1.450 | -0.200 | 0.070 |

## Decomposition — har family ke top-2 OOS configs

| family | exit | dim | group | n | win | expR | pnl01 | final_eq | avg_month_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| london_orb | fixed_RR3 | symbol | AUDUSD | 140 | 47.857 | -0.048 | -20.280 | nan | nan |
| london_orb | fixed_RR3 | symbol | EURUSD | 583 | 46.827 | 0.110 | 192.520 | nan | nan |
| london_orb | fixed_RR3 | symbol | GBPUSD | 212 | 38.679 | -0.048 | -30.440 | nan | nan |
| london_orb | fixed_RR3 | symbol | USDCAD | 128 | 43.750 | 0.013 | 7.025 | nan | nan |
| london_orb | fixed_RR3 | symbol | USDJPY | 352 | 44.034 | 0.169 | 126.759 | nan | nan |
| london_orb | fixed_RR3 | symbol | XAUUSD | 128 | 29.688 | 0.170 | 65.443 | nan | nan |
| london_orb | fixed_RR3 | direction | long | 805 | 43.975 | 0.123 | 256.377 | nan | nan |
| london_orb | fixed_RR3 | direction | short | 738 | 42.954 | 0.042 | 84.651 | nan | nan |
| london_orb | fixed_RR3 | year | 2021 | 260 | 47.692 | 0.079 | 53.803 | nan | nan |
| london_orb | fixed_RR3 | year | 2022 | 260 | 39.615 | 0.160 | 112.367 | nan | nan |
| london_orb | fixed_RR3 | year | 2023 | 259 | 38.610 | -0.011 | -11.873 | nan | nan |
| london_orb | fixed_RR3 | year | 2024 | 260 | 48.846 | 0.205 | 132.608 | nan | nan |
| london_orb | fixed_RR3 | year | 2025 | 259 | 42.085 | 0.079 | 49.941 | nan | nan |
| london_orb | fixed_RR3 | year | 2026 | 245 | 44.082 | -0.012 | 4.182 | nan | nan |
| london_orb | fixed_RR3 | ex_best_symbol | ex-EURUSD | 960 | 41.458 | 0.069 | 148.508 | 273.608 | 1.838 |
| london_orb | fixed_RR2 | symbol | AUDUSD | 140 | 47.857 | -0.041 | -17.370 | nan | nan |
| london_orb | fixed_RR2 | symbol | EURUSD | 583 | 47.170 | 0.085 | 147.880 | nan | nan |
| london_orb | fixed_RR2 | symbol | GBPUSD | 212 | 40.566 | -0.035 | -21.950 | nan | nan |
| london_orb | fixed_RR2 | symbol | USDCAD | 128 | 43.750 | -0.013 | -1.134 | nan | nan |
| london_orb | fixed_RR2 | symbol | USDJPY | 352 | 46.307 | 0.137 | 103.067 | nan | nan |
| london_orb | fixed_RR2 | symbol | XAUUSD | 128 | 35.938 | 0.069 | 26.443 | nan | nan |
| london_orb | fixed_RR2 | direction | long | 805 | 45.093 | 0.083 | 170.571 | nan | nan |
| london_orb | fixed_RR2 | direction | short | 738 | 44.715 | 0.034 | 66.365 | nan | nan |
| london_orb | fixed_RR2 | year | 2021 | 260 | 48.846 | 0.075 | 52.553 | nan | nan |
| london_orb | fixed_RR2 | year | 2022 | 260 | 41.154 | 0.104 | 71.794 | nan | nan |
| london_orb | fixed_RR2 | year | 2023 | 259 | 40.154 | -0.011 | -13.474 | nan | nan |
| london_orb | fixed_RR2 | year | 2024 | 260 | 50.000 | 0.158 | 105.174 | nan | nan |
| london_orb | fixed_RR2 | year | 2025 | 259 | 44.402 | 0.055 | 33.736 | nan | nan |
| london_orb | fixed_RR2 | year | 2026 | 245 | 44.898 | -0.031 | -12.846 | nan | nan |
| london_orb | fixed_RR2 | ex_best_symbol | ex-EURUSD | 960 | 43.542 | 0.044 | 89.056 | 176.247 | 1.127 |
| m5_scalp | time_only_12bars_SLonly | symbol | AUDUSD | 412 | 29.126 | 0.084 | 7.417 | nan | nan |
| m5_scalp | time_only_12bars_SLonly | symbol | EURUSD | 399 | 30.075 | 0.166 | 43.640 | nan | nan |
| m5_scalp | time_only_12bars_SLonly | symbol | GBPUSD | 421 | 31.354 | 0.373 | 63.893 | nan | nan |
| m5_scalp | time_only_12bars_SLonly | symbol | USDCAD | 411 | 24.574 | -0.073 | 1.692 | nan | nan |
| m5_scalp | time_only_12bars_SLonly | symbol | USDJPY | 443 | 24.831 | -0.106 | 13.680 | nan | nan |
| m5_scalp | time_only_12bars_SLonly | symbol | XAUUSD | 440 | 29.318 | 0.150 | 206.524 | nan | nan |
| m5_scalp | time_only_12bars_SLonly | direction | long | 1370 | 28.759 | 0.102 | 160.867 | nan | nan |
| m5_scalp | time_only_12bars_SLonly | direction | short | 1156 | 27.509 | 0.093 | 175.979 | nan | nan |
| m5_scalp | time_only_12bars_SLonly | year | 2025 | 1296 | 28.627 | 0.081 | 195.506 | nan | nan |
| m5_scalp | time_only_12bars_SLonly | year | 2026 | 1230 | 27.724 | 0.115 | 141.340 | nan | nan |
| m5_scalp | time_only_12bars_SLonly | ex_best_symbol | ex-XAUUSD | 2086 | 27.948 | 0.087 | 130.322 | 253.143 | 4.122 |
| m5_scalp | fixed_RR5 | symbol | AUDUSD | 412 | 20.388 | 0.192 | 25.556 | nan | nan |
| m5_scalp | fixed_RR5 | symbol | EURUSD | 399 | 19.549 | 0.171 | 52.268 | nan | nan |
| m5_scalp | fixed_RR5 | symbol | GBPUSD | 421 | 22.565 | 0.321 | 62.805 | nan | nan |
| m5_scalp | fixed_RR5 | symbol | USDCAD | 411 | 14.842 | -0.109 | 1.246 | nan | nan |
| m5_scalp | fixed_RR5 | symbol | USDJPY | 443 | 15.350 | -0.087 | 12.891 | nan | nan |
| m5_scalp | fixed_RR5 | symbol | XAUUSD | 440 | 18.636 | 0.105 | 227.152 | nan | nan |
| m5_scalp | fixed_RR5 | direction | long | 1370 | 18.978 | 0.126 | 183.392 | nan | nan |
| m5_scalp | fixed_RR5 | direction | short | 1156 | 17.993 | 0.063 | 198.525 | nan | nan |
| m5_scalp | fixed_RR5 | year | 2025 | 1296 | 18.364 | 0.089 | 228.095 | nan | nan |
| m5_scalp | fixed_RR5 | year | 2026 | 1230 | 18.699 | 0.106 | 153.823 | nan | nan |
| m5_scalp | fixed_RR5 | ex_best_symbol | ex-XAUUSD | 2086 | 18.504 | 0.095 | 154.765 | 272.144 | 4.660 |
| sr_bounce | fixed_RR5 | symbol | AUDUSD | 229 | 23.144 | -0.087 | -18.351 | nan | nan |
| sr_bounce | fixed_RR5 | symbol | EURUSD | 326 | 26.994 | 0.061 | 2.477 | nan | nan |
| sr_bounce | fixed_RR5 | symbol | GBPUSD | 325 | 26.769 | 0.097 | 19.522 | nan | nan |
| sr_bounce | fixed_RR5 | symbol | USDCAD | 183 | 26.230 | 0.065 | -1.694 | nan | nan |
| sr_bounce | fixed_RR5 | symbol | USDJPY | 262 | 24.046 | -0.076 | -12.709 | nan | nan |
| sr_bounce | fixed_RR5 | symbol | XAUUSD | 181 | 21.547 | 0.086 | 15.899 | nan | nan |
| sr_bounce | fixed_RR5 | direction | long | 704 | 24.858 | -0.048 | -40.605 | nan | nan |
| sr_bounce | fixed_RR5 | direction | short | 802 | 25.312 | 0.091 | 45.748 | nan | nan |
| sr_bounce | fixed_RR5 | year | 2021 | 258 | 22.093 | 0.011 | -20.914 | nan | nan |
| sr_bounce | fixed_RR5 | year | 2022 | 256 | 23.047 | 0.012 | 16.121 | nan | nan |
| sr_bounce | fixed_RR5 | year | 2023 | 257 | 23.346 | -0.024 | -10.700 | nan | nan |
| sr_bounce | fixed_RR5 | year | 2024 | 252 | 30.556 | 0.303 | 90.883 | nan | nan |
| sr_bounce | fixed_RR5 | year | 2025 | 251 | 23.904 | -0.114 | -58.110 | nan | nan |
| sr_bounce | fixed_RR5 | year | 2026 | 232 | 28.017 | -0.037 | -12.137 | nan | nan |
| sr_bounce | fixed_RR5 | ex_best_symbol | ex-GBPUSD | 1181 | 24.640 | 0.006 | -14.379 | 85.621 | 1.360 |
| sr_bounce | time_only_16bars_SLonly | symbol | AUDUSD | 229 | 35.371 | 0.082 | 12.976 | nan | nan |
| sr_bounce | time_only_16bars_SLonly | symbol | EURUSD | 326 | 34.663 | 0.026 | 1.533 | nan | nan |
| sr_bounce | time_only_16bars_SLonly | symbol | GBPUSD | 325 | 35.077 | 0.103 | 17.985 | nan | nan |
| sr_bounce | time_only_16bars_SLonly | symbol | USDCAD | 183 | 36.066 | -0.004 | -11.523 | nan | nan |
| sr_bounce | time_only_16bars_SLonly | symbol | USDJPY | 262 | 30.916 | -0.097 | -27.386 | nan | nan |
| sr_bounce | time_only_16bars_SLonly | symbol | XAUUSD | 181 | 23.204 | -0.014 | -30.325 | nan | nan |
| sr_bounce | time_only_16bars_SLonly | direction | long | 704 | 32.812 | -0.022 | 2.758 | nan | nan |
| sr_bounce | time_only_16bars_SLonly | direction | short | 802 | 33.167 | 0.059 | -39.497 | nan | nan |
| sr_bounce | time_only_16bars_SLonly | year | 2021 | 258 | 29.845 | -0.098 | -66.134 | nan | nan |
| sr_bounce | time_only_16bars_SLonly | year | 2022 | 256 | 30.469 | 0.071 | -11.940 | nan | nan |
| sr_bounce | time_only_16bars_SLonly | year | 2023 | 257 | 32.296 | -0.058 | -29.252 | nan | nan |
| sr_bounce | time_only_16bars_SLonly | year | 2024 | 252 | 39.683 | 0.230 | 79.128 | nan | nan |
| sr_bounce | time_only_16bars_SLonly | year | 2025 | 251 | 31.873 | 0.008 | -26.382 | nan | nan |
| sr_bounce | time_only_16bars_SLonly | year | 2026 | 232 | 34.052 | -0.026 | 17.841 | nan | nan |
| sr_bounce | time_only_16bars_SLonly | ex_best_symbol | ex-GBPUSD | 1181 | 32.430 | -0.001 | -54.724 | -0.115 | -78.949 |
| donchian_d1 | fixed_RR5 | symbol | AUDUSD | 88 | 14.773 | -0.446 | -437.581 | nan | nan |
| donchian_d1 | fixed_RR5 | symbol | BTC | 95 | 24.211 | 0.296 | 823.389 | nan | nan |
| donchian_d1 | fixed_RR5 | symbol | ETH | 98 | 25.510 | 0.335 | 21.101 | nan | nan |
| donchian_d1 | fixed_RR5 | symbol | EURUSD | 90 | 16.667 | -0.288 | -258.792 | nan | nan |
| donchian_d1 | fixed_RR5 | symbol | GBPUSD | 98 | 19.388 | -0.156 | -97.858 | nan | nan |
| donchian_d1 | fixed_RR5 | symbol | SOL | 99 | 32.323 | 0.667 | 2.521 | nan | nan |
| donchian_d1 | fixed_RR5 | symbol | USDCAD | 87 | 17.241 | -0.102 | -93.032 | nan | nan |
| donchian_d1 | fixed_RR5 | symbol | USDJPY | 85 | 23.529 | 0.158 | 160.827 | nan | nan |
| donchian_d1 | fixed_RR5 | symbol | XAUUSD | 77 | 29.870 | 0.551 | 2715.329 | nan | nan |
| donchian_d1 | fixed_RR5 | direction | long | 452 | 25.221 | 0.343 | 3005.155 | nan | nan |
| donchian_d1 | fixed_RR5 | direction | short | 365 | 19.452 | -0.168 | -169.253 | nan | nan |
| donchian_d1 | fixed_RR5 | year | 2021 | 132 | 18.939 | -0.068 | -601.222 | nan | nan |
| donchian_d1 | fixed_RR5 | year | 2022 | 125 | 24.000 | 0.054 | 439.254 | nan | nan |
| donchian_d1 | fixed_RR5 | year | 2023 | 148 | 21.622 | 0.080 | -155.364 | nan | nan |
| donchian_d1 | fixed_RR5 | year | 2024 | 140 | 27.143 | 0.399 | 901.961 | nan | nan |
| donchian_d1 | fixed_RR5 | year | 2025 | 139 | 20.863 | 0.065 | 1383.862 | nan | nan |
| donchian_d1 | fixed_RR5 | year | 2026 | 133 | 23.308 | 0.143 | 867.411 | nan | nan |
| donchian_d1 | fixed_RR5 | ex_best_symbol | ex-XAUUSD | 740 | 21.892 | 0.069 | 120.574 | -7.163 | -95.328 |
| donchian_d1 | time_only_20bars_SLonly | symbol | AUDUSD | 88 | 25.000 | -0.331 | -288.888 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | symbol | BTC | 95 | 36.842 | 0.336 | 472.254 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | symbol | ETH | 98 | 39.796 | 0.314 | 35.659 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | symbol | EURUSD | 90 | 36.667 | -0.125 | -137.251 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | symbol | GBPUSD | 98 | 32.653 | -0.228 | -266.559 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | symbol | SOL | 99 | 43.434 | 0.747 | 3.242 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | symbol | USDCAD | 87 | 36.782 | 0.004 | -12.721 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | symbol | USDJPY | 85 | 35.294 | -0.013 | 69.471 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | symbol | XAUUSD | 77 | 35.065 | 0.116 | -87.444 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | direction | long | 452 | 37.168 | 0.260 | 1080.916 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | direction | short | 365 | 34.247 | -0.097 | -1293.155 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | year | 2021 | 132 | 31.061 | 0.114 | -378.631 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | year | 2022 | 125 | 37.600 | 0.001 | 68.144 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | year | 2023 | 148 | 36.486 | 0.229 | -149.596 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | year | 2024 | 140 | 37.143 | 0.069 | 191.184 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | year | 2025 | 139 | 33.094 | -0.056 | 650.780 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | year | 2026 | 133 | 39.850 | 0.233 | -594.121 | nan | nan |
| donchian_d1 | time_only_20bars_SLonly | ex_best_symbol | ex-BTC | 722 | 35.734 | 0.070 | -684.493 | -0.500 | -81.142 |

## Sweet-spot candidates (OOS win >=50% AND expR>0 AND scaling final equity >$100)

| family | exit | is_expR | oos_n | oos_win | oos_expR | oos_avg_risk | oos_avg_month_pct_base | oos_pct_months_ge10_base | oos_worst_month_base | oos_avg_month_pct | oos_maxdd_pct | oos_final_eq | oos_ruin12 | oos_halve12 | oos_trades_day | folds_pos |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| london_orb | fixed_RR1 | 0.039 | 1543 | 51.717 | 0.028 | 2.748 | 1.765 | 26.389 | -38.535 | 1.422 | -48.638 | 206.420 | 0.300 | 10.150 | 0.997 | 4/6 |
| london_orb | partial50@1R_BE_restRR2 | 0.041 | 1543 | 51.717 | 0.028 | 2.748 | 1.674 | 27.778 | -39.635 | 1.428 | -47.800 | 210.376 | 0.400 | 12.450 | 0.997 | 4/6 |
| london_orb | struct_next_cap5 | 0.032 | 1543 | 55.412 | 0.022 | 2.748 | 1.279 | 30.556 | -32.274 | 1.468 | -48.423 | 192.079 | 0.800 | 17.200 | 0.997 | 4/6 |
| m5_scalp | trail_act0.5_dist0.5R | -0.009 | 2526 | 60.333 | 0.019 | 0.918 | 2.888 | 25.000 | -19.268 | 2.851 | -41.796 | 169.306 | 1.800 | 17.800 | 4.995 | 2/2 |
| london_orb | partial50@1R_BE_restRR3 | 0.042 | 1543 | 51.717 | 0.018 | 2.748 | 1.018 | 22.222 | -38.135 | 1.026 | -49.545 | 159.734 | 0.500 | 15.950 | 0.997 | 4/6 |
| london_orb | fixed_RR0.5 | -0.018 | 1543 | 66.105 | 0.018 | 2.748 | 1.101 | 13.889 | -26.828 | 0.909 | -29.495 | 170.259 | 0.050 | 4.250 | 0.997 | 4/6 |
| london_orb | fixed_RR1_time16bars | 0.007 | 1543 | 50.227 | 0.016 | 2.748 | 0.835 | 15.278 | -27.239 | 0.922 | -36.666 | 160.116 | 0.000 | 5.650 | 0.997 | 4/6 |
| london_orb | trail_act1_distATR | 0.017 | 1543 | 51.134 | 0.015 | 2.748 | 0.951 | 23.611 | -39.638 | 1.280 | -62.229 | 168.491 | 0.600 | 17.050 | 0.997 | 2/6 |
| london_orb | fixed_RR0.75 | -0.002 | 1543 | 56.643 | 0.010 | 2.748 | 0.734 | 19.444 | -37.280 | 0.877 | -36.103 | 152.851 | 0.350 | 11.450 | 0.997 | 4/6 |
| london_orb | partial50@1R_BE_restTrail1R | 0.026 | 1543 | 51.717 | 0.009 | 2.748 | 0.619 | 19.444 | -41.436 | 1.071 | -61.930 | 144.573 | 0.700 | 18.750 | 0.997 | 3/6 |

## Caveats (plain)
- Selection bias: 104 configs me se best chunna inflated hai; IS-best ka OOS result upar har family me diya hai, wahi honest judge hai.
- Scalp OOS sirf ~2 saal (2025-26) hai; baaki families ka OOS 2021-26 (~6 saal). Scalp numbers sabse kam reliable hain.
- Entry pre-selection exit-independent rakhi hai (cap/spacing fixed) taaki exit comparison saaf ho; live me overlap rules thode alag honge.
- Donchian trades overlap kar sakte hain (per-symbol spacing 10d); equity sequential entry-order me hai, margin model nahi hai.
- Gap-through-SL par exit -1R exact mana hai (thoda optimistic). RAW hai: asal spread/fees lage to khaaskar scalp/tight-trail numbers girenge — user rule ke hisaab se kata nahi gaya.
- Final equity scaling-lot compounding se bada dikhta hai; worst month / maxDD / ruin-halve saath padho.
## Verdict (plain)

1. **Win rate kharida ja sakta hai, return nahi.** RR 0.25 par win 69-79% har family me, lekin expR har jagah negative (-0.007 se -0.135). RR ghataane se win badhta hai, expectancy aam taur par girti hai — frontier ka slope yahi hai.
2. **Sweet spot (win + return dono): London ORB.** RR1: win 51.7%, expR +0.028, avg month +1.77% (0.01 base), final $206 scaling, IS bhi positive (+0.039). Structure-next exit: win 55.4%, expR +0.022, +1.28%/mo. RR0.5: win 66.1%, expR +0.018, +1.10%/mo, sabse kam DD (-29%) — lekin IS expR negative tha (-0.018), isliye RR0.5 OOS-luck ho sakta hai; RR1/struct dono IS+OOS positive hain.
3. **Return-max ORB RR3 hai** (IS-best bhi yahi tha): win 43.5%, expR +0.084, +4.74%/mo base, 34.7% months >=+10%, final $836 scaling — lekin maxDD -61%, worst month -38% base. Ex-EURUSD bhi expR +0.069, final $274 — ek symbol par dependent nahi. Long +0.123R, short +0.042R; 2023 aur 2026 folds negative.
4. **M5 scalp return bada, win chhota:** RR5 win 18.5% expR +0.097 +15.9%/mo base; time-only-60min win 28.2% expR +0.098. Trail 0.5/0.5 win 60.3% expR +0.019 +2.89%/mo — sweet-spot candidate, lekin IS negative aur OOS sirf 2025-26, sabse kam reliable. Gold hata kar bhi expR +0.087-0.095 bachta hai.
5. **S/R bounce exit se nahi bachta:** har exit IS-negative, best OOS expR +0.026 (RR5, win 25%) aur scaling equity ruin. Entry hi kamzor hai.
6. **Donchian D1 expR sabse bada (+0.115 RR5) lekin $100/0.01 lot par ruin pakka:** avg risk $15.9/trade (gold/crypto D1 ATR), ruin12 97%. Ye sizing ka masla hai, exit ka nahi — 0.5% risk sizing par hi ye family chalegi, 0.01-lot floor par nahi.
7. **Partial+BE / trailing expectancy nahi badhate** (ORB partial ~ RR1 ke barabar, trail ATR se kam; scalp trail sirf win-rate deta hai). Time-exit scalp me kaam karta hai (60min cap ~ RR5 jitna expR, zyada win), ORB me time-cap expR ghataata hai.
8. Kuch proven nahi: 104 configs, best numbers selection-inflated; IS-best -> OOS har family me report me diya hai. Demo/paper only.
