# Track D — Intraday micro-account deep test ($100, 0.01 lot)

**Verdict plainly: $1/day ($5–6/week) intraday par NAHI mila — best tradable
combined config OOS sirf $0.187/day hai, aur wo bhi IS-negative
aur selection-biased hai. Sabse credible (IS+OOS dono positive) combined config
$0.181/day OOS / $0.254/day IS hai —
target ka ~1/5. Median config paisa dubota hai. Demo/paper only, kuch proven nahi.**

## Frame & conventions (exact)

- $100 capital, fixed 0.01 lot, INTRADAY only, same-day exit, flat by 21:00 UTC
  (exit at close of last bar starting <21:00), ~1 trade/day target frame.
- Charges/swap NOT calculated (user rule). RR >= 1 always. Long+short.
  No martingale/grid/averaging-down. Paper tracker / meta-shadow untouched.
- Symbols: EURUSD USDJPY GBPUSD AUDUSD USDCAD XAUUSD **spot** (canonical loader
  `research/engine.py:load_canonical`). M15 from 2019-01-01 (data 2018-11+),
  H1 families from 2011-01-01 (data 2010-11+). End 2026-12-09 (last full day).
- IS <= 2020-12-31 (M15 IS = 2019–2020 only, ~2y — weak; H1 IS = 2011–2020;
  `is1920_avg_day` column in CSV for like-for-like), OOS 2021-01-01→2026-12-09
  (1,545 trading days), yearly OOS in CSV (`y2021..y2026_avg_day`, 2026 partial).
- Signal on completed bar, entry next bar open. Stop-entry variants labelled
  `stopentry`: fill at breakout level, or at bar open if it opens beyond the
  level (gap); entry-bar extremes counted conservatively (both-hit = SL).
- SL/TP intrabar both-hit = SL first. Gap through SL/TP fills at bar open.
- $ P&L 0.01 lot: EUR/GBP/AUD $0.10/pip; USDJPY 10/price $/pip; USDCAD
  0.1/price $/pip (conversion at entry price); gold $1 per $1 move (1 oz).
- Baseline max 1 trade/day/symbol (first signal, non-overlapping).
- Denominator for avg $/day = **all trading days** in period (Mon–Fri dates with
  enough bars; per-symbol for symbol rows, union for combined), including
  no-trade days. Weeks = ISO weeks with >=3 trading days.
- Equity = $100 + cumulative realised P&L at fixed 0.01 lot (can go negative in
  the table = account would have been stopped/ruined in reality; margin not modelled).
  Max DD $ = peak-to-trough of daily realised equity. OOS equity restarts at $100
  on 2021-01-01; IS equity restarts at $100 at IS start.

## Volume / VWAP reliability

Forex volume is tick-count-like (median M15 ~1.0–1.9k, but extreme outliers,
e.g. USDJPY max 16.1M) — usable only as a capped weight (capped at 50,000/bar here).
**Gold volume is constant ~15 per M15 bar / ~60 per H1 bar (a minutes counter,
not volume)** — gold "VWAP" here is effectively TWAP. Session VWAP from 07:00 UTC,
typical price, capped tick volume. VWAP families were mediocre anyway (below).

## Grid (documented)

101 parameter configs × symbols = **561 symbol evaluations** + 92 configs × 4
combined variants = 368 combined evaluations (929 rows in `all_configs.csv`).
SL modes: `fixed20/30/50` = 20/30/50 pips forex, $2/$3/$5 gold;
`opp_cap5` = opposite range edge, capped $5, floor $0.80;
`struct_cap5` = beyond pullback/retest structure, capped $5, floor $0.80;
`atr1.5/atr2` = 1.5×/2× ATR14 of signal bar, clipped $0.50–$6.
RR in {1, 1.5, 2, 3} (1.5/3 only on selected structure configs).
Range-width filters: narrow = Asian/London width <=30 pips forex / <=$6 gold;
wide = >=50 pips / >=$10 gold.

1. **Asian range** 00:00–07:00 UTC, breakout close 07:00–10:00:
   filter{none,narrow,wide} × SL{opp_cap5,fixed30,atr1.5} × RR{1,2} (18)
   + RR{1.5,3} none/opp_cap5 + stop-entry SL{opp_cap5,fixed30} × RR{1,2} (4).
