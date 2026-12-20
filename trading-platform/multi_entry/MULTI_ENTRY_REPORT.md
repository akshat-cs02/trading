# Multi-Entry + 2-SL Day-Stop Backtest (14 Dec 2026)

User rule: din me ek se zyada entry mile to saari entries lo, koi 1-trade/day
rule nahi — lekin din me 2 stop-loss hit ho jayein to uske baad us din ek bhi
naya trade nahi (open trades normally close honge).

RAW calculation only — koi fees/brokerage/spread/swap nahi kata, $1 profit = $1.
$100 start, lot = max(0.01, floor(equity/100) x 0.01), equity ke saath scale.
Intraday, long+short, same-day exit, demo/paper only, koi guarantee nahi.
OOS windows: ORB 2021–Nov 2026 (71 months), ICT/mix 2022–Nov 2026 (59,
ML walk-forward 2021 fold train kam tha), scalp 2025–Nov 2026 (23, M5 data
2024-02+ hai, 2024 IS). Dec 2026 partial month excluded.

## Plain verdict

**Multi-entry general rule 1/day se behtar nahi hai. Sirf scalping par
2-SL rule kaam karta dikha.** ORB par saare symbols ke breakout lene se
account ruin (<$20) ho gaya — RR1 aur RR3 dono par, 2-SL rule ke saath bhi.
ICT par signals itne kam hain ki rule lagbhag kabhi trigger hi nahi hota
(29 din/5 saal) aur jo 6 trades kate wo +$31 ke the — rule ne khoya.
Portfolio mix me bhi multi-entry purane cap se kharab raha.
Scalping ekmatra exception: saare entries bina rok = ruin, lekin 2-SL stop
ke saath final $192 vs purana cap-5 $174, avg +3.71%/mo vs +3.09%/mo.
Wajah simple hai: ORB ka edge din ke *pehle* breakout me hai, baad wale
symbols ke breakout late/correlated hain (ek hi USD move par 6x risk);
scalping me signals bahut zyada hain, wahan 2-SL rule ek daily circuit
breaker ka kaam karta hai.

## Method / sequencing

- Candidates ke outcomes fixed exits se pre-simulate; chronological simulator
  entry order me chalta hai, exits pehle process hote hain, SL count exit
  time par badhta hai, trigger ke baad naye entries block, open trades
  close hote rahte hain. Ek symbol par ek samay me ek position.
- Variants: (a) purana cap, (b) saare entries bina rok, (c) saare + 2 SL
  day-stop (user rule), (d) 3 SL, (e) 2 SL + daily +5% target stop.
  Concurrent cap default 5, c par cap-3/unlimited sensitivity bhi.
- Margin check $100 par: open margin (1:100 approx — forex $10/0.01 lot,
  gold entry/100, crypto notional/100) <= realized equity. Scaling lot ke
  saath margin bhi badhta hai. Ruin stop: equity <$20 to naye trades band
  (paper-shadow wala rule) — isliye ruin variants ke n/avg-mo truncated hain.
- Saaf comparison ke liye fixed-unit (0.01 lot, no margin, monthly % =
  $ pnl on $100 base) table bhi di hai — scaling path-dependence hata kar.
- ORB definition paper-shadow wali hi hai (range 07–08 UTC, breakout close
  08–16 UTC +0.05 ATR buffer, SL 30 pips/gold $3, flat 21:00 UTC).
  Multi pool = har symbol ka din ka pehla breakout (max 6/day); re-entry
  variant = har crossing, position close ke baad dobara entry allowed.
  Validation: a_old n=1,535, RR1 win 51.9%, RR3 win 43.8% — shadow verify
  (1,543 trades Dec 10 tak, 51.85%/43.88%) se match.
- Scalp: M5 EMA9 retest, full 9>50>200 alignment, trailing act0.5/dist0.5R,
  SL count = initial -1R stop hit (trailing-stop exit SL nahi gina).
- ICT: sweep+FVG + HistGB meta RR2 take-set, purged walk-forward recompute
  (n=562, win 45.9%, exp +0.125R — freestyle report se exact match).
  Crypto/gold risk $ asal 0.01-lot par hai, isliye worst day bade hain.
- Mix: ORB RR2 multi + ICT meta, split weight 1/2-1/2 (freestyle P3 jaisa
  risk-normalized; exact P3 streams ke exit-time/reason nahi the, isliye
  yahi do streams exact sequencing ke saath).


## London ORB RR1 — scaling lot

