# Track E — Real-trader intraday setup test (structure-based exits headline)

Demo/paper only. No guarantee. Charges/swap not calculated (user rule); spread sensitivity alag se diya hai.
Capital $100, 0.01 lot, long+short, 1 trade/day portfolio cap (sab symbols mila ke, din ka pehla signal),
same-day exit, flat 21:00 UTC, entries 07:00–19:59 UTC (London/NY).
Symbols: EURUSD, GBPUSD, AUDUSD, USDCAD, USDJPY, XAUUSD **spot** (futures nahi). Timeframes M15 + H1.
Data: ForexSB/Dukascopy primary (`~/workspace/forex-gold/forexsb/`) + `~/workspace/trading-platform/data/*_refresh_*.csv` gap merge.
M15: 2018-06/11 → 2026-12-11 (~8.5 saal); H1: 2010-02/11 → 2026-12-11 (~16.8 saal).

## Verdict pehle (plain)

1. **Monthly +10% reliably nahi aaya kisi bhi structure-based config me.** Sabse saaf headline config
   (M15 full setup, swing SL, next-level TP) me **0/98 months** +10% tak pahunche — kyunki swing SL ka
   median risk sirf ~$0.56 (M15) / ~$0.98 (H1) hai $100 par. 0.01 lot par structure risk itna chhota hai
   ki mahine me +$10 ke liye ~15-20 net R chahiye, jo 1 trade/day par nahi banta.
2. Monthly +10% wale months sirf un configs me dikhe jahan per-trade risk bada tha (fixed $5 SL reference,
   ya no-cap bade swing) — wahan 31-41% months >=+10% aaye, lekin max DD $116–$245 (capital se bada),
   worst month -$43 se -$104, aur 1-year halving probability 26-36%. Matlab +10% months kharide gaye
   ruin risk se, edge se nahi.
3. **Expectancy lagbhag zero ke aas-paas hai.** 576 configs me median expR setup-wise -0.025 se +0.002,
   sirf 33% configs full-period expR>0. Best numbers selection-inflated hain (576 correlated configs).
4. Exit style me **trailing stop sabse kam bura** raha (median expR +0.032 across configs),
   partial-book+breakeven sabse kharab (median -0.063 next-level version) — win rate badhta hai,
   expectancy girti hai. Ye pehle ke ladder result se consistent hai.
5. **Volume-decline filter gold par kaam hi nahi kar sakta:** XAUUSD tick volume CSV me constant hai
   (M15 par 15/bar, H1 par 60/bar — placeholder/capped). Full setup (vol+conf) me gold trades lagbhag
   zero hain (vol_ok rate 0.04%). Forex tick volume broker tick-count proxy hai, real volume nahi.

## Setup definitions (exact, no lookahead)

- **S/R zone:** fractal swing high/low (k=3 bars dono taraf), swing **3 bars baad confirm** hota hai,
  tabhi zone ban sakta hai. Zone = confirmed swings ka cluster (lookback M15 384 bars / H1 240 bars,
  tolerance 0.20×ATR14, kam se kam 2 swings cluster me). Touch: price zone me aaye, pichhla bar zone se
  bahar tha (first touch), aur pichhle 10 bars me price zone se >=1 ATR door tha (approach, range-on-zone nahi).
- **Volume decline:** approach ke last 3 bars ka avg tick volume < usse pehle 10 bars ke avg ka 0.90×.
- **Confirmation candle:** bullish/bearish engulfing, pin bar (wick >=2× body, close range ke top/bottom 40% me),
  ya zone pierce karke close wapas zone ke paar (reclaim). Entry **next bar open**.
- **SL (structure):** touch sequence ke last swing low/high ke paar + buffer (0.08×ATR, min gold $0.30 / forex 3 pips).
  Per-trade risk $ me stated hai (avg_risk column). Risk caps: `cap5` (>$5 skip), `cap10` (>$10 skip), `nocap`.
  Minimum risk $0.50 se kam wale micro-SL trades skip (noise). Median swing risk M15 $0.56, H1 $0.98;
  risk >$5 sirf 1.6% (M15) / 3.9% (H1) signals me, >$10 sirf 0.3% / 1.1% me — cap rarely bind karta hai.
