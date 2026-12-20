# Track F — Scalping: M5 9/50/200 MA-retest (gold spot + forex majors, $100, 0.01 lot)

**Verdict: monthly +10% NAHI banta. Gross (zero spread) me halka sa edge hai, spread lagte hi har config negative hai — best spread-adjusted config bhi −$0.088/trade, avg month −6.8%, 12-month halving probability 79–89%. Scalp par spread hi sabse bada kharcha hai aur wahi is setup ko maarta hai. Demo/paper only, koi guarantee nahi.**

## Data
- M5 ForexSB (`~/workspace/forex-gold/forexsb/`, 200,000 bars/symbol) + refresh splice (`~/workspace/trading-platform/data/*_M5_refresh_2026-12-13.csv`), dedup.
- XAUUSD spot: 2024-02-04 → 2026-12-11 (202,029 bars; refresh me 27 Nov→2 Dec gap hai). Forex (EURUSD/GBPUSD/USDJPY/AUDUSD/USDCAD): 2024-03-26 → 2026-12-11 (~202,976 bars each).
- **M5 history sirf ~2.7 saal hai — 2021+ IS/OOS split possible nahi.** IS = 2024, OOS = 2025+ use kiya. Monthly distribution 33 full months par hai.
- $100 capital, 0.01 lot fixed (gold 1 oz → $1 per $1 move; forex 1,000 units, pip ≈ $0.10, JPY/CAD price-adjusted). Monthly % = monthly $ / $100 (non-compounding). Intraday: entries 07:00–20:30 UTC (London+NY), flat 21:00 UTC. RR ≥ 1 hamesha.

## Precise rule (no lookahead)
- EMA 9/50/200 on M5 (SMA variant bhi test hua), ATR14.
- Alignment variants: full (9>50>200 long / 9<50<200 short), 9/50 only, price-vs-200, none.
- Retest (long): signal bar low ≤ EMA + 0.1×ATR (zone touch), low ≥ EMA − 0.5×ATR (blow-through nahi), close > EMA, bullish confirmation candle (close>open), aur prior 6 bars me price EMA se ≥0.5×ATR door tha (chop-along-MA filter). Short mirror.
- Entry: next bar open. SL: EMA ∓ 0.25×ATR (swing-SL variant: 5-bar extreme ∓ 0.1×ATR). SL distance 0.3–2.0×ATR ke bahar trade skip. TP: RR 1.0/1.5/2.0 × SL distance (S/R-TP variant: prior 48-bar swing, ≥1R, cap 3R). Same bar SL+TP dono hit → SL first (conservative).
- One position/symbol, exit ke baad 3-bar cooldown. Portfolio cap 5 trades/day (chronological first-5), daily loss limit −$10 (realized P&L par), variants cap 3/none, −$5/none, daily target +$5/+$10.
- **Spread: gold $0.35/trade, forex 1 pip/trade; half-spread variant (gold $0.175, forex 0.5 pip) aur gross (zero) side-by-side.** Slippage/commission alag se nahi — real cost isse zyada hoga.

## Headline: best config gross vs spread-adjusted
Best gross config = **9-EMA retest, full alignment, RR 1:1.5, cap 5/day, daily loss −$10** (3,689 trades, 4.34/day):

| | Gross (0 spread) | Half spread | Full spread |
|---|---|---|---|
| Win rate | 40.6% | 40.6% | 40.5% |
| Expectancy $/trade | **+$0.053** | −$0.019 | **−$0.092** |
| Avg $/day | +$0.23 | −$0.08 | −$0.40 |
| Avg month | +6.2% | −1.4% | −9.0% |
| Median month | +2.4% | −4.6% | −11.6% |
| % months ≥ +10% | 30.3% | 18.2% | 12.1% |
| % months positive | 57.6% | 39.4% | 27.3% |
| Worst month | −$24.0 | −$31.2 | −$38.4 |
| Max DD | −$96 | −$165 | −$344 |
| MC halve (12m) | 5.4% | 47.4% | 88.9% |
| MC ruin (12m) | 0.1% | 12.8% | 64.3% |
| IS 2024 exp | +$0.063 | −$0.020 | −$0.103 |
| OOS 2025+ exp | +$0.048 | −$0.019 | −$0.087 |

Matlab: signal me asli lekin chhota gross edge hai (RR1.5 breakeven win 40%, mila 40.6%), lekin avg spread $0.144/trade us edge (+$0.053) se ~2.7× bada hai. **Half spread par bhi negative.** Monthly +10% ke liye ~+$0.10/trade net chahiye tha (4.34 trades/day × ~22 din); best net −$0.088 hai — gap ~$0.19/trade, yani spread ka ~1.3× aur.

Best spread-adjusted config overall (200-EMA retest, full alignment, RR 1:2): 2,223 trades, win 34.3%, exp −$0.088, avg month −6.8%, median −8.3%, months ≥+10% 21.2%, positive months 30.3%, worst −$42.5, DD −$275, MC halve 79.0%, ruin 48.6%, IS −$0.121 / OOS −$0.074. Phir bhi clearly negative.

