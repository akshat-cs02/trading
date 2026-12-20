# GitHub Sweep Track 2 — 3 Topic Pages (15 Dec 2026)

Topics: `trading-journal-software` (4 repos), `trading-guide` (**0 repos — live page
khaali hai**, sirf "add this topic" prompt), `trading-bot-ai-automated` (page 24 kehta
hai, crawl me 20 descriptions dikhe). Poori list `repos.csv` me hai (name/stars/
description/claim; jahan topic page ne owner/stars expose nahi kiye wahan blank —
guess nahi kiya). Phase-4/scaling-bots wale repos (freqtrade, NFI, jesse,
smart-money-concepts, FinSight aadi) repeat nahi hue. Third-party code sirf
read-only padha; execute/import/install kuch nahi. Raw calculation only — koi
fees/spread/swap nahi. Demo/paper only.

## Plain verdict

1. **Journal/guide topics me strategy hai hi nahi.** Journal = record/review tool,
   guide = khaali topic. Inse koi entry logic nahi nikalta; sirf OpenWick/JLJ ke
   screener/strategy-builder *features* hain, tested strategy nahi.
2. **Bot topic zyadatar landing-page/binary/meme-coin repos hai** (Polymarket,
   Kalshi, Pump.fun, Solana DEX) — hamare forex/gold/crypto intraday frame se
   bahar. Kai repos me source hi nahi: SamDesantos = README+screenshots+`.exe`,
   SolHorizon = compiled binary "proprietary engine". `.exe`/binary chalana to
   door, audit bhi possible nahi — aise repos par bharosa zero.
3. **Do honest repos mile** (martex-quant, DonDevv/hl-agent, PkLavc/Autotrader bhi
   kaafi saaf hai) — aur teeno khud kehte hain: proven edge nahi hai. Martex ka
   apna baad wala audit: rotation ka Sharpe 1.47 → 0.86 point-in-time universe par
   (survivorship), paper rotation account −17.5%. Yahi is sweep ka sabse kaam ka
   sabak hai.
4. **Hamare data par 5 logics test hue.** Breakout-filter aur trend-sleeve ruin;
   momentum-family (rotation/Kronos-proxy) raw positive lekin −55% se −72% DD aur
   worst month −32% ke saath — $100 frame me ye "achha return" nahi, roller-coaster
   hai. Kuch adopt nahi, kuch proven nahi.

## Audit table (18 naye repos)

