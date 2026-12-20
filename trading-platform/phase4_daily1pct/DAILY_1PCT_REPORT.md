# Phase 4 — Daily 1% / weekly 5–6%: feasibility, honest math + tests (13 Dec 2026)

Demo/paper only. No profit guarantee. Charges/swap/funding NOT calculated
(user instruction) — every number below is **gross**, i.e. an upper bound,
and for intraday that upper bound is especially unrealistic (see §5).
RR ≥ 1:1, long+short, no new configs/grids, no curve-fitting.

## Plain verdict pehle

**Nahi. 1%/day (5–6%/week) average in compounding terms is not achievable
with anything we have tested, at any risk level, in-sample or
out-of-sample.** Numbers:

- 5%/week compounded = **+1,164%/year** (10,000 → 126,428 in one year).
  The best long-term funds in history do roughly 20–39%/year
  (≈0.35–0.64%/week). The target is ~8× the weekly rate of the best fund
  ever, sustained.
- Our best candidate (combined W1 fixed_3r + D1 atr_trail) actually gives
  OOS **+0.09%/week geometric at 0.5% risk, +0.20%/week at 1%, +0.36%/week
  at 2%** — i.e. the target is 14–54× what the best tested system delivers
  at sane risk.
- Raising risk does not close the gap; it hits a wall. Geometric weekly
  return peaks at **+0.71%/week (combined, 10% risk/trade, daily DD −86.5%)**
  and **+1.22%/week (W1 alone, 15% risk, DD −83.0%, and IS at the same risk
  is −0.17%/week)** — then collapses to ruin at 20–30% risk. There is **no
  risk level** at which geometric weekly return reaches 5%; the curve peaks
  at roughly one-quarter to one-seventh of the target and then dies.
- To even *arithmetic*-average 5%/week at the combined system's trade rate
  and expectancy would need **≈22% risk per trade** (W1 alone ≈36%, IS
  ≈61–107%). Monte Carlo at just 10% risk already gives **36% probability
  of halving within 52 weeks** (combined, OOS bootstrap); at 5% risk 9.6%.
- Intraday does not rescue it. More trades/week at near-zero/negative
  expectancy just reaches ruin faster: H1 Donchian gross expectancy is only
  +0.024R (≈0 after any real spread; −0.127R with the published cost model),
  M15 session-range is +0.001R gross OOS. At 2% risk/trade both are
  effectively dead OOS (final 1,523 and 16 on 10,000).
- The only cells anywhere that "average ≥5%/week" do so as an **arithmetic
  mean of weekly % returns on a ruined or near-wiped account** (e.g. M15
  at 10% risk: mean week +24.3%, final equity 0; W1 IS at 30% risk: mean
  +5.2%, daily DD −98.1%). Arithmetic average is not what money
  compounds at. Anyone quoting "average 5% a week" without geometric
  compounding + drawdown is quoting the ruined-account statistic.

Closest realistic (gross, OOS, selection-inflated, crypto/gold-bull regime):
combined pair at 1% risk ≈ **+0.20%/week geometric ≈ +11%/year, daily DD
−17.2%, worst week −4.7%, only 1.3% of weeks ≥ +5%**. At the tracker's
0.5% risk: +0.09%/week ≈ +5%/year, DD −10.0%. That is the honest scale:
**tenths of a percent per week, not 5%.**

---

## 1. Compounding math — what the target actually is

`compounding_math.csv`

| Scenario | Multiple | 10,000 becomes | Implied annual |
|---|---:|---:|---:|
| +1%/day × 252 trading days | 12.27× | 122,740 | **+1,127%** |
| +5%/week × 52 weeks | 12.64× | 126,428 | **+1,164%** |
| +6%/week × 52 weeks | 20.70× | 206,969 | **+1,970%** |
| +1%/day × 5 days | 1.051×/week | — | (= 5.10%/week) |
| +5%/week × 5 years | 323,011× | 3.23 billion | +1,164%/yr |
| +5%/week × 10 years | 1.04×10¹¹× | 1.04×10¹⁵ | +1,164%/yr |

At exactly +5%/week, 10,000 → 1,000,000 takes 94 weeks (1.8 years) and
10,000 → 1 billion takes 236 weeks (4.5 years). A strategy that truly did
this would own a noticeable fraction of world markets within a decade;
that is the scale of claim being made whenever "5% a week" is promised.

