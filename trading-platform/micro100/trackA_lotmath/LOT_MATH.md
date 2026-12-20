# Track A — Micro-account lot math ($100, 0.01 lot)

Frame (exact, user ka): capital **$100**, forex/gold **0.01 lot**, target average
**$1/day = $5–6/week** (midpoint $5.50/week use kiya hai). Demo/paper framing.
Charges/swap **calculate nahi kiye** (user instruction) — saare numbers gross hain,
asli result isse thoda kam hoga.

Prices: canonical data (`research/engine.py load_canonical`) + 2026-12-13 refresh
merge (engine khud sirf 12-10 refresh merge karta hai). Latest close sab symbols ka
**2026-12-11** (Friday) hai. XAUUSD spot hai, futures nahi.
Reproduce: `python3 compute_lotmath.py` (isi folder me). CSVs neeche listed hain.

## Bottom line pehle

1. **Forex me $5.50/week = 55–89 pips/week net capture** — ye ek normal week ke
   high–low range ka **31–56%** hai, aur normal week ke net (close-to-close) move
   ke barabar ya usse zyada (86–133%). Matlab forex me target chhota nahi hai;
   har hafte market ke directional move ka lagbhag poora hissa sahi direction me
   pakadna padega, galat trades ke losses ke baad bhi.
2. **Gold me ulta hai:** $5.50/week sirf **$5.50 ka move** hai = median weekly range
   ($116.9) ka **4.7%**. Move plenty hai — problem target nahi, **minimum lot ka
   size** hai: 0.01 lot = 1 oz, to $5 ka SL = $5 loss, lekin gold ka median H1 ATR
   hi $5.6 hai (latest $20.1) aur D1 ATR median $30.5 (latest $100.6). $2–5 ka SL
   gold me noise ke andar hai; D1/W1-size ka SL ($30–93) $100 account ko 1–3 trades
   me khatm kar sakta hai. Upar se margin: 1:100 par ek gold position $37.30 margin
   khaati hai; agar broker gold leverage 1:20 cap karta hai to margin $186.51 —
   **$100 se position khulegi hi nahi**. Broker ka gold contract/leverage pehle check karna zaroori hai.
3. **Risk per trade $2–3 se zyada rakha to streak account kha jayegi, $2–3 rakha to
   win-rate requirement bahut uncha hai.** 5 trades/week, $3 risk, RR 1:2 par
   $5.50/week ke liye **45.6% win rate** chahiye (breakeven 33.3%) = **+0.37R/trade**
   sustained expectancy — ye bahut bada edge hai. 10 trades/week par bhi 39.4%
   (+0.18R/trade) chahiye. Aur 40–45% win rate par bhi 100 trades me 8-loss streak
   aane ka chance **31–49%** hai; $3 risk par wo streak = **−$24**, $5 risk par **−$40**.

---

## 1) Lot math table (0.01 lot)

Assumptions: forex standard contract 100,000 units → 0.01 lot = 1,000 units.
Gold standard contract 100 oz → 0.01 lot = **1 oz** (zyadatar brokers par yahi hai;
kuch brokers par gold contract alag hota hai — apne broker par verify karna).
USDJPY/USDCAD me $/pip price ke saath badalta hai (conversion exit price par hota
hai, yahan latest close se approx). Baaki teen pairs me quote USD hai, isliye
$/pip fixed $0.10 hai.

| Symbol | Latest close (2026-12-11) | 1 lot contract | 0.01 lot size | Pip | $/pip | $ per 1.0 price move | $ per 100 pips (gold: $10 move) |
|---|---|---|---|---|---|---|---|
| EURUSD | 1.07825 | 100,000 units | 1,000 EUR | 0.0001 | $0.1000 | $1,000.00 | $10.00 |
| GBPUSD | 1.29148 | 100,000 units | 1,000 GBP | 0.0001 | $0.1000 | $1,000.00 | $10.00 |
| AUDUSD | 0.65219 | 100,000 units | 1,000 AUD | 0.0001 | $0.1000 | $1,000.00 | $10.00 |
| USDJPY | 161.357 | 100,000 units | 1,000 USD | 0.01 | $0.0620 (=10/161.357) | $6.20 | $6.20 |
| USDCAD | 1.43785 | 100,000 units | 1,000 USD | 0.0001 | $0.0695 (=0.1/1.43785) | $695.48 | $6.95 |
| XAUUSD (spot) | 3730.255 | 100 oz | 1 oz | $1 move | $1.00 per $1 | $1.00 | $10.00 per $10 |

Yaad rakhne layak: forex me **10 pips ≈ $0.62–$1.00**, 50 pips ≈ $3.10–$5.00.
Gold me **$1 move = $1, $10 move = $10** — gold ka ek normal din ka move
($30–100 ATR, §4) forex ke 300–1000 pips ke barabar paisa hai 0.01 lot par.