2. **London range** 07:00–12:00, breakout 12:00–16:00:
   filter{none,narrow,wide} × SL{opp_cap5,fixed30} × RR{1,2} (12) + RR{1.5,3}.
3. **Opening range** first H1: OR07 range 07:00–08:00 break 08:00–12:00;
   OR12 range 12:00–13:00 break 13:00–17:00; each SL{opp_cap5,fixed30} × RR{1,2}.
4. **VWAP** reclaim (cross back through session VWAP + EMA20/50 trend) and
   VWAP pullback/rejection, 08:00–16:00: SL{struct_cap5,fixed30,atr1.5} × RR{1,2} each.
5. **EMA20/50 trend pullback** M15 and H1, 07:00–17:00: SL{struct_cap5,fixed30} × RR{1,2}.
6. **Donchian intraday** M15/H1 × N{10,20} close-breakout 07:00–17:00:
   fixed30 × RR{1,2} all; + atr2 × RR{1,2} for M15.
7. **Prev-day high/low breakout** close 07:00–17:00 (prev full trading day):
   SL{fixed20,fixed30,fixed50} × RR{1,2} + stop-entry fixed30 × RR{1,2}.
8. **Gold NY momentum**: 07:00→12:00 move >= $3/$6 enter 12:00 in direction;
   12:00–13:00 range (min width $2/$4) break 13:00–16:00; fixed30 ($3) × RR{1,2}
   (+ one fixed50 RR2). Gold only.
9. **S/R breakout-retest**: prev-day H/L + Asian H/L levels, break then retest
   within 8 M15 bars with rejection close: SL{struct_cap5,fixed30} × RR{1,2}
   + struct RR{1.5,3}.

Rule variants (top-10 combined configs + 8 pre-chosen family representatives,
`rule_variants.csv`): max1/day/symbol pooled, max2/day/symbol pooled,
max2 + stop-day (+$2 / −$3) pooled, combined first-chronological 1/day,
combined first-2/day, combined strongest-signal/ATR 1/day (**oracle timing
upper bound — strongest of the day is only known after the fact, not directly
tradable**), combined all-symbols (<=6/day reference).

## Headline numbers (OOS 2021+, ranked by avg $/day)

### Combined first-chronological 1 trade/day across 6 symbols (the ~1/day frame)