- **TP headline (structure):** next opposite S/R zone. Agar next level 1R se paas hai to trade **skip**
  (RR>=1 rule) — ye **48.6%** base signals ko skip karta hai, kyunki next level/SL ratio ka median sirf 1.36 hai.
  `struct_next_any` variant bina skip ke leta hai (avg realized RR ~0.73-0.94, expectancy negative — chhota target/bada SL trap confirm).
- **Trailing:** +1R favorable extreme ke baad stop = max favorable − 1R, bar-close par update, intrabar check purane stop se.
  `trail_only` me koi fixed TP nahi, sirf trail + 21:00 time exit. `struct_next_trail` = next-level TP + trail dono.
- **Partial+BE:** +1R par 50% book, SL breakeven, baaki next level (`partial_BE_next`) ya trail (`partial_BE_trail`).
  Partial wale bar me TP touch ho to remainder continue (conservative), SL+partial same bar ho to SL-first.
- **Fixed reference only:** SL exactly $5 distance (gold $5, EUR/GBP/AUD 50 pips, USDCAD/USDJPY pip-value adjusted
  ~67/75 pips), TP $10/$15/$25 (RR 1:2/1:3/1:5). `struct_RR2/3/5` = swing SL + fixed RR multiple (secondary).
- **ICT variants:** (a) `a_sweep` zone pierce + reclaim close; (b) `b_fvg_mss` touch ke baad MSS
  (5-bar high/low break) phir FVG formation par entry next open (limit-entry simplification stated);
  (c) `c_ob_retest` displacement candle (body>=0.8 ATR, 5-bar break) se pehle ki opposite candle = order block,
  retest + confirmation close par entry. Mirror shorts sab me.
- **Intrabar ordering:** SL-first conservative (ek bar me SL+TP dono to SL). Gap-through-SL par exit stop price par
  capped hai (thoda optimistic). Time exit: 21:00 se pehle ke last bar ke close par.
- **Metrics:** win%, expectancy R aur $, $/day aur $/week (252/52 per year), monthly $ (= % on $100) distribution
  saare calendar months par (zero-trade month = 0), worst month, max DD $, Monte Carlo 1-year bootstrap
  (2000 paths, fixed $ per trade kyunki lot fixed hai) ruin (<=0) / halving (<=50) probability,
  IS (<2021) vs OOS (2021+) expectancy. Breakeven win rate: RR2 = 33.3%, RR3 = 25%, RR5 = 16.7% —
  lekin time-exit ki wajah se realized avg win/loss hi asal breakeven deta hai (realized_RR column).

## Ablation — har piece ka contribution (headline exit: swing SL + next-level TP, cap10)

