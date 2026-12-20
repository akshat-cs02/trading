# Track C micro-account — meta-filter + Monte Carlo/ruin + growth path (13 Dec 2026)

Plain verdict pehle: **$5–6/week ka average kagaz par cross hota hai ($7.92/week OOS),
lekin ye $100 account par chalane layak tareeke se nahi hota.** Average gold ke
bade 0.01-lot SL se aata hai — gold median SL **$48.02**, average **$63.71**, matlab
ek trade me account ka ~50–64% risk. Median week **$0**, sirf 31.6% weeks ≥ +$5,
worst week **−$164**, aur bootstrap me 26 weeks ke andar equity <$50 jaane ki
probability **~37%**, ruin (<$20) **~27%**. Forex-only (gold hata do) sirf
**$0.60/week** hai — target se ~9x neeche. Demo/paper only, charges calculate
nahi kiye (user rule), RR ≥ 1, long+short. Paper tracker / meta-shadow state
touch nahi hua (read-only reference).

## Setup

- Strategy: phase4 Donchian combined — W1 Donchian20 fixed 3R + D1 Donchian20
  ATR-trail (SL 1.5×ATR14, trail 2.5×ATR), logreg meta-filter take/skip
  (pre-registered thresholds: D1 p>0.40, W1 p>0.50), purged walk-forward folds
  phase4 jaise hi. Primary variant me model phase4 ke 9-symbol pool par trained
  hai lekin **trade sirf forex5 + gold** (crypto excluded); fg-only retrain
  sensitivity alag se diya hai.
- Micro sizing: $100 start, fixed 0.01 lot, max 3 concurrent, 1 position/symbol.
  Pip values: EUR/GBP/AUD $0.10/pip; USDJPY 10/price $/pip; USDCAD 0.1/price
  $/pip (dono ka $ P&L = 1000·dir·(exit−entry)/exit); gold $1 per $1 move.
  $ P&L direct exit price se hai (gap fills open par, timeout close par —
  phase4 exit logic as-is), sirf R×SL$ approximation nahi.
- Equity daily mark-to-market (D1 close), weekly P&L Friday equity change.
  Margin/stop-out model nahi kiya — jahan equity ≤ $0 gaya, asal account wahi
  khatam ho jaata; uske baad ke numbers "top-up assumed" hypothetical hain.
- Validation: hamari logreg reimplementation (scipy LBFGS, sklearn-equivalent
  objective; sklearn is env me installed nahi) phase4 ke 277 kept OOS trades
  me se **277/277 match** karti hai (+1 extra EURUSD D1 trade threshold ke
  bilkul paas), expR +0.492 vs phase4 +0.491. Logic sahi reproduce hua.
- Windows: IS-window 2016–2020 (walk-forward test folds), OOS 2021-01-01 →
  2026-12-13 (~310 weeks).

## 1) Micro results at fixed 0.01 lot

| Variant | Period | Trades (taken/skipped) | Trades/wk | Win% | ExpR | Avg SL$ | Avg $/wk | Median wk | %wk ≥+$5 | %wk pos | Worst wk | Max DD $ (%) | Final equity | Min equity |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **meta forex+gold** | IS 2016–20 | 68 (5) | 0.26 | 36.8 | +0.345 | 19.02 | **+1.81** | 0.00 | 30.7 | 38.3 | −85.70 | −198 (−101.8%) | 572.56* | **−3.47 (Sep 2016)** |
| **meta forex+gold** | OOS 2021+ | 105 (1) | 0.34 | 51.4 | +0.561 | 26.46 | **+7.92** | 0.00 | 31.6 | 37.7 | −164.34 | −544 (−37.9%) | 2,556.23 | 65.20 |
| unfiltered forex+gold | IS | 156 (199) | 0.60 | 32.7 | +0.137 | 16.12 | +3.06 | +0.27 | 40.2 | 51.3 | −128.61 | −320 (−79.3%) | 898.47 | 24.18 |
| unfiltered forex+gold | OOS | 222 (258) | 0.72 | 36.9 | +0.044 | 19.90 | +4.30 | +0.57 | 40.3 | 50.6 | −217.67 | −462 (−128.7%) | 1,434.29* | **−84.29 (Feb 2022)** |
| meta fg-only retrain | OOS | 101 (8) | 0.33 | 45.5 | +0.405 | 26.87 | +5.78 | 0.00 | 27.7 | 35.8 | −402.28 | −429 (−58.7%) | 1,894.68 | 47.79 |
| meta forex-only | OOS | 74 (1) | 0.24 | 44.6 | +0.275 | 10.86 | +0.60 | 0.00 | 19.7 | 29.4 | −29.43 | −90.66 (−58.3%) | 285.25 | 56.84 |
| meta gold-only | OOS | 31 (0) | 0.10 | 67.7 | +1.243 | 63.71 | +7.32 | 0.00 | 19.4 | 21.0 | −157.47 | −542 (−43.4%) | 2,370.98 | 67.91 |
| unfiltered forex-only | OOS | 217 (192) | 0.70 | 36.4 | −0.033 | 12.14 | −0.68 | −0.08 | 37.4 | 49.0 | −65.51 | −398 | −109.45* | −236.02 |

