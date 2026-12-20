# GitHub Sweep 2 — bada systematic sweep (15 Dec 2026)

Raw calculation only (koi fees/brokerage/spread/swap nahi), $100 start, lot equity ke saath scale,
intraday forex/gold/crypto, long+short, same-day flat, demo/paper only.
Third-party code sirf READ-ONLY audit hua — execute/import/install bilkul nahi; logics clean reimplement karke apne data par test huin.
Phase4 (15 repos) aur scaling_bots (18+ bots) wale repos repeat nahi kiye.

## Coverage

- User ke links: `trading-journal-software` (4 repos, journal/charting tools, strategy nahi),
  `trading-guide` (topic page khaali, 0 repos), `trading-bot-ai-automated` (page 24 kehta hai, 20-25 list hue, 18 audit),
  `asavinov/intelligent-trading-bot` deep audit + reimplement test.
- Khud se aur topics: trading-strategy, algorithmic-trading, forex-bot, crypto-trading-bot, quant, backtesting
  (algorithmic-trading aur crypto-trading-bot topic pages 404 aaye, top repos search/rankings se liye) — 20 naye repos audit.
- Kul: ~42 naye repos audit, 11 logics clean reimplement karke poore historical data par raw OOS backtest
  (intelligent-trading-bot ke 51 configs × 5 thresholds alag).

## Plain verdict

**Koi bot hamare best ko nahi haraata.** London ORB RR3 (+4.74%/month avg, win 43.5%) aur RR1 (win 51.7%, +1.77%/month)
ab bhi aage hain. Is sweep ke sabse achhe raw numbers ya crypto-beta hain (momentum rank +3.4%/month, DD −55%),
ya 0.3 pip/flip jaisi selection-inflated micro-edge (intelligent-trading-bot forex), ya grid/martingale geometry.
60%+ win rate RR>=1 par kahin nahi mili. 10%/month average kahin nahi.

## Track 1 — asavinov/intelligent-trading-bot (1,913★)

- Koi accuracy/return claim hi nahi, hardcoded performance number nahi — framework hai, fake-claim repo nahi.
- Features raw close par SMA/slope/stddev (koi % normalization nahi); labels triple-barrier first-cross
  (1min +2%/−0.4% h=120; 1h +3%/−0.15% h=24); do classifiers, score = p_high − p_low, flip trading,
  koi SL/TP/sizing nahi, live default 99% account/trade.
- Leakage: scaler train-only, walk-forward purge sahi config par; kamzoriyan: threshold grid usi data par
  optimize jis par evaluate, in-sample metrics bina warning, interpolate() gap-fill lookahead, win% double-divide bug.
- OOS test (51 configs × 5 thresholds): label AUC 0.52–0.69 lekin ye volatility prediction hai, direction coin-toss ke paas;
  "accuracy" 82–96% rare-label base rate hai.
- **BTC har config ruin** (best final $10.28), **gold har config ruin**.
- Forex M15 best EURUSD: win 61.7%, $100→$77,915 raw — lekin avg trade sirf +0.30bp ≈ 0.3 pip/flip,
  ~13 flips/day, bada final ~11× lot leverage + compounding, 255 configs me se chuna hua, worst month −34%, DD −65.8%.
  Placebo AUC 0.503 — pipeline leakage-free, signal raw me real (t=4.05) par per-flip itna chhota ki asal execution me tikna mushkil.
- Best-config 62-month pair/month table: track1_intelligent/TRACK1.md me.

## Track 2 — user ke topic pages (18 audit, 5 logics test)

Highlights: SamDesantos bot = README+screenshots+.exe, source hi nahi; SolHorizon compiled binary, RR<1 exits;
jahanzaib ka "≥70%" win rate nahi, XGBoost confidence threshold hai; Polymarket bundle-arb headline fill/fee risk chhupata hai;
teen honest repos (martex-quant, hl-agent, PkLavc/Autotrader) khud kehte hain edge proven nahi —
martex ke apne audit me Sharpe 1.47→0.86, paper rotation −17.5%.

| Logic | Win% | Exp R | Avg mo% | Worst mo | DD | $100 final |
|---|---:|---:|---:|---:|---:|---:|
| Breakout filters (jahanzaib) | 49.5 | −0.009 | −4.6 | ruin ~25mo | −100% | $0 |
| Rotation (martex adapt) | 51.4 | +0.027 | +3.7 | −32.9% | −71.5% | $388 |
| Momentum rank (Kronos proxy) | 52.2 | +0.044 | +3.4 | −32.0% | −55.4% | $647 |
| Trend48 (hl-agent sleeve) | 49.5 | −0.012 | −7.9 | ruin ~20mo | −100% | $0 |
| Vol-momentum crypto (Kalshi proxy) | 50.4 | +0.010 | +2.5 | −56.2% | −99.8% | $45 |

