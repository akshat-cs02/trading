# Micro account $100 / 0.01 lot — intraday $1/day research

Date: 2026-12-13. Frame exact: capital **$100**, fixed **0.01 lot**, intraday
~1 trade/day, same-day exit, target avg **$1/day = $5–6/week**.
Demo/paper only, koi guarantee nahi. Charges/swap calculate nahi kiye
(user instruction) — real spread/slippage results ko aur kharab karega.
RR >= 1 har config me, long+short, no martingale/grid/averaging-down.
Paper tracker / meta-shadow touch nahi hue.

## Plain verdict pehle

**$5–6/week average intraday se nahi mila.** Do independent intraday grids
(Track B: 240 configs; Track D: 929 evaluations) ek hi jagah pahunche:

- Sabse credible config (IS+OOS dono positive): London opening-range breakout,
  M15, SL 30 pips / gold $3, RR 1:3, combined pehla signal/day —
  OOS **+$1.10/week ($0.22/day)**, 29.3% weeks >= +$5, 51.1% weeks positive,
  worst week **−$15**, max DD **$91**, final equity $441 (2021→2026).
- Track D ka same-family config (OR07, fixed30, RR2): OOS **+$0.90/week
  ($0.18/day)**, 28% weeks >= +$5, worst week −$15, max DD −$98.
- 2 trades/day karne par best ~**$1.46/week**, DD aur worst week double ke
  aas-paas. Target ka ~1/4, phir bhi door.
- Median config paisa dubota hai. Track D combined configs me sirf 22/92
  (first-1/day scope) OOS positive; 58% configs OOS $50 se neeche end hue.

Matlab: $100 par 0.01 lot intraday se honest expectation **~$1/week average**
hai best-known config par, wo bhi selection-inflated aur saal-dar-saal
unstable (2023 aur 2026 negative). $5–6/week ke liye ya edge ~5x chahiye
(jo kisi test me nahi mili), ya risk/trade itna bada ki account ruin
probable ho jaye (neeche meta/gold wala example).

## 1) Lot math — $100 par 0.01 lot asal me kya hai (Track A)

Latest close 2026-12-11. Gold assumption: 0.01 lot = 1 oz (broker confirm
karna, kuch broker alag contract dete hain).

| Symbol | 0.01 lot size | $/pip | $5.50/week ke liye capture | Margin 1:100 | Margin 1:500 |
|---|---|---:|---:|---:|---:|
| EURUSD | 1,000 EUR | $0.100 | 55 pips | ~$10.8 | ~$2.2 |
| GBPUSD | 1,000 GBP | $0.100 | 55 pips | ~$12.9 | ~$2.6 |
| AUDUSD | 1,000 AUD | $0.100 | 55 pips | ~$6.5 | ~$1.3 |
| USDJPY | 1,000 USD | $0.062 | 89 pips | $10.0 | $2.0 |
| USDCAD | 1,000 USD | $0.070 | 79 pips | $10.0 | $2.0 |
| XAUUSD | 1 oz | $1 per $1 | $5.50 gold move | **$37.3** | $7.5 |

- Forex me $5.50/week = median weekly range ka 31–56%, aur median net
  weekly move ka 86–133% — matlab har hafte lagbhag poora directional move
  pakadna padega. Yahi target ki asal mushkil hai.
- Gold me $5.50 move weekly range ka sirf ~5% hai — move plenty hai,
  problem SL noise aur margin hai: gold margin 1:100 par $37.30 (account
  ka 37%), 1:20 leverage par $186 = position khulegi hi nahi. Broker ka
  gold leverage cap pehle confirm karna zaroori hai.
- SL ka $ matlab: forex 30 pips = $1.86–$3.00, 50 pips = $3.10–$5.00;
  gold SL $3 = $3, $5 = $5. $100 account par har trade 2–5% risk hai —
  min lot se isse chhota risk possible hi nahi.