| tf | setup | cap | exit | n | win | expR | total | usd_week | m_ge10 | m_pos | m_worst | maxdd | half1y | avg_risk | is_expR | oos_expR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M15 | d_base | cap10 | struct_next | 744 | 33.065 | -0.019 | 17.466 | 0.04 | 5.825 | 46.602 | -13.712 | 63.731 | 0.55 | 1.035 | 0.108 | -0.074 |
| M15 | e_base_vol | cap10 | struct_next | 675 | 36.444 | -0.011 | 3.447 | 0.008 | 0.0 | 45.918 | -7.328 | 45.564 | 0.0 | 0.731 | -0.199 | 0.045 |
| M15 | f_base_conf | cap10 | struct_next | 656 | 32.317 | -0.057 | -11.282 | -0.026 | 3.883 | 41.748 | -11.14 | 55.124 | 0.45 | 1.12 | -0.033 | -0.068 |
| M15 | full_vol_conf | cap10 | struct_next | 497 | 39.235 | 0.042 | 15.379 | 0.035 | 0.0 | 55.102 | -8.19 | 24.763 | 0.0 | 0.793 | -0.165 | 0.111 |
| M15 | full_goldvolwaived | cap10 | struct_next | 740 | 30.541 | -0.136 | -130.482 | -0.295 | 8.738 | 38.835 | -26.898 | 160.914 | 18.35 | 1.73 | -0.162 | -0.124 |
| M15 | a_sweep | cap10 | struct_next | 842 | 32.067 | -0.031 | 24.186 | 0.055 | 6.796 | 42.718 | -19.287 | 49.908 | 0.55 | 1.03 | 0.042 | -0.064 |
| M15 | b_fvg_mss | cap10 | struct_next | 280 | 36.071 | -0.117 | -33.629 | -0.076 | 2.941 | 38.235 | -13.578 | 70.473 | 0.05 | 1.735 | 0.024 | -0.169 |
| M15 | c_ob_retest | cap10 | struct_next | 356 | 37.921 | -0.018 | 35.741 | 0.081 | 2.913 | 46.602 | -13.596 | 55.669 | 0.05 | 1.397 | -0.326 | 0.081 |
| H1 | d_base | cap10 | struct_next | 2225 | 31.326 | 0.016 | -98.541 | -0.113 | 6.404 | 45.813 | -29.003 | 187.282 | 6.25 | 1.244 | 0.049 | -0.044 |
| H1 | e_base_vol | cap10 | struct_next | 1010 | 33.762 | -0.062 | -49.861 | -0.057 | 0.5 | 41.5 | -9.089 | 75.378 | 0.0 | 1.016 | -0.088 | -0.015 |
| H1 | f_base_conf | cap10 | struct_next | 1632 | 35.417 | -0.029 | -101.006 | -0.116 | 5.97 | 46.766 | -19.386 | 141.465 | 3.95 | 1.564 | -0.086 | 0.069 |
| H1 | full_vol_conf | cap10 | struct_next | 474 | 37.764 | -0.01 | -6.032 | -0.007 | 1.036 | 36.269 | -4.956 | 49.206 | 0.0 | 1.261 | -0.079 | 0.109 |
| H1 | full_goldvolwaived | cap10 | struct_next | 938 | 35.928 | -0.0 | -84.489 | -0.097 | 7.96 | 45.771 | -26.646 | 153.88 | 7.4 | 2.226 | -0.032 | 0.059 |
| H1 | a_sweep | cap10 | struct_next | 1894 | 32.049 | -0.027 | 24.695 | 0.028 | 8.955 | 43.284 | -19.061 | 142.799 | 2.9 | 1.277 | -0.085 | 0.075 |
| H1 | b_fvg_mss | cap10 | struct_next | 327 | 43.731 | -0.01 | -29.456 | -0.034 | 0.99 | 34.653 | -13.42 | 48.204 | 0.0 | 2.797 | 0.004 | -0.034 |
| H1 | c_ob_retest | cap10 | struct_next | 906 | 39.625 | -0.029 | 10.818 | 0.012 | 2.956 | 45.32 | -15.985 | 63.026 | 0.65 | 2.013 | -0.046 | 0.006 |

Padhna: M15 par full (vol+conf) base se behtar hai (expR +0.042 vs -0.019, OOS +0.111 vs -0.074) lekin
IS expR -0.165 hai — regime-dependent, proven nahi. H1 par koi piece consistently positive nahi.
Volume akela (e) aur confirmation akela (f) dono base se kharab ya barabar — contribution sirf combination
me dikhta hai aur wo bhi IS/OOS sign flip ke saath. Sweep (a) struct_next par negative; FVG (b) sabse kharab;
OB (c) M15 OOS +0.081 lekin IS -0.326. **Koi ICT piece akela edge nahi deta.**
Gold volume waived variant (`full_goldvolwaived`) M15 par bahut kharab (-0.136) — gold S/R bounce bina
volume filter ke paisa dubota hai; H1 par ~zero.

## Exit-style comparison (cap10, full / sweep / OB)

