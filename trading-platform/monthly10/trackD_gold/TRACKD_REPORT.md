# Track D — Gold micro intraday deep test ($100, 0.01 lot)

**Date:** 13 Dec 2026 · **Demo/paper only. No guarantee. Nothing here is proven.**
**Setup:** $100 capital, XAUUSD spot 0.01 lot = 1 oz, so $1 price move = $1 = 1% of account.
Max 1 trade/day (first signal), long+short, flat by 21:00 UTC, RR ≥ 1 always (TP ≥ SL).

## Verdict (plain)

**Chhota target ($1–3) win rate itna NAHI badhata ki $1/day ya 10%/month bane. Ulta hota hai:
target jitna chhota, spread uska utna bada hissa kha jata hai, aur win rate breakeven se
neeche rehti hai.**

- 207 configs test hue (7 entries × 3 sessions × 9 TP/SL combos + 2 controls × 9).
  **$0.35 spread ke baad 0/207 positive** (avg $/day). Gross (bina spread) sirf 16/207 positive,
  aur unme sabse upar koi strategy nahi — roz 08:00 UTC bina soche LONG wala control hai
  (gold 2018→2026 ke bull drift ka fayda, strategy ka edge nahi).
- Sabse achhi asli strategy (prev-day H/L breakout, NY session, TP $5 / SL $3):
  gross **+$0.02/day**, $0.35 spread ke baad **−$0.14/day** (−$3.10/month avg, median month −$3.42,
  sirf 9.8% months ≥ +$10, worst month −$30.15, max DD −$349 on a $100 account = account khatm).
- $1/day ke liye chahiye avg +$1.00/day. Best gross number poore test me +$0.24/day (control long).
  Best strategy gross +$0.05/day. Gap ~20x hai, tuning se nahi bharega.

## Key question ka jawab: breakeven win rate vs achieved

| TP/SL | RR | Breakeven win% (gross) | Breakeven win% ($0.35 spread) | Achieved win% (avg, all strategies) | Avg gross $/day | Avg net35 $/day |
|---|---|---|---|---|---|---|
| $1/$1 | 1.0 | 50.0 | **67.5** | 36.3* | −0.22 | −0.51 |
| $2/$1 | 2.0 | 33.3 | 45.0 | 28.5* | −0.12 | −0.41 |
| $2/$2 | 1.0 | 50.0 | 58.8 | 45.4* | −0.15 | −0.43 |
| $3/$1 | 3.0 | 25.0 | 33.8 | 23.2* | −0.07 | −0.35 |
| $3/$2 | 1.5 | 40.0 | 47.0 | 38.1* | −0.09 | −0.38 |
| $3/$3 | 1.0 | 50.0 | 55.8 | 48.1* | −0.09 | −0.38 |
| $5/$1 | 5.0 | 16.7 | 22.5 | 16.8* | −0.04 | −0.32 |
| $5/$2 | 2.5 | 28.6 | 33.6 | 28.9* | −0.05 | −0.34 |
| $5/$3 | 1.67 | 37.5 | 41.9 | 37.8* | −0.06 | −0.34 |

\* Achieved win% intrabar-ambiguity se neeche biased hai (neeche dekho) — lekin fair correction
ke baad bhi spread wala breakeven cross nahi hota. Pattern saaf hai: **TP badhne par result
behtar hota hai** (median net35: TP$1 −$0.52/day → TP$5 −$0.36/day), kyunki fixed spread
bade target ka chhota hissa hai. User ka intuition ki "$1–5 move chhota hai" sahi hai —
problem ye hai ki spread bhi usi $1 ka 20–50% hai.

Spread ka maths seedha hai: TP $1 par $0.35 spread = target ka 35%. Win par +$0.65, loss par
−$1.35. Isi liye 67.5% win rate chahiye jo koi entry nahi deti. TP $5/SL $3 par spread
target ka 7% hai — phir bhi achieved win (~38–40%) spread-breakeven (41.9%) se neeche hai.

## Intrabar ambiguity — imandaari wala hissa

M15 bar ke andar TP aur SL dono hit ho jayein to order pata nahi chalta. TP$1/SL$1 par
**33% trades** me aisa hua (TP$5/SL$3 par sirf 4%). Main results me: 2024-02+ M5 sub-bar
path use hua, usse pehle (aur M5 ke andar bhi ambiguous ho to) **SL-first conservative**.
Ye chhote targets ko penalize karta hai, isliye do sensitivity checks kiye:

1. **Fair-ambiguity** (ambiguous bar = 50/50 TP/SL expected value): gross avg/trade
   TP$1/SL$1 par −$0.28 → −$0.01, TP$3/SL$1 par +$0.10. Lekin **$0.35 spread ke baad
   phir bhi 0/207 positive**; $0.20 spread par sirf control-long TP$5 wale 3 configs
   +$0.01–0.07/trade positive. (`trackD_fair_ambiguity.csv`)
2. **M1-path validation** (May–Dec 2026, asli M1 ordering, 8 strategy/session subsets):
   TP$1/SL$1 win rate M15-SL-first 14% → M5-path 21% → **M1-path 39%**, gross avg
   **−$0.22/trade** — asli path par bhi 50% breakeven se neeche, spread to baad me hai.
   TP$5/SL$3 M1-path gross +$0.13/trade avg (control-long +$0.92 is period ke bull drift se).
   (`trackD_m1path_validation_2026.csv`)

Matlab conclusion ambiguity-assumption par tika nahi hai: teeno tareekon se spread ke baad
sab negative hai.

## Best configs (gross vs spread side-by-side)

Full sample Jul 2018–Dec 2026, 2,179 trading days. avg/day sab trading days par
(no-trade din = $0). Final balance fixed 0.01 lot, bina compounding/stop-out ke —
negative final ka matlab hai $100 account beech me hi khatm ho jata.

| Config | Trades | Win% | Gross $/day | Net $0.20/day | Net $0.35/day | Net $0.50/day | Net35 $/month | %months ≥+$10 (net35) | Median month (net35) | Worst month (net35) | Max DD (net35) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| prev-day H/L breakout, NY, TP5/SL3 | 1,038 | 40.1 | +0.021 | −0.074 | **−0.145** | −0.217 | −3.10 | 9.8% | −3.42 | −30.15 | −349 |
| prev-day H/L breakout, NY, TP5/SL2 | 1,038 | 31.5 | +0.013 | −0.082 | −0.154 | −0.225 | −3.29 | 6.9% | −4.44 | −21.20 | −344 |
| prev-day H/L breakout, London, TP5/SL2 | 1,227 | 29.6 | +0.023 | −0.090 | −0.174 | −0.258 | −3.72 | 10.8% | −5.05 | −28.25 | −386 |
| prev-day H/L breakout, both, TP5/SL2 | 1,419 | 30.9 | +0.052 | −0.078 | −0.176 | −0.273 | −3.75 | 11.8% | −5.25 | −28.25 | −390 |
| best small-target (TP≤3): prev-day, NY, TP3/SL3 | 1,038 | 48.6 | −0.031 | −0.126 | −0.198 | −0.269 | −4.22 | 4.9% | −3.17 | −24.15 | −443 |
| CONTROL: roz 08:00 long, TP5/SL3 (strategy nahi) | 2,179 | 40.7 | +0.235 | +0.036 | −0.114 | −0.264 | −2.43 | 25.5% | −1.70 | −54.35 | −464 |
| CONTROL: roz 08:00 short, TP5/SL3 | 2,179 | 35.7 | −0.186 | — | −0.533 | — | — | 9.8% | — | — | −1,191 |

Best-per-strategy (net35 $/day): prev-day H/L −0.14, Donchian H1 (London TP5/SL1) −0.23,
VWAP reclaim −0.25, EMA pullback −0.29, Donchian M15 −0.31, session-range breakout −0.32,
momentum candle −0.35. Session medians: NY −0.35, London −0.39, both −0.41 $/day.

IS (≤2020) vs OOS (2021+), avg $/trade net35: prev-day NY TP5/SL3 IS −0.41 / OOS −0.26;
prev-day both TP5/SL2 IS −0.11 / OOS −0.34; control-long TP5/SL3 IS +0.03 / OOS −0.17.
Koi config IS+OOS dono me spread ke baad positive nahi. Yearly (net35 $) top-OOS configs
ke liye `trackD_yearly_top5.csv` me hai — har config ke zyadatar saal negative hain.

## Monte Carlo (OOS daily PnL bootstrap, net35, 5,000 × 252 din)

Top-10 OOS configs me se sabse achhe (prev-day NY TP5/SL2): 1 saal me account aadha
(−$50) hone ka chance **42%**, ruin (−$100) **3.3%**, P(month ≥ +$10) sirf **10.2%**,
median saal **−$33.5**, P(saal positive) 17.5%. EMA-pullback wale best-OOS configs aur
bure hain: halving 72–87%, ruin 30–36%. (`trackD_montecarlo_top10.csv`)
Note: ruin yahan −$100 cumulative hai; asal broker margin-stop usse pehle lagega.