- ATR context (2021+ median): forex H1 ATR ~$0.95–$1.64 risk, H4
  $1.92–$3.31, D1 $4.62–$8.22. Gold H1 ATR $5.6, D1 $30.5 (11 Dec ko
  D1 ATR $100+). Gold par $2–5 SL noise ke andar hai; D1/W1 strategies
  $100 par oversize hain.
- Concurrent positions: 50% equity free rakh kar 1:100 par forex 3–7
  positions margin se khul sakti hain, gold sirf 1. Forex me margin nahi,
  risk binding hai: 3 positions x $3 SL = $9 = 9% account ek saath.

Detail: `trackA_lotmath/LOT_MATH.md` + CSVs.

## 2) Intraday backtests (Track B + D) — headline

Conventions: signal completed bar par, entry next bar open, SL/TP intrabar
(both hit = SL first), flat by 21:00 UTC, IS <=2020, OOS 2021→Dec 2026,
weekly denominator saare calendar weeks. Families: Asian→London range,
London→NY range, London/NY opening range, VWAP pullback/reclaim, EMA
pullback, Donchian M15/H1, S/R breakout-retest, prev-day H/L breakout,
gold NY momentum. SL fixed 20/30/50 pips (gold $2/$3/$5) ya ATR, RR 1–3.

### Sabse credible config

**London opening range (07:00 UTC first hour) breakout, M15, SL 30 pips /
gold $3, RR 1:3, din ka pehla signal (6 symbols me se earliest):**

- IS (2019–20 M15): +$1.03/week
- OOS: **+$1.10/week, $0.22/day**, ~1.0 trade/day, win 43.9%,
  expectancy **+$0.22/trade**
- % days >= +$1: 35.7%; % weeks >= +$5: 29.3%; % weeks positive: 51.1%
- Median week +$0.19, worst day −$3, worst week **−$15**, max DD **$91.27**
- Final equity $440.84 (fixed 0.01, $100 start, ~6 saal OOS)
- Yearly OOS $: 2021 +83, 2022 +136, 2023 −19, 2024 +103, 2025 +63,
  2026 −25. Har saal positive nahi hai.

Track D ne isi family ko alag definition se test kiya (OR07 fixed30 RR2):
IS $0.25/day, OOS $0.18/day, 28% weeks >=+$5, worst week −$15, DD −$98.
Do grids ka ek hi family par converge karna isse baaki sab se zyada
credible banata hai — lekin phir bhi target ka ~1/5.

### Baaki sach

- Opening-range families hi standout hain (London + NY M15, 12/12 exit
  configs OOS-positive). Asian range, VWAP, EMA pullback, Donchian
  intraday, S/R retest, prev-day H/L — median negative ya IS/OOS flip.
- **Gold NY momentum ke saare configs OOS negative.** Gold intraday
  fixed-$ SL par bleed hai (median −$0.18/day) — $3–5 SL gold ke H1 ATR
  $5.6 ke andar noise hai.
- USDJPY sabse broadly positive symbol (yen downtrend regime beta,
  universal edge ka proof nahi). Best saaf single-symbol: USDJPY Asian
  range, OOS $0.24/day, DD −$39.
- Zyada trades/day best row ko mechanically upar le jata hai (2/day:
  $1.46/week; saare symbols max-3 concurrent: $4.69/week lekin IS ruin,
  worst day −$135, DD $509) — median config aur ruin count dono kharab
  hote hain. Stop-for-day (+$2/−$3) median ko rescue nahi karta.
- Lot step-up (0.02 @ $200, 0.03 @ $300): OR-London OOS $2.79/week tak
  gaya lekin worst day −$51, DD $1,056 (0.17 lot par). Account bada hone
  ke baad ki baat hai, $100 se shuruaat me madad nahi karta.
- Ruin: $3–5 SL = 3–5% risk/trade. Top configs ka bhi max DD $74–161
  hai — poore $100 ke barabar. 5-loss streak $3 risk par −$15, 8-loss
  −$24, 10-loss −$30; 100 trades me 8-loss streak ki probability
  17–49% (win rate par nirbhar). Account aadha hone ke baad min-lot se
  risk ghata kar recovery ka option nahi bachta — yahi asal ruin
  mechanism hai.