| Variant | n | Trades/day | Win% | Avg mo% | %mo ≥10 | Worst mo% | Max DD% | Final $ | Worst day $ | Trigger days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| a_old | 1535 | 0.99 | 51.9 | +1.80 | 21.1 | -27.3 | -46.2 | 257 | -9 | 0 |
| b_all | 739 | 0.48 | 48.3 | +0.09 | 2.8 | -74.7 | -83.6 | 19 | -17 | 0 |
| c_2sl | 776 | 0.50 | 48.5 | -0.59 | 2.8 | -75.5 | -86.1 | 17 | -14 | 104 |
| d_3sl | 765 | 0.50 | 48.5 | -0.41 | 2.8 | -79.0 | -86.3 | 17 | -17 | 61 |
| e_2sl_target5 | 800 | 0.52 | 48.6 | -0.81 | 2.8 | -70.6 | -88.1 | 17 | -15 | 103 |
| c_2sl_conc3 | 1332 | 0.86 | 49.4 | +0.83 | 9.9 | -64.2 | -88.7 | 16 | -12 | 178 |
| c_2sl_unlim | 813 | 0.53 | 48.6 | -0.59 | 2.8 | -74.2 | -86.1 | 18 | -17 | 109 |

Re-entry variant:

| Variant | n | Trades/day | Win% | Avg mo% | %mo ≥10 | Worst mo% | Max DD% | Final $ | Worst day $ | Trigger days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| b_reentry | 227 | 0.15 | 42.3 | -1.48 | 0.0 | -81.0 | -87.0 | 14 | -33 | 0 |
| c_reentry_2sl | 264 | 0.17 | 43.9 | -1.61 | 0.0 | -66.1 | -82.9 | 19 | -14 | 37 |

### London ORB RR1 — fixed 0.01 lot (saaf comparison)

| Variant | n | Trades/day | Win% | Avg mo% | %mo ≥10 | Worst mo% | Max DD% | Final $ | Worst day $ | Trigger days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| a_fixed | 1535 | 0.99 | 51.9 | +2.07 | 31.0 | -38.5 | -28.6 | 247 | -3 | 0 |
| b_fixed | 8714 | 5.65 | 49.9 | -0.50 | 39.4 | -79.6 | -115.1 | 64 | -17 | 0 |
| c_fixed | 8424 | 5.46 | 49.8 | -0.84 | 39.4 | -74.4 | -105.4 | 40 | -17 | 996 |

## London ORB RR3 — scaling lot

| Variant | n | Trades/day | Win% | Avg mo% | %mo ≥10 | Worst mo% | Max DD% | Final $ | Worst day $ | Trigger days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| a_old | 1535 | 0.99 | 43.8 | +4.45 | 29.6 | -30.9 | -60.4 | 989 | -51 | 0 |
| b_all | 3815 | 2.47 | 39.2 | +0.49 | 18.3 | -69.0 | -98.6 | 16 | -160 | 0 |
| c_2sl | 3592 | 2.33 | 39.0 | +0.27 | 18.3 | -68.2 | -95.3 | 29 | -53 | 519 |
| d_3sl | 3747 | 2.43 | 39.2 | +0.29 | 21.1 | -63.6 | -98.3 | 17 | -130 | 387 |
| e_2sl_target5 | 3584 | 2.32 | 38.9 | -0.61 | 14.1 | -57.7 | -95.9 | 17 | -53 | 520 |
| c_2sl_conc3 | 5149 | 3.34 | 40.9 | +5.65 | 36.6 | -45.2 | -93.5 | 234 | -55 | 768 |
| c_2sl_unlim | 3946 | 2.56 | 38.6 | +0.62 | 19.7 | -63.2 | -97.9 | 17 | -130 | 564 |

Re-entry variant:

| Variant | n | Trades/day | Win% | Avg mo% | %mo ≥10 | Worst mo% | Max DD% | Final $ | Worst day $ | Trigger days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| b_reentry | 220 | 0.14 | 35.0 | -1.12 | 0.0 | -79.8 | -84.1 | 20 | -42 | 0 |
| c_reentry_2sl | 3864 | 2.50 | 38.7 | +0.97 | 16.9 | -71.0 | -97.2 | 27 | -86 | 565 |

### London ORB RR3 — fixed 0.01 lot (saaf comparison)

| Variant | n | Trades/day | Win% | Avg mo% | %mo ≥10 | Worst mo% | Max DD% | Final $ | Worst day $ | Trigger days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| a_fixed | 1535 | 0.99 | 43.8 | +4.84 | 38.0 | -38.0 | -24.8 | 443 | -3 | 0 |
| b_fixed | 8484 | 5.50 | 40.3 | +3.94 | 43.7 | -85.2 | -71.5 | 380 | -17 | 0 |
| c_fixed | 8169 | 5.29 | 40.1 | +2.54 | 43.7 | -84.0 | -78.7 | 280 | -17 | 1085 |

## M5 scalping trailing — scaling lot