Benchmarks (approximate, well-known long-term figures, for scale only):

| Benchmark | Annual | Weekly equiv. | Daily equiv. (252) | 10-yr multiple |
|---|---:|---:|---:|---:|
| Top hedge funds, long-term | ~20% | 0.35%/wk | 0.072%/day | 6.2× |
| Elite long-term | ~30% | 0.51%/wk | 0.104%/day | 13.8× |
| Medallion (best known, net) | ~39% | 0.64%/wk | 0.131%/day | 26.9× |
| **Target** | **+1,164%** | **5.00%/wk** | **1.00%/day** | **1.04×10¹¹×** |

Ruin/recovery framing (why the average must be geometric):

| Loss | Gain needed just to get back |
|---:|---:|
| −5% | +5.3% |
| −20% | +25% |
| −50% | +100% |
| −80% | +400% |
| −90% | +900% |
| −99% | +9,900% |

Volatility drag: alternating +10%/−10% weeks have arithmetic mean 0% but
compound at −0.50%/week. Alternating +15%/−5% (arithmetic mean exactly
+5%) compounds at +4.52%/week. In our own sims the gap is brutal at high
risk: combined OOS at 10% risk has arithmetic mean week **+1.90%** but
geometric **+0.71%**; D1 atr_trail at 10% has mean **+1.94%** and geometric
**−0.13%**. The mean week is a marketing number; the geometric week is the
money.

## 2. Required expectancy — what edge 5%/week needs

`required_expectancy.csv`. Required expectancy E[R] per taken trade for
+5%/week, approximation E ≈ 0.05/(trades/week × risk/trade):

| Trades/week | Risk 0.5% | Risk 1% | Risk 2% | Risk 5% |
|---:|---:|---:|---:|---:|
| 1 | 10.00R | 5.00R | 2.50R | 1.00R |
| 2 | 5.00R | 2.50R | 1.25R | 0.50R |
| 5 | 2.00R | 1.00R | 0.50R | 0.20R |
| 10 | 1.00R | 0.50R | 0.25R | 0.10R |
| 20 | 0.50R | 0.25R | 0.125R | 0.05R |

Compounding-aware versions are in the CSV. Deterministic compounding
((1.05)^(1/n)−1)/risk) is slightly *lower* (e.g. 5 trades/wk at 1% risk:
0.981R vs 1.000R approx). Variance drag pushes it back *up*: solving
E[log(1+risk·R)] = log(1.05)/n with the actual combined OOS taken-R
distribution gives 0.992R for that cell, 1.053R for 1 trade/wk at 5% risk,
and 0.104R (double the 0.05R approximation) for 20 trades/wk at 5% risk.
For +6%/week multiply the approximation by 1.2.

What those R numbers mean as win rates: at fixed 3R exits
E = 4p − 1, so E = 1.00R needs 50% wins at 3R, E = 2.50R needs 87.5%,
E ≥ 3R is impossible. At 1:1 RR, E = 1.00R needs 100% wins.

What we actually have (gross; `candidate_rates.csv`):

| Candidate | Signal exp OOS | Taken exp @1% | Taken/week @1% | Taken/week @0.5% |
|---|---:|---:|---:|---:|
| W1 Donchian fixed_3r | +0.471R (108) | +0.555R | 0.25 | 0.26 |
| Combined W1+D1 atr | +0.163R (758) | +0.198R | 1.13 | 1.33 |
| D1 Donchian atr_trail | +0.112R (654) | +0.130R | 1.50 | 1.69 |
| D1 Donchian fixed_3r | +0.161R (613) | +0.140R | 1.37 | 1.55 |
| H1 Donchian fixed_3r (gross) | +0.024R (12,337) | +0.029R | 28.9 | 32.0 |
| M15 session-range fixed_3r (gross) | +0.001R (11,251) | −0.002R | 28.1 | 31.0 |

(Phase 3 pooled gross figures — W1 +0.47R, combined +0.16R, D1 atr +0.11R —
match; small differences are period-entry filtering.)

