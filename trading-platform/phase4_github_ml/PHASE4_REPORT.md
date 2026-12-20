# Phase 4 — GitHub repos, FinSight/ML recheck, benchmark reality (13 Dec 2026)

Plain verdict first: **koi GitHub claim hamare candidates ko nahi harata, FinSight-style
ML signal coin toss hi hai, aur average institutions 30–40%/yr sustain nahi karte.**
Ek genuinely promising cheez mili: ML meta-labeling filter (Donchian signals par
take/skip) — OOS me combined expectancy +0.167R → +0.491R, positive months
56.3% → 67.6%. Lekin ye paper-shadow candidate hai, proven nahi; tracker change
abhi nahi. Demo/paper only, charges calculate nahi kiye (user instruction),
RR ≥ 1:1, long+short. Third-party code execute/import/install nahi hua —
repos sirf read-only padhe gaye, saari backtest logic apni clean Python hai.

Detail: [Track A](trackA_github/TRACK_A_REPORT.md) ·
[Track B](trackB_ml/TRACK_B_REPORT.md) ·
[Track C](trackC_benchmark/TRACK_C_REPORT.md)

---

## Track A — GitHub claims vs reality (15 repos audited, 5 logics reimplemented)

Audit highlights:
- Frameworks (freqtrade 57.9k★, Jesse 8.9k, backtrader 23.9k dormant,
  backtesting.py, vectorbt): tool hain, edge nahi. Headline examples BTC-bull /
  single-stock cherry periods hain (Jesse +1,699% BTC 2016–20, SMA GOOG +718%).
- **NostalgiaForInfinity: REJECT** — code me `stoploss=-0.99`, averaging-down
  rebuy/grind, 3x futures leverage, 40–80 pair survivorship, hyper-tuned.
- **Dip-buy family (E0V1E type): REJECT** — 83–92% win rate lekin ~25% stop
  vs 1–2% wins (RR ≪ 1); dead coins pool se excluded.
- **smart-money-concepts (ICT): code me lookahead confirm** — swing detection
  future candles (`shift(-swing/2)`) use karta hai; naive backtest inflated.
- Grid/DCA (Hummingbot/OctoBot): user risk rules ke against.
- FinRL-X / FreqAI / DeepAlpha claims: selection bias, tiny sample, RR<1.
- Jesse example-strategies khud kehta hai "NOT profitable strategies".

Clean reimplementations, OOS 2021+, 72 months, 0.5% risk, gross, RR≥1,
long+short, max 5 concurrent, 10,000 capital:

| Logic | Trades | Win% | Exp R | Final | MaxDD | Pos mo | Worst mo |
|---|---:|---:|---:|---:|---:|---:|---:|
| Turtle D1 (Jesse) | 357 | 37.3 | +0.223 | 14,513 | −12.3% | 44.4% | −2.94% |
| Supertrend H1 triple (freqtrade, adapted) | 3,047 | 23.1 | +0.173 | 98,367 | −46.2% | 58.3% | −15.72% |
| BbandRsi H1 | 6,698 | 33.0 | −0.025 | 3,686 | −74.4% | 47.2% | −27.79% |
| Connors RSI2 D1 | 736 | 61.8 | −0.006 | 9,766 | −8.8% | 51.4% | −3.21% |
| ClucDip H1 (NFI proxy, no averaging) | 1,400 | 44.1 | −0.151 | 3,413 | −66.7% | 25.0% | −7.92% |

Supertrend ka bada final trap hai: 803 trades/yr, median risk 0.45% price —
0.1% round-trip cost = 0.22R > 0.17R expectancy, normal fees par net negative;
DD −46% month-end objective fail; params 2021+ par hyperopt hue the.
Turtle hamare W1 Donchian (+0.471R, 59.2% pos) ka weaker cousin hai.
Dip-buy/mean-reversion RR≥1 + no-averaging lagate hi negative — win rate
huge stop se kharidi hui thi. **Tracker me koi change nahi.**

## Track B — FinSight ML idea, properly done

Setup: 48 no-lookahead features, triple-barrier labels (SL 1.5×ATR, TP 3R/1R),
XGB/HistGB/LogReg, purged walk-forward + embargo, threshold IS-only,
OOS 2021+. Baseline replication pass (W1 +0.477R vs quoted +0.471).

**Primary ML signal: coin toss, phir se.** RR 1:1 par OOS accuracy
50.5–51.3%, AUC 0.506–0.515. RR3 ki "82–88% accuracy" base-rate artifact hai
(TP-first sirf 12–18%). Forex expectancy saare 12 configs me negative;
forex-only training ke 5 variants negative. Paisa crypto+gold long beta se
hai, direction prediction se nahi. FinSight ka 70–80% claim is proper test me
bhi nahi tikta. LSTM nahi chalaya (TensorFlow installed nahi, install nahi kiya).