| config | IS $/d | OOS $/d | tr/d | win% | exp $/tr | avg win/loss $ | OOS $/wk avg/med | %d>=+$1 | %d>0 | %wk>=$5 | worst d/wk $ | final eq $ | min eq $ | maxDD $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `7_prevday|none|fixed50|RR2` | -0.038 | 0.187 | 0.99 | 46.6 | 0.189 | 4.07/-3.21 | 0.93/0.00 | 36.7 | 46.0 | 31.3 | -5.00/-23.40 | 389 | 94 | -117 |
| `3_opening_range_or07|none|fixed30|RR2` | 0.254 | 0.181 | 1.00 | 43.5 | 0.181 | 3.49/-2.37 | 0.90/0.27 | 36.5 | 43.4 | 28.1 | -3.00/-15.00 | 379 | 92 | -98 |
| `9_sr_retest|none|fixed30|RR1` | -0.036 | 0.120 | 1.00 | 52.9 | 0.120 | 2.38/-2.42 | 0.60/0.92 | 47.1 | 52.8 | 21.3 | -3.00/-14.28 | 285 | 46 | -75 |
| `3_opening_range_or07|none|fixed30|RR1` | 0.179 | 0.110 | 1.00 | 51.9 | 0.110 | 2.44/-2.41 | 0.55/1.38 | 47.4 | 51.8 | 24.2 | -3.00/-15.00 | 269 | 88 | -74 |
| `3_opening_range_or07|none|opp_cap5|RR2` | 0.187 | 0.098 | 1.00 | 39.0 | 0.098 | 3.90/-2.33 | 0.49/-0.20 | 34.7 | 38.9 | 28.1 | -5.00/-15.62 | 251 | 61 | -93 |
| `9_sr_retest|none|fixed30|RR2` | -0.097 | 0.083 | 1.00 | 43.8 | 0.083 | 3.27/-2.41 | 0.41/0.28 | 35.0 | 43.8 | 24.5 | -3.00/-15.00 | 228 | -10 | -161 |
| `1_asian_range|wide|opp_cap5|RR2` | -0.101 | 0.083 | 0.55 | 42.8 | 0.152 | 6.01/-4.23 | 0.41/0.00 | 20.8 | 23.4 | 30.0 | -5.00/-25.00 | 228 | 100 | -86 |
| `5_ema_m15|none|fixed30|RR2` | 0.251 | 0.072 | 1.00 | 41.0 | 0.072 | 3.54/-2.35 | 0.36/-0.13 | 34.5 | 41.0 | 23.2 | -3.00/-15.00 | 212 | 68 | -118 |
| `1_asian_range|none|opp_cap5|RR1.5` | 0.141 | 0.068 | 0.99 | 45.8 | 0.068 | 3.53/-2.86 | 0.34/0.10 | 38.4 | 45.2 | 28.1 | -5.00/-23.38 | 204 | -4 | -149 |
| `1_asian_range|wide|opp_cap5|RR1` | 0.143 | 0.063 | 0.55 | 51.9 | 0.116 | 4.12/-4.20 | 0.32/0.00 | 26.1 | 28.4 | 28.1 | -5.00/-25.00 | 198 | 64 | -95 |
| `1_asian_range|wide|atr1.5|RR1` | -0.087 | 0.049 | 0.55 | 51.9 | 0.089 | 2.82/-2.85 | 0.24/0.03 | 26.1 | 28.4 | 14.8 | -6.00/-18.86 | 175 | 67 | -60 |
| `1_asian_range|none|atr1.5|RR2` | 0.014 | 0.047 | 0.99 | 33.0 | 0.048 | 2.73/-1.28 | 0.23/-0.74 | 32.4 | 32.6 | 15.5 | -6.00/-15.37 | 173 | 22 | -110 |

### Best per-symbol rows (max 1/day in that symbol)

| sym | config | IS $/d | OOS $/d | tr/d | win% | exp $/tr | OOS $/wk | %wk>=$5 | worst d/wk $ | final/min eq $ | maxDD $ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| XAUUSD | `2_london_range|none|opp_cap5|RR3` | 0.056 | 0.280 | 0.88 | 33.2 | 0.319 | 1.38 | 38.7 | -5.00/-25.00 | 529/15 | -137 |
| USDJPY | `1_asian_range_stopentry|none|opp_cap5|RR2` | 0.164 | 0.238 | 0.72 | 49.1 | 0.332 | 1.18 | 23.9 | -5.00/-17.81 | 467/98 | -39 |
| USDJPY | `1_asian_range|none|opp_cap5|RR3` | 0.147 | 0.188 | 0.59 | 50.3 | 0.318 | 0.94 | 21.9 | -5.00/-16.14 | 391/98 | -62 |
| EURUSD | `6_don_m15_20|none|fixed30|RR2` | -0.158 | 0.182 | 0.99 | 46.8 | 0.183 | 0.91 | 26.1 | -3.00/-15.00 | 381/87 | -67 |
| USDJPY | `3_opening_range_or07|none|fixed30|RR2` | -0.027 | 0.177 | 0.91 | 44.7 | 0.194 | 0.88 | 22.3 | -2.92/-11.30 | 373/86 | -47 |
| USDJPY | `7_prevday|none|fixed50|RR2` | 0.102 | 0.173 | 0.71 | 51.0 | 0.244 | 0.86 | 23.5 | -4.73/-15.24 | 368/93 | -64 |
| EURUSD | `1_asian_range|none|opp_cap5|RR3` | 0.113 | 0.172 | 0.79 | 44.6 | 0.219 | 0.86 | 21.6 | -5.00/-18.24 | 365/91 | -64 |
| USDJPY | `3_opening_range_or07|none|opp_cap5|RR2` | 0.010 | 0.167 | 0.91 | 43.4 | 0.183 | 0.83 | 18.4 | -5.00/-17.38 | 358/98 | -49 |
| USDJPY | `1_asian_range|none|opp_cap5|RR2` | 0.118 | 0.157 | 0.59 | 50.5 | 0.264 | 0.78 | 21.3 | -5.00/-16.14 | 342/89 | -58 |
| EURUSD | `1_asian_range|none|opp_cap5|RR2` | 0.078 | 0.156 | 0.79 | 45.5 | 0.199 | 0.78 | 21.0 | -5.00/-14.72 | 341/91 | -65 |
| USDJPY | `1_asian_range|wide|opp_cap5|RR2` | 0.062 | 0.154 | 0.28 | 53.9 | 0.556 | 0.77 | 14.5 | -5.00/-13.44 | 338/98 | -45 |
| EURUSD | `1_asian_range_stopentry|none|opp_cap5|RR2` | 0.065 | 0.151 | 0.90 | 43.2 | 0.168 | 0.75 | 21.6 | -5.00/-15.88 | 333/94 | -62 |