\* Equity beech me ≤ $0 gaya tha — asal $100 account wahi mar jaata, final
number sirf top-up hypothetical hai. Meta OOS sequence me min equity $65.20
raha, matlab is particular sequence me account bacha — lekin IS-window me wahi
strategy Sep 2016 me negative gayi thi. Sequence luck hai, safety nahi.

Kya drive kar raha hai:

- **Gold = 92.5% of OOS profit** ($2,271 of $2,456, sirf 31 trades). Top-5
  trades hi 69% profit hain; 2025+2026 akela 65% ($1,597). Longs +$2,549,
  shorts −$93 (expR shorts bhi +0.46, lekin bade SL wale shorts haare).
  W1 leg ka forex+gold me OOS contribution ~zero hai (kept W1 trades lagbhag
  saare crypto the); ye asal me D1 gold + thoda forex hai.
- Crypto exclude karne ka asar vs phase4: expR +0.491 → +0.561 (taken), lekin
  trades 277 → 105, trades/week 0.89 → 0.34, aur profit ek hi symbol (gold)
  par concentrate ho gaya. Phase4 ka 67.6% positive-months wala smoothness
  micro $ me nahi dikhta — median week $0, 29.7% weeks bilkul flat.
- Unfiltered bhi $4.30/week average deta hai lekin Feb 2022 me equity −$84 —
  average ka koi matlab nahi jab account pehle mar jaaye. Meta-filter ka asal
  fayda yahi hai: kam trades, behtar sequence survival OOS me — phir bhi IS
  me mara tha.
- Yearly meta fg OOS $ (realized, exit year): 2021 +141, 2022 +113, 2023 +182,
  2024 +423, 2025 +910, 2026 +687. Har saal positive, lekin paisa 2025–26 gold
  bull me concentrated hai. IS yearly: 2016 −6, 2017 +140, 2018 +127,
  2019 +137, 2020 +74.

Per-symbol OOS (meta, taken): XAUUSD D1 31 trades, win 67.7%, expR +1.243,
median SL $48.02, +$2,271 · USDJPY 27, +0.368, SL med $8.79, +$77 · GBPUSD 13,
+0.312, $12.40, +$70 · EURUSD 17, +0.352, $9.92, +$57 · AUDUSD 7, +0.363,
$9.98, +$11 · USDCAD 10, −0.216, $9.70, −$31.

## 2) Monte Carlo / ruin (20,000 paths, seed 42)

Bootstrap meta-fg OOS weekly $ P&L (mean +$7.92, SD $46.57/week) aur trade-level:

| Method | Horizon | P(equity <$50) | P(ruin <$20) | P(≤$0) | P(avg ≥$5/wk) | Median final | P10 | P90 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| weekly iid | 26w | 36.7% | 26.7% | 21.5% | 59.7% | $281 | $26 | $617 |
| weekly iid | 52w | 40.3% | 30.4% | 25.2% | 65.7% | $488 | $106 | $951 |
| weekly block-4 | 26w | 31.3% | 21.4% | 17.4% | 58.2% | $273 | $32 | $639 |
| weekly block-4 | 52w | 35.1% | 25.4% | 21.3% | 64.2% | $471 | $106 | $996 |
| trade iid (~9 trades/26w) | 26w | 25.8% | 16.7% | 13.0% | 52.4% | $242 | $34 | $731 |
| trade iid | 52w | 30.5% | 21.2% | 17.3% | 60.0% | $447 | $89 | $1,060 |

