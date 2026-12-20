# Trading Project — Complete Handover (Sab Kuch Ek ZIP Me)

Ye ZIP ek trader ke poore project ka handover hai: historical data, khud ka banaya candlestick/backtesting platform, saari strategy research reports + code, paper-trading trackers, aur ek Indian-index OI bot ka code. Ye README dusre AI (ya insaan) ke liye likhi hai taaki wo bina puche kaam aage badha sake. Language Hinglish + English mix hai, jaise user bolta hai.

**Date of snapshot: 19 Dec 2026.** Paper-test state 18 Dec 2026 close tak ka hai.

---

## 1. User ka goal aur frame (sabse important — pehle ye padho)

- User intraday trader hai (4 saal ka experience, uske kehne par). **Trading matlab intraday forex pairs + gold: buy/sell, long/short, same-day exit.** Delivery stocks / swing trading NAHI chahiye. Crypto (BTC/ETH/SOL) data bhi hai aur kabhi-kabhi scope me aata hai.
- **Capital frame: $100 start, 0.01 lot. Lot equity ke saath scale hota hai — $200 par 0.02, $1000 par 0.10.** Hamesha $100 fixed mat samjho.
- **RAW calculation only: koi fees, brokerage, spread, swap, charges calculate NAHI karne. $1 profit hai to $1 hi count hoga.** Ye user ki sakht instruction hai, baar-baar boli gayi hai. Reports me kuch purane numbers spread-adjusted hain — unhe raw headline mat banao, aur naye tests me charges bilkul mat katao.
- **Target: achha win rate + achha return dono.** Monthly ~10% average ki ummeed hai (20–30% na mile to kam se kam ~10%). Profit har hafte zaroori nahi, losing weeks accepted hain. Daily 1% / weekly 5–6% ki baat bhi hui thi.
- **Strategy design delegated hai (14 Dec 2026):** stop-loss, target, pair — sab agent decide kare. User ko sirf result se matlab hai: win rate aur return. Isliye purani RR>=1:1 wali pabandi ab user-imposed constraint nahi hai; har exit style test ho sakta hai (chhota target high win-rate samet). Lekin win rate hamesha uske RR/payoff ke saath dikhana hai — chhote target se kharidi win rate ko edge mat bolo.
- **Multi-entry rule (user, 14 Dec):** din me saari entries lo, koi 1-trade/day rule user ka nahi hai — lekin **2 stop-loss hit hote hi us din ke baad koi naya trade nahi.**
- **Backtest hamesha POORA historical data use karke**, aur result table format: **Pair | Month | Trades | Win% | Starting Capital | Profit $ | Ending Capital.** Agar kisi timeframe ka data chhota hai (jaise forex/gold M5 sirf Mar 2024 se), coverage pehle batao, result ke baad nahi.
- **Demo/paper only.** Kuch bhi proven nahi hai. Real money ki salah kabhi mat do, profit guarantee kabhi mat karo.
- **Gold spot (XAUUSD) aur gold futures (GC=F) kabhi mix mat karo** — alag series hain.
- User direct Hinglish bolta hai (Roman ya Devanagari, din ke hisaab se). Usi script/register me jawab do. Numbers pehle, plain verdict, hype nahi, bade-capital percentage lecture nahi. User khud check karke galti pakadta hai — jo bhi do, checkable do (code + data + table).
- Third-party repo code **execute/import/install mat karo** — read-only audit karo, logic clean reimplement karke apne data par test karo.

---

## 2. ZIP me kya-kya hai (folder map)

