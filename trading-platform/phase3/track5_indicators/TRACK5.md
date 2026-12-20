# Phase 3 Track 5 — indicator iteration 2 (2026-12-13)

Demo/paper research only. No profit guarantee. XAUUSD spot only. Long+short, RR ≥ 1:1.
**Charges NOT calculated** (zero spread/slippage/swap/funding/fees) — every R/equity
below is gross and reads higher than INDICATORS.md / RESEARCH_REPORT.md, which deducted
costs. Hypotheses, thresholds, sensitivities and kill rules were written in
`HYPOTHESES.md` **before** running tests. Inputs frozen by copy in `inputs/`
(hashes `inputs/MANIFEST.csv`); paper tracker untouched (read-only); shared files and
platform overlays not modified. IS = entry/eval ≤ 2020, OOS = ≥ 2021. Portfolio =
shared 10,000, max 5 concurrent, one/symbol, 5% open-risk cap, month-end MTM;
OOS 2021-01..2026-11 (71 mo), IS portfolio 2015-01..2020-12 (72 mo). Primary risk 0.5%.

## Verdicts first

| # | Idea | Verdict | Headline numbers (gross, zero charges) |
|---|---|---|---|
| 1 | Vol-compression Donchian D1 | **Gold+crypto-beta artifact — not a breadth edge; do not adopt as filter** | Compressed OOS +0.093R (376, t=1.25) vs expanded −0.014R, but gold = 74% of OOS total R; forex-only −0.099R (203), 0/5 forex symbols positive OOS, forex negative in 9/9 sensitivity cells; portfolio positive months 47.9% OOS / 37.5% IS, worse than all-Donchian (54.9% / 48.6%) |
| 2 | Level freshness (old-untouched S/R bounces more) | **Killed — closed, no re-fishing** | Distance-standardised DiD vs random levels: OOS +5.3pp but 95% CI [−3.5, +14.5]pp (includes 0), IS −2.3pp (opposite sign), k=3 sensitivity OOS −2.3pp (flip), folds inconsistent. Real old−recent bounce gap itself only +2.1pp OOS / −1.6pp IS |
| 3 | Peak-R Giveback Guard (new: cap giveback at 1R after +2R peak) | **Killed as specified on both bases — do not add to paper candidates** | D1 atr_trail: OOS worst month −4.25%→−4.04% (only +0.22pp, needed ≥0.5), daily DD −10.39%→−10.38% (no improvement), exp 0.111→0.091R, IS worst/DD both worsen. W1 fixed_3r: exp 0.471→0.267R, worst month unchanged, DD worse, positive months 59.2%→54.9% |

Nothing here changes the paper-tracker candidates or justifies real money. The one
genuinely new information: compression and the giveback guard both *look* helpful in
pooled OOS aggregates and both dissolve under breadth/IS/portfolio scrutiny — same
pattern as Phase B/C.

---

## Task 1 — Vol-compression Donchian (D1)

Primary = Phase B definition exactly (Donchian-20 first cross, ATR14/close percentile
trailing 252 incl. signal bar, compressed ≤33rd / expanded ≥67th, SL 1.5·ATR from
signal close, TP 2R, timeout 60, non-overlapping per group), except zero charges.
Trade counts reproduce Phase B exactly (compressed IS 915 / OOS 376; all 2,028 / 786),
confirming the frozen-data rerun; expectancy is higher by the removed cost
(compressed OOS +0.067R with costs → +0.093R gross; ex-gold −0.001R → +0.026R).

| Group (33/252) | IS n / expR | OOS n / expR / win | OOS ex-gold | OOS forex | OOS crypto | OOS gold |
|---|---|---|---|---|---|---|
| Compressed | 915 / +0.132 | 376 / **+0.093** / 36.7% | +0.026 (342) | **−0.099** (203) | +0.209 (139) | +0.767 (34) |
| Mid | 684 / +0.037 | 252 / +0.124 / 37.7% | +0.103 (220) | −0.005 (127) | +0.249 (93) | +0.275 (32) |
| Expanded | 755 / +0.034 | 252 / −0.014 / 33.7% | −0.002 (228) | +0.015 (141) | −0.030 (87) | −0.125 (24) |
| All Donchian | 2,028 / +0.078 | 786 / +0.031 / 34.9% | −0.003 (709) | −0.089 (417) | +0.118 (292) | +0.349 (77) |

- **Breadth fails.** Compressed OOS per-symbol: XAUUSD +0.767R, SOL +0.412, BTC +0.154,
  ETH +0.041; AUDUSD −0.010, USDCAD −0.001, USDJPY −0.067, EURUSD −0.071, GBPUSD −0.298.
  4/9 positive, all four are gold/crypto. Gold alone is 26.1R of 35.0R total (74%);
  gold+crypto = 55.1R against forex −20.1R. Long +0.122R (250) vs short +0.037R (126) OOS;
  IS shorts were −0.039R — the long-beta signature again.