| tf | setup | cap | exit | n | win | expR | total | usd_week | m_ge10 | m_pos | m_worst | maxdd | half1y | avg_risk | is_expR | oos_expR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M15 | full_vol_conf | cap10 | struct_next | 497 | 39.235 | 0.042 | 15.379 | 0.035 | 0.0 | 55.102 | -8.19 | 24.763 | 0.0 | 0.793 | -0.165 | 0.111 |
| M15 | full_vol_conf | cap10 | struct_next_any | 1632 | 56.801 | -0.011 | -23.332 | -0.053 | 0.0 | 45.918 | -18.231 | 63.154 | 0.0 | 0.867 | -0.109 | 0.023 |
| M15 | full_vol_conf | cap10 | struct_next_trail | 497 | 50.704 | 0.007 | 6.99 | 0.016 | 0.0 | 55.102 | -5.704 | 12.749 | 0.0 | 0.793 | -0.088 | 0.039 |
| M15 | full_vol_conf | cap10 | trail_only | 1632 | 48.652 | 0.011 | -8.387 | -0.019 | 4.082 | 43.878 | -15.008 | 46.412 | 0.2 | 0.867 | -0.047 | 0.03 |
| M15 | full_vol_conf | cap10 | partial_BE_next | 497 | 50.704 | -0.006 | 0.535 | 0.001 | 0.0 | 47.959 | -5.258 | 18.722 | 0.0 | 0.793 | -0.139 | 0.039 |
| M15 | full_vol_conf | cap10 | partial_BE_trail | 1632 | 48.652 | -0.009 | -34.219 | -0.077 | 1.02 | 42.857 | -14.724 | 51.234 | 0.05 | 0.867 | -0.056 | 0.008 |
| M15 | full_vol_conf | cap10 | fixed_RR2 | 1632 | 48.652 | -0.008 | -66.224 | -0.15 | 19.388 | 45.918 | -30.376 | 173.448 | 29.0 | 5.0 | -0.04 | 0.003 |
| M15 | a_sweep | cap10 | struct_next | 842 | 32.067 | -0.031 | 24.186 | 0.055 | 6.796 | 42.718 | -19.287 | 49.908 | 0.55 | 1.03 | 0.042 | -0.064 |
| M15 | a_sweep | cap10 | struct_next_any | 2143 | 49.743 | -0.049 | -99.602 | -0.226 | 5.825 | 37.864 | -34.261 | 183.696 | 10.1 | 1.052 | -0.011 | -0.064 |
| M15 | a_sweep | cap10 | struct_next_trail | 842 | 47.387 | 0.004 | 40.488 | 0.092 | 4.854 | 47.573 | -14.566 | 36.297 | 0.05 | 1.03 | 0.047 | -0.015 |
| M15 | a_sweep | cap10 | trail_only | 2143 | 47.97 | 0.013 | 92.037 | 0.208 | 9.709 | 49.515 | -20.983 | 82.263 | 3.65 | 1.052 | 0.029 | 0.007 |
| M15 | a_sweep | cap10 | partial_BE_next | 842 | 47.387 | -0.075 | -32.334 | -0.073 | 1.942 | 42.718 | -14.566 | 64.339 | 0.1 | 1.03 | -0.02 | -0.1 |
| M15 | a_sweep | cap10 | partial_BE_trail | 2143 | 47.97 | -0.014 | 33.451 | 0.076 | 9.709 | 49.515 | -18.436 | 76.757 | 2.55 | 1.052 | 0.016 | -0.026 |
| M15 | a_sweep | cap10 | fixed_RR2 | 2143 | 44.424 | -0.036 | -381.651 | -0.864 | 23.301 | 39.806 | -54.216 | 412.431 | 67.35 | 5.0 | -0.026 | -0.04 |
| M15 | c_ob_retest | cap10 | struct_next | 356 | 37.921 | -0.018 | 35.741 | 0.081 | 2.913 | 46.602 | -13.596 | 55.669 | 0.05 | 1.397 | -0.326 | 0.081 |
| M15 | c_ob_retest | cap10 | struct_next_any | 2169 | 53.988 | -0.014 | -20.155 | -0.046 | 16.505 | 47.573 | -31.972 | 139.327 | 10.85 | 1.43 | -0.051 | 0.002 |
| M15 | c_ob_retest | cap10 | struct_next_trail | 356 | 47.753 | -0.024 | 13.149 | 0.03 | 2.913 | 48.544 | -11.944 | 50.349 | 0.05 | 1.397 | -0.325 | 0.073 |
| M15 | c_ob_retest | cap10 | trail_only | 2169 | 49.378 | 0.027 | 87.632 | 0.198 | 18.447 | 49.515 | -28.556 | 111.035 | 11.15 | 1.43 | 0.038 | 0.022 |
| M15 | c_ob_retest | cap10 | partial_BE_next | 356 | 47.753 | -0.062 | -6.07 | -0.014 | 2.913 | 46.602 | -12.004 | 51.818 | 0.05 | 1.397 | -0.323 | 0.023 |
| M15 | c_ob_retest | cap10 | partial_BE_trail | 2169 | 49.378 | 0.008 | 17.081 | 0.039 | 13.592 | 49.515 | -29.389 | 104.237 | 9.85 | 1.43 | 0.012 | 0.006 |
| M15 | c_ob_retest | cap10 | fixed_RR2 | 2169 | 48.271 | 0.035 | 380.685 | 0.862 | 35.922 | 60.194 | -43.095 | 116.214 | 25.85 | 5.0 | 0.034 | 0.036 |
| H1 | full_vol_conf | cap10 | struct_next | 474 | 37.764 | -0.01 | -6.032 | -0.007 | 1.036 | 36.269 | -4.956 | 49.206 | 0.0 | 1.261 | -0.079 | 0.109 |
| H1 | full_vol_conf | cap10 | struct_next_any | 1082 | 45.656 | -0.06 | -69.971 | -0.08 | 2.062 | 39.175 | -9.44 | 105.084 | 0.0 | 1.482 | -0.104 | 0.01 |
| H1 | full_vol_conf | cap10 | struct_next_trail | 474 | 48.312 | 0.005 | 0.777 | 0.001 | 0.518 | 42.487 | -4.669 | 32.669 | 0.0 | 1.261 | 0.01 | -0.005 |
| H1 | full_vol_conf | cap10 | trail_only | 1082 | 47.135 | 0.025 | 41.916 | 0.048 | 4.124 | 46.392 | -8.967 | 61.583 | 0.0 | 1.482 | 0.031 | 0.016 |
| H1 | full_vol_conf | cap10 | partial_BE_next | 474 | 48.312 | -0.03 | -23.878 | -0.027 | 0.0 | 41.969 | -4.669 | 41.283 | 0.0 | 1.261 | -0.052 | 0.006 |
| H1 | full_vol_conf | cap10 | partial_BE_trail | 1082 | 47.135 | -0.019 | -13.861 | -0.016 | 1.031 | 47.423 | -9.375 | 66.822 | 0.0 | 1.482 | -0.017 | -0.023 |
| H1 | full_vol_conf | cap10 | fixed_RR2 | 1082 | 47.689 | -0.004 | -19.348 | -0.022 | 12.371 | 47.938 | -25.274 | 125.872 | 8.1 | 5.0 | -0.017 | 0.017 |
| H1 | a_sweep | cap10 | struct_next | 1894 | 32.049 | -0.027 | 24.695 | 0.028 | 8.955 | 43.284 | -19.061 | 142.799 | 2.9 | 1.277 | -0.085 | 0.075 |
| H1 | a_sweep | cap10 | struct_next_any | 3424 | 39.632 | -0.062 | -221.114 | -0.253 | 10.396 | 41.584 | -21.805 | 306.831 | 17.7 | 1.496 | -0.101 | 0.007 |
| H1 | a_sweep | cap10 | struct_next_trail | 1894 | 45.143 | 0.015 | 110.243 | 0.126 | 8.458 | 49.751 | -15.838 | 79.188 | 0.35 | 1.277 | -0.028 | 0.091 |
| H1 | a_sweep | cap10 | trail_only | 3424 | 45.619 | 0.059 | 311.524 | 0.357 | 18.812 | 53.465 | -25.004 | 79.115 | 4.45 | 1.496 | 0.052 | 0.069 |
| H1 | a_sweep | cap10 | partial_BE_next | 1894 | 45.195 | -0.09 | -122.171 | -0.14 | 3.98 | 40.796 | -16.466 | 182.71 | 1.15 | 1.277 | -0.135 | -0.01 |
| H1 | a_sweep | cap10 | partial_BE_trail | 3424 | 45.648 | -0.016 | 22.728 | 0.026 | 13.861 | 49.01 | -25.452 | 92.939 | 6.5 | 1.496 | -0.029 | 0.008 |
| H1 | a_sweep | cap10 | fixed_RR2 | 3424 | 46.875 | -0.013 | -228.886 | -0.262 | 24.752 | 48.02 | -35.161 | 326.226 | 44.1 | 5.0 | -0.014 | -0.012 |
| H1 | c_ob_retest | cap10 | struct_next | 906 | 39.625 | -0.029 | 10.818 | 0.012 | 2.956 | 45.32 | -15.985 | 63.026 | 0.65 | 2.013 | -0.046 | 0.006 |
| H1 | c_ob_retest | cap10 | struct_next_any | 3953 | 48.647 | -0.043 | -126.418 | -0.145 | 18.227 | 39.901 | -31.96 | 192.41 | 29.2 | 2.57 | -0.042 | -0.047 |
| H1 | c_ob_retest | cap10 | struct_next_trail | 906 | 46.689 | 0.006 | 84.941 | 0.097 | 3.941 | 45.813 | -14.2 | 55.162 | 0.15 | 2.013 | -0.011 | 0.041 |
| H1 | c_ob_retest | cap10 | trail_only | 3953 | 47.179 | 0.009 | 124.308 | 0.142 | 21.675 | 46.305 | -39.478 | 191.125 | 24.6 | 2.57 | 0.002 | 0.022 |
| H1 | c_ob_retest | cap10 | partial_BE_next | 906 | 46.689 | -0.064 | -23.537 | -0.027 | 2.463 | 44.335 | -15.209 | 109.459 | 0.3 | 2.013 | -0.091 | -0.011 |
| H1 | c_ob_retest | cap10 | partial_BE_trail | 3953 | 47.179 | -0.021 | -87.953 | -0.101 | 18.719 | 46.798 | -37.602 | 244.61 | 26.55 | 2.57 | -0.034 | 0.002 |
| H1 | c_ob_retest | cap10 | fixed_RR2 | 3953 | 46.952 | 0.003 | 53.119 | 0.061 | 23.645 | 48.768 | -43.568 | 184.571 | 36.0 | 5.0 | -0.001 | 0.009 |