## Margin note

Gold ~$3,730 (11 Dec 2026 close) par 0.01 lot = 1 oz notional ≈ $3,730.
**1:100 leverage par margin ≈ $37.3 (account ka 37%)** — ek position ke baad sirf ~$63
free margin, $63 adverse move par stop-out zone; SL $1–3 hai to ek trade se nahi marega,
lekin lagatar losses se equity margin ke paas aayegi. **1:500 par margin ≈ $7.5 (7.5%)** —
margin problem nahi hai, problem expectancy hai. Leverage badhane se spread-cost nahi ghatti.

## Context: $1 move kitna chhota hai — aur kyun phir bhi nahi banta

Median daily range: 2018 me $10.6, 2021 me $20.9, 2024 me $30.0, 2025 me $51.5,
**2026 me $97.9**. $1 target 2026 ke daily range ka ~1% hai — price wahan aaram se
jaata hai, lekin $1 SL bhi utni hi aaram se hit hota hai (noise dono taraf barabar hai),
aur har trade par spread $0.20–0.50 pakka kata hai. First-touch probability lagbhag
random-walk wali hi milti hai (fair-ambiguity gross ≈ $0 for 1:1 combos) — entry signals
usme itna edge nahi jodte ki spread cover ho. Fixed-$ targets ka ek aur issue: 2018 me
$5 target daily range ka ~47% tha, 2026 me ~5% — same config do alag regimes me
alag cheez hai; phir bhi dono eras me spread ke baad negative raha
(2024+ M5-path era me bhi sirf control-long TP5 wale 2/207 net35 positive).

## Method / data

- **Data:** XAUUSD **spot only** (GC=F futures kahin use nahi). M15 ForexSB/Dukascopy
  13 Jun 2018–27 Nov 2026 (200k bars) + Dec 2026 refresh files (2–11 Dec; 28 Nov–1 Dec
  gap hai, ~2 trading days missing). M5 4 Feb 2024+ intrabar path ke liye, M1 May 2026+
  validation ke liye, H1 (2010+) Donchian-H1 signal ke liye. Sample: 2 Jul 2018–11 Dec 2026.
- **Entries (M15, signal bar close → next bar open):** session-range breakout
  (Asia 00–08 range London me / London-am 08–13:30 range NY me), EMA20/50 trend pullback,
  VWAP reclaim (volume = tick-count proxy), prev-day H/L breakout, Donchian20 M15,
  Donchian20 H1, momentum candle (body ≥ 1×ATR14, close extreme 20% me).
  Sessions (entry window UTC): London 08:00–16:00, NY 13:30–20:45, both 08:00–20:45.
  Pehla signal hi trade, din me ek hi.
- **Exits:** TP $1/$2/$3/$5 × SL $1/$2/$3, sirf RR≥1 combos (9). Flat 21:00 UTC
  (time-exit sirf 0.2–7% trades me hua; zyadatar TP/SL hi hit hota hai).
  Intrabar: M5 path jahan available (2024+), warna SL-first (upar sensitivity dekho).
- **Spread:** gross pehle, phir $0.20/$0.35/$0.50 per trade kata. Koi swap/commission
  nahi joda (user instruction: small account par charges nahi) — spread isliye joda kyunki
  wo price ka hissa hai, charge nahi. Slippage/news-spread-widening model nahi hua —
  asal result isse bura hi hoga, khaas kar NY open/news par.
- **Selection bias:** 207 correlated configs me "best" chunna numbers ko inflate karta hai —
  phir bhi best negative hai, isliye verdict aur pakka hai.

## Files

- `trackD_all_configs.csv` — 207 configs, gross + net20/35/50, IS/OOS, win%, DD, months stats
- `trackD_selected_spread_table.csv` — best configs × 4 spread levels, full $ metrics
- `trackD_fair_ambiguity.csv`, `trackD_m1path_validation_2026.csv`, `trackD_m5era_2024plus.csv` — sensitivity
- `trackD_montecarlo_top10.csv`, `trackD_yearly_top5.csv`, `trackD_daily_range_context.csv`
- `trades_*.csv` — top-10 OOS configs ke trade lists
- `trackD_backtest.py`, `trackD_sensitivity.py` — reproducible code

**Bottom line:** $100 par gold 0.01 lot se $1/day (10%/month) is approach se nahi banta —
chhota target spread ki wajah se ulta nuksaan badhata hai, aur bada target ($5) bhi
spread ke baad −$0.14/day best case hai. Demo/paper se aage kuch recommend nahi.
