# Track 1 — Position Sizing Scale Test ($100 → lot equity ke saath)

**Verdict pehle, plain:** Lot scale karne se **% return nahi badhta, sirf $ amount badhta hai** — aur step-rule (har $100 par lot double/triple) me ek chhupa hua nuksan bhi hai: $199 equity par bhi lot 0.01 hi rehta hai (under-invested), aur $200 cross karte hi lot ekdum double ho jata hai, to agla drawdown double $ me lagta hai. Isi wajah se kai configs me scaling ka final equity fixed 0.01 lot se **kam** aaya, aur Monte Carlo median bhi scaling me fixed se neeche raha — lekin $1000 tak pahunchne ki probability (right tail) scaling me hi banti hai. $1000 realistic hai sirf sabse tez configs me, wo bhi 4–23% probability 3 saal me, beech me 50–88% drawdown ke saath. Demo/paper only, koi guarantee nahi.

**Raw calculation only** — koi fees/brokerage/spread/swap nahi kata, $1 profit = $1 (user rule). Intraday forex+gold, long+short, same-day exit, RR>=1 — ye sab purane trade streams se as-is liye gaye hain, naye signals nahi banaye.

## Rule jo test hua

- **Step (user rule):** lot = floor(equity/100) × 0.01, min 0.01. $100→0.01, $200→0.02, $1000→0.10. Equity ghate to lot bhi ghata (symmetric), $100 se neeche min 0.01.
- **Fixed:** hamesha 0.01.
- **Continuous:** lot = equity/100 × 0.01 exact (min 0.01) — broker 0.01 steps deta hai, ye sirf comparison ke liye hai ki floor-step kitna khata hai.
- **Withdraw:** equity $200 se upar ka profit har trade ke baad withdraw, lot 0.02 par cap. Total = withdrawn + final equity.
- Equity ≤ 0 = account khatm, wahi ruk jata hai. Lot har trade se pehle current equity se decide hota hai.

## Trade streams (purane, reuse)

| Config | Stream | OOS definition | OOS trades | Exp $/trade (0.01 lot) |
|---|---|---|---|---|
| A Scalp M5 | 9-EMA retest, full align, RR1.5, cap 5/day, **gross** column (`trackF_scalp/best_trades.csv`) | 2025+ (M5 data hi 2024-02 se hai) | 2,519 | +0.048 |
| B S/R M15 headline | full vol+conf, swing SL, next-level TP (`trackE_realtrader`) | 2021+ | 372 | +0.063 |
| B2 OB M15 best-saved | c_ob_retest, nocap, struct RR5 (576 configs me best $/week wala — selection-inflated) | 2021+ | 1,541 | +0.329 |
| C London ORB M15 | opening-range 07:00, fixed30 SL, RR2, combined 1/day (`micro100/trackD`) | 2021+ | 1,542 | +0.181 |
| D Meta forex | HistGB meta max-p/day, forex-only (`finsight_v2`) | 2021+ (stream hi OOS hai) | 1,540 | +0.116 |

Verify (khud check kiya): C fixed OOS final $379.31 (purani report $379), A gross total +$193.40 (report ~+$193), D +$0.58/week (report $0.58), B2 OOS total +$506.22 (configs.csv 506.216). Streams sahi uthaye gaye hain.

## Headline: OOS, $100 start, scaling (step) vs fixed

| Config | Fixed final | Step final | Cont final | Withdraw total (wd+final) | $200 kab (step) | $500 kab | $1000 kab | Step max DD | Fixed max DD |
|---|---|---|---|---|---|---|---|---|---|
| A Scalp | $220 | $197 | $176 | $215 ($27+$188) | 2026-03-23 | kabhi nahi | kabhi nahi | $96 (52%) | $96 (52%) |
| B S/R headline | $124 | $124 | $125 | $124 | kabhi nahi | kabhi nahi | kabhi nahi | $15 (15%) | $15 (15%) |
| B2 OB best | $606 | $158 | $359 | $603 ($603+$0, account khatm) | 2022-06-02 | 2025-05-19 | 2026-01-30, phir crash | $1,081 (88%) | $212 (26%) |
| C London ORB | $379 | $602 | $729 | $426 ($291+$135) | 2022-03-22 | 2024-11-01 | 2025-03-31, phir DD | $842 (64%) | $98 (22%) |
| D Meta forex | $279 | $341 | $424 | $303 ($130+$173) | 2024-08-05 | kabhi nahi | kabhi nahi | $96 (23%) | $43 (24%) |

Padhna: B me equity kabhi $200 gaya hi nahi, isliye scaling = fixed, ek paisa farak nahi. A me scaling fixed se peeche raha ($197 vs $220) — $200 cross karke lot double hua aur phir drawdown double size me laga. B2 sabse saaf warning hai: step scaling $1,236 peak (Jan 2026) tak gaya, phir 88% drawdown karke $158 par khatm — fixed lot wahi stream $606 par khatm hua. C aur D me scaling aage raha, lekin C ka peak $1,309 (Apr 2025) se girke final $602 hai — $1000 "pahuncha" tha, tika nahi.