- **Mid-tercile still beats compressed OOS** (+0.124 vs +0.093 pooled; +0.103 vs +0.026
  ex-gold), so even the pooled pattern is not "compression is special", it is
  "expanded is bad" — and expanded forex OOS (+0.015) actually beat compressed forex.
- **Sensitivity (threshold 20/33/50 × lookback 126/252/504):** pooled compressed OOS
  positive in 9/9 cells (+0.010 to +0.128R) and IS positive 9/9; compressed > expanded OOS in 8/9 cells (exception 33/126: +0.094 vs +0.109R) — sign-stable pooled.
  But forex-only OOS is negative in **9/9** cells (−0.000 to −0.183R) and ex-gold OOS
  ranges −0.014 to +0.076R. The stability is stability of the gold/crypto beta, not breadth.
- **Walk-forward folds (compressed expR):** pre-2000 +0.240 (215), 2000–04 +0.276 (114),
  2005–09 +0.089 (154), 2010–14 +0.114 (195), 2015–18 **−0.050** (139), 2019–22 +0.074
  (203), 2023–26 +0.107 (271) → 5/6 post-2000 folds positive. Ex-gold folds:
  +0.276 / +0.067 / +0.007 / **−0.105** / +0.042 / +0.024 — much thinner, one bad fold.
- **Portfolio (0.5% risk):** compressed OOS final 11,644, **47.9% positive months**,
  worst −5.2% (2025-08), daily DD −10.8%; IS final 10,144, 37.5% positive, worst −3.0%,
  daily DD −16.3%. All-Donchian OOS 11,746 / 54.9% / worst −5.4% / DD −13.1%; expanded
  OOS 9,387 / 36.6%. Filtering to compressed *reduces* positive-month share vs taking
  all breakouts in both periods — it fails the month-end objective even where its
  per-trade expectancy looks better (fewer, clustered trades; flat months count negative).

**Verdict vs pre-declared rules:** pooled/fold/sensitivity criteria pass, but the
gold-share rule (>50% of OOS total R; actual 74%) classifies it as a **gold-beta
artifact**, and the breadth evidence (forex 9/9 sensitivity cells negative, 0/5 forex
symbols positive) confirms that classification. Not a real filter. The only defensible
residual claim is the Phase B one, unchanged: expanded-volatility D1 breakouts are the
weak group pooled — itself mostly a gold/crypto statement. Do not add to platform
overlays as a signal; no paper watch warranted beyond the existing candidates.

## Task 2 — Level freshness (one deeper test, then stop)