## Base grid (48 configs × gross/spread — `base_grid.csv`)
- **Har ek spread-adjusted config negative hai** (exp −$0.088 se −$0.215/trade). Koi exception nahi.
- MA ablation: 9-EMA retest sabse kam bura; 50-EMA sabse kharab (full-align RR1.5 net −$0.187); 200-EMA kam trades (2.6/day) lekin per-trade similar. "Any MA" (50→9→200 priority) beech me (−$0.118).
- Alignment: full alignment halka sa behtar hai none/p200 se, lekin farak chhota — alignment edge nahi banata, sirf kam nuksan karta hai.
- RR: 1.5 aam taur par 1.0 aur 2.0 dono se behtar gross; net me teeno negative.
- Cap 5/day bind karta hai (signals bahut zyada hain). Uncapped raw expectancy aur bhi kharab hai (MA9/full/RR1.5: 26,515 trades, −$0.114/trade) — cap sirf nuksan ki speed kam karta hai, sign nahi badalta. Cap-first-5 chronological selection hai, ye bhi note karo.

## Ablation (reference = any-MA, full align, RR1.5, spread-adjusted; `ablation.csv`)
Reference: 3,687 trades, win 39.8%, exp −$0.118, avg month −12.3%, worst −$46.7, DD −$455.
- SL swing: −$0.132 (worse). BE at 1R: −$0.123. Trail 1×ATR: −$0.139. TP at S/R: −$0.117. SMA instead of EMA: −$0.111. **Koi exit variant rescue nahi karta.**
- Sessions: NY-only (13–20:30) −$0.096, London-only −$0.123, all-day −$0.108. NY halka behtar, phir bhi negative.
- Cap 3: −$0.131/trade lekin avg month −8.3% (kam trades = slow bleed). Daily loss −$5: −$0.126. Daily target +$5/+$10: −$0.117/−$0.115. Cap3+loss−5+target+5: −$0.130, avg month −8.1%. **Daily limits bleed slow karte hain, edge nahi banate.**
- Gold-only (any-MA): −$0.328/trade, avg month −32.7% — gold ka $0.35 spread aur bada $ risk (avg risk $2.41/trade portfolio me) sabse zyada maarta hai. Forex-only: −$0.089/trade, avg month −9.7%, positive months sirf 3.1%.
- Per-symbol (uncapped, any-MA): sab negative — USDJPY −$0.074, USDCAD −$0.075, EURUSD −$0.100, GBPUSD −$0.106, AUDUSD −$0.114, XAUUSD −$0.288.

## Best config per-symbol / yearly (spread-adjusted; `best_*.csv`)
| Symbol | n | Win% | Exp $ | Total $ | Gross $ | Spread paid $ | Avg risk $ |
|---|---|---|---|---|---|---|---|
| XAUUSD | 803 | 42.8 | −0.153 | −123.2 | +157.8 | 281.1 | 2.41 |
| AUDUSD | 563 | 38.9 | −0.110 | −61.8 | −5.5 | 56.3 | 0.26 |
| EURUSD | 558 | 41.4 | −0.075 | −41.6 | +14.2 | 55.8 | 0.34 |
| USDCAD | 570 | 39.6 | −0.069 | −39.4 | −1.3 | 41.0 | 0.20 |
| GBPUSD | 572 | 40.4 | −0.066 | −37.7 | +19.5 | 57.2 | 0.43 |
| USDJPY | 621 | 39.0 | −0.056 | −34.7 | +5.7 | 40.4 | 0.37 |

Yearly (net): 2024 −$120.5 (exp −$0.103), 2025 −$134.8 (−$0.104), 2026 −$83.2 (−$0.068). Gross teeno saal positive (+73/+41/+79) — har saal spread hi sign flip karta hai. Gold gross sabse bada (+$157.8) lekin spread bhi sabse bada ($281.1); gold-only capped version aur bhi kharab hai (−$0.365/trade) kyunki cap alag (zyada, kharab) gold trades chun leta hai.

## Sach, saaf shabdon me
1. M5 MA-retest signal me gross edge ~+$0.05/trade hai — real ho sakta hai, lekin itna chhota ki normal spread (avg $0.144/trade) use 2.7× se kha jata hai. Half-spread (0.5 pip / $0.175 gold) par bhi negative.
2. Monthly +10% ke liye net +$0.10/trade chahiye; best mila −$0.088. Ye setup monthly 10% ke aas-paas bhi nahi hai — avg month −7% se −12% hai.
3. $100 par risk bhi bada hai: gold avg risk $2.41/trade (2.4% capital), worst month −$38, DD capital se 3× zyada — account pehle hi mahino me khatm hoga (MC ruin 49–64% ek saal me).
4. Koi variant — MA choice, alignment, RR, BE/trail, S/R TP, session, cap, daily limits — sign nahi badalta. Ye multiple-testing ke baad bhi uniformly negative hai, isliye "best config" selection bias ka sawal hi nahi uthta.
5. Agar kabhi scalp try karna hai to shart ye hogi: near-zero spread account + bade SL distance (taaki spread/risk ratio chhota ho) — lekin wo is setup se alag strategy hogi, aur pehle demo/paper par prove karna hoga. Is form me: **mat chalao, demo par bhi ummeed mat rakho.**

## Files
- `base_grid.csv` — 96 rows (48 configs × gross/spread), saare metrics.
- `ablation.csv` — exit/session/cap/limit/symbol/uncapped variants.
- `best_deepdive.csv`, `best_per_symbol.csv`, `best_yearly.csv`, `best_monthly.csv`, `best_trades.csv` — best config (9-EMA/full/RR1.5) detail.
- `ref_*.csv` — reference (any-MA) trades/per-symbol/yearly/monthly.
- `trackF.py`, `trackF_ablation.py` — reproducible engine (seed fixed MC).
