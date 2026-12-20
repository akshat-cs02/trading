# Portfolio + Sizing + Selection Control (14 Dec 2026)

Raw calculation only — koi fees/spread/swap nahi, $1 profit = $1. $100 start,
lot step = floor(equity/100) × 0.01 (min 0.01, user rule), demo/paper only.
Naye signals nahi banaye: purane tracks ke trade streams reuse hue hain
(scalp M5 gross, London ORB RR2, meta intraday forex, H1 sweep trail,
S/R M15 headline, OB RR5 best-saved, meta Donchian D1/W1 reference).
Cutoff 2026-11-30 (complete months). Trades entry-time order me sequentially
stack hue hain; concurrent margin/overlap risk model nahi hua — full-stack
numbers isiliye upper bound hain, asal broker par itni positions ek saath
khulna margin se ruk sakta hai.

## Plain verdict

1. **Diversification asli hai, return-magic nahi.** Streams ki daily-pnl
   correlation lagbhag zero hai (−0.05 se +0.07). Risk-normalized (split)
   portfolio akeli best config se zyada smooth hai: positive months
   53.5% → 63.4%, worst month −24.3% → −8.8%, max DD 64% → 26% — lekin
   avg monthly % kam hai (3.68% → 2.14%), kyunki kamzor streams best ko
   dilute karte hain. Monthly mean/sd 0.25 → 0.36 (annualized Sharpe-jaisa
   0.87 → 1.26) — yahi portfolio ka asli fayda hai.
2. **Full-stack ke bade final ($7,056 / $38,051 / $84,650) leverage ka
   artifact hain, edge ka nahi.** Har stream full lot par chalana matlab
   3–4 guna concurrent risk ek hi equity par; compounding use explode
   karta hai aur DD bhi 67–96% ho jata hai (P4 peak $601,780 → final
   $38,051). In numbers ko return samajhna galti hogi.
3. **Sizing tricks me sirf ek cheez kaam karti hai: DD me size aadha.**
   Daily target stop, daily loss stop, weekly stop, anti-martingale —
   sab ya to final ghataate hain ya dono windows me ulta result dete hain
   (noise). DD-half DD 67% → 45% aur worst month −34% → −17% karta hai,
   keemat final equity me hai.
4. **Selection inflation bada hai aur numbers me dikhta hai:** ab tak
   ≥2,331 documented configs try hue; intraday streams ke t-stat 1.0–2.2
   hain jabki itni searching ke baad null par bhi best t ≈ 3.9 expected
   hai. 2025–26 holdout me ORB expectancy −54%, meta −47% gir gayi.
   Portfolio ka 2026 saal negative hai. Kuch proven nahi hai.

## 1. Streams aur correlation

| Stream | Window | Trades | Win% | Exp $/trade (0.01 lot) | t-stat | 2025–26 exp (2021–24 se) |
|---|---|---:|---:|---:|---:|---|
| London ORB M15 RR2 | 2021–26 | 1,535 | 43.6 | +0.188 | 2.24 | +0.106 (+0.230) |
| Meta intraday forex | 2021–26 | 1,538 | 47.7 | +0.116 | 2.09 | +0.073 (+0.137) |
| Sweep H1 trail | 2021–26 | 1,223 | 48.0 | +0.129 | 2.20 | +0.120 (+0.135) |
| S/R M15 headline | 2021–26 | 369 | 40.9 | +0.060 | 1.03 | +0.138 (+0.021) |
| OB RR5 best-saved | 2021–26 | 1,533 | 26.1 | +0.351 | 1.42 | +0.586 (+0.237) |
| Scalp M5 (gross) | 2025–26 OOS | 2,474 | 39.5 | +0.049 | 0.96 | — (2024 IS +0.062) |
| Meta Donchian D1/W1 (ref, $2 risk) | 2021–26 | 272 | 46.7 | +0.978 | 4.56 | +0.750 (+1.082) |

Daily-pnl correlation (2021–26): sab pairs −0.05…+0.07 — streams sach me
alag cheezon par jeette-haarte hain. Scalp sirf 2024-02 se hai, isliye do
windows: LONG 2021–26 (bina scalp) aur RECENT 2025–26 (scalp ke saath).

## 2. Portfolio vs akela best (scaling lot, $100 start)

P3 = ORB + meta + sweep. **Split** = har stream 1/3 weight (total risk
akeli config jitna — asli comparison). **Full** = har stream full lot
(3 guna risk).