Trailing (`trail_only`, `struct_next_trail`) har setup me struct_next se behtar ya barabar expectancy deta hai
aur win rate ~46-51% tak le jata hai (avg win ~ avg loss, realized RR ~1.0-1.2). Partial+BE win rate badhata
hai lekin expectancy sabse zyada girata hai. Fixed $5 reference (fixed_RR2) full/sweep par negative hai —
50-pip SL intraday noise me fasta hai; sirf OB setup par positive dikha (neeche).

## Best configs (selection-inflated — 576 configs me se top, sach mat mano)

Top by OOS expectancy (n>=300):
| tf | setup | cap | exit | n | win | expR | total | usd_week | m_ge10 | m_pos | m_worst | maxdd | half1y | avg_risk | is_expR | oos_expR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | full_vol_conf | cap5 | struct_RR5 | 1063 | 31.232 | 0.035 | 101.48 | 0.116 | 6.186 | 42.268 | -11.679 | 57.411 | 0.05 | 1.387 | -0.054 | 0.177 |
| H1 | full_vol_conf | nocap | struct_RR5 | 1084 | 31.365 | 0.032 | 77.254 | 0.088 | 5.67 | 41.753 | -11.679 | 73.567 | 0.25 | 1.503 | -0.056 | 0.171 |
| H1 | full_vol_conf | cap10 | struct_RR5 | 1082 | 31.331 | 0.033 | 86.894 | 0.099 | 5.67 | 41.237 | -11.679 | 63.928 | 0.3 | 1.482 | -0.055 | 0.171 |
| H1 | full_goldvolwaived | cap5 | struct_RR5 | 1802 | 29.911 | 0.042 | 234.227 | 0.268 | 18.812 | 45.545 | -18.875 | 99.405 | 7.75 | 1.938 | 0.002 | 0.122 |
| H1 | full_vol_conf | cap5 | struct_next | 472 | 37.924 | -0.007 | 2.158 | 0.002 | 1.036 | 36.788 | -4.956 | 48.046 | 0.0 | 1.24 | -0.078 | 0.116 |
| H1 | full_goldvolwaived | cap5 | struct_next | 888 | 36.036 | 0.014 | 26.084 | 0.03 | 4.478 | 45.771 | -12.517 | 59.939 | 1.0 | 1.851 | -0.034 | 0.114 |
| H1 | full_vol_conf | cap5 | struct_RR3 | 1063 | 33.49 | 0.003 | 35.768 | 0.041 | 3.093 | 42.784 | -11.679 | 79.906 | 0.0 | 1.387 | -0.065 | 0.113 |
| M15 | full_vol_conf | nocap | struct_next | 497 | 39.235 | 0.042 | 15.379 | 0.035 | 0.0 | 55.102 | -8.19 | 24.763 | 0.0 | 0.793 | -0.165 | 0.111 |
| M15 | full_vol_conf | cap5 | struct_next | 497 | 39.235 | 0.042 | 15.379 | 0.035 | 0.0 | 55.102 | -8.19 | 24.763 | 0.0 | 0.793 | -0.165 | 0.111 |
| M15 | full_vol_conf | cap10 | struct_next | 497 | 39.235 | 0.042 | 15.379 | 0.035 | 0.0 | 55.102 | -8.19 | 24.763 | 0.0 | 0.793 | -0.165 | 0.111 |