```
trading-everything/
├── README.md                  <- ye file
├── trading-platform/          <- main project: platform + research + paper trackers
│   ├── platform/              <- FULL platform source (standalone.html + server.py + app.js + overlays.js)
│   ├── data/                  <- refresh bars + crypto M5/M1 sub-bars (canonical data forex-gold/ me hai)
│   ├── *.md reports           <- RESEARCH_REPORT, PHASE2/3, QA, VALIDATION, YAHOO_VERIFICATION, INDICATORS
│   ├── research/ results/ backtest/ structure/ phase2/ phase3/   <- early deep-research code+results
│   ├── phase4_github_ml/      <- GitHub audit + ML meta-labeling (PHASE4_REPORT.md)
│   ├── phase4_daily1pct/      <- daily 1% feasibility (DAILY_1PCT_REPORT.md)
│   ├── phase4_yahoo/          <- Yahoo data verification
│   ├── micro100/              <- $100/0.01 lot intraday (MICRO100_REPORT.md)
│   ├── finsight_v2/           <- FinSight bug audit + clean ICT reimplementation
│   ├── monthly10/             <- monthly 10% test (MONTHLY10_REPORT.md)
│   ├── scaling_bots/          <- lot-scaling + Twitter/GitHub bots audit
│   ├── freestyle/             <- win-rate vs return frontier, 560 configs (FREESTYLE_REPORT.md)
│   ├── multi_entry/           <- multi-entry + 2-SL rule backtest
│   ├── btc5m_prediction/      <- BTC 5-min prediction-market accuracy test
│   ├── github_sweep2/         <- bada GitHub sweep, 42 repos (GITHUB_SWEEP2_REPORT.md)
│   ├── paper_tracker/         <- W1/D1 Donchian paper tracker (code + state.json)
│   ├── meta_shadow/           <- ML meta-labeling paper shadow (frozen logreg)
│   ├── intraday_shadow/       <- London ORB RR3 paper shadow ($100)
│   ├── intraday_shadow_rr1/   <- London ORB RR1 paper shadow ($100, lot scale)
│   └── scalp_shadow_2sl/      <- M5 scalping + 2-SL rule paper shadow + MONTHLY_TABLE.md
├── platform-simple/           <- SIMPLE platform source (sirf candlesticks, koi trendline/ICT/SMC/indicator nahi)
├── forex-gold/                <- saara raw/canonical historical data + early research
│   ├── multi-asset/data/      <- CANONICAL platform data (9 symbols + extra, W1/D1/H4/H1/M15)
│   ├── forexsb/               <- ForexSB/Dukascopy raw intraday CSVs (M1/M5/M15/M30/H1/H2/H4)
│   ├── spot-max/              <- gold spot maximum history (D1 2004 se) + RR research
│   ├── multi-asset/           <- 15-symbol strategy test reports (TABLE.md, REPORT.md)
│   └── *.csv                  <- Yahoo daily (EURUSD/GBPUSD/USDJPY/USDINR/GC=F futures)
├── trading-bot/               <- Indian index OI-first intraday bot (NIFTY/BANKNIFTY/SENSEX)
├── scoreboard/                <- paanchon paper tests ka ek-page scoreboard (paper_scoreboard.html)
└── finsight-audit/            <- FinSight repo audit reports (78.4% claim false nikla)
```

**ZIP me jaan-bujh kar nahi hai:** regenerable caches (.pkl/.npy/.npz feature stores), third-party repo clones (repos_readonly), Binance raw archive zips (unhi se bane M5/M1 CSVs shamil hain), phase3 ke duplicate data snapshots, __pycache__/.git/.venv. Koi API key/secret/password nahi hai.

---

## 3. Data — kya hai, kitna hai

Platform ke 9 symbols: **EURUSD, USDJPY, GBPUSD, AUDUSD, USDCAD, XAUUSD (spot), BTC, ETH, SOL.** Timeframes W1/D1/H4/H1/M15 canonical, plus M5/M30/M1 sub-bars replay/scalping ke liye.

