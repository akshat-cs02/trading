# Track C — Monthly-10 aggressive sizing (13 Dec 2026)

Sawaal: hamare best existing configs ko OOS average **+10%/month** par le jaane ke
liye risk/trade kitna chahiye, aur uski keemat kya hai? Demo/paper only, koi
guarantee nahi. Charges/swap/funding calculate nahi kiye (user instruction) —
gross R use hua hai, real results isse kharab honge, khaas karke multi-week
holds par swap.

## Plain verdict pehle

**Arithmetic average +10%/month teeno configs par risk badha kar ban jaata hai —
lekin sirf ek config par wo number asal compounding me bhi bachta hai.**

| Config | Risk/trade for avg +10%/mo OOS | Median month | Geo (compounded) %/mo | Worst month | Max DD (month-end MTM) | P(halve in 12m) MC | P(ruin ≤10% in 12m) |
|---|---:|---:|---:|---:|---:|---:|---:|
| London ORB M15 RR3 (intraday) | **5.47%** | +6.5% | +4.7% | **−53.2%** | **−84.4%** | **28.2%** | 0.9% |
| Meta-filter Donchian combined (logreg) | **6.12%** | +8.0% | +8.2% | −33.7% | −36.0% | 1.3% | ~0.0% |
| Tracker pair (W1 3R + D1 ATR-trail) | **14.87%** | **−1.0%** | **+0.5%** | −54.6% | **−96.0%** | **53.8%** | 8.9% |

- **Tracker pair par 10%/month ek arithmetic jhooth hai:** 14.9% risk/trade
  (5 concurrent = 74% account open risk), median month negative, compounded
  growth sirf +0.5%/month, aadhe se zyada chance account 12 mahine me aadha.
  Ye sizing kabhi nahi.
- **London ORB par bhi variance drag kha jaata hai:** avg +10% lekin compounded
  +4.7%/month, DD −84%, har ~3.5 saal me ek baar account aadha hone ki 12m
  probability ~28%. 2026 me isi risk par avg **−6.8%/month** raha, 2023 ~0%.
- **Meta-filter Donchian hi ekmatra config hai jahan 10% avg ke saath numbers
  kagaz par survivable hain** — 6.12% risk/trade, worst month −33.7%, DD −36%,
  halving probability 1.3%/12m. Lekin ye usi expectancy par tika hai jo
  selection-inflated hai (+0.51R taken, gold/crypto long beta, W1 leg tiny).
  Agar asal expectancy aadhi nikli, to ya avg ~5%/month milega is risk par, ya
  10% ke liye ~12% risk chahiye hoga jahan DD −66% aur halving ~11% hai
  (Pareto table). Paper-shadow se aage kuch nahi.

## Method (exact)

- Trade R series, portfolio compounding sim: risk_amt = risk% × realised equity
  at entry, max 5 concurrent, 1 position/symbol, month-end MTM at D1 close
  (wahi accounting jo tracker/meta reports me thi). Open-risk cap risk ke saath
  proportionally scale kiya (10× risk; max-5 rule ke kaaran cap binding nahi
  hota — agar 5% cap fixed rakha jaaye to 1%+ risk par trades block hone
  lagenge aur 10%/month aur door ho jaayega).
- OOS = Jan 2021–Nov 2026, 71 full months, teeno configs ke liye same window.
  "Avg +10%/month" = arithmetic mean of monthly returns; geometric
  (compounded) rate alag se diya hai kyunki wahi asal growth hai.
- Risk bisection se solve kiya (avg month = +10.00%). Ladder 0.5%–15% Pareto
  CSV me hai.
- Monte Carlo: 100,000 paths, OOS monthly returns ka bootstrap, 12 months;
  halving = equity kabhi ≤50% start, ruin = ≤10% start (month-end basis —
  intramonth asal me isse kharab). Trade-level bootstrap check bhi chalaya
  (sequential compounding, trades/month × 12 trades) — dono numbers diye hain.
- Validation 0.5% risk par: meta final 18,261 vs report 18,262; tracker gross
  final 13,315 vs Phase-3 gross 13,315; ORB avg +0.88%/month OOS.

Configs: (1) London opening-range M15, SL 30p/$3, RR 1:3, first signal/day
(micro100 Track B, R = pnl/risk_usd, 1,535 OOS trades, exp +0.081R, win 43.8%,
21.6 trades/month). (2) Meta logreg-filtered W1 fixed-3R + D1 ATR-trail combined
(phase4 Track B kept signals, 246 taken OOS, exp +0.509R, win 47.6%,
3.46 trades/month). (3) Tracker pair unfiltered W1+D1 (phase3 inputs, gross R,
412 taken OOS, exp +0.148R, win 39.6%, 5.80 trades/month).

## 10%/month wale risk par poori keemat (OOS)