| Config | Trades/day | Win% | Final $ | Avg %/mo | Median %/mo | Pos mo% | ≥+10% mo | Worst mo | Max DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ORB akela (best) | 1.0 | 43.6 | 657 | 3.68 | 1.72 | 53.5 | 29.6 | −24.3% | 64% |
| Meta akela | 1.0 | 47.7 | 338 | 2.01 | 0.88 | 56.3 | 15.5 | −16.0% | 23% |
| Sweep akela | 0.8 | 48.0 | 260 | 1.50 | 0.84 | 60.6 | 7.0 | −12.4% | 24% |
| **P3 split (risk-normalized)** | 2.8 | 46.3 | **400** | 2.14 | 2.12 | **63.4** | 9.9 | **−8.8%** | **26%** |
| P3 full (3× risk) | 2.8 | 46.3 | 7,056 (peak 16,373) | 8.23 | 6.34 | 67.6 | 43.7 | −33.7% | 67% |
| P4 split (+OB best-saved) | 3.8 | 41.0 | 645 | 3.12 | 1.00 | 62.0 | 16.9 | −26.4% | 50% |
| P4 full (+OB) | 3.8 | 41.0 | 38,051 (peak 601,780) | 15.93 | 5.37 | 56.3 | 47.9 | −75.0% | 96% |
| Scalp akela (2025–26) | 5.0 | 39.5 | 197 | 4.33 | −0.04 | 47.8 | 21.7 | −17.0% | 52% |
| PR4 split (scalp+ORB+meta+sweep, 2025–26) | 7.7 | 41.3 | 163 | 2.35 | 0.56 | 56.5 | 17.4 | −7.4% | 18% |
| PR4 full (2025–26) | 7.7 | 41.3 | 281 (peak 661) | 8.19 | 3.23 | 56.5 | 39.1 | −35.7% | 72% |
| P3 split + Donchian ref ($2 risk) | 3.0 | 46.3 | 4,718 | 6.00 | 5.58 | 71.8 | 32.4 | −10.3% | 29% |

Padhna:
- **Win rate portfolio se nahi badhta** — 46.3% (P3), streams ka weighted
  average hi hai. High win rate yahan bhi nahi banta.
- Split P3 ka final ($400) ORB akele ($657) se kam hai, lekin raasta
  bahut smooth hai. Agar maksad month-end positive hai to split behtar
  hai (63.4% pos months, worst −8.8%); agar maksad max final hai to
  akela ORB — uske 64% DD ke saath.
- OB best-saved jodne se split final badhta hai ($645) lekin worst month
  −26% aur DD 50% ho jata hai; full me peak-to-final crash 94% hai.
  Ye wahi selection-inflated stream hai — portfolio me daalna uski
  kamzori ko chhupata nahi, bada karta hai.
- Scalp jodne se (PR4) recent window me kuch khaas nahi badha: split
  final $163, pos months 56.5% — P3-recent full se bhi kamzor. Scalp ke
  5 trades/day portfolio ko dominate karte hain bina edge diye (t=0.96).
- **Donchian mix headline nahi hai:** $2 risk/trade fractional lot maangta
  hai jo $100 par 0.01 lot se possible nahi (asal SL ~$26/trade), aur
  uska edge crypto/gold beta + tiny W1 sample par tika hai. Reference
  ke roop me: wahi ekmatra stream hai jiska t-stat (4.56) selection
  threshold paar karta hai.

## 3. Sizing variants (P3 full LONG par; RECENT PR4 CSV me)

Stops $ per base-unit par hain (equity badhe to threshold lot ke saath
scale hota hai). Base: final $7,056, pos mo 67.6%, worst −33.7%, DD 67%.

| Variant | Final $ | Pos mo% | Worst mo | Max DD | Verdict |
|---|---:|---:|---:|---:|---|
| Mult 0.5 (lot per $200) | 904 | 62.0 | −16.6% | 38% | Sane end — aadha risk, aadhe se kam DD |
| Mult 1.5 / 2 / 3 | 28k / 66k / 52k | 62/61/56 | −50/−61/−77% | 84/93/99% | Return aur ruin dono explode |
| Daily target +$2 / +$5 / +$10 | 1,311 / 4,780 / 7,967 | 62/66/68 | −29/−32/−35% | 71/72/66% | Jeetne wale din band karna +EV trades kaatta hai; DD kam nahi hota |
| Daily loss −$3 / −$5 | 1,916 / 5,933 | 62/66 | −34/−35% | 77/67% | DD bachata nahi (loss din ke pehle trades me hi ho jata hai) |
| Max 1 / 2 trades/day | 667 / 3,172 | 65/65 | −28/−30% | 70/66% | Pehla trade (subah ka ORB) hi reh jata hai — diversification khatm |
| **DD>10% par size aadha** | 1,983 | 63.4 | **−16.5%** | **45%** | **Ekmatra variant jo DD/worst-month sach me kaatta hai** |
| DD>20% par size aadha | 3,873 | 60.6 | −18.8% | 52% | Beech ka raasta |
| Anti-martingale streak3 ×1.5 | 5,399 | 62.0 | −35.4% | 74% | Koi fayda nahi, DD bada |
| Anti-martingale at-peak ×1.5 | 7,417 | 62.0 | −34.7% | 68% | Noise ke andar |
| Weekly target +$10 / +$25 | 2,937 / 7,463 | 68/66 | −33/−36% | 67/67% | Daily target jaisa hi — kaatta hai, bachata nahi |
| Weekly loss −$10 | 8,144 | 66.2 | −29.6% | 71% | Ek window me achha, dusre me bura = noise |