The gap, concretely: combined at 1% risk and 1.13 trades/week needs
E ≈ 4.4R/trade for 5%/week; it has 0.198R — **22× short**. W1 at 1% risk
needs ≈20R; it has 0.555R — **36× short**. Even at 5% risk/trade combined
needs ≈0.89R vs 0.198R actual. There is no plausible expectancy
improvement of 4–36× hiding in these families: across all 182 configs the
median OOS expectancy is −0.091R and only 22% are positive at all
(RESEARCH_REPORT).

## 3. Empirical tests — aggressive risk ladder

Method: existing gross trade files (Phase 3 Track 1) for W1 fixed_3r,
D1 atr_trail, D1 fixed_3r, combined pair; intraday representatives
regenerated with the same engine (2 configs, not a re-grid; validated
exact vs `config_results.csv`, §5). Portfolio: fresh 10,000, risk =
risk% × realized equity at entry, max 5 concurrent, one/symbol, open-risk
cap = max(5%, 5×risk) so 0.5%/1% cells reproduce Phase 3 exactly
(14/14 finals exact, `verification_vs_phase3.csv`) while 2%+ cells
genuinely raise total open-risk budget. Weekly returns = 7-day blocks on
the daily-close MTM curve; IS 2015–2020 (313 weeks), OOS 2021-01–2026-11
(308 weeks). Equity floored at 0 on ruin (margin-call convention).
Full grid incl. 15/20/30% diagnostic risks: `aggressive_grid.csv`;
weekly series: `weekly_returns.csv`.

### OOS weekly distribution (gross)

| Candidate | Risk | Final | Geo/wk | Mean/wk | Median/wk | % wks >0 | % wks ≥+5% | Worst wk | Daily DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Combined | 0.5% | 13,315 | +0.09% | +0.10% | +0.09% | 54.6% | 0.0% | −3.2% | −10.0% |
| Combined | 1% | 18,732 | +0.20% | +0.22% | +0.12% | 53.3% | 1.3% | −4.7% | −17.2% |
| Combined | 2% | 30,082 | +0.36% | +0.42% | +0.20% | 53.6% | 10.7% | −9.3% | −31.2% |
| Combined | 5% | 75,695 | +0.65% | +1.01% | +0.49% | 52.6% | 28.2% | −22.6% | −60.1% |
| Combined | 10% | 87,128 | +0.71% | +1.90% | +1.12% | 52.9% | 36.7% | −43.2% | −86.5% |
| W1 fixed_3r | 0.5% | 12,200 | +0.06% | +0.07% | +0.03% | 54.9% | 0.0% | −1.7% | −4.6% |
| W1 fixed_3r | 1% | 15,105 | +0.13% | +0.14% | +0.04% | 53.3% | 0.0% | −3.3% | −10.1% |
| W1 fixed_3r | 2% | 22,157 | +0.26% | +0.28% | +0.08% | 53.3% | 2.6% | −6.2% | −18.7% |
| W1 fixed_3r | 5% | 60,186 | +0.58% | +0.68% | +0.23% | 53.6% | 15.3% | −13.9% | −39.0% |
| W1 fixed_3r | 10% | 188,900 | +0.96% | +1.31% | +0.47% | 53.3% | 26.6% | −23.9% | −63.6% |
| D1 atr_trail | 0.5% | 13,992 | +0.11% | +0.12% | +0.03% | 51.6% | 0.6% | −3.9% | −10.4% |
| D1 atr_trail | 1% | 16,805 | +0.17% | +0.20% | +0.10% | 52.3% | 4.2% | −6.6% | −18.5% |
| D1 atr_trail | 2% | 24,723 | +0.29% | +0.42% | +0.21% | 51.6% | 14.9% | −12.6% | −32.8% |
| D1 atr_trail | 5% | 38,555 | +0.44% | +1.07% | +0.49% | 51.6% | 30.5% | −27.9% | −67.4% |
| D1 atr_trail | 10% | 6,887 | −0.13% | +1.94% | +0.35% | 50.3% | 37.7% | −48.9% | −96.8% |
| D1 fixed_3r | 1% | 16,418 | +0.16% | +0.19% | +0.11% | 51.6% | 3.3% | −7.5% | −21.0% |
| D1 fixed_3r | 2% | 23,485 | +0.28% | +0.39% | +0.18% | 52.0% | 13.6% | −14.3% | −38.8% |
| D1 fixed_3r | 5% | 29,466 | +0.35% | +0.97% | +0.41% | 51.0% | 31.2% | −31.0% | −75.2% |
| D1 fixed_3r | 10% | 3,802 | −0.31% | +1.79% | +0.92% | 51.6% | 39.9% | −51.6% | −96.0% |

