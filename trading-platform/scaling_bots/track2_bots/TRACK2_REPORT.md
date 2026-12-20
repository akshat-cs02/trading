# Track 2 — Twitter/GitHub high win-rate forex/gold bots audit (14 Dec 2026)

**Plain verdict: 70–98% win-rate wale naye bots me se ek bhi user rules
(RR ≥ 1, no grid/martingale/averaging-down, intraday same-day exit, raw
calculation) par hamare data par edge nahi dikhata.** High win rate har jagah
teen cheezon se kharida hua hai: (1) chhota target / bada stop, (2) grid /
martingale / DCA averaging-down, ya (3) cherry-picked chhota period /
compounding backtest. Jo logics rules me fit hue, unki clean reimplementation
OOS 2021–2026 me expectancy **−0.04R se +0.01R** ke beech hai — coin toss ke
aas-paas, aur $100 account par gold ka per-trade risk hi $4–$11 hai, isliye
drawdown account se kai guna bada hai. Demo/paper only, kuch proven nahi.

Rules applied: raw P&L only (koi fees/brokerage/spread/swap nahi kata),
intraday forex+gold, long+short, same-day exit (21:00 UTC force-close),
RR ≥ 1, no grid/martingale. Third-party code **execute/import/install/download-run
nahi hua** — sirf web pages/README/params read-only padhe gaye; saari backtest
logic apni clean Python hai (`backtest_track2.py`). Phase 4 ke 15 repos
(freqtrade, Jesse, NFI, E0V1E, smart-money-concepts, Hummingbot, OctoBot,
FinRL-X, FreqAI, DeepAlpha, backtrader, backtesting.py, vectorbt, NASOSv5,
freqtrade-strategies) repeat nahi kiye.

Twitter/X note: web search se koi direct X post with verifiable bot logic nahi
mila; social.search Instagram/Facebook/Threads cover karta hai (X nahi). Social
claims BRTAlgo (Instagram) aur GASSAK V5 (Facebook group) se liye gaye hain.

---

## 1. Audit table — 18 naye bots/repos