| Data | Kahan | Coverage |
|---|---|---|
| Canonical OHLC (platform server yahi padhta hai) | `forex-gold/multi-asset/data/` | EURUSD D1 1980 se, USDJPY 1987 se, gold spot D1 2004 se, BTC/ETH Aug 2017 se, SOL Aug 2020 se; Dec 2026 tak. Extra symbols bhi hain (USDCHF, NZDUSD, ADA, XRP, BNB, DOGE...) |
| Refresh/gap bars + crypto sub-bars | `trading-platform/data/` | 10/13 Dec 2026 refresh files, BTC/ETH/SOL M5 (2017/2020 se) + M1 (Jun–Dec 2026), forex/gold M5/M30/M1 refresh |
| ForexSB raw intraday | `forex-gold/forexsb/` | 6 symbols (5 majors + XAUUSD spot) × M1/M5/M15/M30/H1/H2/H4. **200k-bar cap: M1 sirf ~6.5 mahine, M5 Mar 2024 se, M15 ~2018 se, M30/H1/H4 ~2010 se.** H2 M30 se aggregate hai, native nahi |
| Gold spot max history | `forex-gold/spot-max/` | D1 11 Jun 2004 se (Kaggle MT4 M1 aggregate + ForexSB splice), H1/H4 2010 se, M15 2018 se |
| Yahoo daily | `forex-gold/*.csv` | EURUSD/GBPUSD/USDJPY/USDINR + GC=F **futures** (spot nahi!), 2021–2026 |

Data quality: 45 series / ~3.19M bars, 0 invariant errors (NaN, high<low, non-monotonic sab check hue — `trading-platform/VALIDATION_REPORT.md`). Yahoo se cross-check hua hai, charts sahi hain (`YAHOO_VERIFICATION.md`; dhyan: Yahoo forex "close" day-start price hota hai, 1-day shift karke compare karna padta hai). XAUUSD D1 me Sep–Oct 2025 ka hole same-source bars se patch hai. Volume tick/bar-count hai, exchange volume nahi; gold tick volume aksar constant hai.

**Coverage ki sachai jo user ko pehle batani hai:** forex/gold M5 sirf Mar 2024 se hai, isliye M5 scalping backtest chhota padta hai. M15 2018 se, H1 2010 se hai — lamba test chahiye to wahi logic M15/H1 par chalao.

---

## 4. Platform kaise run kare

Do versions hain: **full** (`trading-platform/platform/`, auto S/R, trendlines, BOS/CHoCH, sweep, FVG, order blocks, indicators, drawing tools, replay) aur **simple** (`platform-simple/`, sirf candlesticks + zoom/pan + crosshair + replay, koi concept/overlay nahi — user candles/data ki galti check karne ke liye ye use karta hai).

1. **Sabse asaan:** `standalone.html` double-click karo. Browser me khulta hai, internet nahi chahiye, recent-window data embedded hai (full history nahi).
2. **Full history:** terminal me project root se `python3 trading-platform/platform/server.py`, phir browser me `http://127.0.0.1:8765`. Sirf Python 3 chahiye. Server canonical data `forex-gold/multi-asset/data/` se aur refresh bars `trading-platform/data/` se padhta hai — folder structure aise hi rakho warna paths tootenge.
3. Simple version ke liye `platform-simple/standalone.html` double-click; uska server bhi wahi data paths expect karta hai.

Features: symbol/timeframe selector, price-axis drag zoom, time-axis drag zoom, pinch, crosshair price/time tags, replay do mode me — **live forming candle** (lower-timeframe data se banti hui) aur **Skip** button (seedha next candle). Sab overlays/indicators replay-safe hain (future bars leak nahi hote, truncation tests pass hue — `QA_REPORT.md`).

---

## 5. Ab tak ke main results (numbers me, raw calculation)

**Plain sach: high win rate aur high return ek saath nahi milta. Monthly 10% average kahin nahi mila. Honest intraday band ~+1–4%/month average hai aggressive-but-sane risk par, bade worst months ke saath. Kuch proven nahi, sab demo/paper hai.**