Read the %≥+5% column carefully: at 5–10% risk, 15–40% of weeks do gain
≥5% — and a similar share lose ≥5% (combined 10%: 33.1% of weeks ≤−5%;
D1 atr 10%: 37.0%). Big weeks both ways, median week still ≈0.5–1.1%,
geometric still ≤0.96%/week. That is leverage on a small edge, not a
5%/week system.

Extended diagnostic risks (OOS): combined geo peaks +0.71%/wk at 10%,
+0.57% at 15% (DD −94.4%), −2.38% at 20% (final 7), ruin 2021-10-01 at
30%. W1 geo peaks +1.22%/wk at 15% (final 410,426, DD −83.0%), +1.08% at
20% (DD −96.0%), ruin 2022-12-13 at 30%. D1 candidates are already
geometric-negative at 10% and ruined/near-zero at 15–20%.

### IS (2015–2020) — same ladder, much weaker

Geometric %/week (final, daily DD in CSV): combined 0.5% +0.06%, 1%
+0.06%, 2% +0.10%, 5% +0.17% (DD −69.7%), 10% +0.18% (DD −89.4%), ruin at
20%. W1: 1% +0.03%, 5% +0.10% (DD −55.4%), 10% +0.05% (DD −81.4%),
15% −0.17%. D1 atr_trail peaks +0.13%/wk at 2% (DD −44.0%) and is
geometric-negative from 10%. So the eye-catching OOS high-risk finals
(W1 188,900 at 10% risk) are **regime/selection artefacts**: the same risk
in IS gives final 11,530 with −81.4% DD. Nothing here is a stable
high-risk plan, in either period. No tested cell in IS or OOS reaches
5%/week geometric; the best IS cell of all 182 original configs at 1%
risk is +0.47%/week geometric (vol_squeeze_h4 swing_trail, final 43,276,
OOS expectancy −0.022R — textbook curve-fit/selection, labelled as such;
`intraday_family_summary.csv`). Best OOS cell of the 182 at 1% risk:
+0.34%/week.

### Concurrency / exposure variants (`concurrency_variants.csv`)

More concurrency does not manufacture return: combined OOS at 5% risk,
geo/wk is +0.57% (conc 3, DD −44.1%), +0.65% (conc 5, DD −60.1%), +0.40%
(conc 9, DD −63.6%, 588 taken vs 345). Median across candidates, conc 9
has the worst DD at every risk in both periods. Keeping the original 5%
total open-risk cap while raising per-trade risk just concentrates:
combined OOS 5% risk fixed-cap geo +0.27%/wk (58 taken, DD −29.6%), and at
10% risk/trade with a 5% cap **zero trades are taken** (final = 10,000).
There is no concurrency setting that turns a ~0.1–0.2R edge into 5%/week.

## 4. Monte Carlo ruin (52 weeks)

`montecarlo_ruin.csv`: 50,000 paths, bootstrap of OOS weekly returns
(iid; 4-week block and trade-R sequential bootstrap in CSV agree closely),
plus IS weekly bootstrap for the main candidates. P(min ≤ x) = probability
weekly-close equity touches ≤ x× start at some point in 52 weeks
(intraweek drawdown would be worse).

OOS weekly bootstrap:

| Candidate | Risk | P(halve) | P(≤20% left) | Median final | P(final ≥12.64× = 5%/wk yr) |
|---|---:|---:|---:|---:|---:|
| Combined | 0.5% | 0.0% | 0.0% | 1.05× | 0% |
| Combined | 1% | 0.0% | 0.0% | 1.11× | 0% |
| Combined | 2% | 0.04% | 0.0% | 1.20× | 0% |
| Combined | 5% | **9.6%** | 0.07% | 1.40× | 0.02% |
| Combined | 10% | **36.1%** | **6.8%** | 1.44× | 2.6% |
| W1 fixed_3r | 2% | 0.0% | 0.0% | 1.14× | 0% |
| W1 fixed_3r | 5% | 0.2% | 0.0% | 1.35× | 0% |
| W1 fixed_3r | 10% | 5.6% | 0.03% | 1.64× | 0.04% |
| D1 atr_trail | 2% | 1.4% | 0.0% | 1.16× | 0% |
| D1 atr_trail | 5% | **25.6%** | 1.9% | 1.26× | 0.28% |
| D1 atr_trail | 10% | **58.5%** | **24.7%** | 0.95× | 3.5% |
| D1 fixed_3r | 5% | **26.7%** | 2.0% | 1.20× | 0.17% |
| D1 fixed_3r | 10% | **61.6%** | **27.1%** | 0.85× | 3.3% |
| H1 Donchian (gross) | 0.5% | 5.9% | 0.01% | 1.15× | 0% |
| H1 Donchian (gross) | 1% | **30.9%** | 2.9% | 1.13× | 0.24% |
| H1 Donchian (gross) | 2% | **67.5%** | **34.8%** | 0.73× | 4.4% |
| M15 session (gross) | 0.5% | 9.3% | 0.01% | 0.95× | 0% |
| M15 session (gross) | 1% | **44.9%** | 5.6% | 0.75× | 0.02% |
| M15 session (gross) | 2% | **79.4%** | **48.5%** | 0.35× | 0.88% |

Even gambling at 10% risk/trade, a full year at 5%/week (12.64×) is a
0.04–3.5% lottery tail for the slow candidates, bought with 6–62%
halving probability and median final equity of only 0.85–1.64×. IS
bootstrap is worse (combined P(halve) 14.5% at 5% risk, 39.9% at 10%;
median final at 10% only 1.09× vs 1.44× OOS) — OOS bootstrap flatters
because OOS is a crypto/gold bull regime. Bootstrap also cannot invent
unseen regimes; treat these ruin probabilities as floors, not ceilings.

## 5. Intraday H1/M15 — more trades, no edge

Reused 182-config results (`intraday_family_summary.csv`, cost basis as
published): all 49 H1 configs OOS-negative (median −0.148R, best
−0.086R); all 21 M15 configs OOS-negative (median −0.258R, best −0.233R).
Breakout/trend families specifically: donchian20_h1 median OOS −0.134R,
ma_pullback_h1 −0.143R, session_range_h1 −0.164R, session_range_m15
−0.258R (7 exits each, 0% positive).

Regenerated representatives, gross (`intraday_regen_validation.csv`,
exact match to published cost expectancy/n):

- donchian20_h1 fixed_3r: gross exp +0.014R IS / **+0.024R OOS**;
  published cost exp −0.126R / −0.127R (avg cost 0.140–0.151R/trade).
  Gross portfolio OOS: 0.5% risk geo +0.27%/wk, final 22,675, **DD
  −51.9%**; 1% risk geo +0.26%/wk, DD −77.4%; 2% risk geo −0.61%/wk,
  final 1,523; 5% risk ruined 2022-09-13. IS gross geo peaks +0.75%/wk
  at 1% risk with DD −72.7%. **This gross "edge" exists only at exactly
  zero spread/slippage** — user instruction says don't calculate charges,
  so it is reported, but it is not executable and must not be read as an
  intraday candidate. With any realistic H1 spread it is the published
  −0.127R.
- session_range_m15 fixed_3r: gross exp +0.070R IS (2019–20 data only) /
  **+0.001R OOS**; cost exp −0.205R / −0.249R. Gross OOS geo −0.09%/wk
  at 0.5% risk, −0.54% at 1%, −2.00% at 2% (final 16), ruined at 5%.

Trade frequency is not the bottleneck — expectancy per trade is.
28 trades/week × ~0.00–0.03R gross × risk cannot reach 5%/week except at
risk levels (≈6%+/trade for H1 gross) where variance/ruin dominates
(Kelly-approx for H1 gross is only ≈0.9% risk/trade; §6).

## 6. Closest realistic + required risk