| Variant | n | Trades/day | Win% | Avg mo% | %mo ≥10 | Worst mo% | Max DD% | Final $ | Worst day $ | Trigger days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| a_old | 2481 | 4.97 | 60.3 | +3.09 | 21.7 | -18.3 | -41.8 | 174 | -15 | 0 |
| b_all | 2007 | 4.02 | 59.8 | -5.41 | 0.0 | -58.3 | -80.3 | 20 | -11 | 0 |
| c_2sl | 2691 | 5.39 | 60.9 | +3.71 | 17.4 | -18.7 | -43.5 | 192 | -18 | 496 |
| d_3sl | 3746 | 7.50 | 60.9 | -5.16 | 13.0 | -40.8 | -82.8 | 20 | -19 | 468 |
| e_2sl_target5 | 2531 | 5.07 | 61.1 | +3.33 | 17.4 | -17.7 | -44.9 | 178 | -18 | 453 |
| c_2sl_conc3 | 2682 | 5.37 | 60.7 | +3.44 | 17.4 | -19.0 | -45.4 | 179 | -18 | 496 |
| c_2sl_unlim | 2691 | 5.39 | 60.9 | +3.71 | 17.4 | -18.7 | -43.5 | 192 | -18 | 496 |

### M5 scalping trailing — fixed 0.01 lot (saaf comparison)

| Variant | n | Trades/day | Win% | Avg mo% | %mo ≥10 | Worst mo% | Max DD% | Final $ | Worst day $ | Trigger days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| a_fixed | 2481 | 4.97 | 60.3 | +3.22 | 26.1 | -19.3 | -41.8 | 174 | -15 | 0 |
| b_fixed | 13450 | 26.94 | 60.8 | -18.08 | 17.4 | -62.3 | -437.4 | -316 | -72 | 0 |
| c_fixed | 2691 | 5.39 | 60.9 | +3.98 | 21.7 | -19.8 | -43.5 | 192 | -18 | 496 |

## ICT sweep+FVG + ML meta RR2 — scaling lot

| Variant | n | Trades/day | Win% | Avg mo% | %mo ≥10 | Worst mo% | Max DD% | Final $ | Worst day $ | Trigger days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| a_old | 549 | 0.43 | 45.4 | +2.59 | 15.3 | -21.1 | -36.3 | 321 | -87 | 0 |
| b_all | 558 | 0.44 | 45.7 | +2.30 | 16.9 | -21.4 | -41.0 | 264 | -86 | 0 |
| c_2sl | 552 | 0.43 | 45.5 | +2.19 | 16.9 | -21.3 | -36.7 | 267 | -86 | 29 |
| d_3sl | 554 | 0.43 | 45.3 | +2.17 | 16.9 | -21.3 | -36.7 | 264 | -86 | 5 |
| e_2sl_target5 | 550 | 0.43 | 45.5 | +2.55 | 16.9 | -21.2 | -36.6 | 323 | -86 | 29 |
| c_2sl_conc3 | 544 | 0.42 | 45.2 | +2.20 | 15.3 | -21.6 | -39.1 | 264 | -87 | 29 |
| c_2sl_unlim | 552 | 0.43 | 45.5 | +2.19 | 16.9 | -21.3 | -36.7 | 267 | -86 | 29 |

### ICT sweep+FVG + ML meta RR2 — fixed 0.01 lot (saaf comparison)

| Variant | n | Trades/day | Win% | Avg mo% | %mo ≥10 | Worst mo% | Max DD% | Final $ | Worst day $ | Trigger days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| a_fixed | 549 | 0.43 | 45.4 | +4.01 | 20.3 | -28.1 | -24.1 | 337 | -44 | 0 |
| b_fixed | 558 | 0.44 | 45.7 | +4.40 | 22.0 | -28.1 | -22.2 | 360 | -43 | 0 |
| c_fixed | 552 | 0.43 | 45.5 | +3.87 | 22.0 | -28.1 | -25.2 | 328 | -43 | 29 |

## Portfolio mix ORB RR2 + ICT (split) — scaling lot

| Variant | n | Trades/day | Win% | Avg mo% | %mo ≥10 | Worst mo% | Max DD% | Final $ | Worst day $ | Trigger days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| a_old | 1804 | 1.41 | 44.8 | +2.77 | 15.3 | -16.4 | -36.0 | 406 | -65 | 0 |
| b_all | 7458 | 5.82 | 41.9 | +1.98 | 30.5 | -27.4 | -80.8 | 164 | -26 | 0 |
| c_2sl | 6958 | 5.43 | 41.5 | +2.83 | 30.5 | -43.1 | -87.8 | 114 | -8 | 916 |
| d_3sl | 7231 | 5.64 | 41.8 | +1.90 | 25.4 | -32.4 | -84.9 | 136 | -14 | 641 |
| e_2sl_target5 | 6860 | 5.35 | 41.3 | +1.75 | 28.8 | -46.2 | -87.1 | 72 | -8 | 910 |
| c_2sl_conc3 | 4505 | 3.51 | 42.3 | +2.07 | 28.8 | -16.8 | -59.2 | 218 | -17 | 667 |
| c_2sl_unlim | 7477 | 5.83 | 41.2 | +2.64 | 32.2 | -37.2 | -76.2 | 147 | -9 | 979 |