Top by total $ (n>=300):
| tf | setup | cap | exit | n | win | expR | total | usd_week | m_ge10 | m_pos | m_worst | maxdd | half1y | avg_risk | is_expR | oos_expR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | full_goldvolwaived | nocap | trail_only | 2051 | 48.123 | 0.062 | 532.601 | 0.61 | 23.267 | 51.98 | -101.378 | 244.497 | 21.35 | 3.224 | 0.087 | 0.019 |
| M15 | c_ob_retest | nocap | struct_RR5 | 2170 | 25.438 | 0.056 | 531.497 | 1.203 | 31.068 | 47.573 | -103.503 | 211.989 | 35.65 | 1.678 | -0.016 | 0.086 |
| M15 | c_ob_retest | cap10 | fixed_RR5 | 2169 | 47.072 | 0.039 | 422.671 | 0.957 | 40.777 | 57.282 | -44.3 | 139.948 | 30.35 | 5.0 | 0.042 | 0.038 |
| M15 | c_ob_retest | cap10 | fixed_RR3 | 2169 | 47.395 | 0.038 | 406.858 | 0.921 | 35.922 | 59.223 | -44.3 | 133.347 | 28.25 | 5.0 | 0.042 | 0.036 |
| M15 | c_ob_retest | cap5 | fixed_RR5 | 2169 | 47.533 | 0.037 | 405.206 | 0.918 | 37.864 | 56.311 | -44.3 | 171.262 | 29.2 | 5.0 | 0.043 | 0.035 |
| H1 | a_sweep | nocap | trail_only | 3441 | 45.713 | 0.06 | 395.278 | 0.453 | 22.277 | 53.96 | -87.06 | 198.956 | 12.45 | 1.662 | 0.054 | 0.07 |
| M15 | c_ob_retest | cap10 | fixed_RR2 | 2169 | 48.271 | 0.035 | 380.685 | 0.862 | 35.922 | 60.194 | -43.095 | 116.214 | 25.85 | 5.0 | 0.034 | 0.036 |
| M15 | c_ob_retest | nocap | fixed_RR3 | 2170 | 47.005 | 0.035 | 379.549 | 0.859 | 35.922 | 59.223 | -44.3 | 138.278 | 29.85 | 5.0 | 0.038 | 0.034 |
| M15 | c_ob_retest | nocap | fixed_RR2 | 2170 | 48.065 | 0.035 | 376.356 | 0.852 | 37.864 | 60.194 | -43.095 | 119.781 | 25.65 | 5.0 | 0.029 | 0.037 |
| M15 | c_ob_retest | nocap | fixed_RR5 | 2170 | 46.544 | 0.035 | 374.819 | 0.849 | 40.777 | 57.282 | -44.3 | 144.879 | 32.95 | 5.0 | 0.037 | 0.033 |