| # | Bot (source) | Claim | Asli logic / win rate kis RR par | Verdict |
|---|---|---|---|---|
| 1 | EA31337 (GitHub, 1,405★) https://forexr.com/expert-advisors/ea31337-ea31337 | 35+ optimised strategies, EURUSD default | Multi-strategy framework, 300+ params, EURUSD par optimised, "unknown market conditions" khud kehta hai; koi pinned result nahi | Tool/overfit surface, edge ka saboot nahi. Single logic nahi, backtest nahi kiya |
| 2 | GoldenKafle (GitHub ryankafle) https://forexr.com/expert-advisors/goldenkafle-ryankafle | Prop-firm gold EA, koi win% claim nahi | EMA trend + ADX + M15 swing breakout + ATR expansion + RSI; ATR SL/TP, trailing, BE; no grid/martingale | Rules-fit → reimplement kiya (proxy), **−0.039R** |
| 3 | GoldScalperM15 (GitHub Kla1524) https://forexr.com/expert-advisors/goldscalperm15-kla1524 | Koi win% claim nahi; 0.5% risk/trade | Asian 00–08 range breakout, 1 trade/day, SL=4×ATR, TP=0 (time exit 20:00), daily-ATR≥1.6% filter | Rules-fit (TP=1R lagaya) → **+0.007R**, gold-only −0.006R; median gold risk $10.51/trade = $100 ka 10.5% |
| 4 | WHAM-FX Gold Scalper (GitHub) https://forexr.com/expert-advisors/wham-fx-gold-scalper-wham-fx | "AI" naam, trading default OFF, koi result nahi | EMA9/21 + RSI 55/45, ATR SL/TP, 0.01 lot; README minimal, AI logic code me nahi | Rules-fit → reimplement, **−0.009R** (gold −0.048R) |
| 5 | Deriv Trading Bot (GitHub Mundia1) https://github.com/mundia1/deriv-trading-bot/blob/HEAD/README.md | SELL-only 66.7% win, PF 4.056 | Sirf 18 trades, synthetic R_50 index, BUY jodte hi PF 1.029; cherry side + tiny sample | Logic rules-fit → long+short reimplement, **−0.001R** all, gold +0.033R lekin DD −$218/$100 |
| 6 | ALGO-TRADE-BOT-INDIA (GitHub) https://github.com/atharva-balodi/algo-trade-bot-india-/blob/HEAD/README.md | "85% accuracy, 100 trades/sec" | README me example/format numbers, NIFTY scope (user scope ke bahar), koi real backtest output pinned nahi | Hardcoded/marketing claim, reject |
| 7 | XAUUSD Martingale Grid (GitHub coler07) https://forexr.com/expert-advisors/xauusd-martingale-grid-coler07 | Basket TP se "win" | 0.01 lot, ×2 multiplier, $5 grid step, max 8 orders, **koi individual SL nahi** | REJECT: martingale. $40 adverse gold move = **−$2,510** basket loss (25× $100 account) |
| 8 | Tabranij Gold EA (GitHub surgabot) https://forexr.com/expert-advisors/tabranij-gold-ea-surgabot | Multi-strategy GT v1.11 | Martingale multiplier 2.0, max 5 steps, grid layering + breakout/zigzag | REJECT: martingale/grid |
| 9 | XAUUSD Auto Trader (GitHub) https://forexr.com/expert-advisors/xauusd-auto-trader-ibadnarpatih-create | Triple-EMA + ADX "smart recovery" | Recovery = martingale, fixed steps par lot double; hardcoded licence check | REJECT: martingale |
| 10 | GoldenMartingaleTrader (MQL5) https://www.mql5.com/en/market/product/209541 | "Controlled martingale grid" | EMA9/21 direction, 0.8×ATR grid step, ×1.6 lot, 4 layers, basket TP 0.5×ATR, 12% equity circuit-breaker | REJECT: TP basket ka 0.5 ATR, haar ek event me −12% account; RR≪1 geometry |
| 11 | Gold Hybrid Engine (MQL5) https://www.mql5.com/en/market/product/196543 | Adaptive grid + hedge + basket recovery | BUY+SELL dono, soft-martingale progression, averaging zones; khud risk warning deta hai | REJECT: grid/martingale/hedge-averaging |
| 12 | Waka Waka EA (commercial) https://therobotictrader.com/waka-waka-ea-review · https://tradebotscore.com/expert-advisors/waka-waka-ea/ | 7,500%+ / 65 mahine profit, win 74–84% | BB35+RSI20 contrarian first entry, phir 9-trade grid, 35-pip spacing, lot multiplier 2×; avg win $13.93 vs avg loss $63.13 (Smart TP) | REJECT + saboot: developer ka apna MQL5 signal **Oct 2026 me −99%** blow hua; equity DD 57–91% teen accounts par |
| 13 | AI Gold Scalp Pro EA (MQL5 reseller page) https://cheaperforex.com/product/ai-gold-scalp-pro-ea-mt5/ | 89.2% long / 86.2% short win, PF 2.02, 22-yr backtest | Breakout pending orders + "deep learning" filter, closed source; Feb 2026 release, sirf 1 review, live record ban raha hai | Unverifiable: 89% win + PF 2.02 ka matlab avg loss ≈ 4× avg win (RR≪1) — arithmetic khud bolta hai |
| 14 | SlingShot Gold (MQL5, free) https://www.mql5.com/en/market/product/209903 | **88.7% win 2024–2026 backtest**, no martingale/grid | 5 pullback engines M1/M2/M5, hard SL, time-based exits; min $1,000 per 0.01 lot khud kehta hai; avg win/loss publish nahi | Pullback logic proxy reimplement: RR 1.5 par win **40.2%**, −0.012R. 88.7% sirf chhote TP/time-exit geometry se aa sakta hai (diagnostic §3) |
| 15 | Gold Fish Scalp EA https://eaforexstore.com/product/gold-fish-scalp-ea-mt4/ | 80.33% win, $50 → $95.35 million, DD 2.51% | Breakout+trend M1/M5, closed source, 11 mahine | REJECT: compounding fantasy — $50 se $95M matlab lot har jeet par badha; $100/0.01 frame me meaningless |
| 16 | Gold Ambush EA (verified portfolio) https://confirmedtrades.com/p/00003_gold-ambush-ea-ea-275d150 | 88.7% win, +222.86% | 1,486 trades, avg hold 11 min, SL hai TP nahi, **PF sirf 1.1, max DD 44.3%**, avg loss avg win se bahut bada | Win rate asli hai, paisa nahi: 88.7% win par bhi PF 1.1 — ek haar ~8 jeet kha jaati hai |
| 17 | BRTAlgo Gold Scalper (Instagram/social) https://www.instagram.com/p/Dgf8CZ5j2a5/ | 92% win, +210% profit, 30+ trades/day | SL 5–15 pips, TP 8–25 pips claim, koi verified account/link nahi, sirf graphic | Unverifiable marketing; 92% win is SL/TP par tabhi jab haar chhupayi/average ki jaye |
| 18 | GASSAK V5 Scalper King (Facebook group) https://www.facebook.com/groups/1567708210416592/permalink/2598017700718966/ | 94.52% win, $1,000→$13,561 ek mahine me | M5, 146 trades, **relative DD 77.34%**, sirf Mar 2026 cherry month | REJECT: 77% DD ke saath 94.5% win = bada SL/grid geometry; ek mahina sample |
| + | Golden Liquid EA https://outletforexshop.com/product/golden-liquid-ea-v1-0-mt4-build-1492original/ | 91.7% win, 20,879 trades | Scalping + **DCA position management**, auto-lot compounding $500→$24.4M claim | REJECT: DCA averaging-down |
| + | Gold Scalper Trading v1.0 https://ea-forexlab.com/2024/09/18/free-download-expert-advisor-mt4-forex-gold-scalper-trading/ | **98.19% win**, PF 2.89 | TP ~$1.00, SL ~$30 at 0.01 lot gold = **1:30 RR**; avg win +$1.00, avg loss −$18.83; 5 stop-outs = 99.9% gross loss | Textbook case: breakeven ke liye 96.8% win chahiye; ek SL = 30 jeet |
| + | TwisterPro Scalper https://unlockea.com/product/twister-pro-ea/ | 80% win live, PF 2.02, +84% | 105 trades/39 weeks, DD 19.48%, $200 account, closed logic | Sabse kam-bura claim, lekin 105 trades chhota sample, logic band hai — reimplement nahi ho sakta, proven nahi |
| + | AVA AIGPT5 / XAUUSD HF Scalper https://bestmt4ea.com/product/ava-aigpt5-ea/ · https://rbot.cc/product/xauusd-high-frequency-scalper-ea/ | 80.3% / 81% win, PF 10.61 / 3.59 | AVA: 63.2% modelling quality, long-only gold bull period; HF: momentum+grid, independent test me win 58.4% PF 1.14 | Cherry period + low-quality backtest / grid |