### IS+OOS both positive — most credible subset

Combined (13 of 92 configs IS+OOS positive; ranked by min(IS,OOS)):

| config | IS $/d | OOS $/d | tr/d | win% | OOS $/wk | %wk>=$5 | maxDD $ | min eq $ |
|---|---|---|---|---|---|---|---|---|
| `3_opening_range_or07|none|fixed30|RR2` | 0.254 | 0.181 | 1.00 | 43.5 | 0.90 | 28.1 | -98 | 92 |
| `3_opening_range_or07|none|fixed30|RR1` | 0.179 | 0.110 | 1.00 | 51.9 | 0.55 | 24.2 | -74 | 88 |
| `3_opening_range_or07|none|opp_cap5|RR2` | 0.187 | 0.098 | 1.00 | 39.0 | 0.49 | 28.1 | -93 | 61 |
| `5_ema_m15|none|fixed30|RR2` | 0.251 | 0.072 | 1.00 | 41.0 | 0.36 | 23.2 | -118 | 68 |
| `1_asian_range|none|opp_cap5|RR1.5` | 0.141 | 0.068 | 0.99 | 45.8 | 0.34 | 28.1 | -149 | -4 |
| `1_asian_range|wide|opp_cap5|RR1` | 0.143 | 0.063 | 0.55 | 51.9 | 0.32 | 28.1 | -95 | 64 |
| `5_ema_m15|none|fixed30|RR1` | 0.221 | 0.044 | 1.00 | 50.3 | 0.22 | 21.3 | -118 | 74 |
| `3_opening_range_or07|none|opp_cap5|RR1` | 0.207 | 0.036 | 1.00 | 50.3 | 0.18 | 23.2 | -94 | 68 |

Per-symbol (144 of 561 rows IS+OOS positive):

| sym | config | IS $/d | OOS $/d | tr/d | win% | maxDD $ |
|---|---|---|---|---|---|---|
| USDJPY | `1_asian_range_stopentry|none|opp_cap5|RR2` | 0.164 | 0.238 | 0.72 | 49.1 | -39 |
| USDJPY | `1_asian_range|none|opp_cap5|RR3` | 0.147 | 0.188 | 0.59 | 50.3 | -62 |
| GBPUSD | `1_asian_range|none|opp_cap5|RR3` | 0.326 | 0.139 | 0.82 | 42.7 | -78 |
| GBPUSD | `1_asian_range_stopentry|none|opp_cap5|RR2` | 0.289 | 0.128 | 0.92 | 42.5 | -84 |
| USDJPY | `1_asian_range|none|opp_cap5|RR2` | 0.118 | 0.157 | 0.59 | 50.5 | -58 |
| EURUSD | `1_asian_range|none|opp_cap5|RR3` | 0.113 | 0.172 | 0.79 | 44.6 | -64 |
| USDJPY | `1_asian_range|none|opp_cap5|RR1.5` | 0.104 | 0.148 | 0.59 | 51.3 | -60 |
| USDJPY | `7_prevday|none|fixed50|RR2` | 0.102 | 0.173 | 0.71 | 51.0 | -64 |