Matlab: average target se upar hone ke bawajood, **har 3–4 me se 1 account
26 weeks ke andar aadha ya usse bhi neeche** jaata hai, kyunki ek gold SL hi
−$48…−$129 hai. Ye distribution "salary" jaisi bilkul nahi hai — lottery
jaisi hai jiska mean positive hai.

Generic grid (binary trades, RR 2 assumed: win +2·risk, loss −risk; win% aisi
ki expectancy = di gayi $/trade; full 18-cell table `mc_generic_grid.csv` me):

| Exp $/trade | Trades/wk | Risk/trade | Implied win% | P(<$50, 26w) | P(<$20, 26w) | P(avg ≥$5/wk, 26w) | Median final 26w / 52w |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.25 | 2 | $2 | 37.5 | 0.1% | 0.0% | 0.0% | $110 / $126 |
| 0.25 | 2 | $5 | 35.0 | 20.3% | 5.4% | 1.7% | $110 / $120 |
| 0.25 | 5 | $3 | 36.1 | 12.5% | 2.5% | 2.9% | $133 / $166 |
| 0.25 | 5 | $5 | 35.0 | 36.0% | 17.7% | 13.4% | $125 / $165 |
| 0.50 | 2 | $3 | 38.9 | 1.7% | 0.0% | 0.1% | $124 / $148 |
| 0.50 | 5 | $2 | 41.7 | 0.2% | 0.0% | 3.3% | $164 / $228 |
| 0.50 | 5 | $5 | 36.7 | 24.8% | 10.1% | 24.2% | $170 / $225 |
| 1.00 | 2 | $5 | 40.0 | 7.1% | 1.1% | 9.3% | $155 / $210 |
| 1.00 | 5 | $2 | 50.0 | 0.0% | 0.0% | 53.4% | $230 / $360 |
| 1.00 | 5 | $3 | 44.4 | 0.4% | 0.0% | 51.9% | $232 / $364 |
| 1.00 | 5 | $5 | 40.0 | 11.2% | 3.0% | 53.6% | $230 / $360 |

Seekh: (a) $5.50/week average ke liye expected value hi $5.50/week chahiye —
sirf $1/trade × 5 trades/week wali row wahan pahunchti hai, aur tab bhi
P(avg ≥$5 over 26w) sirf ~53% hai (coin flip ke aas-paas, kyunki mean hi
target par hai). (b) Same expectancy par risk $2 → $5 karne se ruin probability
kai guna badh jaati hai; expectancy same, survival alag. Hamari asal strategy
risk/trade ~$26 average hai — grid ke sabse risky column se 5x zyada.

## 3) Growth path agar $5.50/week sach me mile

Deterministic (har week exactly $5.50 per 0.01 lot; asal me upar wali
distribution hai, ye sirf arithmetic hai):

| Horizon | Weekly withdraw (equity $100 fixed) | Total value | Compound: lot step-up 0.01 per $100 equity (floor) | Smooth 5.5%/week compound (upper bound) |
|---:|---:|---:|---:|---:|
| 26w | $143 withdrawn | $243 | $281.50 (0.02 lot) | $402 |
| 52w | $286 withdrawn | $386 | $974.50 (0.09 lot) | $1,619 |
| 104w | $572 withdrawn | $672 | $15,060 (1.50 lot) | $26,197 |

Step-up compounding tabhi kaam karta hai jab per-0.01-lot edge equity ke saath
scale kare aur beech me ruin na ho — upar wali ruin probabilities ke saath
104-week wala number sapna hai, plan nahi. Withdraw-wala raasta $100 risk par
$143/26w deta hai agar edge real ho.

Sequence risk (meta fg OOS taken trades, exit order): longest losing streak
**5 trades (−$107)**; worst cumulative losing run 4 trades **−$314**; worst
rolling 3 trades −$307, worst rolling 5 −$309, worst rolling 10 −$89; worst
single trade **−$168** (ek gold SL), best +$594. $100 account par ek bura
gold trade hi account khatam kar sakta hai — ye streaks bade equity par aayi
thi isliye survive huin.

## 4) Direct math: $5.50/week ke liye kya chahiye

$/week = trades/week × SL$ × expR, jahan expR = win%·(RR+1) − 1.