## 2) $5/week market terms me — normal week ka kitna hissa capture karna hai

Median weekly range = last 156 W1 bars (2023-12-22 → 2026-12-11) ka median
high–low. "Net move" = median |weekly close − pichla close| — ye wo directional
move hai jo asal me ek direction me milta hai; range dono directions mila kar hai,
isliye range ke % se target aasan lagta hai, net move ke % se asal tasveer milti hai.

| Symbol | $5/week ke liye | $5.50/week ke liye | Median weekly range | $5.50 = range ka | Median net weekly move | $5.50 = net move ka |
|---|---|---|---|---|---|---|
| EURUSD | 50.0 pips | 55.0 pips | 141.1 pips | 39.0% | 52.3 pips | 105% |
| GBPUSD | 50.0 pips | 55.0 pips | 175.6 pips | 31.3% | 63.8 pips | 86% |
| AUDUSD | 50.0 pips | 55.0 pips | 116.1 pips | 47.4% | 48.9 pips | 112% |
| USDJPY | 80.7 pips | 88.7 pips | 257.3 pips | 34.5% | 102.9 pips | 86% |
| USDCAD | 71.9 pips | 79.1 pips | 141.3 pips | 56.0% | 59.5 pips | 133% |
| XAUUSD | $5.00 move | $5.50 move | $116.9 | 4.7% | $61.1 | 9.0% |

Matlab: ek hi forex pair se, ek hi position/week se $5.50 nikaalna matlab har hafte
poora net move sahi pakadna — ye realistic nahi hai. Forex me ye target tabhi
banta hai jab **kai trades/pairs mila kar** net 55–89 pips/week bane, losses ke baad.
Gold me move ki kami nahi hai; wahan rukawat SL-size aur margin hai (§3–4).

## 3) Margin — $100 me kitni positions

Notional = 0.01 lot ki kul value $. Margin = notional / leverage.

| Symbol | Notional (0.01 lot) | Margin 1:100 | Margin 1:500 | Margin 1:50 | Margin 1:20 | Positions (50% equity free rakh kar) 1:100 / 1:500 |
|---|---|---|---|---|---|---|
| EURUSD | $1,078.25 | $10.78 | $2.16 | $21.57 | $53.91 | 4 / 23 |
| GBPUSD | $1,291.48 | $12.91 | $2.58 | $25.83 | $64.57 | 3 / 19 |
| AUDUSD | $652.19 | $6.52 | $1.30 | $13.04 | $32.61 | 7 / 38 |
| USDJPY | $1,000.00 | $10.00 | $2.00 | $20.00 | $50.00 | 5 / 25 |
| USDCAD | $1,000.00 | $10.00 | $2.00 | $20.00 | $50.00 | 5 / 25 |
| XAUUSD | $3,730.26 | **$37.30** | $7.46 | **$74.61** | **$186.51** | **1 / 6** |

- Forex me margin rukawat nahi hai — **risk rukawat hai**. 1:500 par margin 19–38
  positions allow karta hai, lekin har position ka $3 SL matlab 10 positions =
  $30 ek saath risk par. Margin allow karna ≠ lena chahiye.
- Gold me margin asal rukawat hai: 1:100 par ek position $100 ka $37.30 bandh deti
  hai (free margin $62.70 bachta hai); 1:50 par $74.61; 1:20 par position khulegi
  hi nahi. Kai brokers gold par leverage cap lagate hain — **broker ka gold
  leverage pehle confirm karna hai**, warna gold plan kagaz par hi reh jayega.
- Margin call / stop-out (approx, broker-dependent): aam taur par margin call
  100% margin level par (equity = used margin) aur stop-out 50% level par
  (equity = aadha used margin) hota hai; kuch brokers 20% stop-out rakhte hain.
  Ek position, 1:100 par: forex me stop-out equity ≈ $3.26–$6.46 (matlab ~$94–97
  loss ke baad broker band karega), gold me ≈ $18.65 (~$81.35 loss ke baad).
  SL sahi jagah laga ho to stop-out tak baat kabhi jaani hi nahi chahiye — ye sirf
  ye dikhata hai ki bina SL ke ek position poora $100 le sakti hai.

## 4) SL distance = kitne $ — aur ATR ke hisaab se realistic hai ya nahi

$100 capital par $ loss aur % loss ek hi number hai ($3 = 3%), isliye sirf $ likha hai.