## Yearly OOS avg $/day (top combined + top symbol)

| scope/sym | config | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| combined_first1 | `7_prevday|none|fixed50|RR2` | 0.18 | 0.26 | 0.41 | -0.16 | 0.61 | -0.20 |
| combined_first1 | `3_opening_range_or07|none|fixed30|RR2` | 0.33 | 0.35 | -0.12 | 0.35 | 0.30 | -0.14 |
| combined_first1 | `9_sr_retest|none|fixed30|RR1` | -0.20 | 0.20 | -0.07 | 0.12 | 0.40 | 0.28 |
| combined_first1 | `3_opening_range_or07|none|fixed30|RR1` | 0.17 | 0.17 | -0.05 | 0.26 | 0.23 | -0.14 |
| combined_first1 | `3_opening_range_or07|none|opp_cap5|RR2` | 0.03 | 0.63 | -0.25 | 0.22 | 0.14 | -0.21 |
| XAUUSD | `2_london_range|none|opp_cap5|RR3` | -0.04 | 0.31 | -0.00 | 0.21 | 1.33 | -0.16 |
| USDJPY | `1_asian_range_stopentry|none|opp_cap5|RR2` | 0.01 | 0.55 | 0.24 | 0.30 | 0.14 | 0.17 |
| USDJPY | `1_asian_range|none|opp_cap5|RR3` | 0.03 | 0.47 | 0.05 | 0.38 | 0.15 | 0.04 |

2026 is partial (to 9 Dec) and is negative for most top combined configs —
recent regime is worse, not better.

## Family & symbol summary (OOS avg $/day)

Combined-first1 by family (median is the honest centre; max is selection-biased):

| family | configs | median | max |
|---|---|---|---|
| 3_opening_range_or07 | 4 | 0.104 | 0.181 |
| 5_ema_m15 | 4 | 0.017 | 0.072 |
| 9_sr_retest | 6 | -0.006 | 0.120 |
| 1_asian_range | 20 | -0.014 | 0.083 |
| 6_don_m15_10 | 4 | -0.036 | -0.007 |
| 7_prevday | 6 | -0.036 | 0.187 |
| 6_don_m15_20 | 4 | -0.040 | 0.000 |
| 4_vwap_reclaim | 6 | -0.050 | -0.021 |
| 2_london_range | 14 | -0.052 | 0.015 |
| 4_vwap_pullback | 6 | -0.054 | -0.011 |
| 6_don_h1_20 | 2 | -0.073 | -0.059 |
| 1_asian_range_stopentry | 4 | -0.079 | -0.038 |
| 6_don_h1_10 | 2 | -0.088 | -0.077 |
| 5_ema_h1 | 4 | -0.105 | -0.063 |
| 3_opening_range_or12 | 4 | -0.152 | -0.106 |
| 7_prevday_stopentry | 2 | -0.156 | -0.121 |

Per-symbol rows:

| symbol | rows | median | max | % rows OOS>0 |
|---|---|---|---|---|
| AUDUSD | 92 | -0.023 | 0.019 | 22% |
| EURUSD | 92 | 0.015 | 0.182 | 62% |
| GBPUSD | 92 | -0.009 | 0.139 | 43% |
| USDCAD | 92 | -0.018 | 0.106 | 32% |
| USDJPY | 92 | 0.041 | 0.238 | 88% |
| XAUUSD | 101 | -0.182 | 0.280 | 8% |

- **USDJPY** is the only broadly positive symbol (88% of configs OOS>0) — that is
  largely yen-downtrend/breakout regime beta 2021+, not proof of a universal edge.
  EURUSD median slightly positive; AUDUSD/USDCAD/GBPUSD medians negative.
- **Gold intraday at fixed $2–5 SL is mostly a bleed** (median −$0.18/day, only
  8% of rows OOS>0): $3 SL is tiny vs 2025–26 gold M15 volatility, so trades get
  stopped by noise. The one big gold row (London-range opp_cap5 RR3, $0.28/day)
  is driven by 2025 (+$1.33/day that year; 2021/2023/2026 ~flat/negative) with
  maxDD −$137 and min equity $15 — regime luck, not a $100-account strategy.
