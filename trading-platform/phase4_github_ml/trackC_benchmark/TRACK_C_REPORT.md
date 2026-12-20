# Track C — Benchmark reality check + cross-sectional momentum
**13 Dec 2026. Demo/paper only, koi guarantee nahi. Charges calculate nahi kiye (user instruction). XAUUSD spot only.**

## Plain verdict pehle
**"Bade institutions stocks se sustained 30–40%/yr banate hain" — average institution ke liye ye galat hai.**
Sustained 30%+ net sirf ek documented outlier hai: Renaissance Medallion (~39% net average 1988–2018),
jo 1993 se outsiders ke liye band hai, ~$10bn par capped hai, aur 5%+44% fees leta hai.
Sabse best bade multi-strategy funds (Citadel Wellington ~19.2%/yr net since 1990, Millennium ~14%/yr
since 1989) bhi 30% se bahut neeche hain — aur wo bhi 5–8.5x gross leverage, hundreds of pods/teams,
pass-through fees ke saath. Average hedge fund ~7–9%/yr net, S&P 500 ~10%/yr long-run,
Nifty 50 TRI ~12.4–12.7%/yr, Indian equity MF/PMS average ~14–14.5%/yr (10y, bull decade).
30–40% wale saal hote hain (best year ≠ average); sustained 30–40% average lagbhag koi nahi karta.
Hamara candidate ~5%/yr CAGR OOS hai lekin sirf ~6.6% vol aur −10% daily DD par — Sharpe ~0.77,
jo risk-adjusted hisaab se average hedge fund / index ke aas-paas hai. Return kam hai kyunki risk
bhi kam liya hai; leverage badha kar 30% CAGR ka matlab ~3.8% risk/trade aur −50%+ drawdown
lagbhag pakka (neeche math). Wo trade-off institutions bhi nahi lete — wo Sharpe badhate hain,
sirf leverage nahi.

---

## 1) Benchmark table — kaun sach me kitna banata hai

| Who | Sustained return | Period | Basis / catch |
|---|---|---|---|
| S&P 500 (total return) | **14.7% / 10.9% / 10.3% CAGR** (10/20/30y); 10.0% 1928–2025 | to end-2025 | Dividends reinvested, pre-tax. Last decade unusually strong. |
| Nifty 50 TRI | **15.1% / 12.4% CAGR** (10/20y); 12.74% since inception (1995) | to 27 Feb 2026 | INR, dividends in. Vol 16–22.5%. Price-only 10/20/30y: 12.1/10.0/12.1% (to 11 Dec 2026). |
| Average hedge fund (HFRI FWC) | **7.17%/yr** (10y to Jan 2026); 9.0–9.1% since 1990 | net of fees | Equal-weight 1,000+ funds, voluntary reporting → survivorship/backfill bias upar dhakelta hai (est. +2.5%/yr +1.0%/yr, 1994–2006 study). Investable HFRX Global sirf 3.08%/yr (10y). |
| Citadel Wellington | **19.19%/yr net** since 1990; 2023 +15.3%, 2024 +15.2%, 2025 +10.3% | to Dec 2025 | Best-in-class multi-strategy. ~8x gross (regulatory gross $570.6bn vs ~$71bn capital, Jun 2026 filing analysis). Fees ~2+30 / pass-through. |
| Millennium | **~14%/yr net** since 1989, sirf ek down year (2008) | to 2024 | 330+ pods, pass-through costs ~5–8%/yr + ~25% performance. Top-10 multi-PM average gross leverage 8.5x. |
| Renaissance Medallion | **~66% gross / ~39% net average** 1988–2018 | arithmetic average, compound gross ~63.3% | **Ekmatra sustained 30%+.** Closed to outsiders since 1993, capped ~$10bn, profits paid out (compound nahi hone diya), fees 5+44, heavy leverage (basket options ~12.5–20x reported), numbers Zuckerman book se, audited public nahi. Capacity hi wajah hai band hone ki. |
| Indian equity mutual funds | **14.5% CAGR average** (79 funds) | 10y to 31 Aug 2026 | Bull decade. 76.3% large-cap active funds benchmark se peeche (10y, SPIVA India YE2025, survivorship-counted). |
| Indian equity PMS | **14.0% CAGR average** (73 PMS); sirf 4% PMS >20% CAGR | 10y to 31 Aug 2026 | 12% PMS <10%/yr. Top-quartile bull-market me 18–25% (5y) — average nahi. |
| India Cat-III AIF index (Crisil) | 22.2%/yr 5y, **12.1%/yr 7y** | to 31 Mar 2025 | Post-expense, pre-carry, pre-tax — net investor return isse kam. 5y window bull-biased. |

