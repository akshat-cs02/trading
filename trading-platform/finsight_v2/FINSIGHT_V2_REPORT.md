# FinSight v2 — bug fix + addons, intraday $100 / 0.01 lot frame

**Date:** 13 Dec 2026 · Demo/paper only, no profit guarantee, charges/swap not
calculated (user instruction), RR ≥ 1, long+short.
**Security:** FinSight repo code was only READ (text), never executed/imported/
installed. All logic below is clean-room reimplementation in this folder.

## Plain verdict

1. **User-reported bug SACH hai** — paper-trading path me exact wahi bug hai:
   SL pehle hit ho, TP baad me touch ho jaye to trade `CLOSED_TP` win count
   hoti hai. Live signal path me ye bug tha aur fix ho chuka hai (code comment
   khud admit karta hai), paper path me reh gaya.
2. **Faithful FinSight ICT logic, fixed exits ke saath, intraday OOS edge
   nahi deta:** win 34.9%, expectancy −0.050R.
3. **Addons me sirf ML agreement filter (p ≥ 0.55) survive kiya:**
   expectancy −0.050R → +0.103R, win 34.9% → 44.9%. Baaki HTF filter,
   kill-zone-only, volatility band, confidence threshold — sab KILLED.
4. **$1/day / $5–6/week credibly nahi milta.** Headline final config
   +$2.24/week hai lekin wo gold-2026 driven hai (38 gold trades = +$610 of
   +$695, avg risk $21.78/trade = capital ka 22% — $100 par sane nahi).
   Credible forex-only variant: **+$0.29/week**, win 44.4%, worst week
   −$7.99, MaxDD −$31.98, ruin P(<$50) 0.75%.
5. **60%+ win-rate RR≥1 par kisi variant me nahi mili.** 60%+ sirf RR<1
   (chhota target/bada SL) se banta hai aur wahan expectancy negative hai.

## 1) Bug audit (detail: BUG_AUDIT.md)

| Path | Verdict |
|---|---|
| Paper trading (`paper_trading_service.py:174-180`) | **BUG HAI** — `hit_tp = any(...)` poori post-entry history scan, `if hit_tp` pehle, `elif hit_sl` baad me. Same-bar dono touch → TP jeet-ta hai. Expiry nahi; win-rate sirf closed trades par, open losers denominator se bahar. |
| Live signal resolver (`signal_service.py:528-554`) | **PARTIAL** — first-touch ab sahi, same-bar SL jeet-ta hai; comment L525-527 purane TP-first bug ko admit karta hai. Bache bugs: scan window signal se pehle ki candles leta hai, breakeven-SL retroactive, expiry kabhi assign nahi hota. |
| Backtest engine (`backtesting_service.py:430,443-458`) | **PARTIAL** — exit sirf bar close par, intrabar SL wick ignore. SL priority + denominator sahi. Lookahead: swing ±3 bar, MSS `shift(-1)`. |
| ICT scripts | Exit SL-first sahi; lookahead hai (swing future window, same-day daily HTF bias). |
| Win-rate denominator | Live: TP/(TP+SL), EXPIRED+PENDING exclude. 78.4%/0.72 hardcoded. |

**Bug kitna inflate karta hai** (illustration: Donchian20 H1, forex5+XAUUSD
spot, 2010–2026, SL 1.5ATR TP 2R, horizon 240 bars, same entries, n=24,464;
`bug_impact.csv`):

- Fixed first-touch: win **33.5%**, net +110.6R
- Buggy TP-priority: win **77.3%**, net +32,240.6R — 16,271 SL trades me se
  **10,710 (66%) TP win ban gaye**
- Close-only: win 36.6%
- Horizon lamba = inflation bada (24 bars → 44.7%, 240 → 77.3%)

Buggy 77.3% claimed 78.4% ke paas hai — claim hardcoded hai, lekin ye
mechanism ka size dikhata hai: aisi accuracy banana aasan hai, asal nahi hoti.

**Hamare v2 me fix:** first-touch exits, same-bar SL-first (conservative),
same-day intraday exit, saare trades denominator me.