Full period (jahan data hai) step final: A $197 (2024-02 se, fixed $293), B $115 (2018-11 se), B2 $160 (2018-06 se, fixed $632), C $1,482 (2019-01 se, fixed $511, $1000 Oct 2024 me). Poori table `summary.csv` me hai.

## Monthly % distribution (OOS, month-start equity par %)

| Config | Mode | Avg %/mo | Median %/mo | % months ≥+10% | % months positive | Worst month |
|---|---|---|---|---|---|---|
| A Scalp | fixed / step | 4.8 / 4.2 | −0.0 / −0.0 | 21 / 21 | 46 / 46 | −$24 (−17%) |
| B S/R | fixed / step | 0.3 / 0.3 | 0.5 / 0.5 | 0 / 0 | 58 / 58 | −$7 (−7%) |
| B2 OB | fixed / step | 3.1 / 2.8 | −0.0 / −0.9 | 24 / 29 | 49 / 46 | −$104 / −$813 (−66%) |
| C ORB | fixed / step | 2.2 / 3.5 | 0.8 / 1.5 | 17 / 29 | 54 / 53 | −$33 / −$182 (−24%) |
| D Meta | fixed / step | 1.6 / 2.0 | 0.7 / 0.8 | 13 / 15 | 58 / 57 | −$18 / −$38 (−16%) |

**Scaling % kyun nahi badhata:** per-trade expectancy $ me lot ke saath badhti hai, lekin equity bhi utni hi badi hai — % me wahi rehta hai. Continuous sizing me expected %/month = exp$/trade × trades/month (0.01-lot frame me): A ~5.2%, B ~0.3%, B2 ~7.1%, C ~3.9%, D ~2.5% — chahe equity $100 ho ya $1000. $1000 par C ka expected month ~+$39 hai, $100 par ~+$3.9 — % wahi ~3.9. Step-rule isse bhi thoda kam deta hai kyunki $100–199 ke beech lot badhta hi nahi (avg % step < continuous har config me: C 3.5 vs 4.3, D 2.0 vs 2.5). Upar table me step ka avg % fixed se zyada dikhna (C, D) % edge nahi hai — fixed lot me equity badhne par wahi $ profit chhota % banta hai; scaling bas % ko constant rakhta hai, badhata nahi.

$/week pehle saal vs aakhri saal (OOS step): A $0.83 → $0.76, B $0.03 → $0.12, B2 −$0.04 → −$15.13 (crash wala saal, lot 0.12 tak gaya tha), C $1.59 → −$5.38 (peak ke baad wala saal), D $0.78 → −$0.06. Matlab $/week equity ke saath badhta hai jab equity badhi ho — aur utna hi tez girta bhi hai. Aakhri saal sab me kamzor tha, isliye bade lot par nuksan bade $ me dikha.

## Monte Carlo (20,000 paths, OOS trades resample, step sizing)

| Config | P($200) 1/2/3 yr | P($500) 1/2/3 yr | P($1000) 1/2/3 yr | P(halving $50) 1yr / 3yr | Median time to $1000 (jo pahunche) | Median final 3yr (step vs fixed) |
|---|---|---|---|---|---|---|
| A Scalp | 45 / 70 / 80% | 4 / 20 / 37% | 0.5 / 6 / 17% | 30 / 40% | 2.3 yr | $226 vs $276 |
| B S/R | 0 / 0 / 0% | 0% | 0% | 0 / 0% | — | $112 vs $112 |
| B2 OB | 43 / 65 / 73% | 12 / 28 / 41% | 4 / 13 / 23% | 37 / 49% | 1.9 yr | $196 vs $282 |
| C ORB | 23 / 59 / 78% | 0 / 5 / 20% | 0 / 0.3 / 4% | 10 / 16% | 2.6 yr | $234 vs $241 |
| D Meta | 4 / 28 / 54% | 0 / 0.1 / 2% | 0 / 0 / 0.1% | 3 / 6% | — | $186 vs $189 |

Fixed lot par P($1000, 3yr) A/B2/C/D me 0 / 2.6 / 0 / 0% hai — $1000 ka raasta scaling se hi banta hai, kyunki fixed par +$900 chahiye. Lekin dhyan do: **median final equity scaling me har config me fixed se kam ya barabar hai.** Scaling distribution ko chauda karta hai — upar ki tail ($1000) banti hai, neeche ki tail (halving/ruin) bhi gehri hoti hai, aur beech wala (median) banda fixed se peeche rehta hai. Ye volatility drag hai: lot jeet ke baad badhta hai, haar ke baad ghatta hai, to bade lot par haar aur chhote lot par jeet ka hisaab median ko khata hai.

$1000 ka realistic hisaab: sabse tez B2 (jo khud 576 configs me se chuna hua hai, selection-inflated) me bhi 3 saal me sirf 23% chance, aur 49% chance account aadha ($50) ho jayega. C (sabse credible tez config) me $1000 ka 3-yr chance sirf 4%, median time jo pahunche unme 2.6 saal. D me $1000 lagbhag nahi banta (0.1%), $500 bhi 2% hi hai — lekin halving risk sabse kam (6%) hai. B me scaling ka koi matlab hi nahi, equity $200 tak jati hi nahi.