**Survivorship bias, plain me:** jo fund band ho gaya wo database se gayab ho jata hai; jo bacha
wo average ko upar dikhata hai. Hedge-fund databases me iska + backfill (achha track record banne
ke baad report shuru karna) ka combined asar ~3–4.5%/yr tak estimate hua hai. Isi liye "average
hedge fund" ke published numbers bhi asal investor experience se upar hain. Wahi cheez stocks/
PMS marketing me hoti hai — sirf jeetne wale dikhte hain, band hue nahi. SPIVA isiliye band hue
funds ko count karta hai, aur tab 76–79% Indian active funds 10y me benchmark se peeche nikalte hain.

**Gross vs net, leverage, capacity — teen catch:**
1. **Gross ≠ net.** Medallion 66% gross → 39% net. Multi-strategy gross gains ka ~1/3 fees me jata hai.
2. **Leverage.** Citadel/Millennium ke 14–19% net ke peeche 5–8.5x gross leverage hai, lekin
   market-neutral pods me — net exposure chhota, isliye DD chhota. Directional leverage (hamari
   strategy ko scale karna) bilkul alag risk hai: DD bhi usi ratio se badhta hai.
3. **Capacity.** Edge jitna asli, utna chhota paisa usme samaata hai. Medallion ne paisa wapas
   kar diya; Citadel capital return karta hai. 30–40% sustained + bada paisa + open to public —
   ye teeno ek saath kahin documented nahi hai.

Sources (full list `benchmark_sources.csv`):
- S&P: https://utilitycal.com/guides/historical-cagr-stocks-bonds-gold-real-estate/ (Damodaran Jan-2026 data); https://www.don.money/guides/sp500-long-term-returns (29 Oct 2026)
- Nifty: https://www.niftyindices.com/docs/default-source/indices/nifty-50/nifty-50-whitepaper_2026.pdf?sfvrsn=41f76335_5 (data 27 Feb 2026); https://tietiy.in/tools/cagr-calculator/ (11 Dec 2026)
- HFRI: https://moneyscience.org/articles/hedge-fund-index.php ; https://www.evanstoncap.com/uploads/downloads/Evanston-Capital-Modeling-the-Expected-Return-for-Hedge-Funds-Should-It-Be-Higher-Today.pdf
- Citadel: https://www.kbra.com/publications/tjxcVPXk/kbra-affirms-issuer-ratings-for-citadel-s-flagship-multi-strategy-funds-and-affirms-assigns-ratings-to-senior-unsecured-notes-issued-by-citadel-finance-llc (21 Apr 2026)
- Millennium: https://www.forbesmiddleeast.com/billionaires/world-billionaires/how-the-10-richest-american-hedge-fund-managers-got-$20-billion-richer-in-a-year-1 (Sep 2025)
- Leverage: https://thehedgefundjournal.com/13th-feri-hedge-fund-investor-day/ ; https://navnoorbawaresearch.com/p/citadel-filed-570-billion-with-the (secondary, SEC filing based)
- Medallion: https://finabase.io/learn/articles/jim-simons-and-renaissance-technologies (Zuckerman 2019 figures)
- India MF/PMS: https://www.thehindubusinessline.com/portfolio/personal-finance/a-data-driven-analysis-of-mutual-funds-vs-pms/article71516224.ece (data 31 Aug 2026)
- SPIVA: https://nivritee.com/research/index-vs-active-funds-spiva (SPIVA India YE2025)
- AIF: https://www.dspim.com/media/pages/documents/1d81d62330-1768387817/benchmark-report_dsp-india-enhanced-equity-satcore-fund_cat-iii_mar-2025.pdf (31 Mar 2025)
- Bias: https://tesidottorato.depositolegale.it/bitstream/20.500.14242/159508/1/01frontespizio_tesiphd_Dongmo.Guefack.pdf

## 2) Hamare candidates vs buy-hold — same OOS window (2021-01..2026-11, 71 months)
Monthly stats, Sharpe rf=0. Candidate files Phase-3 gross (zero charges); buy-hold monthly closes
canonical D1 snapshot se. Full table `candidate_vs_buyhold_oos.csv`.