### Best configs (OOS 2021–2026, $100 start, lot scale, raw)
| Config | Win% | Avg/month | Worst month | $100 se final | Note |
|---|---:|---:|---:|---:|---|
| London opening-range breakout M15, RR3 | 43.5% | +4.74% | −38% | $836 | Return-max; range 12:30–13:30 IST, SL 30 pips/gold $3, din ka pehla signal, same-day flat |
| London ORB RR1 | 51.7% | +1.77% | −38.5% | $206 | Win-rate/return balance ki recommendation |
| Portfolio mix (ORB+meta+sweep) | 46.3% | +2.14% | −8.8% | $400 | 63% months positive, diversification asli hai |
| ICT sweep+FVG + ML meta RR2 | 45.9% | ~+1% median | −7.8% | $183 | Sabse kam DD, lekin 0.3 trades/day |
| W1 Donchian20 fixed 3R (swing-ish, reference) | — | — | −3.6% | 10,000→15,006 (1% risk) | Zyadatar crypto+gold long beta, forex-only ~0 |
| D1 Donchian + ML meta-label filter | — | — | −3.3% | 10,000→18,262 | +0.491R, 67.6% pos months; daily leg asli sample, weekly leg unproven |

Exit frontier (same London ORB entries): RR0.25 win 78.1%/−0.46% per month → RR0.5 win 66.1%/+1.10% → RR1 win 51.7%/+1.77% → RR3 win 43.5%/+4.74%. **Win rate chhote target se kharida jata hai, return nahi.** Partial+breakeven/trailing expectancy nahi badhate.

### Kya fail hua (dobara mat chalao bina nayi wajah ke)
- **ICT/SMC intraday** (FVG retest, order block, kill-zone sweep+MSS, premium/discount): OOS negative, median −0.11R se −0.71R. Auto S/R drawing aid hai, signal nahi (random levels se behtar bounce nahi).
- **M5 scalping 9/50/200 MA + 2-SL rule:** 23 months (2025–26) me $100→$192, win 60.9% — lekin **poora data Apr 2024 se chalane par ruin $19.86**, M15 2019–2026 bhi ruin. 23-month result luck/regime tha. Table: `scalp_shadow_2sl/MONTHLY_TABLE.md`.
- **Multi-entry (saari entries):** London ORB/ICT/mix par ruin — edge din ke pehle breakout me hai, baaki late/correlated hain. Sirf scalping par 2-SL rule circuit-breaker ka kaam karta hai.
- **Gold chhota target ($1–5):** best gross +$0.02/day, kuch khaas nahi.
- **S/R bounce + volume decline + dynamic exits:** $0.035/week, 98 months me ek bhi 10%+ nahi.
- **BTC 5-min prediction market:** window-start accuracy best 52–53%, selective 20 trades/day par 57.2%. 80% kahin nahi. Late entry par 88–96% accuracy milti hai lekin share tab 85–95c ka hota hai — 85c par 8/10 sahi = loss. Accuracy bina entry price ke bekaar hai.
- **GitHub/Twitter bots:** kul 75 repos audit hue (15 + 18 + 42). Ek bhi best config ko OOS nahi haraata. High win-rate claims ke peeche chhota target/bada SL, grid/martingale, lookahead, hardcoded numbers ya cherry-picked period nikla. intelligent-trading-bot saaf framework hai lekin BTC/gold har config ruin.
- **FinSight repo:** 78.4% accuracy hardcoded thi; paper-trading me TP-before-SL bug user ne khud pakda (buggy win 77.3% vs fixed 33.5%). Fixed ICT logic OOS −0.050R. Sirf ML agreement filter bacha.
- **ML direction prediction:** coin toss (50.5–51.3%, AUC ~0.51) har baar. ML **meta-labeling** (take/skip filter) hi ek promising cheez hai.
- **Funded-firm simulation:** expected payout $77–148/month on $10k (0.8–1.5%) bust months samet. Survivor ka achha month ~10% sach hai, average nahi.
- **Daily 1%/weekly 5–6%:** sustainably nahi banta; best config ~$1.10/week raw $100 par.
- **EOD OI rules (Indian index):** ~1,200 din, combined 49.3% — coin toss, question closed.

Selection warning: ab tak 2,331+ configs try ho chuke hain, top numbers selection-inflated hain, forward return kam hone ki poori sambhavna hai. Holdout decay 2021–24 → 2025–26 me ORB −54%, meta −47%.

### Paper tests — current state (18 Dec 2026 close)
Paanch tests chal rahe hain, roz subah ~07:55 IST auto-update hote the (cron is ZIP me nahi hai, sirf code+state hai). Scoreboard: `scoreboard/paper_scoreboard.html`.