| Repo | Stars | Claim | Asli sach | Hamare data par result |
|---|---:|---|---|---|
| openwickhq/OpenWick | 18 | 92 indicators, journal, backtest, replay | Charting/journal tool hai, strategy nahi; broker nahi, order nahi lagata; data delayed ho sakta hai | Test layak logic nahi |
| Yildirim (Android, owner unknown) | — | 9-panel workstation, auto journal, replay | Journal/checklist app; strategy claim hi nahi | Test layak logic nahi |
| jorudr/JLJ | 0 | Costly-pattern detection, visual strategy builder | Journal/analytics; koi licence nahi; builder hai, tested strategy nahi | Test layak logic nahi |
| LogToLast/logtolast-mcp | — | Claude/Cursor ko MT5 journal se jodo | Sirf MCP connector; playbook analytics, signal nahi | Test layak logic nahi |
| zadescoxp/Jev-Trades + Bob-Trades | 65 / 8 | AI (Jev) buy/hold decide karta hai | LLM/model decision, koi audited track record nahi; Bob backend "not production-verified"; spot long-only bias | Model black-box, reimplement nahi ho sakta |
| pspomyl2020/Hyperliquid-Trade-Bot | 66 | Leaderboard ROI/win-rate verify karo, martingale detect | Read-only audit tool — ye sahi disha hai; README ke demo numbers illustrative hain, asli nahi; survivorship phir bhi rehta hai | Strategy nahi; audit-tool ke roop me kaam ka |
| PkLavc/Autotrader (Kronos) | 49 | Kronos 5-session forecast, rank, paper-trade | Paper-only, achhi safety (next-open fill, no retro fill); lekin 49-stock fixed watchlist = survivorship, author khud kehta hai 13-obs sample insufficient; long-only | Proxy test neeche (kronos) |
| martex-dev/martex-quant | 18 | Rotation DSR 0.990, Sharpe 1.47, DD −29% | Sabse honest repo: pre-registration + failure ledger. Lekin universe end-of-sample chuna gaya tha — apne audit me Sharpe 1.47→0.86, CAGR aadha; paper rotation −17.5%, rotation-stop −6.6% | Adapted test neeche (rotation) |
| mnem0nic7/kalshi_bot | — | 15m BTC binary, vol model + XGBoost | Binary market hai, spot/forex nahi; apne docs me fee-blind PnL top risk likha hai; edge band-pass (750–1500bps) hyper-specific | Proxy test neeche (volmom, crypto) |
| SamDesantos/Crypto-Ai-Trading-Bot | 8 | AI signals, backtesting, automated trading | **Source code hi nahi** — README + screenshots + Windows `.exe`. Audit impossible, chalana unsafe | Reject, test nahi |
| jahanzaib-codes/intelligent-intraday-breakout | 8 | XGBoost ≥70% confidence gate, NASDAQ breakout | 70% win rate nahi, model-confidence threshold hai; koi backtest/track record nahi; SL 3–5% vs TP +10/+25% ladder (micro-cap geometry, forex par nahi chalta); repo me `src/`/`models/` README me hain, root me sirf main/config | Rule-proxy test neeche (breakout) |
| jahanzaib-codes/ibkr-telegram-trading-bot | 5 | Telegram presets, DCA, profit par full sell | Execution relay hai; DCA = averaging-down family; edge claim nahi | Test layak logic nahi |
| CrewAI NSE research (owner unknown) | — | BUY/SELL/HOLD multi-agent API | LLM recommendation, koi backtest nahi; yfinance data | Test layak logic nahi |
| jahanzaib-codes/polymarket-arb-bot | — | YES+NO ≤0.985 par "1.5%+ locked, zero directional risk" | Math sahi hai, headline galat: dono legs ka fill, depth, fees, resolution risk headline me gayab; binary market hamare frame se bahar | Forex/gold par lagu nahi |
| abstradeapi/MicroaiBots-polymarket | 2 | Solana/Polymarket automation catalog | Scripts ka catalog, verified result koi nahi | Test layak logic nahi |
| SolHorizon/SolHorizon | — | Gemini 8–10/10 momentum, rotational exits | Compiled binary, "proprietary engine" — source audit impossible; exits TP trail +25%/−8% vs SL −15% = RR<1 geometry, win-rate wahi se aayegi; meme-coin survivorship (rug filter ke baad bache tokens) | Reject (binary), logic bhi RR<1 |
| jahanzaib-codes/solana-pumpfun-sniper | — | 98.5% 0-block, 110–180ms, anti-rug | Benchmarks unverified; latency/MEV game retail ke liye nahi; naye meme tokens = extreme survivorship | Frame se bahar |
| XcharizardY/HFTScanner | 1 | Binance/Kraken HFT arb, risk-gated | Sirf testnet-verified; cross-exchange latency arb $100 retail par replicate nahi hota | Frame se bahar |
| DonDevv/hl-agent | 0 | Risk-managed perps agent, same engine backtest/live | Honest repo: "no strategy has a proven edge"; testnet 8 trades +14% jisme ek ARB trade +130% ROE sab kuch hai; trend sleeve long-only, 5x leverage | Trend-proxy test neeche (trend48) |
| Zero-key Polymarket x402 API (owner unknown) | — | Momentum + slippage + arb API $0.005/call | Paid data API hai, strategy track record nahi | Test layak logic nahi |

Grid/martingale/averaging: is sweep me seedha grid bot nahi mila; DCA (IBKR bot)
averaging family hai, Hyperliquid verifier ulta martingale *detect* karta hai.
Lookahead: martex universe-selection lookahead khud pakda; PkLavc next-open fill
se lookahead roka gaya hai (achhi baat). Hardcoded: SolHorizon/SamDesantos binary
hai isliye check hi nahi ho sakta; jahanzaib ke thresholds (70%, 1.5x) bina
validation ke hardcoded hain.

## Backtest — 5 clean reimplementations (apna code, `backtest.py`)