### Portfolio mix ORB RR2 + ICT (split) — fixed 0.01 lot (saaf comparison)

| Variant | n | Trades/day | Win% | Avg mo% | %mo ≥10 | Worst mo% | Max DD% | Final $ | Worst day $ | Trigger days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| a_fixed | 1804 | 1.41 | 44.8 | +3.72 | 27.1 | -19.9 | -21.8 | 320 | -22 | 0 |
| b_fixed | 7458 | 5.82 | 41.9 | +2.25 | 37.3 | -44.8 | -56.8 | 233 | -13 | 0 |
| c_fixed | 6970 | 5.44 | 41.5 | +0.28 | 33.9 | -42.4 | -90.5 | 116 | -8 | 917 |

## 2-SL rule ne kitna bachaya/khoya (b run ke andar hisaab)

b (bina rok) ke taken trades me jo entries 2nd SL exit ke baad aayi —
rule unhe kaat-ta. Unka fixed-unit pnl:

| Config | Trigger days (b me) | Cut trades | Cut trades ka pnl01 | Matlab |
|---|---:|---:|---:|---|
| ORB RR1 | 95 | 19 | -$21.69 | rule bachata, lekin multi phir bhi ruin |
| ORB RR3 | 526 | 177 | +$95.62 | rule ne khoya |
| Scalp | 75 | 1,600 | -$69.68 | rule ne bachaya — yahi uska kaam hai |
| ICT meta | 29 | 6 | +$31.09 | rule ne khoya |
| Mix | 917 | 488 | +$116.57 | rule ne khoya |

Note: scalp b scaling run jaldi ruin ho gaya, isliye trigger days kam dikhte
hain; c run me rule 496 din trigger hua (lagbhag har din) aur 10,764 entries
block hui. Matlab scalp par 2-SL rule asal me ek sakht daily cap hai
(5.39 trades/day — purane cap-5 ke paas), koi magic nahi.

## Kyun multi-entry ORB par fail hai

- Har symbol ka pehla breakout pool (RR1, fixed unit): total -$98.80 OOS,
  gold akela -$306.26. Din ka pehla signal overall +$147.22 deta hai.
  Edge "sabse pehle jo toota" me hai; baaki symbols ke breakout usi move ke
  late, correlated copies hain — risk 6 guna, edge nahi.
- Scaling lot ke saath ye aur bura hota hai: equity badhte hi lot badhta hai,
  phir ek correlated din worst day -$160 (RR3 b) tak le jata hai, margin
  block aur ruin. Concurrent cap-3 RR3 c ko $234 tak le gaya lekin DD -93.5%
  ke saath — path luck hai, purane 1/day ($989, DD -60%) se phir bhi peeche.
- Re-entry (har crossing) sabse kharab: RR1/RR3 dono ruin, fixed pool
  expectancy negative. Range ke bahar baar-baar cross karna chop hai.
- Walk-forward (fixed unit, pnl01/saal): ORB RR3 multi 2022/2025 bade
  positive, 2023/2024/2026 negative — saal-dar-saal bharosa nahi. 1/day
  4/6 saal positive. Scalp c dono saal positive lekin 2026 hi $84.3 of
  $91.6 deta hai — ek saal par tika hai. ICT c 3/5 saal positive, b se
  kabhi behtar nahi.

## Recommendation

1. **ORB / ICT / mix: purana cap rakho** (ORB 1/day first signal, ICT
   max-6/day + conc-3). Multi-entry + 2-SL inpar mat lagao — numbers
   kharab hain, rule bachata nahi.
2. **Scalping par 2-SL rule paper-shadow layak hai** — cap-5 ki jagah
   "saare entries, 2 initial SL ke baad din band" final/avg-mo dono me
   aage raha. Lekin OOS sirf 23 months hai, 2026-driven hai, aur raw
   numbers hain; proven nahi. Judge 30–50 din ke forward paper par.
3. Daily target stop (e) kahin fayda nahi deta. 3-SL (d) scalp par ruin
   hai — 2 hi sahi threshold dikha, wo bhi sirf scalp par.

Selection warning: ab tak 2,331+ configs try ho chuke hain; ye variants
usi search ke upar hain, top numbers selection-inflated hain. Kuch proven
nahi, demo/paper only.

Files: multi_entry.py (rerun: finsight venv python), results.csv,
yearly.csv, rule_effect.csv, cand_*.csv.