---

## 2. Clean reimplementations — OOS 2021-01-01 → 2026-11-27, raw, $100 / 0.01 lot

Data: ForexSB M15 (EURUSD, GBPUSD, AUDUSD, USDCAD, USDJPY, XAUUSD spot).
Signal close → entry next bar open; intrabar SL pehle; 21:00 UTC same-day
force-exit; ek position/symbol; per-day cap strategy ke hisaab se (Asian 1,
baaki 2–3 per symbol). **Trade count bada hai kyunki 6 symbols ek saath chale
hain — $/week ko ~1 trade/day frame se mat padho; expectancy R aur DD hi asli
comparator hain.** Gold par median risk/trade $3.7–$10.5 hai, matlab $100
account par ek SL = 4–11% account.

| Logic (source bot) | Trades | Win% | Avg win $ | Avg loss $ | Exp R | Total $ (fixed 0.01) | $/week | Pos months | Worst month $ | Max DD $ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Asian breakout (GoldScalperM15, SL 4ATR, TP 1R) | 8,553 | 50.3 | +4.05 | −3.89 | **+0.007** | +939 | +3.05 | 54.9% | −174 | −547 |
| EMA9/21+RSI (WHAM-FX, SL 1.5ATR, TP 1.5R) | 18,851 | 40.6 | +2.44 | −1.72 | −0.009 | −584 | −1.90 | 42.3% | −146 | −843 |
| Swing breakout+ADX (GoldenKafle proxy, TP 1.5R) | 13,315 | 39.2 | +2.77 | −1.88 | −0.039 | −811 | −2.63 | 32.4% | −236 | −1,211 |
| Trend pullback (SlingShot proxy, TP 1.5R) | 25,108 | 40.2 | +2.49 | −1.69 | −0.012 | −133 | −0.43 | 49.3% | −298 | −564 |
| EMA+MACD+RSI (Deriv bot, long+short, TP 1.5R) | 16,901 | 41.0 | +2.53 | −1.64 | −0.001 | +1,268 | +4.12 | 53.5% | −188 | −224 |
| Waka first-entry, NO grid (BB fade, TP 1R) | 8,247 | 49.5 | +2.18 | −2.21 | −0.015 | −318 | −1.03 | 42.3% | −189 | −454 |