| Combo | Trades/wk | SL$ (risk/trade) | RR | Required expR | Required win% | Risk = % of $100 |
|---|---:|---:|---:|---:|---:|---:|
| A | 2 | $5 | 2.0 | +0.550 | 51.7% | 5% |
| B | 5 | $3 | 1.5 | +0.367 | 54.7% | 3% |
| C | 1 | $10 | 3.0 | +0.550 | 38.8% | 10% |
| D | 3 | $2 | 2.0 | +0.917 | 63.9% | 2% |
| E (forex D1-size SL) | 2 | $10 | 2.0 | +0.275 | 42.5% | 10% |
| F (gold D1-size SL) | 0.35 | $50 | 2.0 | +0.314 | 43.8% | 50% |
| **ACTUAL meta fg OOS** | **0.34** | **$26.46 avg** | **2.35 eff.** | **+0.561 actual** | **51.4% actual** | **26.5%** |
| ACTUAL meta forex-only OOS | 0.24 | $10.86 | 2.07 eff. | +0.275 actual | 44.6% | 10.9% → sirf $0.60/wk |
| ACTUAL unfiltered fg OOS | 0.72 | $19.90 | 1.85 eff. | +0.044 actual | 36.9% | 19.9% → $4.30/wk, account mara |

Hamari best OOS strategy target isliye cross karti hai kyunki wo combo F jaisi
hai — bahut kam trades, bahut bada SL$. Agar wahi expR (+0.561) sane risk par
rakho to: $3 risk/trade par **$0.57/week**, $5 par $0.95/week, $10 par
$1.90/week (hypothetical fractional lot; 0.01 lot par gold/forex D1 SL itna
chhota ho hi nahi sakta). Forex-only ko $5.50/week ke liye ya to ~1.84
trades/week chahiye same expR/SL par (abhi 0.24 hai, 7.7x), ya SL$ ~$84/trade
(account ka 84%). Dono realistic nahi hain is strategy ke saath.

## Bottom line

1. Meta-filter unfiltered se sach me behtar hai (OOS expR +0.56 vs +0.04 taken,
   sequence survive ki), lekin $100/0.01-lot par iska $/week gold ke
   account-size SL se banta hai — edge chhota hai, size bada hai.
2. $5–6/week **average** OOS me mila (+$7.92), lekin median week $0, 26-week
   ruin (<$20) probability ~21–27%, aur IS-window me account mara tha.
   Ise income mat samjho; ye positive-mean, high-ruin bet hai.
3. Sane risk ($2–5/trade) par wahi edge $0.4–0.95/week hai. Target ke liye
   ya frequency ~5 trades/week at $1/trade expectancy chahiye (jo hamare paas
   kisi tested strategy me nahi hai), ya account bada chahiye taaki gold ka
   0.01-lot SL equity ka chhota hissa bane (e.g. $1,000 par gold median SL
   ~4.8% — tab bhi bada hai; $2,500+ par ~2%).
4. Demo/paper hi rakho. Agar micro par kuch test karna hai to pehle ye decide
   karo ki gold include karna hai ya nahi — gold bina target door hai, gold
   ke saath ruin paas hai.

## Files

- `trackc.py` — poora reproducible script (phase4 logic copied read-only,
  logreg scipy reimplementation, seed 42)
- `summary_micro.csv`, `yearly_micro.csv`, `per_symbol_oos.csv`
- `trades_meta_fg_oos_taken.csv`, `trades_unfilt_fg_oos_taken.csv`
- `daily_equity_*_oos.csv`, `weekly_pnl_*_oos.csv`
- `mc_bootstrap.csv`, `mc_generic_grid.csv` (18 cells), `growth_path.csv`,
  `streaks_meta_fg_oos.csv`, `direct_math.csv`, `summary.json`, `run.log`

Caveats: charges/spread/swap = 0 (user rule) — asal me gold spread aur
slippage is edge ko aur ghataenge; margin/stop-out leverage par depend karta
hai, model nahi kiya; meta model primary variant me crypto-inclusive pool par
trained hai (fg-retrain $5.78/week, min equity $47.79 — kahani same);
OOS 2025–26 gold bull profit ka 65% hai, regime badla to average gir sakta
hai; multiple-testing/selection caveats phase4 wale hi laagu hain.
