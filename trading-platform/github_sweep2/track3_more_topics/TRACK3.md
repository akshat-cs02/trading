# Track 3 — More GitHub topics sweep (15 Dec 2026)

Topics: trading-strategy, algorithmic-trading, forex-bot, crypto-trading-bot,
quant, backtesting (github.com/topics/<name>; algorithmic-trading aur
crypto-trading-bot topic pages 404 aaye, unke top repos search/rankings se liye).
Phase4 + scaling_bots wale repos repeat nahi kiye (freqtrade, NFI, Jesse,
backtrader, backtesting.py, vectorbt, Hummingbot, OctoBot, smart-money-concepts,
FinRL, EA31337, Waka, gold scalpers aadi excluded).
Third-party code READ-ONLY audit (README/code text padha, execute/import/install
nahi), logics clean reimplement. Raw calculation: koi fees/spread/swap nahi.
Demo/paper only, kuch proven nahi.

Files: `topic_top_repos.csv` (har topic top repos), `audit.csv` (20 naye repos),
`backtest_track3.py`, `results_summary.csv`, `trades_<logic>_oos.csv`,
`monthly_<logic>.csv`, `persymbol_<logic>.csv`.

## Plain verdict

**Is sweep me bhi koi proven edge nahi mila.** Sabse bade naam framework hain
(tool, edge nahi), sabse loud claims ya lookahead (TradingAgents), ya grid/
martingale/no-SL (passivbot, chrisleekr, bbgo, ByTamerFX), ya finetuned
unverifiable (SMC 60–300%/yr). 5 test-layak logics hamare data par: 3 negative,
1 coin-toss, 1 (PSAR flip) halka positive +0.020R lekin −56% DD / worst month
−19% ke saath — 7,159 trades me chhota expectancy, selection-inflated
(5 logics me best), paper-worthy nahi bina forward shadow ke.

## Audit table

| Repo | Stars | Claim | Asli sach | Hamare data par result |
|---|---:|---|---|---|
| TauricResearch/TradingAgents | 126.3k | AAPL +26.6% 3 mahine, Sharpe 8.2 | 1 quarter, 3 mega-cap; baad me users ne lookahead leaks pakde (fundamentals timestamp, FRED revisions, memory, sentiment bina date-window), rerun non-deterministic | Test nahi — LLM pipeline, lookahead class |
| microsoft/qlib | 51.1k | AI quant platform | ML factor platform (equities), intraday strategy nahi; example universes survivorship-prone | Framework, test nahi |
| vnpy/vnpy | 46.7k | Quant platform | Gateway/event framework, koi shipped edge nahi | Framework |
| nautechsystems/nautilus_trader | 32.3k | Backtest=live engine | Consistency ka claim hai, edge ka nahi | Framework |
| QuantConnect/Lean | 23k | Algo engine | Engine+data; alpha user ka | Framework |
| quantopian/zipline | 20.3k | Algo library | 2024-02 se dormant | Framework |
| StockSharp/StockSharp | 11.3k | Algo platform | C# platform, pinned OOS proof nahi | Framework |
| je-suis-tm/quant-trading | 11.4k | 17 strategies | Har script apne cherry instrument/period par, frictionless; unified OOS nahi | Dual Thrust −0.009R, PSAR +0.020R, Awesome −0.004R (neeche) |
| Superalgos/Superalgos | 5.9k | Visual bot platform | Designer tool; edge user-design par | Framework |
| chrisleekr/binance-trading-bot | 5.6k | Trailing grid/momentum | Author khud: profit guarantee nahi, real funds ke liye nahi; trailing-trade = grid averaging-down | REJECT grid |
| Haehnchen/crypto-trading-bot | 3.6k | Indicator strategies | Author: built-ins zyadatar profitable nahi; DcaDipper unlimited buys, koi cap nahi | PSAR/Awesome test hue; DCA reject |
| enarjord/passivbot | 2.2k | Perps market-maker + optimizer | Default `trailing_martingale`: double-down grid re-entry, average price; optimizer = hazaron backtest overfit | REJECT martingale |
| c9s/bbgo | 1.7k | Go bot framework, grid/bollgrid | Grid strategies ka backtest support README me blank — verify hi nahi ho sakta | REJECT grid/framework |
| nkaz001/hftbacktest | 5.2k | HFT tick backtester | Queue/latency simulator; tick data chahiye jo hamare paas nahi | Tool |
| pmorissette/bt | 3.0k | Flexible backtesting | Portfolio blocks framework | Framework |
| stefan-jansen/zipline-reloaded | 2.0k | Maintained zipline | Framework fork | Framework |
| geraked/metatrader5 | 726 | MT5 EAs + backtest reports | README caution: kuch EAs Grid se "forcefully enhance profitability"; BBRSI code me Grid=true default, 20 levels, vol×1.1; params XAUUSD M5 2021–23 tuned | BBRSI bina-grid −0.070R; CEZLSMA-proxy +0.007R |
| KVignesh122/MT5-SMC-trading-bot | 98 | 60–300%+/yr XAUUSD | "Finetuned parameters" ke saath claim, trade list/DD pinned nahi; SMC lookahead risk class | Unverifiable, test nahi |
| NulvexN/Forex-Scalping-EA | 41 | M1/M5 scalping | README me placeholder clone URL, koi result nahi | Marketing, test nahi |
| ntamero/ByTamerFX | 5 | MT5 EA | Source hi nahi; **bina stop-loss**, FIFO recovery, haar par trend-add = averaging; liquidation warning khud deta hai | REJECT no-SL |