| Series | Final (10k) | CAGR | Vol | Sharpe | Max DD (monthly) | Pos-mo | Worst mo |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Combined W1+D1 gross 0.5% risk** | 13,315 | **4.96%** | 6.6% | **0.77** | −7.5% (daily −10.0%) | 53.5% | −3.21% |
| Combined cost-included | 12,758 | 4.20% | 6.6% | 0.66 | −8.4% (daily −10.9%) | 52.1% | −3.27% |
| W1 Donchian fixed-3R gross | 12,200 | 3.42% | 3.9% | 0.88 | −3.7% (daily −4.6%) | 59.2% | −1.87% |
| D1 Donchian ATR-trail gross | 13,992 | 5.84% | 8.5% | 0.71 | −7.1% | 53.5% | −4.25% |
| Buy-hold XAUUSD spot | 19,117 | 11.57% | 17.4% | 0.72 | −30.3% | 54.9% | −11.8% |
| Buy-hold BTC | 20,610 | 13.00% | 58.9% | 0.49 | −73.0% | 53.5% | −37.3% |
| Buy-hold ETH | 22,616 | 14.79% | 81.7% | 0.54 | −76.9% | 50.7% | −44.8% |
| Buy-hold SOL | 481,457 | 92.48% | 178% | 0.94 | −95.2% | 50.7% | −56.5% |
| Forex-5 EW rebalanced | 10,676 | 1.11% | 2.6% | 0.44 | −4.1% | 53.5% | −1.49% |
| EW-9 monthly rebalanced | 40,827 | 26.84% | 31.9% | 0.90 | −39.0% | 54.9% | −12.5% |
| Buy-hold EW-9 (no rebal, research file) | 56,660 | 34.07% | 99.6% | 0.71 | −89.4% | 56.3% | −39.4% |

Read: return me buy-hold (gold/crypto bull OOS) aage hai, lekin DD 3–9x bada. Sharpe me combined
candidate (0.77) gold buy-hold (0.72), BTC/ETH (0.49/0.54) se aage, SOL/EW-9 se peeche.
S&P/Nifty same-window local data fetchable nahi tha — unke long-run numbers Section 1 me hain
(S&P ~10–15%, Nifty TRI ~12–15% CAGR, vol ~16–21% → Sharpe roughly 0.5–0.9). Matlab: hamara
Sharpe institutional range me hai, return isliye kam hai kyunki vol 6.6% hai, 16–20% nahi.
Selection-inflation caveat (182 configs) har candidate number par laagu hai.

## 3) Leverage math — 5%/yr ko 30%/yr banane ki keemat
Combined gross monthly returns ko scale kiya (risk% usi ratio se). `leverage_scaling.csv`,
bootstrap `leverage_bootstrap.csv` (60k paths, monthly resample; Phase-3 MC se consistent).

| Target CAGR | Scale | Risk/trade | Monthly max DD (OOS path) | Worst month | P(DD>50% in 5y) OOS / pooled | P(below start, 5y) pooled |
|---:|---:|---:|---:|---:|---:|---:|
| ~5% (current) | 1.0x | 0.5% | −7.5% (daily −10%) | −3.2% | ~0% | — |
| 10% | 2.07x | 1.03% | −15.3% | −6.6% | 0.04% / 0.3% | 13.2% |
| 15% | 3.20x | 1.60% | −23.2% | −10.3% | 1.7% / 5.7% | 14.7% |
| 20% | 4.45x | 2.22% | −31.6% | −14.3% | 10.2% / 22.8% | 17.2% |
| **30%** | **7.64x** | **3.82%** | **−50.6%** | **−24.6%** | **55.7% / 74.6%** | **24.3%** |

- 30% CAGR ke liye ~7.6x scale chahiye. Us par 5 saal me −50% se bada drawdown OOS distribution
  me 56%, pooled (IS+OOS, zyada honest) me 75% probability hai; −70% DD 13%/28%. Median max DD
  −52%/−60%. Ek bura month −25% ka hoga. Ye "ruin-adjacent" hai — aadha capital gaya to wapas
  aane ke liye +100% chahiye.
- 40% CAGR scaling se milta hi nahi: variance drag se peak ~35.5% CAGR ~11.7x (Kelly approx) par
  hai, uske baad return girta hai aur DD ~−100% ki taraf jata hai. Matlab is Sharpe (~0.77) par
  40% sustained mathematically lagbhag impossible hai, chahe kitna leverage lo.
- Institutions isiliye leverage market-neutral Sharpe-2+ books par lagate hain, directional
  Sharpe-0.8 book par nahi. Hamare liye honest lever return target nahi, Sharpe improve karna hai
  (jo Phase 3 me filters/indicators se nahi hua) ya vol target ~10–15% CAGR par rakhna
  (1–1.6% risk, DD −15 to −23%) — wo bhi demo/paper evidence ke baad hi sochna hai.

## 4) Cross-sectional momentum rotation (9 symbols, monthly)
Method: month-end rank by trailing 3/6/12m return, next month hold. Long-only top-k EW;
long-short top-k/bottom-k dollar-neutral gross=1; vol-scaled (inverse 6m vol) long top-3.
No charges (instruction). IS = ≤2020 (universe available hisaab se — forex 1980s/90s se, gold
2004 se, BTC/ETH 2017, SOL 2020 — IS universe badalta hai, ye limitation hai), OOS 2021-01..2026-11.
Full grid `momentum_rotation.csv`, monthly series `momentum_monthly_returns.csv`.