| SL distance | EURUSD | GBPUSD | AUDUSD | USDJPY | USDCAD | XAUUSD ($ move) |
|---|---|---|---|---|---|---|
| 10 pips / gold $2 | $1.00 | $1.00 | $1.00 | $0.62 | $0.70 | $2.00 |
| 20 pips / gold $3 | $2.00 | $2.00 | $2.00 | $1.24 | $1.39 | $3.00 |
| 30 pips / gold $5 | $3.00 | $3.00 | $3.00 | $1.86 | $2.09 | $5.00 |
| 50 pips / gold $10 | $5.00 | $5.00 | $5.00 | $3.10 | $3.48 | $10.00 |
| 80 pips / gold $15 | $8.00 | $8.00 | $8.00 | $4.96 | $5.56 | $15.00 |

ATR context — median ATR14, 2021-01-01 se ab tak (Wilder/EWM, engine jaisa hi).
Bracket me: SL = 1× median ATR rakha to 0.01 lot par kitne $ risk.

| Symbol | D1 ATR | H4 ATR | H1 ATR | (extra) W1 ATR |
|---|---|---|---|---|
| EURUSD | 64.7 pips ($6.47) | 25.5 pips ($2.55) | 12.6 pips ($1.26) | 163.2 pips ($16.32) |
| GBPUSD | 82.2 pips ($8.22) | 33.1 pips ($3.31) | 16.4 pips ($1.64) | 207.8 pips ($20.78) |
| AUDUSD | 56.9 pips ($5.69) | 23.5 pips ($2.35) | 11.6 pips ($1.16) | 146.4 pips ($14.64) |
| USDJPY | 107.7 pips ($6.68) | 41.7 pips ($2.58) | 19.8 pips ($1.22) | 281.3 pips ($17.43) |
| USDCAD | 66.5 pips ($4.62) | 27.6 pips ($1.92) | 13.6 pips ($0.95) | 181.0 pips ($12.59) |
| XAUUSD | $30.5 ($30.47) | $10.8 ($10.81) | $5.6 ($5.61) | $61.8 ($61.84) |

Latest ATR (2026-12-11) gold me median se bahut upar hai: D1 $100.6, H4 $46.2,
H1 $20.1, W1 $234.6. Forex latest ATR median ke aas-paas hi hai.

Isse seedha nikalta hai:
- **Forex H4** par 1×ATR SL ≈ $1.92–$3.31 risk — $100 account ke hisaab se yahi
  ek timeframe hai jahan SL noise se bahar bhi hai aur risk $2–3 ke andar bhi.
  H1 par 1×ATR ≈ $0.95–$1.64 (SL 12–20 pips, tight lekin chal sakta hai).
- **Forex D1** par 1×ATR SL = $4.62–$8.22, 1.5×ATR = $6.94–$12.32 per trade.
  W1 par 1.5×ATR = $18.88–$31.17. $100 par ye sizes streak me account khatm
  karte hain (§6). Paper tracker wali W1/D1 strategies 0.5% risk par chalti hain
  kyunki $10,000 par position size ghata sakte hain — **$100 par 0.01 lot se
  neeche ja hi nahi sakte**, isliye wahi strategies is account par usi risk par
  copy nahi hoti.
- **Gold** par $2–5 SL median H1 ATR ($5.6) se bhi chhota hai, latest H1 ATR
  ($20.1) ka chautha hissa. Aisa SL direction sahi hone par bhi noise me katega.
  Gold ka "sahi size" SL (H4 1×ATR $10.8, D1 $30.5) $100 ke hisaab se bahut bada
  hai. Ye minimum-lot ki majboori hai, strategy ki galti nahi.

## 5) Expectancy math — $5.50/week ke liye kya chahiye

Formula: per-trade expectancy `E = p × RR × R − (1 − p) × R`, jahan R = SL risk $,
RR = target/SL ratio, p = win rate. Ulta: **`p = (E/R + 1) / (RR + 1)`**.
Breakeven win rate (E=0): RR 1 → 50.0%, 1.5 → 40.0%, 2 → 33.3%, 3 → 25.0%.

$3 risk/trade par, $5.50/week ke liye win rate needed (%):

| Trades/week | Avg $/trade needed | Expectancy needed | RR 1:1 | RR 1:1.5 | RR 1:2 | RR 1:3 |
|---|---|---|---|---|---|---|
| 1 | $5.50 | +1.83R/trade | 141.7% ✗ impossible | 113.3% ✗ impossible | 94.4% | 70.8% |
| 2 | $2.75 | +0.92R/trade | 95.8% | 76.7% | 63.9% | 47.9% |
| 3 | $1.83 | +0.61R/trade | 80.6% | 64.4% | 53.7% | 40.3% |
| 5 | $1.10 | +0.37R/trade | 68.3% | 54.7% | 45.6% | 34.2% |
| 10 | $0.55 | +0.18R/trade | 59.2% | 47.3% | 39.4% | 29.6% |