Win-rate/RR note: in repos me kahin bhi high win-rate RR≥1 par pinned nahi hai.
Jahan win-rate banta hai wahan geometry hai — grid basket TP (passivbot/bbgo/
chrisleekr), no-SL FIFO close (ByTamerFX), ya DCA dip-buy (Haehnchen).
Hardcoded/marketing: NulvexN placeholder, KVignesh finetuned claim.
Survivorship: qlib/zipline equity examples, passivbot coin universe.
Lookahead: TradingAgents (documented, baad me fix hue).

## Clean reimplementations — backtest setup

Data (poora historical, M15): forex 5 + XAUUSD spot 2018-06/11 → 2026-11-27
(200k bars/symbol, ForexSB), BTC/ETH 2017-08 → 2026-12-01, SOL 2020-08 →
2026-12-01. `~/workspace/trading-platform/data` me sirf refresh slices hain,
isliye full history manifest wale source paths se li (data_manifest.csv).
OOS 2021-01-01 → end (72 months), pehle ka data sirf indicator warmup.
Signal closed bar par, entry next bar open, SL intrabar pehle check
(conservative), same-UTC-day flat, long+short, 1 position ek time par
($100 account), user ka 2-SL/day rule, risk 1% equity/trade
(lot equity ke saath scale: $100 base, $200 par 2x, $1000 par 10x equivalent),
raw — koi charges nahi.

Logics:
1. **Dual Thrust** (je-suis-tm): prev-day range breakout k=0.5, din ka pehla
   break, SL 1×ATR14, TP 1.5R.
2. **BBRSI bina-grid** (geraked): BB(500,2)+RSI(7) band ke andar wapas cross,
   original SL formula, TP 1R (original TPCoef=1), grid OFF.
3. **PSAR flip** (je-suis-tm/Haehnchen): Wilder SAR (0.02/0.2) flip,
   SL 1.5×ATR, TP 1.5R.
4. **Awesome zero-cross** (Haehnchen): AO(5,34) zero cross, SL 1.5×ATR, TP 1.5R.
5. **CEZLSMA-proxy** (geraked): Heikin-Ashi close ka ZLSMA(50) cross +
   Chandelier(22,3) direction agreement, SL 1.5×ATR, TP 1.5R. (Proxy hai —
   original MQL indicator exact nahi.)

## Results (OOS 2021–2026, $100 start, raw)

| Logic | Trades | Win% | Exp R | Avg month % | Worst month % | Pos months | Max DD | $100 final |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Dual Thrust | 5,997 | 39.7 | −0.009 | −0.75 | −24.0 | 47.2% | −79.9% | $37.75 |
| BBRSI bina-grid | 626 | 48.7 | −0.070 | −0.61 | −3.6 | 34.7% | −40.0% | $63.77 |
| PSAR flip | 7,159 | 41.1 | **+0.020** | +1.95 | −19.1 | 55.6% | −56.0% | $250.53 |
| Awesome zero | 6,919 | 40.2 | −0.004 | −0.55 | −17.8 | 43.1% | −79.4% | $44.45 |
| CEZLSMA-proxy | 7,022 | 40.5 | +0.007 | +0.61 | −24.1 | 51.4% | −63.3% | $96.07 |

Padhna kaise hai:
- Win% sab me ~40–49% hai RR 1–1.5 par — kahin 70–90% win nahi, kyunki
  grid/no-SL/chhota-TP geometry hatayi gayi hai. Yahi in repos ke claims ka sach hai.
- PSAR ka +0.020R sabse kam-bura hai lekin 100 trades/mahina, −56% DD,
  worst month −19%: $100 → $250 chhe saal me, beech me aadha account gaya.
  5 logics me best chuna gaya hai (selection), aur itna chhota expectancy
  kisi bhi real friction me ghul jayega (raw rule ke hisaab se charges
  calculate nahi kiye, lekin number ka size khud warning hai).
- BBRSI grid hatate hi −0.070R: original ki profitability grid se thi,
  signal se nahi. XAUUSD par bhi ~0/negative.
- Dual Thrust/Awesome negative; CEZLSMA-proxy coin-toss ke paas.
- Koi logic 10%/month ke aas-paas bhi nahi; best avg +1.95%/month
  bhayankar DD ke saath.

## Verdict

1. Naye topics se bhi wahi pattern: bade stars = framework, bade claims =
   grid/martingale/no-SL/lookahead/finetuned.
2. Koi repo adopt nahi, tracker/shadow me change recommend nahi.
3. PSAR flip ekmatra halka-positive hai; agar kabhi forward paper-shadow
   chahiye to ye candidate hai, lekin pehle se chal rahe shadows se behtar
   saboot iska nahi hai — proven bilkul nahi, demo/paper only.