Design (pre-declared, fixes Phase B's distance confound): D1 auto S/R every 60 bars
(k=2, tol 0.25·ATR, unchanged), levels 0.5–6 ATR away, touch/bounce/break as Phase B;
each real level paired with a randomly shifted level (1–4 ATR, seed 42) inheriting its
age/touches. Estimand = DiD of bounce rate (old >150 bars since last touch minus
recent ≤50), real minus random, each rate standardised to the pooled
distance-bin × side distribution. OOS resolved: real recent 949 / old 325;
random recent 663 / old 260. (Level counts reproduce Phase B D1: real IS 8,243 / OOS 3,217.)

| Test | IS DiD | OOS DiD | Real old−recent (IS / OOS) | Random old−recent (IS / OOS) |
|---|---|---|---|---|
| **Primary age ≤50 vs >150, k=2** | **−2.3pp** | **+5.3pp** | −1.6pp / +2.1pp | +0.7pp / −3.2pp |
| Sens. age ≤30 vs >100 | −3.3pp | +1.2pp | −1.5pp / +1.0pp | +1.8pp / −0.1pp |
| Sens. age ≤100 vs >250 | +2.1pp | +6.3pp | −2.3pp / +1.8pp | −4.5pp / −4.4pp |
| Sens. primary cutoffs, k=3 | +4.6pp | **−2.3pp** | +1.6pp / +2.8pp | −2.9pp / +5.1pp |
| Secondary touches 2 vs 4+ | −6.2pp | −2.7pp | +0.5pp / −1.4pp | +6.7pp / +1.3pp |

- OOS cluster-bootstrap 95% CI for primary DiD: **[−3.5, +14.5]pp** (2,000 resamples
  of symbol×eval-bar clusters; 13.7% of resamples ≤ 0). Includes 0 by a wide margin.
- The OOS DiD is driven more by random levels behaving oddly (−3.2pp) than by real
  levels bouncing more when old (+2.1pp, from 60.2% recent to 62.3% old standardised).
  IS real gap is negative. Sign flips across IS/OOS, across k, and across age cutoffs.
- Folds (DiD): pre-2000 −7.5pp, 2000–09 +0.3pp, 2010–14 −10.1pp, 2015–20 +10.1pp, 2021–23 +1.1pp, 2024–26 +8.1pp — 3/5 post-2000 folds positive but magnitudes swing wildly and the two OOS folds disagree in size by 7pp; no stable effect.
- Breakout follow-through (secondary, descriptive): after a break, signed 20-bar move
  in ATR units — old levels OOS mean −0.70 ATR (124 breaks, median −1.28) vs recent
  +0.32 ATR (374); IS old +0.57 vs recent +0.32. Opposite signs IS vs OOS; if anything
  OOS breaks of old levels *reverse*, contradicting a clean "old levels matter more" story
  in either direction. Not tradeable evidence (entry timing undefined), reported only
  because it was pre-declared.
- Touch-count secondary is negative DiD in both splits — more-tested levels do not
  bounce less than random mechanics predict, either.

**Verdict vs pre-declared rules:** keep required OOS DiD ≥ +3pp with CI excluding 0,
IS same sign, ≥3/5 folds positive, all sensitivities same sign. It fails CI, IS sign,
and sensitivity sign. **Level freshness is killed and closed.** Auto S/R remains a
drawing aid only; age/touch counts must not be presented as predictive. No further
freshness variants should be fished from this data.

## Task 3 — Peak-R Giveback Guard (new concept)

Definition (pre-declared): on unchanged base entries/stops, track peak favourable
excursion in R (bar extremes, updated at close, effective next bar); once peak ≥ A=2R,
stop ratchets to entry + dir·(peak_R − G)·risk, G=1R, tighten-only (TP unchanged,
risk never widened, long+short symmetric). Sensitivity: G ∈ {0.75, 1.5} at A=2,
A ∈ {1.5, 2.5} at G=1. Earlier guard exits free the symbol sooner, so trade counts rise
vs base — part of the overlay's real effect, and a source of portfolio path noise.

**Base rerun vs reports (charges zero is the only intended difference):**
donchian20_d1 atr_trail IS 1,266 trades exp +0.131R (report +0.114), OOS 654 / +0.111R
(report +0.088); portfolio OOS 0.5% final 13,992 / 53.5% pos / worst −4.3% / daily DD
−10.4% (report 13,185 / 52.1% / −4.4% / −10.7%). donchian20_w1 fixed_3r IS 254 / +0.225R
(report +0.218), OOS 108 / +0.471R (report +0.463); OOS 0.5% final 12,200 / 59.2% /
worst −1.9% / daily DD −4.6% (report 12,159 / 59.2% / −1.9% / −4.7%). Counts match
exactly; deltas are the removed costs. Good — the guard comparison is clean.

### Base A: donchian20_d1 atr_trail (primary base)

| Variant | IS expR (n) | OOS expR (n) | OOS port 0.5%: final / pos-mo / worst / daily DD | IS port 0.5%: pos-mo / worst / daily DD |
|---|---|---|---|---|
| Base | +0.131 (1,266) | +0.111 (654) | 13,992 / 53.5% / −4.25% / −10.39% | 54.2% / −5.02% / −14.76% |
| **PRG A2/G1 (primary)** | +0.089 (1,397) | +0.091 (715) | 14,696 / 57.7% / −4.04% / −10.38% | 45.8% / −5.22% / −16.33% |
| PRG A2/G0.75 | +0.057 (1,453) | +0.089 (734) | 14,384 / 52.1% / −4.04% / −12.07% | 50.0% / −5.01% / −18.55% |
| PRG A2/G1.5 | +0.122 (1,297) | +0.128 (664) | 15,712 / 53.5% / −4.17% / −10.05% | 52.8% / −5.46% / −14.24% |
| PRG A1.5/G1 | +0.084 (1,450) | +0.108 (733) | 15,136 / 53.5% / −3.93% / −11.25% | 54.2% / −4.89% / −13.64% |
| PRG A2.5/G1 | +0.108 (1,359) | +0.107 (694) | 14,637 / 52.1% / −3.95% / −9.67% | 52.8% / −5.54% / −17.12% |

Guard fired on 211/715 OOS trades (182 guard exits). Folds expR base vs primary:
2000–04 +0.231→+0.132, 2005–09 +0.077→+0.080, 2010–14 +0.139→+0.075,
2015–18 +0.091→+0.050, 2019–22 +0.112→+0.058, 2023–26 +0.123→+0.137 — positive in
all folds both ways, but primary is lower in 4/6. OOS longs +0.224→+0.200R,
shorts −0.022→−0.038R. Portfolio final rises despite lower expectancy because more
trades are taken (596 vs 522 OOS) — taken/skipped path noise, not evidence of edge;
at 1% risk worst month improves −8.35%→−7.77% but daily DD worsens −18.45%→−19.23%.

**Against pre-declared keep rules (0.5% primary):** worst month +0.22pp (needed ≥0.5) ✗;
daily DD +0.01pp (needed ≥1.0) ✗; expectancy −0.020R (limit ≤0.02) ~borderline ✓;
positive months +4.2pp ✓; IS worst and DD both worsen ✗. **Fails. Killed as specified.**
Sensitivity variants do not rescue it: none improves OOS worst month ≥0.5pp *and*
daily DD ≥1pp at 0.5% (best DD gain A2.5/G1: +0.72pp, with IS DD worsening 2.4pp).
The mechanism diagnosis was right that giveback exists; a 1R cap after +2R mostly
amputates continuation (avg peak_R 1.62→1.41 OOS) and re-times entries, rather than
cutting the specific worst months, whose MTM peaks often occur *within* the month
before any close-confirmed +2R ratchet can bind at month-end marks.

### Base B: donchian20_w1 fixed_3r (secondary base)

| Variant | IS expR (n) | OOS expR (n) | OOS port 0.5%: final / pos-mo / worst / daily DD |
|---|---|---|---|---|
| Base | +0.225 (254) | +0.471 (108) | 12,200 / 59.2% / −1.87% / −4.61% |
| **PRG A2/G1 (primary)** | +0.213 (270) | +0.267 (117) | 11,562 / 54.9% / −1.87% / −5.25% |
| PRG A2/G1.5 | +0.177 (268) | +0.275 (115) | 11,523 / 54.9% / −1.86% / −5.38% |
| PRG A2.5/G1 | +0.192 (263) | +0.386 (109) | 11,896 / 59.2% / −1.58% / −4.94% |

On an already-capped 3R exit the guard is pure tail amputation: OOS expectancy
nearly halves, worst month unchanged, DD and positive months worse. Folds stay
positive but shrink (2023–26 +0.444→+0.197R). **Killed, clearly.** This also
re-confirms the prior ladder/BE lesson in a new form: protecting open profit after
+1–2R raises win rate (44.4%→46.2% OOS) and lowers expectancy.

**Overall Task 3 verdict:** Peak-R Giveback Guard is **not adopted** on either base
and should not be added to the paper tracker. Smaller risk (0.5%) and capped targets
remain the only demonstrated worst-month levers. A future giveback idea would need a
different mechanism (e.g. month-end-aware or volatility-expansion-triggered, tested
fresh with its own pre-declared hypothesis) — not a parameter tweak of this one,
which would be re-fishing.

## Caveats (apply to every number above)

- Zero charges flatter everything; with prior cost conventions Task 1 ex-gold OOS
  was ≈0 and Task 3 base expectancy was 0.01–0.02R lower. Marginal gross edges here
  would not survive real spreads/fees, especially crypto.
- OOS 2021–26 is gold+crypto bull-heavy; pooled positives are regime-conditioned.
  Forex-only cuts are negative in Tasks 1 and 3 bases alike.
- Multiple testing: this track adds 9 sensitivity cells + 5 guard variants × 2 bases
  on top of ~182 prior configs; pooled "sign-stable" results are still selected
  hypotheses. t-stats descriptive; observations correlated across symbols/time.
- Portfolio finals are path-dependent (taken/skipped selection); quote to ~2 sig figs.
  Daily DD is daily-close MTM, a lower bound on true intramonth DD.
- Data splices/Sunday stubs inherited from canonical series (DATA_MANIFEST.md);
  Dec-2026 partial month excluded from portfolios (a few Dec entries in trade stats).
- Nothing here is proven; demo/paper only; no month-end-positive guarantee exists.

## Files / reproduce

- `HYPOTHESES.md` — pre-declared designs + kill rules (written before tests).
- Code: `common.py`, `task1_compression.py`, `task2_freshness.py`, `task3_giveback.py`
  (+ frozen copies `indicators.py`, `structure_detect.py`, `research_engine.py`).
- Inputs: `inputs/data/` (primary+refresh W1/D1/H1, XAU hole-patch), `inputs/code/`,
  `inputs/MANIFEST.csv` with source paths + sha256 prefixes.
- Results: `results/task1_{trades,summary,per_symbol,folds,portfolio,sensitivity_cuts}.csv`
  + monthly CSVs; `results/task2_{levels_k2,levels_k3,summary,folds,bootstrap_oos,break_followthrough}.csv`;
  `results/task3_{trades,trade_summary,folds,per_symbol_oos,portfolio}.csv` + monthly CSVs;
  logs `results/task{1,2,3}_log.txt`.

```bash
cd ~/workspace/trading-platform/phase3/track5_indicators
python3 task1_compression.py   # ~30s
python3 task2_freshness.py     # ~2.5min (incl. 2000x cluster bootstrap)
python3 task3_giveback.py      # ~20s
```