Gold-only split (`results_by_universe.csv`): Asian −0.006R, WHAM −0.048R,
Kafle −0.053R, Pullback +0.002R, Deriv +0.033R, Waka-nogrid −0.037R.
Deriv gold ka +$1,318 total bhi DD −$218 ke saath aata hai — $100 account
raaste me hi khatam ho jayega, total sirf fixed-lot arithmetic hai, survivable
equity path nahi. Saal-wise: koi logic har saal positive nahi; Deriv ka paisa
2025–26 gold volatility se hai (2021–24 mila ke ~0), Asian ka 2026 se.

Per-trade $ me: Asian +$0.11/trade, Deriv +$0.08/trade, baaki negative.
~5 trades/week (1/day) par ye **+$0.4–0.6/week** banta hai — aur wo bhi
$200–$550 drawdown ke badle, $100 account par possible hi nahi.

## 3. Win rate kaise banta hai — diagnostic (RR<1, sirf samjhane ke liye)

Wahi pullback entries, TP sirf **0.25R** (chhota target, bada SL — user rule ke
khilaf, sirf audit): win rate 40.2% → **77.2%** ho gaya, avg win +$0.44,
avg loss −$1.67, total **−$1,197**, expectancy −0.031R. Matlab 77–89% win
rate koi edge nahi hai — target chhota karte hi win rate apne aap badh jata
hai aur paisa aur tez ghata hai. Gold Scalper Trading (98.19% win, TP $1 /
SL $30) aur Gold Ambush (88.7% win, PF 1.1) isi geometry ke live saboot hain.

## 4. Grid/martingale arithmetic (`grid_martingale_arithmetic.csv`)

- **coler07 martingale grid** (0.01, ×2, $5 step, 8 levels, no SL): gold pehle
  entry se $40 against gaya to basket loss **−$2,510** = $100 account ka 25×.
  Margin pehle hi khatam hoga; "win rate" tab tak 100% dikhega jab tak blow nahi hota.
- **Waka grid** (9 trades, 35-pip spacing, multiplier 2×, base 0.01): price
  315 pips against gaya to open loss **−$242** = 2.4× account. Asliyat me
  developer ka signal Oct 2026 me −99% hua — ye arithmetic live ho chuka hai.
- **GoldenMartingaleTrader**: basket TP 0.5×ATR, circuit-breaker −12% equity
  per basket — jeet chhoti-chhoti, haar ek baar me account ka 12%.

## 5. Verdict

1. **Koi naya bot adopt karne layak nahi.** Rules-fit logics (Asian breakout,
   EMA/RSI, swing breakout, pullback, EMA/MACD/RSI, BB fade) sab OOS me
   expectancy ≈ 0 ya negative hain, RR ≥ 1 lagate hi win rate 39–50% par aa
   jata hai — 70%+ claim geometry ka khel tha, signal ka nahi.
2. High win-rate claims ka pattern har baar wahi hai jo Phase 4 me mila tha:
   chhota TP/bada SL, grid/martingale/DCA, cherry period, ya compounding
   backtest ($50→$95M). Waka Waka ka Oct 2026 blow-up iska sabse saaf live saboot hai.
3. $100 / 0.01 lot par gold intraday ka risk/trade hi $4–$11 hai; in bots ko
   6 symbols par chalana DD ko account se kai guna bada kar deta hai. Koi bhi
   config $5–6/week reliably nahi deta; sabse kam-bura Asian breakout hai
   (+0.007R) lekin wo bhi coin toss hai, proven edge nahi.
4. Tracker/paper-shadow me koi change recommend nahi. TwisterPro jaisa
   selective closed-source EA (105 trades) aage demo-watch ke layak ho sakta
   hai, lekin logic band hai isliye verify nahi ho sakta.

Files: `backtest_track2.py`, `results_summary.csv`, `results_by_universe.csv`,
`results_per_symbol.csv`, `grid_martingale_arithmetic.csv`, `trades_*.csv` (7 files).