## Withdraw variant ($200 cap, lot 0.02 max)

OOS total (withdrawn + final): A $215, B $124, B2 $603 lekin account aakhir me $0 (withdrawn $603 bacha liya, ye is variant ki taakat hai), C $426, D $303. Step-scaling final se compare karo: B2 me withdraw ne crash se pehle $603 bahar nikaal liya jabki scaling $158 par reh gaya; C me ulta hai — scaling $602 vs withdraw $426, kyunki C ka peak tikne ke baad bhi equity unchi rahi. Withdraw = profit lock karna, compounding chhodna. Kaun sa behtar hai ye ispar hai ki peak ke baad crash aata hai ya nahi — pehle se pata nahi chalta.

## Recovery analysis (bade DD ke baad wapas peak tak)

Historical OOS max-DD episode: A peak $185 (May 2025) → trough $89 (Mar 2026), −52%; B $104 → $88, −15%; B2 $1,236 → $154, −88% (data khatm tak recover nahi hua); C $1,309 → $467, −64% (recover nahi hua); D $425 → $329, −23% (recover nahi hua). Monte Carlo se trough se recovery (10,000 paths):

| Config | DD | Scaling: P(recover 1yr / 3yr), median time | Lot peak par freeze: P(1yr / 3yr), median time |
|---|---|---|---|
| A Scalp | −52% | 47 / 79%, 9.8 mo | 47 / 79%, 9.9 mo |
| B S/R | −15% | 14 / 56%, 17.9 mo | 15 / 56%, 18.1 mo |
| B2 OB | −88% | 4 / 26%, 22.1 mo | 21 / 24%, 4.3 mo |
| C ORB | −64% | 11 / 59%, 20.3 mo | 48 / 73%, 9.2 mo |
| D Meta | −23% | 61 / 89%, 7.6 mo | 75 / 96%, 5.4 mo |

Lot ghataane se recovery slow hoti hai — ye ganit hai: −50% ke baad wapas aane ko +100% chahiye, aur chhote lot par har jeet chhote $ me aati hai. Lot freeze karne se recovery tez hoti hai lekin wo trough equity par bahut bada % risk hai (B2 me $154 equity par 0.12 lot = normal se ~8× risk; wahi freeze account ko zero bhi kar sakta hai — isiliye uski 3-yr recovery probability scaling se zyada nahi hai, sirf tez hai jab hoti hai). Scaling ka kaam recovery tez karna nahi hai; kaam hai account ko zinda rakhna taaki recovery ka chance bane.

## Sach, saaf shabdon me

1. **Scaling % return nahi badhata.** $100 par jo config ~3.9%/month expected hai (C), $1000 par bhi ~3.9% hi hai — bas $3.9 ki jagah ~$39/month expected, aur worst month −$33 ki jagah −$330 ke aas-paas. Risk aur reward dono equity ke saath scale hote hain.
2. **Step-rule (har $100) continuous se thoda kamzor hai** — $199 tak lot nahi badhta, phir ekdum double. Agar kabhi scale karna ho to ye cliff samajh ke karna; numbers me continuous har config me step se aage raha final equity me.
3. **$1000 tak ka raasta scaling se banta hai, lekin probability kam hai:** credible config C me 3 saal me 4%, D me ~0%, sabse tez (selection-inflated) B2 me 23% — aur in sab me beech me 40–88% drawdown aaya ya halving probability 16–49% rahi. $200 pahunchna realistic hai (C 78%, D 54%, A 80% 3-yr me), $500 mushkil (2–41%), $1000 lottery-tail hai.
4. **Median banda scaling me fixed se peeche rehta hai** (MC median final har config me step ≤ fixed). Scaling unke liye hai jo badi tail chahte hain aur gehri girawat jhel sakte hain.
5. **Withdraw variant crash se bachata hai, compounding chhodta hai** — B2 me isne $603 bacha liya, C me $176 peeche raha. Dono ka farak pehle se nahi pata chalta.
6. Ye sab purane streams par hai jinka edge khud proven nahi hai (B2 selection-inflated, A gross hai — raw rule ke hisaab se spread nahi kata, lekin asal me scalp par spread edge se bada tha purani report me; yahan user rule ke mutabiq raw hi dikhaya hai). Scaling kisi kamzor edge ko mazboot nahi banata — B me scaling ka zero asar iska sabse saaf saboot hai.

## Files

- `summary.csv` — har config × period (OOS/FULL) × mode (fixed/step/cont/withdraw) ke saare numbers.
- `equity_monthly.csv` — monthly equity paths (fixed + step).
- `monte_carlo.csv` — 20,000-path MC, step + fixed.
- `recovery.csv`, `recovery_mc.csv` — DD episode aur recovery MC.
- `track1.py`, `recovery_mc.py` — reproducible code (seed 42).