**Meta-labeling: strongest ML result ab tak.** ML take/skip filter Donchian
signals par, random-filter placebo test ke saath:
- D1 ATR-trail: unfiltered +0.113R → logreg filter **+0.414R** (keep 39%,
  n=253, AUC 0.566, placebo p<0.001, pos-mo 63.4%, DD −3.4%,
  final 16,552 vs 14,184). Har OOS saal positive; IS me bhi logreg best tha
  (+0.632R), matlab selection sirf OOS dekh ke nahi hua. Forex subset bhi
  positive (+0.270R vs −0.039 unfiltered), 8/9 symbols positive.
- Combined W1+D1 logreg-filtered: **+0.491R, final 18,262, pos-mo 67.6%,
  worst −3.3%, DD −3.4%** vs baseline +0.167R / 12,747 / 56.3% / −8.9%
  (same 0.5% risk).
- Caveats: W1 leg tiny (19–24 kept trades), 3 models × 2 legs multiple
  testing, gold sabse bada contributor (+1.243R), OOS regime crypto/gold-friendly.

Recommendation: primary ML kill. Logreg meta filter (D1 thr 0.40, W1 thr 0.50)
pre-register karke tracker ke saath paper-shadow ≥6 months / ≥30 closed
filtered trades; tracker/risk abhi change mat karo.

## Track C — 30–40%/yr institutions? Benchmark reality

Sources + dates `trackC_benchmark/benchmark_sources.csv` me:
- S&P 500 total return CAGR 14.7/10.9/10.3% (10/20/30y); Nifty 50 TRI
  15.1/12.4% (10/20y), 12.74% since 1995.
- Average hedge fund (HFRI): 7.17%/yr net 10y — survivorship/backfill bias
  se inflated; investable HFRX 3.08%/yr.
- Citadel Wellington 19.19%/yr net since 1990 (~8x leverage);
  Millennium ~14%/yr net since 1989. Top multi-PM gross leverage 8.5x.
- Medallion ~66% gross / ~39% net 1988–2018 — sustained 30%+ ka ekmatra
  example; 1993 se outsiders ke liye band, ~$10bn cap, 5+44 fees.
- India: equity MF avg 14.5% CAGR, PMS avg 14.0% (sirf 4% PMS >20%),
  76.3% large-cap active funds benchmark se peeche (SPIVA).

Hamare candidates OOS 2021–2026: combined CAGR **4.96%**, vol 6.6%,
**Sharpe 0.77**, monthly DD −7.5%, pos-mo 53.5%, worst −3.21%.
Buy-hold same window: gold 11.6%/Sharpe 0.72/DD −30.3%; BTC 13.0%/0.49/−73%;
SOL 92.5%/0.94/−95.2%. Sharpe institutional range me hai; return kam hai
kyunki vol 6.6% hai, 16–20% nahi.

Leverage se 30%/yr: 7.64x scale chahiye (3.82% risk/trade), monthly DD
−50.6%, worst month −24.6%; bootstrap P(DD>50% in 5y) 55.7% OOS / 74.6%
pooled. 40% CAGR scaling se unreachable (variance drag, Kelly peak ~35.5%).
Institutions market-neutral high-Sharpe books lever karte hain, directional
Sharpe-0.8 books nahi.

Cross-sectional momentum (9 symbols, monthly): long-only OOS spectacular
(mom6m top3 CAGR 46.8%) lekin crypto beta hai (2021 +443%, 2025 −12.8%,
2026 −25.8%; IS sirf 3–8%). Long-short weak. Ex-crypto forex+gold mom3m
top2 OOS 7.6% CAGR/Sharpe 0.87 — post-hoc subset, selection bias.
9-symbol universe limitation stated; tracker change recommend nahi.

## Final verdict

1. GitHub profit claims hamare data par survive nahi karte — averaging-down,
   RR≪1, lookahead, survivorship, ya fees-ignore par tike hain.
2. ML direction prediction coin toss hai (FinSight claim phir fail), lekin
   ML meta-filter Donchian signals par genuinely promising hai — paper-shadow
   karo, proven mat samjho.
3. 30–40%/yr average institutions nahi karte; best large funds 14–19% net
   heavy leverage ke saath, average ~7–14%. Hamara ~5%/yr low-vol choice hai;
   leverage se 30% force karna >50% drawdown ko likely bana deta hai.
4. Tracker as-is chale; ekmatra next step meta-filter shadow log hai.