Cross-window check (PR4 recent): daily-loss −$3 wahan sabse best tha
(final $584) jabki LONG me sabse kharab me se ek — **yehi saboot hai ki
stop-variants ka "best" chunna selection noise hai.** DD-half dono
windows me DD kaatta hai (recent: 72% → 50%, final $281 → $414).
Martingale/grid test hi nahi hua (banned hai).

## 4. Selection-inflation control

**Kitne configs try hue (documented lower bound):** research grid 182 +
trackE 576 + gold 207 + scalp 48 + micro100 240 + micro100-D 929
evaluations + GitHub logics 5 + ML variants 18 + FinSight v2 ~20 +
scaling bots 24 + funded/sizing ~30 + is track ke 52 sizing variants
= **≥2,331**. Asal number isse bada hai (har grid ke andar ke sub-variants
ginne hi nahi gaye).

- Itni searching ke baad, agar sab configs coin-toss hote, tab bhi best
  ka |t| ≈ √(2 ln 2331) ≈ **3.94** expected hota. Hamare intraday
  streams ke t: ORB 2.24, sweep 2.20, meta 2.09, OB 1.42, scalp 0.96.
  **Ek bhi intraday stream selection threshold paar nahi karta.**
  Bonferroni 5% threshold ≈ 4.1–4.3 hai; sirf meta Donchian (4.56)
  uske upar hai — aur wo bhi crypto/gold beta + fractional-lot caveat
  ke saath.
- **Holdout decay (2021–24 → 2025–26):** ORB exp +0.230 → +0.106 (−54%),
  meta +0.137 → +0.073 (−47%), sweep +0.135 → +0.120 (−11%, sabse
  stable), Donchian +1.082 → +0.750 (−31%). Dhyan: 2025–26 bhi pichhle
  selection me dikh chuka tha, ye pristine holdout nahi hai — asal
  aage ka decay isse bada ho sakta hai.
- **Walk-forward (P3 full, base-unit pnl/saal):** 2021 +161, 2022 +126,
  2023 +66, 2024 +139, 2025 +168, **2026 −34**. Har saal positive nahi;
  sabse recent saal negative hai. ORB akela 2023 aur 2026 dono negative.
- **Monte Carlo (20k paths, step scaling):**

| Portfolio | Horizon | Edge assumption | Median final | P(halve ≤$50) | P(ruin ≤$20) | P($200) |
|---|---|---|---:|---:|---:|---:|
| P3 split | 3 yr | face value | $200 | 0.1% | 0% | 62% |
| P3 split | 3 yr | 50% haircut | $152 | 2.5% | 0.1% | 16% |
| P3 split | 3 yr | zero edge | $100 | 21.3% | 4.7% | 1.3% |
| P3 full | 3 yr | face value | $782 | 10.5% | 2.7% | 98% |
| P3 full | 3 yr | 50% haircut | $226 | 31.0% | 14.7% | 81% |
| PR4 full (scalp incl.) | 1 yr | face value | $197 | 27.9% | 12.5% | 74% |
| PR4 full | 1 yr | 50% haircut | $150 | 45.5% | 26.4% | 55% |

  Positive-month probability (month-block bootstrap, selected history
  par): P3 69%, ORB akela 55%, scalp akela 48%. Ye numbers tabhi sach
  hain jab history ka edge asal ho — haircut rows dikhati hain ki edge
  aadha nikla to full-stack ka halving risk 31–46% ho jata hai.

## Bottom line user frame me

- **Portfolio banana sahi direction hai** — correlation ~0 hai, split
  version me positive months 63%, worst month −8.8%, DD 26% (akela best:
  54% / −24% / 64%). Lekin avg monthly % ~2.1% hai, 10% nahi; aur
  final $400 (6 saal, scaling ke saath) ORB akele ke $657 se kam hai —
  smoothness ki keemat hai.
- **Full-stack mat chalao:** 3 streams full lot = 3 guna risk; kagaz par
  $7,056 dikhta hai lekin beech me 67% DD aur edge aadha nikla to 31%
  halving chance hai. Agar portfolio chalana hai to split sizing +
  DD-half rule hi sane combination hai (mult 0.5 bhi usi family me hai).
- **Daily/weekly target-loss stops aur anti-martingale se kuch nahi
  milta** — dono windows me ulta result, pure noise. Max-trades/day cap
  diversification ko hi kaat deta hai.
- **Selection warning numbers me:** ≥2,331 configs try hue, best
  intraday t-stat 2.24 hai jabki null par bhi 3.94 expected hai;
  holdout me expectancy aadhi reh gayi; 2026 negative chal raha hai.
  Is portfolio ko bhi proven mat samjho — paper par aage ke 6 mahine
  hi asal test hain. Demo/paper only, koi guarantee nahi.

## Files

- `portfolio.py` — reproducible code (seed 42)
- `streams.csv`, `correlation_daily_long.csv`, `portfolios.csv`,
  `portfolio_monthly_pct.csv`, `sizing_variants.csv` (dono windows),
  `walkforward_yearly.csv`, `monte_carlo.csv`, `selection_count.csv`