`required_risk_kelly.csv`. Risk/trade needed to *arithmetic*-average
5%/week at observed taken rate × taken expectancy (1% risk basis), vs
Kelly-approx (μ/σ² of taken R, sequential single-trade approximation —
concurrency/correlation and estimation error argue for well below this):

| Candidate | Period | Arith. risk needed | Kelly-approx | Best geo/wk in grid (risk, DD) |
|---|---|---:|---:|---|
| Combined | OOS | **22.5%** | 8.2% | +0.71% (10%, −86.5%) |
| Combined | IS | **60.9%** | 3.5% | +0.18% (10%, −89.4%) |
| W1 fixed_3r | OOS | **36.0%** | 17.1% | +1.22% (15%, −83.0%) |
| W1 fixed_3r | IS | **106.5%** | 6.5% | +0.20% (30%, −98.1%) |
| D1 atr_trail | OOS | **25.6%** | 5.4% | +0.44% (5%, −67.4%) |
| D1 fixed_3r | OOS | **26.0%** | 4.4% | +0.35% (5%, −75.2%) |
| H1 Donchian gross | OOS | 6.0% | 0.9% | +0.27% (0.5%, −51.9%) |
| M15 session gross | OOS | ∞ (exp ≤ 0) | ≤0 | −0.09% (0.5%, −59.0%) |

The required risk is 2–6× Kelly even before IS/OOS disagreement, and the
empirical geometric curve (§3) already turns down and ruins *below* those
risk levels. So the answer to "what risk would average 5%/week, and at
what cost" is: **no such risk exists for these systems** — geometric
return peaks at +0.2% to +1.2%/week (period-dependent) at DDs of −60% to
−98%, then goes to ruin. Pushing risk toward the arithmetic requirement
(22–36% OOS, 61–107% IS) is a near-certain account wipeout, not a
5%/week plan.

What the best candidate actually gives (combined, gross, OOS):
0.5% risk → +0.09%/wk geo (≈+5.0%/yr), median week +0.09%, 54.6% weeks
positive, 0.0% weeks ≥+5%, worst week −3.2%, daily DD −10.0%, final
13,315. 1% risk → +0.20%/wk (≈+11.1%/yr), DD −17.2%, final 18,732.
2% risk → +0.36%/wk (≈+20.3%/yr), DD −31.2%, worst week −9.3%, final
30,082 — already a drawdown most people cannot sit through, for
one-fourteenth of the weekly target, in a bull regime, gross of charges,
with selection inflation. IS at 2% is +0.10%/wk with DD −40.5%.

## Caveats

- Gross everywhere (user instruction): real spread/slippage/swap would
  lower every number, intraday catastrophically (§5). Gross is an upper
  bound, not an executable quote.
- Selection inflation: top candidates chosen from 182 configs (median OOS
  −0.091R); OOS 2021–26 is crypto+gold bull, money mostly long beta
  (Phase 3); W1 OOS n=108 signals. High-risk OOS finals are the most
  inflated cells in this report.
- Weekly = 7-day blocks on daily-close MTM (intraday extremes missed, DD
  is a lower bound); M15 IS weekly stats include 2015–18 flat no-data
  weeks (M15 starts 2019), diluting IS geo — OOS is the primary read.
- Monte Carlo resamples observed weeks/trades; unseen regimes, gaps
  through stops at 5–30% risk, margin/liquidation and partial fills are
  not modelled and would worsen aggressive cells.
- Arithmetic-mean-week figures for ruined cells are reported only to
  expose the statistic; they describe dead or near-dead accounts.

## Files

- `run_phase4.py` (all sims/MC, seed 20261213), `run_meta.json`
- `compounding_math.csv`, `required_expectancy.csv`, `candidate_rates.csv`
- `aggressive_grid.csv` (84 cells: candidate × period × risk, weekly
  distribution + DD + ruin), `weekly_returns.csv`,
  `concurrency_variants.csv`
- `montecarlo_ruin.csv` (weekly iid/block-4 + trade-R bootstrap),
  `required_risk_kelly.csv`
- `intraday_family_summary.csv`, `intraday_regen_validation.csv`,
  `trades_donchian20_h1__fixed_3r__withcost.csv`,
  `trades_session_range_m15__fixed_3r__withcost.csv`
- `verification_vs_phase3.csv` (14/14 baseline finals exact)