| Test | Start | Equity | Trades | Win% | Judge |
|---|---|---:|---:|---:|---|
| London ORB RR3 (`intraday_shadow/`) | 14 Dec | **$118.11** / $100 | 5 | 80% | 30–50 trades |
| London ORB RR1 (`intraday_shadow_rr1/`) | 14 Dec | **$107.86** / $100 | 5 | 80% | 30–50 trades |
| M5 scalping 2-SL (`scalp_shadow_2sl/`) | 15 Dec | **$102.81** / $100 | 30 | 73.3% | 100+ trades (long-data ruin warning ke saath) |
| Donchian W1/D1 tracker (`paper_tracker/`) | 13 Dec | 10,000 realized, MTM ~9,991.61 | 0 closed, 4 open | — | 6+ months, kill criteria pre-registered |
| ML meta shadow (`meta_shadow/`) | 13 Dec | ~9,976.46 MTM | 2 TAKE, 2 SKIP | — | 6+ months + 30 closed |

Open tracker positions (18 Dec): AUDUSD W1 SHORT entry 0.65153 (stop 0.66917, TP 0.59862), USDJPY D1 LONG 161.766, EURUSD D1 SHORT, USDCAD D1 LONG. Rules frozen hain — paper test ke beech rules/parameters mat badlo, warna test bekaar ho jayega. Har shadow folder me README me pre-registered rules hain.

Pehle hafte ki seekh: RR3 aur RR1 dono 80% win, lekin RR3 +$18.11 vs RR1 +$7.86 — same win rate, 2.3 guna kamai. Scalping 73% win par sirf +$2.81.

---

## 6. Indian OI bot (`trading-bot/`)

Alag project: NIFTY/BANKNIFTY/SENSEX ke liye OI-first intraday bot — subah 9:15 se live option chain padho (writer activity, S/R shift, unwinding), setup bane tab CALL/PUT + strike. Demo/paper only, 1–2 mahine. **Status: live data route band hai** — NSE/BSE direct API aur browser dono Akamai 403 dete hain is machine se; sirf broker API bacha hai, user ne broker ka naam abhi nahi diya, koi recording start nahi hui, demo tracker khaali hai. Lots: NIFTY 65, BANKNIFTY 30, SENSEX 20. Recorder expiries: NIFTY 22 Dec, SENSEX 17 Dec (beet chuki hogi), BANKNIFTY 29 Dec 2026. Broker setup ho to API keys/secrets chat me kabhi mat mango — secure flow use karo. Plans: `PLAN.md`, `INTRADAY_PLAN.md`; EOD backtest reports `REPORT.md`, `run2/`, `run3/`.

---

## 7. Aage kya karna hai (open items)

1. **Paper tests ko chalne do** aur judge window par faisla lo (intraday 30–50 trades, scalping 100+, tracker/meta 6 months). Beech me rules mat badlo.
2. User platform ZIPs (simple + full) khud check kar raha hai — jo issue wo pakde, wo pehle fix karo, bina defensive hue.
3. Naya research karna ho to: poora historical data, raw calculation, lot scale, table format (Pair|Month|Trades|Win%|Starting|Profit|Ending), coverage pehle batao. Jo cheezein upar fail list me hain unhe bina naye angle ke repeat mat karo.
4. BTC prediction-market ML model ko asal Polymarket prices ke against bina paisa log karna ek paper-test layak idea bacha hai (confirm nahi hua).
5. OI bot ke liye broker ka naam user se pending hai — baar-baar mat puchho, user jis thread me jawab deta hai wahi aage badhta hai. Silence haan nahi hai.
6. Valorant account recovery ek alag thread hai (is ZIP me nahi hai) — user ke login confirm ka intezaar hai, password/OTP kabhi mat mango.

**Sabse bada sach jo har jawab me saath rakho:** kuch proven nahi hai, demo/paper only, koi guarantee nahi, win rate hamesha payoff ke saath, aur numbers user ke frame me — starting capital, scaled lot, dollars, ending capital.