| Metric | ORB 5.47% | Meta 6.12% | Tracker 14.87% |
|---|---:|---:|---:|
| Avg month | +10.0% | +10.0% | +10.0% |
| Median month | +6.5% | +8.0% | −1.0% |
| Geometric %/month | +4.7% | +8.2% | +0.5% |
| % months ≥ +10% | 42.3% | 46.5% | 43.7% |
| % negative months | 39.4% | 32.4% | 50.7% |
| Worst / best month | −53.2% / +89.3% | −33.7% / +63.3% | −54.6% / +151.8% |
| Max DD (month-end MTM) | −84.4% | −36.0% | −96.0% |
| Max open risk (5 concurrent) | 5.5% (1/day) | 30.6% | 74.3% |
| Longest losing streak (OOS) | 11 trades → −36.8% equity | 9 → −32.4% | 9 → −75.7% |
| MC P(halve ≤50%, 12m) | 28.2% (trade-MC 33.3%) | 1.3% (trade-MC 0.6%) | 53.8% (trade-MC 61.7%) |
| MC P(ruin ≤10%, 12m) | 0.9% (0.7%) | ~0.0% (0.0%) | 8.9% (12.1%) |
| MC P(below start after 12m) | 30.8% | 6.4% | 48.2% |
| MC median equity after 12m | 1.76× | 2.55× | 1.07× |
| MC 5th percentile after 12m | 0.27× | 0.93× | 0.09× |
| OOS final (10,000 start, fantasy compounding) | 259,150 | 2,698,568 | 14,206 |

Final-equity numbers sirf arithmetic dikhate hain — margin, liquidity, lot
granularity aur selection bias inhe real nahi banne denge. Implied leverage
bhi dekho: ORB par median notional ~18× equity/trade (30-pip SL par 5.47%
risk), tracker ~7×/trade × 5 concurrent, meta ~1.2×/trade (SL door hai) lekin
30.6% open risk.

Yearly avg month at solved risk (OOS): ORB 2021 +13.5%, 2022 +19.3%, 2023
+0.2%, 2024 +21.7%, 2025 +10.7%, 2026 **−6.8%**. Meta 2021 +14.5%, 2022 +9.7%,
2023 +3.4%, 2024 +14.4%, 2025 +7.5%, 2026 +10.6% — har saal positive, lekin
2023 me worst month −33.7% aaya tha. Tracker saal-dar-saal avg positive dikhta
hai (+2.7% se +22.6%) lekin median month negative hai — kuch bade months poora
average kheench rahe hain.

## IS vs OOS usi risk par (10% wahan bhi banta hai?)

| Config | IS period | IS avg month | IS median | IS geo | IS worst | IS DD | IS final |
|---|---|---:|---:|---:|---:|---:|---:|
| ORB @5.47% | 2019–20 (24m) | +8.0% | +10.4% | +3.0% | −42.9% | −53.4% | 20,419 |
| Meta @6.12% | — | — | — | — | — | — | — |
| Tracker @14.87% | 2015–20 (72m) | +11.3% | +2.4% | **−1.1%** | −71.3% | −98.6% | **4,627** |

- ORB IS me avg +8.0% — 10% nahi banta, aur compounded sirf +3.0%/month.
- Tracker IS me avg +11.3% "banta" hai lekin account 10,000 → 4,627 ho gaya:
  arithmetic average aur asal paisa ulta chal sakte hain, yahi sabse saaf saboot.
- Meta ka IS trade file exist nahi karta (walk-forward folds sirf summary me
  hain): D1 leg IS kept expectancy +0.632R (n=126, 2016–20) vs OOS +0.414R —
  directionally IS kamzor nahi tha, lekin W1 leg ka IS unknown hai aur IS
  portfolio monthly series verify nahi ho sakti. 10% IS par "hold" claim nahi
  kiya ja sakta.

## Pareto: risk vs avg vs keemat (OOS)

### London ORB RR3
| Risk/trade | Avg %/mo | Geo %/mo | Median %/mo | Worst mo | Max DD | P(halve 12m) |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5% | +0.9 | +0.8 | +0.9 | −6.4% | −13.2% | 0.0% |
| 1% | +1.8 | +1.6 | +1.7 | −12.5% | −25.0% | 0.0% |
| 2% | +3.6 | +2.8 | +3.2 | −23.6% | −45.0% | 1.4% |
| 3% | +5.4 | +3.8 | +4.5 | −33.4% | −60.5% | 7.4% |
| 5% | +9.1 | +4.7 | +6.2 | −49.8% | −81.0% | 23.9% |
| **5.47%** | **+10.0** | **+4.7** | **+6.5** | **−53.2%** | **−84.4%** | **28.2%** |
| 8% | +14.7 | +3.6 | +6.9 | −67.9% | −95.7% | 45.8% |