Risk size ka trade-off (5 trades/week, RR 1:2): R=$1 → 70.0% win chahiye;
R=$2 → 51.7%; R=$3 → 45.6%; R=$5 → 40.7%. Bada risk win-rate requirement ghataata
hai lekin streak ka nuksaan badhaata hai (§6) — dono taraf se bandha hua hai.
Poora grid (R = $1/2/3/5) `expectancy.csv` me hai.

Plain baat: 1–2 trades/week par $5.50/week lagbhag impossible hai (har trade
jeetna padega, wo bhi bade RR par). 5–10 trades/week par bhi +0.18R se +0.37R
per trade ka sustained edge chahiye — hamare pichle saare OOS tests me median
strategy negative thi aur best candidates bhi isse kam expectancy par the.
Target mushkil hai, guarantee bilkul nahi; demo/paper par pehle ye number
asal me aata hai ya nahi, wahi test hai.

## 6) Losing streak / ruin risk — plain numbers

Probability exact DP se hai (independent trades assume karke). "100 trades me
kam se kam ek baar" asal sawal hai — ek specific sequence ki probability chhoti
lagti hai, lekin 100 trades me mauke bahut hote hain.

| Win rate | Streak | 100 trades me ≥1 baar | 250 trades me ≥1 baar | Drawdown @ $2 risk | @ $3 risk | @ $5 risk |
|---|---|---|---|---|---|---|
| 40% | 5 losses | 97.6% | ~100% | −$10 | −$15 | −$25 |
| 40% | 8 losses | 49.0% | 82.5% | −$16 | −$24 | −$40 |
| 40% | 10 losses | 20.5% | 45.2% | −$20 | −$30 | −$50 |
| 45% | 5 losses | 92.0% | 99.8% | −$10 | −$15 | −$25 |
| 45% | 8 losses | 30.7% | 61.4% | −$16 | −$24 | −$40 |
| 45% | 10 losses | 10.1% | 24.4% | −$20 | −$30 | −$50 |
| 50% | 5 losses | 81.0% | 98.6% | −$10 | −$15 | −$25 |
| 50% | 8 losses | 17.0% | 38.4% | −$16 | −$24 | −$40 |
| 50% | 10 losses | 4.4% | 11.2% | −$20 | −$30 | −$50 |

- Account aadha ($100 → $50) karne ke liye lagatar losses: $1 risk par 50,
  $2 par 25, **$3 par 17, $5 par sirf 10**. Lagatar na bhi hon — net −17 trades
  ($3 risk) bhi wahi karega, bas dheere.
- Aadha hone ke baad wahi $3 risk ab bache hue $50 ka dugna hissa hai, aur gold
  ki ek position ka margin ($37.30 @1:100) $50 me se $37.30 bandh dega.
  Minimum lot ki wajah se risk ghata kar recover karne ka option nahi hai —
  yahi micro account ka asal ruin mechanism hai.
- 5-loss streak lagbhag pakki hai (81–98% in 100 trades) chahe win rate 50% hi
  kyun na ho. Isliye risk size aisa hona chahiye ki −$15 (5 × $3) normal lage,
  account khatm karne wala na lage. $5 risk par wahi streak −$25 hai aur
  10-streak account aadha kar deti hai — $5/trade is account ke liye zyada hai.

## Strategy design ke liye seedhe constraints (is track se)

1. Risk/trade **$2–3** ke aas-paas hi reh sakta hai; isse upar streak, isse neeche
   win-rate requirement impossible ki taraf jaata hai.
2. Forex **H4 (aur H1)** hi wo timeframe hai jahan 1×ATR SL $2–3 me aata hai.
   D1/W1 ATR-based SL $100/0.01-lot par oversize hai.
3. Gold tabhi sochna jab broker par 0.01 lot = 1 oz aur leverage kam se kam
   1:100 confirm ho; phir bhi SL noise-vs-size ki dikkat bani rahegi, khaas kar
   abhi ke ATR ($20 H1 / $100 D1) par.
4. $5.50/week ke liye **5–10 trades/week** ka flow chahiye; 1–2 bade trades se
   ye target math me hi nahi banta.
5. RR ≥ 1:2 lagbhag zaroori hai — RR 1:1 par 5 trades/week me bhi 68.3% win
   chahiye, jo hamare kisi OOS test me sustain nahi hua.

## Files

- `compute_lotmath.py` — saara computation, asserts ke saath (USDCAD $0.1/price,
  USDJPY $10/price hand-check included)
- `lot_math.csv`, `weekly_target.csv`, `margin.csv`, `sl_table.csv`,
  `atr_context.csv`, `expectancy.csv`, `losing_streak.csv`