- **Gold NY momentum (family 8) failed outright**: all 9 configs OOS negative
  (best -0.088/day, worst -0.524/day).
- OR12 (NY opening range) and prev-day stop-entry are systematically negative
  combined. OR07 (London opening range) is the only family with positive median
  combined. VWAP/EMA-H1/Donchian-H1 medians negative.

## Rule variants (OOS avg $/day, top-10 combined configs)

| config | combined_all | combined_first1 | combined_first2 | combined_strongest_oracle | max1_per_symbol_pooled | max2_per_symbol_pooled | max2_stopday_+2/-3_pooled |
|---|---|---|---|---|---|---|---|
| `1_asian_range|none|opp_cap5|RR1.5` | 0.175 | 0.068 | -0.006 | 0.021 | 0.175 | 0.175 | 0.175 |
| `1_asian_range|wide|opp_cap5|RR1` | 0.032 | 0.063 | 0.068 | -0.034 | 0.032 | 0.032 | 0.032 |
| `1_asian_range|wide|opp_cap5|RR2` | 0.095 | 0.083 | 0.133 | 0.011 | 0.095 | 0.095 | 0.095 |
| `3_opening_range_or07|none|fixed30|RR1` | -0.149 | 0.110 | 0.074 | -0.077 | -0.149 | -0.149 | -0.149 |
| `3_opening_range_or07|none|fixed30|RR2` | 0.018 | 0.181 | 0.186 | -0.043 | 0.018 | 0.018 | 0.018 |
| `3_opening_range_or07|none|opp_cap5|RR2` | -0.207 | 0.098 | 0.081 | -0.081 | -0.207 | -0.207 | -0.207 |
| `5_ema_m15|none|fixed30|RR2` | -0.176 | 0.072 | -0.071 | -0.097 | -0.176 | -0.038 | -0.135 |
| `7_prevday|none|fixed50|RR2` | -0.199 | 0.187 | 0.215 | 0.032 | -0.199 | -0.199 | -0.199 |
| `9_sr_retest|none|fixed30|RR1` | -0.019 | 0.120 | 0.098 | -0.067 | -0.019 | -0.019 | -0.019 |
| `9_sr_retest|none|fixed30|RR2` | 0.025 | 0.083 | 0.088 | -0.052 | 0.025 | 0.025 | 0.025 |

Trades/day for the same (pooled variants trade every symbol — not the 1/day frame):

| config | combined_all | combined_first1 | combined_first2 | combined_strongest_oracle | max1_per_symbol_pooled | max2_per_symbol_pooled | max2_stopday_+2/-3_pooled |
|---|---|---|---|---|---|---|---|
| `1_asian_range|none|opp_cap5|RR1.5` | 4.102 | 0.988 | 1.937 | 0.988 | 4.102 | 4.102 | 4.102 |
| `1_asian_range|wide|opp_cap5|RR1` | 0.835 | 0.548 | 0.740 | 0.548 | 0.835 | 0.835 | 0.835 |
| `1_asian_range|wide|opp_cap5|RR2` | 0.835 | 0.548 | 0.740 | 0.548 | 0.835 | 0.835 | 0.835 |
| `3_opening_range_or07|none|fixed30|RR1` | 5.627 | 0.998 | 1.995 | 0.998 | 5.627 | 5.627 | 5.627 |
| `3_opening_range_or07|none|fixed30|RR2` | 5.627 | 0.998 | 1.995 | 0.998 | 5.627 | 5.627 | 5.627 |
| `3_opening_range_or07|none|opp_cap5|RR2` | 5.627 | 0.998 | 1.995 | 0.998 | 5.627 | 5.627 | 5.627 |
| `5_ema_m15|none|fixed30|RR2` | 5.745 | 0.999 | 1.998 | 0.999 | 5.745 | 7.625 | 6.166 |
| `7_prevday|none|fixed50|RR2` | 4.361 | 0.986 | 1.922 | 0.986 | 4.361 | 4.361 | 4.361 |
| `9_sr_retest|none|fixed30|RR1` | 5.150 | 0.998 | 1.995 | 0.998 | 5.150 | 5.150 | 5.150 |
| `9_sr_retest|none|fixed30|RR2` | 5.150 | 0.998 | 1.995 | 0.998 | 5.150 | 5.150 | 5.150 |