### Teen candidates detail se

**1. Headline structure config — M15 full_vol_conf, cap10, struct_next:** n=497, win 39.2%, expR +0.042,
total +$15.38 / 8.5 saal ($0.035/week), avg risk $0.79, monthly >=+10%: **0/98 months**, positive months 55.1%,
worst month -$8.19, max DD $24.76, halving prob 0%. IS expR -0.165, OOS +0.111. Gold trades ~zero (volume data).
Spread sensitivity: $0.10/trade cost hi total ko -$34 kar deta hai. Ye "safe lekin bekaar" config hai —
risk itna chhota ki monthly 10% mathematically door hai.

**2. Best structure-exit candidate — H1 a_sweep, cap5, trail_only:** n=3389, win 45.7%, expR +0.065,
total +$329 / 16.8 saal ($0.38/week), avg risk $1.37, monthly >=+10%: 34/202 (16.8%), positive 57.9%,
worst month -$24.11, max DD $52.06, halving 1.8%, ruin 0%. OOS expR +0.079. Per-symbol: gold sabse bada
contributor (+$189, expR +0.23, avg risk $2.17), forex mila ke +$121 (own 1/day par expR +0.036).
Gold-only (own 1/day): n=933, expR +0.154, +$267, m>=10% 15.5%, worst -$18.21, DD $54.78.
Lekin $0.10/trade spread cost total ko ~$0 kar deta hai (-$9.58) — edge spread ke barabar hai.
Yearly: 2012/2015/2020/2023/2025 bade saal, beech me flat/negative saal bhi. Demo/paper candidate se aage nahi.