Geo peak ~5% risk par +4.7%/month hai — usse upar risk badhane se avg badhta
hai lekin asal growth girti hai.

### Meta-filter Donchian combined
| Risk/trade | Avg %/mo | Geo %/mo | Median %/mo | Worst mo | Max DD | P(halve 12m) |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5% | +0.9 | +0.9 | +0.7 | −3.3% | −3.4% | 0.0% |
| 1% | +1.7 | +1.7 | +1.4 | −6.4% | −6.8% | 0.0% |
| 2% | +3.4 | +3.2 | +2.7 | −12.4% | −13.1% | 0.0% |
| 3% | +5.0 | +4.6 | +4.1 | −18.1% | −19.1% | 0.0% |
| 5% | +8.3 | +7.0 | +6.7 | −28.4% | −30.2% | 0.5% |
| **6.12%** | **+10.0** | **+8.2** | **+8.0** | **−33.7%** | **−36.0%** | **1.3%** |
| 8% | +12.9 | +10.0 | +10.1 | −41.9% | −46.2% | 3.7% |
| 12% | +18.8 | +12.9 | +14.2 | −57.1% | −65.7% | 10.7% |

### Tracker pair
| Risk/trade | Avg %/mo | Geo %/mo | Median %/mo | Worst mo | Max DD | P(halve 12m) |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5% | +0.4 | +0.4 | +0.2 | −3.2% | −7.5% | 0.0% |
| 1% | +0.8 | +0.8 | +0.2 | −6.2% | −14.7% | 0.0% |
| 2% | +1.6 | +1.4 | +0.4 | −11.5% | −28.1% | 0.0% |
| 3% | +2.4 | +1.9 | +0.5 | −16.2% | −40.0% | 0.8% |
| 5% | +3.9 | +2.5 | +1.0 | −24.3% | −59.3% | 7.9% |
| 8% | +5.9 | +2.7 | +2.0 | −34.4% | −78.4% | 23.3% |
| **14.87%** | **+10.0** | **+0.5** | **−1.0%** | **−54.6%** | **−96.0%** | **53.8%** |

## Caveats (sab par laagu)

- Selection inflation: teeno configs apne grids ke top se chune gaye hain;
  OOS expectancy asal future expectancy ka upper bound hai. Meta ka +0.51R
  sabse zyada inflated ho sakta hai (3 models × 2 legs, gold sabse bada
  contributor, crypto/gold bull regime).
- Charges zero maane gaye hain. ORB M15 par spread/slippage expectancy ka bada
  hissa kha sakta hai (+0.081R hi hai); meta/tracker par multi-week swap real
  account me lagega.
- DD month-end MTM hai; intramonth DD isse kharab hoga (Phase-2: daily DD
  month-end se ~1.5–2×). MC bhi month-end bootstrap hai — halving/ruin
  probabilities lower bound hain.
- Bootstrap unseen regime nahi bana sakta. 2026 ORB ke liye already negative
  hai usi sizing par.
- Bade risk par lot granularity/margin: $100 account par 5–6% risk = $5–6/trade
  0.01 lot par sirf kuch symbols me possible hai; meta/tracker ke D1/W1 SL
  0.01 lot par average $26/trade risk dete hain (micro100 Track C) — ye sizing
  $100 account par physically possible hi nahi hai, bade capital ki baat hai.

## Recommendation (demo/paper only)

1. Tracker pair aur ORB ko 10%/month sizing par kabhi nahi — geo growth
   collapse aur DD −84/−96% hai. ORB sane band 0.5–1% risk (avg +0.9–1.8%/mo,
   DD −13/−25%); tracker 0.5% as-is.
2. Meta config hi ekmatra candidate hai jahan aggressive sizing kagaz par
   arithmetic rakhti hai, lekin 6.12% risk seedha jump nahi: paper-shadow pehle
   0.5% par chal raha hai; agar shadow me expectancy hold kare to 2–3% risk
   (avg +3.4–5.0%/mo, DD −13/−19%, halving ~0%) hi defensible aggressive band
   hai. 10%/month wala 6.12% sirf tab sochna jab shadow sample bada ho aur
   −34% month jhelne ki taiyaari ho.
3. "Avg 10%/month" ko target banane se pehle geo/median dekho — tracker wala
   example dikhata hai avg +10% ke saath account aadha ho sakta hai.

## Files

- `sim.py` (reproducible), `run.log`
- `pareto_ladder.csv` — risk ladder 0.5–30%, OOS+IS, saare metrics + MC
  (20%+ rows ruin-stop artifact ke kaaran sirf indicative hain)
- `risk_for_10pct_summary.csv` — solved risk par full stats + MC + IS
- `monthly_oos_<config>_at10pct.csv`, `monthly_is_<config>_at10pct.csv`