- Taking **all 6 symbols** (pooled max1) is usually much worse than first-1/day:
  the first-chronological filter is doing real work (earliest breakout of the day
  across symbols), but it was also selected ex-post among variants — treat as
  hypothesis, not proof. Strongest/ATR oracle selection is worse than first-1
  (and not tradable as defined). Combined first-2/day slightly raises $/day for
  the top config ($0.215/day max)
  at ~2 trades/day and roughly double the drawdown.
- Max2/day/symbol and stop-day +$2/−$3 barely matter for range families (only
  1 signal/day/symbol exists); for EMA-M15 max2 improves pooled −0.18→−0.04/day
  and stop-day gives part of it back (−0.14). No rule variant gets near $1/day.

## Ruin / drawdown reality on $100

- Symbol rows OOS: 36% end below $50,
  52% dip below $50 at some point (starting $100 in 2021).
- Combined-first1: 58% end below $50,
  84% dip below $50. Median combined config
  -0.040/day; only 22/92 OOS positive.
- Even the top combined configs have maxDD −$74 to −$161 on a $100 account
  (SL $3–5/trade = 3–5% risk/trade). They survived OOS only because early gains
  built a buffer (min equity still ~$88–94 for the top two). Starting at a peak,
  the same DD wipes the account. Fixed 0.01 lot cannot scale risk down further.

Top combined P&L concentration (OOS):
- `3_opening_range_or07|none|fixed30|RR2` OOS P&L by symbol: EURUSD $107 (239 trades), USDJPY $102 (263 trades), GBPUSD $59 (251 trades), AUDUSD $19 (211 trades), XAUUSD $18 (294 trades), USDCAD $-26 (284 trades)
- `7_prevday|none|fixed50|RR2` OOS P&L by symbol: USDJPY $225 (346 trades), XAUUSD $59 (269 trades), GBPUSD $36 (217 trades), AUDUSD $9 (257 trades), USDCAD $3 (236 trades), EURUSD $-44 (198 trades)
- `9_sr_retest|none|fixed30|RR1` OOS P&L by symbol: EURUSD $103 (277 trades), GBPUSD $57 (337 trades), USDJPY $35 (242 trades), USDCAD $21 (272 trades), AUDUSD $1 (205 trades), XAUUSD $-33 (209 trades)

## Selection bias & caveats

- 929 evaluations, highly correlated; top rows are inflated by selection.
  IS for M15 is only 2019–2020. Several top OOS configs are IS-negative
  (e.g. the #1 combined prev-day fixed50 RR2: IS -0.038/day).
- No spread/slippage/commission (per user rule for small accounts) — real fills
  would be worse, especially M15 breakout entries and gold.
- Stop-entry intrabar path is approximated conservatively (both-hit=SL, entry-bar
  extremes counted); close-entry is exact at bar granularity.
- USDJPY positivity is regime-dependent; 2026 YTD is negative for most leaders.

## Bottom line vs target

Target avg $1/day = $5–6/week: **not reached by any intraday config** — best
combined $0.187/day ($0.93/week, 31% of weeks >=$5,
IS-negative), best IS+OOS-positive combined $0.181/day
($0.90/week), best single-symbol $0.280/day
(XAUUSD `2_london_range|none|opp_cap5|RR3`, maxDD $-137).
Realistic intraday expectation from this grid is roughly **$0.00–0.18/day with
drawdowns comparable to the whole $100** — demo/paper candidates at most:
OR07 fixed30 RR2 combined-first1 and USDJPY Asian-range opp_cap5 variants.
Nothing here is proven; do not run real money on it.

Files: `all_configs.csv` (929 rows, IS/OOS/yearly full metrics),
`rule_variants.csv`, `top_trades.csv` (top-5 symbol + top-3 combined trades),
`trackD.py` (reproducible; ~5 min runtime).