**3. Fixed reference jo sabse achha dikha — M15 c_ob_retest, cap10, fixed_RR2 ($5 SL / $10 TP):**
n=2169, win 48.3% (breakeven 33.3% se upar, lekin 69% exits TIME par hain, TP sirf 6.8%),
expR +0.035, total +$381, $0.86/week, monthly >=+10%: 37/103 (35.9%), positive 60.2%, worst month -$43.10,
max DD $116.21, halving 25.9%, ruin 3.8%. Profit 2024-25 me concentrated (+$233 of +$381);
gold-only version negative hai (-$210), pooled me gold +$177 — 1/day selection ka artifact/regime.
$0.20/trade cost par total negative. **Monthly 10% yahan aata hai, lekin $100 account par DD capital se
bada hai — asal me account pehle khatam hota.**

No-cap OB struct_RR5 total +$531 dikhata hai lekin worst month -$103.50, DD $211.99, halving 35.7% —
bade gold swings (avg gold risk $4.08, kuch trades >>$10) ka khel hai, 2025 akela +$231.

## Monthly 10% ka seedha jawab

- Structure risk (median $0.56-$0.98/trade, 1 trade/day): +10% month **0-17% months** me, config par depend.
  Sabse saaf headline config me 0%. Best trail candidate me 16.8% months, median month sirf +$1.11.
- Fixed $5 risk reference: 36-41% months >=+10%, lekin worst month -43% aur halving chance ~26-30%/saal.
- Matlab: 0.01 lot + $100 par ya to risk itna chhota hai ki 10% month banta nahi, ya risk itna bada hai
  ki account survive nahi karta. Beech ka koi config is test me nahi mila jo dono kare.

## Limitations

- Tick volume broker proxy hai; gold ka constant/placeholder hai — volume filter gold par meaningless.
- S/R zone definition ek specific choice hai (fractal k=3, cluster>=2, tol 0.2 ATR); doosri definition
  numbers badlegi, lekin 576 configs ka overall pattern (median ~zero) definition se bada hai.
- FVG entry market-next-open hai, limit-at-FVG nahi. OB standalone hai (support confluence nahi manga).
- 1 trade/day = din ka pehla signal (London open bias). Per-symbol 1/day alag hoga.
- SL-first conservative hai; gap-through-SL optimistic capped hai. Spread/swap/slippage included nahi
  (sensitivity upar: $0.10-0.20/trade hi zyadatar edge kha jata hai).
- 576 correlated configs — top rows selection-inflated hain, OOS bhi selection ke baad ka hai.

## Files

- `configs.csv` — saare 576 configs, saare metrics
- `ablation_struct_next_cap10.csv`, `exit_compare_cap10.csv`
- `signals.csv` — saare raw signals (139k) vol/conf attributes ke saath
- `trades_*.csv`, `monthly_*.csv` — 5 candidate configs ke trades + monthly PnL
- `trackE_engine.py` (signal generation), `trackE_analysis.py` (exits+metrics), `trackE_detail.py`, `make_report.py`