## 2) Faithful baseline (detail: REPORT.md)

M15 ICT (MSS/order-block, RSI-OTE, kill zones, HTF EMA bias, confidence
formula — repo mapping verbatim; detectors documented reconstruction kyunki
repo ka ICT detection allowed read-set ke bahar delegate karta hai), RR2,
SL 1.5ATR, cap 1 trade/day, flat 21:00 UTC, $100/0.01 lot:

- OOS 2021+: 1,540 trades, win 34.9%, exp **−0.050R**, +$0.18/week,
  17.4% weeks ≥$5, worst week −$28.74, MaxDD −$138.98, ruin 65.6%
- IS ≤2020: exp −0.127R. H1 baseline −0.015R. RR 1/1.5/3 sab negative.
- Positive $ sirf gold se; forex-only OOS −$39.12.

## 3) Addon ablation (OOS, `ablation.csv`)

| Addon | expR | $/week | Verdict |
|---|---|---|---|
| Baseline | −0.050 | +0.18 | — |
| HTF H4+D1 EMA filter | −0.085 | −0.13 | KILL |
| Kill-zone only | −0.011 | +0.50 | KILL (selection artifact; chrono −0.069R) |
| Vol band ATR pct 30–80 | −0.062 | −0.03 | KILL |
| Confidence ≥85 | −0.039 | +0.27 | KILL |
| ML agree p>0.50 | +0.025 | +0.91 | weak |
| **ML agree p≥0.55** | **+0.103** | **+2.24** | **KEEP — ekmatra survivor** |

ML = apna logreg direction model, IS-only train, OOS direction accuracy
52.0% lekin probability ranking monotone hai — filter ke roop me kaam karta
hai, direction oracle ke roop me nahi.

**Final config (baseline + ML p≥0.55):** OOS 865 trades, win 44.9%,
exp +0.103R, +$2.24/week, worst week −$59.23, MaxDD −$60.14, ruin 13.3%,
saare folds positive. **Lekin gold-2026 driven** (upar dekho).
**Forex-only credible variant:** 831 trades, win 44.4%, exp +0.088R,
**+$0.29/week**, worst week −$7.99, MaxDD −$31.98, ruin 0.75%.

## 4) Meta-labeling intraday (detail: META_ADDON.md)

Teen signal base (Donchian20, EMA pullback, session-range), 154,929 trades,
OOS 88,113. Baseline pooled win 37.6%, exp −0.007R. Meta-filter (HistGB/XGB)
AUC 0.549–0.553, exp +0.013…+0.017R, placebo p≤0.003 — lift real lekin
~+0.02R hi, yearly decay ke saath. 1-trade/day frame me best +$1.30/week
(gold ke saath, DD −$163); forex-only sane version +$0.58/week, DD −$43.
Phase-4 D1/W1 meta (+0.491R) se bahut kamzor — intraday noise kha gaya.

**Accuracy ka seedha jawab:** RR0.5 win 63.8% exp −0.024R; RR1 win 49.0%;
RR2 win 37.6%; RR3 win 33.7% exp ~0. 60%+ win-rate sirf chhota-target/
bada-SL construction se banta hai jahan paisa doobta hai.

## 5) Files

- `strategy.py` — standalone clean strategy (pandas/numpy, CLI, user PC)
- `backtest.py` — harness (`--refresh` full rebuild)
- `BUG_AUDIT.md`, `bug_impact.py/.csv` — bug verdict + inflation numbers
- `REPORT.md`, `ablation.csv`, `trades_final.csv`, `weekly_final.csv`
- `META_ADDON.md`, `meta_results.csv`, `meta_rr_sweep.csv`, `meta_run.py`

## Caveats

Selection/multiple-testing (addons OOS par judge hue), gold $ weighting
$100 frame ko distort karta hai, spread/charges nahi gine (forex exp
$0.108/trade real spread se materially ghatega), best-of-day selection me
mild hindsight (chrono-first numbers report me alag diye hain), ICT detector
reconstruction fidelity limit. Kuch proven nahi — demo/paper se aage nahi.
Paper karna ho to forex-only ML55 variant, gold $100 par avoid.