Detail: `trackB_backtest/TRACKB.md`, `trackD_intraday/TRACKD.md` + CSVs.

## 3) $5.50/week ke liye asal me kya chahiye (direct math)

$/week = trades/week x SL$ x expectancy(R). RR 1:2 par:

| Flow | SL/trade | Win rate chahiye | Expectancy chahiye |
|---|---:|---:|---:|
| 5 trades/week (1/day) | $3 | 45.6% | +0.37R/trade |
| 5 trades/week | $2 | 51.7% | +0.55R/trade |
| 10 trades/week (2/day) | $3 | 39.4% | +0.18R/trade |
| 3 trades/week, RR 1:3 | $3 | 40.3% | +0.61R/trade |

Hamara best intraday expectancy +$0.22/trade hai $3 SL par = **+0.07R**.
Chahiye +0.37R (1/day) — **5 guna**. Koi bhi tested family (182-config
research, ICT/SMC, GitHub logics, ML) sustained +0.37R intraday nahi
de payi; median config negative hai.

## 4) Reference: meta-filter Donchian micro-size par (Track C)

D1/W1 wali strategy $100 par isliye headline nahi hai kyunki uska SL
0.01 lot par average **$26/trade** hai (gold median $48) — account ka
26–64% risk ek trade me. Numbers isiliye bade dikhte hain:

- Meta-filtered OOS: +$7.92/week average, final $2,556 — lekin median
  week $0, sirf 31.6% weeks >=+$5, worst week −$164, DD −$544,
  profit ka 92.5% sirf gold se, aur IS period me account Sep 2016 me
  negative (dead) ho gaya tha.
- Monte Carlo: P(equity <$50 in 26 weeks) **36.7%**, P(ruin <$20)
  **26.7%**. Ye income nahi, high-ruin bet hai.
- Forex-only meta: +$0.60/week. Wahi expectancy sane $3 risk par
  $0.57/week banti hai.

Seekh: $5+/week average kagaz par sirf tab aata hai jab risk/trade
account ka bada hissa ho — aur tab ruin probability saath aati hai.

Detail: `trackC_meta_mc/TRACKC.md` + CSVs.

## 5) Growth path (agar $5.50/week kabhi achieve ho)

- Withdraw karte raho: $143/26w, $286/52w, $572/104w, equity $100 fixed.
- Lot step-up compound (0.01 per $100): $282/26w, $975/52w — arithmetic
  hai, plan nahi; step-up DD ko bhi scale karta hai (Track B me DD
  $1,056 tak gaya).
- Asli best config (~$1.10/week) par: saal ka ~$57, account $100→~$157
  fixed lot par, beech me −$15 wale hafte aur $91 tak ka peak-to-trough
  DD jhelna padega. Ye bhi gross hai, spread lagega to kam hoga.

## Verdict / demo candidate

1. **Target $5–6/week $100/0.01 lot intraday par proven nahi hai** —
   best credible ~$0.9–1.1/week average, ~29% weeks me >=$5.
2. Demo/paper candidate sirf ek: London opening-range M15, SL 30p/$3,
   RR 1:3, din ka pehla signal, flat 21:00 UTC. Paper par pehle
   30–50 trades dekhna hi sahi next step hai, real money nahi.
3. Gold intraday $100 par avoid: margin $37+, SL noise ke andar.
   Forex (khaas USDJPY/EURUSD) hi micro size par sane hai.
4. Risk band $2–3/trade, 1 trade/day, RR 1:2–1:3 — isse upar risk
   badhane se average $ badhta hai lekin ruin usse tez badhta hai.

Files: `trackA_lotmath/`, `trackB_backtest/`, `trackC_meta_mc/`,
`trackD_intraday/` — reports, all-config CSVs, top trades, code.