OOS highlights (71m):

| Config | CAGR | Sharpe | Max DD | Pos-mo | Turnover/mo |
|---|---:|---:|---:|---:|---:|
| mom6m long top1 | 91.2% | 0.95 | −65.1% | 56.3% | 33.8% |
| mom6m long top3 | 46.8% | 0.89 | −43.8% | 59.2% | 20.7% |
| mom3m long top3 | 38.1% | 0.78 | −52.0% | 62.0% | 32.9% |
| mom12m long top3 | 22.2% | 0.64 | −61.1% | 54.9% | 14.1% |
| mom6m LS top3 (gross 1) | 16.7% | 0.60 | −43.1% | 54.9% | 24.9% |
| mom3m LS top3 | −1.6% | 0.18 | −55.1% | 50.7% | 36.4% |
| mom6m long top3 vol-scaled | 18.3% | 0.60 | −38.8% | 59.2% | 32.7% |

Lekin plain sach ye hai:
- **Ye numbers crypto beta hain, momentum alpha ka proof nahi.** 2021 me mom6m top3 +443%,
  2023 +146% (SOL/crypto rotation), lekin 2022 −29%, 2025 −12.8%, 2026 −25.8%. IS me wahi
  configs sirf 3–8% CAGR, Sharpe 0.2–0.5 the. OOS window SOL ke +4,714% buy-hold wala hai.
- **Ex-crypto sensitivity:** forex+gold (6 symbols) mom3m long top2 OOS CAGR 7.6%, Sharpe 0.87,
  DD −8.5%, pos 62% (IS 4.4%, Sharpe 0.54) — ye ekmatra cell hai jo beta ke bina bhi theek
  dikhta hai, lekin ye post-hoc subset hai (grid ke baad chuna), isliye selection bias hai.
  Forex-only momentum OOS ~−1 to +2% CAGR — kamzor, Phase-3 forex diagnosis se consistent.
- **Long-short (asli institutional style) kamzor hai:** best LS Sharpe 0.64 (mom6m top1, DD −68%),
  3m LS negative. Short leg crypto bull me maarta hai.
- **Universe bahut chhota hai:** 9 symbols (asal me 3 crypto + gold + 5 correlated forex) vs
  stock momentum ke hundreds/thousands names. Ek symbol (SOL) poora result decide karta hai.
  Equity cross-sectional momentum ka evidence yahan transfer nahi hota.
- Turnover 14–53%/month hai; charges zero maane hain, asal me spread/slippage isse khaega,
  khaaskar crypto/forex rotation me. Breakeven cost column CSV me hai lekin gross returns
  beta-inflated hain isliye uspar bharosa mat karo.

**Verdict momentum par:** koi config tracker me add karne layak proven nahi. Forex+gold mom3m
top2 ek hypothesis hai jo pre-register karke paper par test ho sakta hai — bas itna hi.

## 5) Final plain jawab user ke sawal par
1. Bade institutions average 30–40%/yr sustained **nahi** banate. Best bade funds 14–19% net,
   average hedge fund 7–9%, index 10–15%, Indian MF/PMS average ~14%. 30%+ sirf Medallion —
   band, capped, employee-only.
2. Hamara ~5%/yr kam return hai lekin ~6.6% vol par hai; Sharpe 0.77 institutional range me hai.
   Kami Sharpe ki nahi, vol/risk budget ki hai — aur wo jaan-bujh kar chhota rakha hai taaki
   worst month −3.2% rahe.
3. 30%/yr chahiye to ~7.6x leverage / 3.8% risk-per-trade lagega, jisme −50%+ drawdown
   5 saal me 56–75% probable hai. Ye wohi galti hai jisse funds marte hain.
4. Momentum rotation OOS chamakta hai lekin crypto beta hai; ex-crypto sirf ek post-hoc cell
   theek hai. Proven kuch nahi.
5. Demo/paper hi sahi raasta hai. Return badhana hai to pehle Sharpe ka saboot, phir risk budget
   par soch — ulta nahi.

## Files
- `benchmark_sources.csv` — har benchmark number + source URL + date
- `candidate_vs_buyhold_oos.csv` — Section 2 full table
- `leverage_scaling.csv`, `leverage_bootstrap.csv` — Section 3
- `momentum_rotation.csv`, `momentum_monthly_returns.csv`, `monthly_closes_9symbols.csv` — Section 4
- `analysis.py` — reproducible computation