Setup: M15, 9 symbols (EURUSD, GBPUSD, USDJPY, AUDUSD, USDCAD, XAUUSD spot,
BTC/ETH/SOL), intraday same-UTC-day flat, long+short, SL=TP=1.5×ATR14 (RR 1:1),
$100 start, lot equity ke saath scale (0.01 per $100), 1R = $3 per 0.01 lot,
ek time par 1 position (rotation me long+short pair = 2), din me 2 SL ke baad
band, SL/TP dono hit ho to SL pehle (conservative). OOS 2021-01-01 se end tak;
params repo descriptions se fixed, tune nahi kiye. Data coverage pehle saaf:
forex/gold M15 2018-11 se 2026-11-27 (200k bars/symbol), BTC/ETH 2017-08 se,
SOL 2020-08 se 2026-12-01 — full history `~/workspace/forex-gold/` me hai
(`trading-platform/data/` me sirf refresh tails hain, isliye wahi source use hua).

| Logic (repo) | Trades | Win% | Exp R | Avg month% | Pos months | Worst month | Max DD | $100 final |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Breakout filters (jahanzaib) | 2,676 | 49.5 | −0.009 | −4.6 | 36.0% | −100% (ruin ~25 mahine me) | −100% | **$0 (ruin)**, peak $274 |
| Rotation long-top/short-bottom (martex adapt) | 3,068 | 51.4 | +0.027 | +3.7 | 46.5% | −32.9% | −71.5% | $388, peak $487 |
| Momentum+trend rank (Kronos proxy) | 2,003 | 52.2 | +0.044 | +3.4 | 52.8% | −32.0% | −55.4% | $647, peak $797 |
| Trend breakout 48 (hl-agent sleeve) | 2,256 | 49.5 | −0.012 | −7.9 | 30.0% | −110% (ruin ~20 mahine me) | −100% | **$0 (ruin)**, peak $208 |
| Vol-momentum crypto (Kalshi proxy) | 8,441 | 50.4 | +0.010 | +2.5 | 40.3% | −56.2% | −99.8% | $45, peak $5,599 |

Padho kaise:
- **Breakout/trend48:** expectancy negative, $3/trade (3% risk) par ruin pakka.
  Jahanzaib ke filters (volume surge + RSI + MA alignment + green ratio) bina
  XGBoost ke coin-toss se bhi neeche hain; XGBoost gate ka koi saboot repo me nahi.
- **Rotation/Kronos-proxy:** dono asal me ek hi family hain — pichhle 5 din ke
  momentum par sabse strong symbol long (rotation me sabse weak short bhi).
  Raw positive hai, lekin paisa zyadatar crypto se hai (Kronos-proxy: ETH +$273,
  BTC +$201; forex mila-jula, EURUSD/GBPUSD/USDJPY negative), DD −55% se −72%,
  worst month −32%. Ye purane cross-sectional momentum result ka hi doosra roop
  hai — naya edge nahi, aur martex ka apna paper record (−17.5%) isiliye warning hai.
- **Volmom:** peak $5,599 → final $45. Lot scaling DD ko bhi scale karta hai;
  +0.010R expectancy par ye sabse saaf saboot hai ki scaling % nahi badhata,
  sirf $ ka jhoola bada karta hai.
- Win% har jagah ~50-52% hai RR 1:1 par. Is sweep me bhi 60%+ win rate kahin
  nahi mila bina RR ghataaye — SolHorizon type exits (TP chhota trail, SL bada)
  wahi purani geometry hai.

## Bottom line user frame me

- Journal/guide topics se kuch nahi milta — wo record rakhne ke tool hain, paisa
  banane ki strategy nahi. Guide topic to khaali hai.
- Bot topic ke 20 repos me se aadhe binary/meme/latency hain, 2 binary-only
  (`.exe`/compiled — kabhi mat chalana), baaki AI-decision wale bina track record ke.
- Jo 3 repos honest hain (martex, hl-agent, Autotrader) wo khud kehte hain edge
  proven nahi; martex ka paper paisa ghata hai.
- Hamare test me momentum-family raw +3.4–3.7%/month average dikha lekin −32%
  worst month aur −55%+ DD ke saath, zyadatar crypto beta. 10%/month ke paas
  kuch nahi. Kuch adopt nahi, tracker/shadow me koi change recommend nahi.
  Demo/paper only.

Files: `repos.csv`, `backtest.py`, `results.json`, `trades_*.csv` (isi folder me).