Momentum-family raw positive lekin zyadatar crypto beta, purana cross-sectional momentum hi hai, naya edge nahi.

## Track 3 — aur topics (20 audit, 5 logics test)

Highlights: TradingAgents (126.3k★) AAPL +26.6%/3mo claim — 1 quarter, 3 stocks, baad me lookahead leaks pakde gaye;
qlib/vnpy/nautilus/Lean/zipline frameworks hain, edge nahi; passivbot trailing_martingale double-down;
chrisleekr trailing-grid author khud real-funds mana karta hai; geraked BBRSI me Grid=true default 20 levels;
KVignesh SMC 60–300%/yr finetuned unverifiable; ByTamerFX bina stop-loss, source bhi nahi.

| Logic | Trades | Win% | Exp R | Avg mo% | Worst mo% | DD | $100 final |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dual Thrust (je-suis-tm) | 5,997 | 39.7 | −0.009 | −0.75 | −24.0 | −79.9% | $37.75 |
| BBRSI bina-grid (geraked) | 626 | 48.7 | −0.070 | −0.61 | −3.6 | −40.0% | $63.77 |
| PSAR flip | 7,159 | 41.1 | +0.020 | +1.95 | −19.1 | −56.0% | $250.53 |
| Awesome zero-cross | 6,919 | 40.2 | −0.004 | −0.55 | −17.8 | −79.4% | $44.45 |
| CEZLSMA-proxy | 7,022 | 40.5 | +0.007 | +0.61 | −24.1 | −63.3% | $96.07 |

BBRSI grid hatate hi negative — profitability grid se thi. PSAR halka-positive lekin −56% DD, selection-inflated.

## Final table (chune hue repos)

| Repo | Stars | Claim | Asli sach | Hamare data par result |
|---|---:|---|---|---|
| asavinov/intelligent-trading-bot | 1,913 | koi claim nahi | saaf framework, flip trading, no SL/TP | BTC/gold ruin; forex 0.3 pip/flip |
| TauricResearch/TradingAgents | 126,300 | AAPL +26.6%/3mo | 1 quarter, lookahead leaks | test layak strategy nahi |
| microsoft/qlib | 51,100 | AI quant platform | framework | edge nahi, tool hai |
| nautechsystems/nautilus_trader | 32,300 | production engine | framework | tool hai |
| je-suis-tm/quant-trading | 11,430 | 17 strategies | cherry-picked scripts | Dual Thrust −0.75%/mo, PSAR +1.95%/mo DD −56% |
| chrisleekr/binance-trading-bot | 5,639 | trailing grid | grid averaging, author mana karta hai | reject (grid) |
| enarjord/passivbot | 2,210 | perps market maker | trailing_martingale double-down | reject (martingale) |
| geraked/metatrader5 | 726 | MT5 EAs backtest reports | Grid=true default | BBRSI bina-grid −0.61%/mo |
| KVignesh122/MT5-SMC-trading-bot | 98 | 60–300%/yr | finetuned, unverifiable | test layak proof nahi |
| pspomyl2020/Hyperliquid-Trade-Bot | 66 | win-rate verifier | audit tool, trading nahi | — |
| PkLavc/Autotrader | 49 | Kronos rank paper | author: sample insufficient | momentum rank +3.4%/mo, DD −55% (crypto beta) |
| martex-dev/martex-quant | 18 | rotation Sharpe 1.47 | apna audit: 0.86, paper −17.5% | rotation +3.7%/mo, DD −71.5% |
| openwickhq/OpenWick | 18 | charting/journal | journal tool, strategy nahi | — |
| SamDesantos/Crypto-Ai-Trading-Bot | 8 | AI trading platform | sirf .exe, source nahi | audit impossible |
| jahanzaib breakout bot | 8 | "≥70%" | confidence threshold, win rate nahi | win 49.5%, ruin |
| DonDevv/hl-agent | 0 | risk-managed agent | honest: edge proven nahi | Trend48 ruin |

Poori lists: track2_topics/repos.csv, track3_more_topics/topic_top_repos.csv + audit.csv.

## Bottom line

GitHub par hazaron bots hain, lekin is bade sweep (42 naye repos, 11 logics test, intelligent-trading-bot ke 255 configs)
me ek bhi aisa nahi mila jo hamare London ORB ko haraaye ya 60%+ win RR>=1 par de. High win-rate wale sab
grid/martingale/no-SL/chhota-target geometry nikle; bade stars wale frameworks hain; claim wale ya lookahead,
ya cherry-picked, ya source hi nahi. Kuch adopt nahi, tracker/shadow change recommend nahi. Demo/paper only, kuch proven nahi.
