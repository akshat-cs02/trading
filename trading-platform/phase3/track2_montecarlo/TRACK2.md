# Phase 3 Track 2 — Monte Carlo / bootstrap of the paper-tracker pair

Demo/paper research only. No profit guarantee. Pair: `donchian20_w1
fixed_3r` + `donchian20_d1 atr_trail`, shared 10,000, 0.5% risk/trade,
max 5 concurrent, one position/symbol (tracker rules, read-only here —
nothing in `paper_tracker/` was changed). Swap/funding charges NOT
calculated (user instruction); the spread/slippage cost already inside
research `r_net` is kept as-is. 100,000 paths × 24 months per
sample × method, seed 20261213 (`montecarlo.py`, `mc_meta.json`).

## Headline numbers (OOS monthly distribution, 2021-01..2026-11)

- **Positive month: 52.1%** (37/71 OOS months; pooled IS+OOS 51.0%).
  Expected positive months: 3.1 of 6, 6.3 of 12. Probability of a
  majority of positive months in the next 12: 42–45% (method range).
  All 6 months positive: 1.5–1.9%. All 12 positive: ≈0.03%.
  Month-end-positive every month is not a realistic expectation.
- **Equity below the 10,000 start:** after 6 months 27–33% (OOS
  methods) / 35–38% (pooled); after 12 months 20–27% / 32–33%;
  after 24 months 11–18% / 25–26%.
- **Median equity:** 6m ≈ 10,200 (OOS) / 10,150 (pooled);
  12m ≈ 10,410–10,460 / 10,300–10,320; 24m ≈ 10,840–10,880 /
  10,640–10,660. 5th percentile at 12m: 9,370–9,520 (OOS),
  9,200–9,260 (pooled).
- **Kill criterion 1** (3 consecutive months each below −2.0874%):
  iid resampling gives 0.34% / 0.85% / 1.86% within 6 / 12 / 24
  months (OOS) and 0.54% / 1.35% / 2.79% (pooled). Block bootstrap
  gives 0% on OOS — **that zero is a structural artifact, not
  safety** (see below); pooled block-3 gives 0.15% / 0.48% / 1.11%.
  Honest read: roughly **0.5–1.4% within 12 months, 1–3% within
  24** if the historical distribution repeats. Under a zero-mean
  stress (same volatility, edge removed) iid kill probability rises
  to 2.4% (12m) / 5.3% (24m) OOS-shaped, 3.6% / 7.7% pooled-shaped.
- **Kill criterion 2** (expectancy < 0 after ≥30 closed trades) is
  the criterion that will actually bite: even if future trades are
  drawn exactly from the OOS taken-trade distribution (mean
  +0.126R), the mean of the first 30 closed trades is below 0 with
  probability **33%**. If it is checked after every close from trade
  30 onward, cumulative mean dips below 0 at some point by trade 60
  with probability **51%**, by trade 100 **56%**, by trade 200
  **60%** — i.e. as a continuously-checked rule it is more likely
  than not to fire eventually even if the OOS edge is real. (Rules
  not changed here; this is reported for the user's awareness.)
- **30 closed trades timing:** OOS taken rate 5.79 entries/month,
  5.72 exits/month → expected ≈5.2 months of exits in steady state;
  historically the 30th exit came 4.2 months after the OOS fresh
  start and 8.4 months after the IS fresh start (IS rate was lower,
  4.57 exits/month → 6.6 months steady-state). Plan on roughly
  **5–7 months from start, plausibly 4–9**, i.e. kill-2 first becomes
  checkable around the end of the ≥6-full-month judging window.
- **Trade expectancy evidence:** taken OOS trades n=411, mean
  +0.126R, 95% bootstrap CI [−0.017, +0.274]R, bootstrap/Bayesian
  P(mean ≤ 0) ≈ 4%. Taken IS n=333, mean +0.100R, CI [−0.071,
  +0.275], P ≤ 0 ≈ 13%. Pooled taken n=744, mean +0.114R, CI
  [+0.005, +0.227], P ≤ 0 ≈ 2%. These CIs are optimistic: trades
  overlap in time and share regimes, so effective sample size is
  smaller than n, and the pair was selected from 182 configs
  (selection inflation) — true P(expectancy ≤ 0) is higher than
  these figures, by an amount this bootstrap cannot measure.

## Inputs and reconstruction (verified)

Monthly returns for the combined pair at 0.5% risk do not exist as a
file for IS, and the OOS file lives in `paper_tracker/`. Inputs were
copied into `inputs/` at start (trade lists for both configs,
per-strategy monthly files, `combined_oos_monthly_reconstructed.csv`,
`derive_kill_threshold.py`, phase2 DD summary). `reconstruct_monthly.py`
repeats the paper tracker's exact accounting (shared 10,000 fresh at
period start, tie-break W1 before D1 then symbol A–Z, month-end MTM
at D1 close; D1 month-end closes snapshotted once read-only into
`inputs/month_end_d1_closes.csv`):

- OOS 2021-01..2026-11: 71 months, 411 taken trades (49 W1 + 362 D1),
  final 12,758, 52.1% positive, median month +0.06%, mean +0.36%,
  sd 1.90%, worst −3.27%, best +4.70%, q10 −2.0874%.
  **Reconstruction matches the copied paper-tracker file exactly
  (max |Δequity| = 0, max |Δret| = 0).**
- IS 2015-01..2020-12: 72 months, 333 taken (44 W1 + 289 D1), final
  11,558, 50.0% positive, median −0.02%, mean +0.23%, sd 2.31%,
  worst −4.33%, best +7.98%, q10 −2.53%.
- Pooled IS+OOS: 143 months, mean +0.29%, sd 2.11%, 51.0% positive,
  worst −4.33%, q10 −2.13%. (IS and OOS were separate fresh-10,000
  portfolios; pooling treats their monthly returns as one sample.
  The IS→OOS seam month pair is artificial and immaterial.)
- Monthly lag-1 autocorrelation: OOS −0.24, IS +0.07, pooled −0.05 —
  bad OOS months did not cluster. Below-kill months (< −2.0874%):
  OOS 7/71 with **zero adjacent pairs**; IS 9/72 with one adjacent
  pair (2019-03/04, max run 2); no 3-in-a-row in either sample.

## Method

Circular block bootstrap (block 3/6/12 months) and iid resampling of
monthly returns; 6/12/24-month statistics read off the same 24-month
paths. Equity compounds monthly returns from 10,000. Max drawdown is
on the month-end curve including the start point (intramonth/daily DD
is worse — Phase 2: daily DD roughly 1.3–1.4× month-end DD for these
candidates). Trade-R bootstrap: ordinary resampling (50,000 draws)
plus Bayesian bootstrap (Dirichlet weights, 20,000 draws) of taken
`r_net`; cross-checks on all-signal trades. Monte Carlo standard
error at 100k paths: ≤0.16pp for probabilities near 50%, ≈0.03pp
near 1% — method/sample choice matters far more than MC noise.

### Why OOS block-bootstrap kill probability is exactly 0 (artifact)

No two adjacent OOS months are both below −2.0874%. Any 3 consecutive
months in a block-bootstrap path contain at least one historically
adjacent pair, so a below-kill triple is structurally impossible to
assemble — regardless of the true future probability. Block results
are still useful for equity/DD distributions (they preserve the
negative autocorrelation, hence narrower tails than iid), but for
kill criterion 1 only iid (which assumes independence and therefore
likely overstates clustering given lag-1 = −0.24) and the pooled
block-3 (IS contains one adjacent pair) are informative. The truth
is plausibly between pooled-block and iid, and much higher in a
regime worse than 2021–26 (zero-mean stress above).

## Equity distribution (10,000 start)

OOS sample:

| Method | Horizon | p5 | p25 | p50 | p75 | p95 | P(<10,000) |
|---|---:|---:|---:|---:|---:|---:|---:|
| iid | 6m | 9,469 | 9,890 | 10,208 | 10,533 | 11,020 | 33.0% |
| block3 | 6m | 9,597 | 9,931 | 10,199 | 10,480 | 10,887 | 29.9% |
| block6 | 6m | 9,569 | 9,959 | 10,203 | 10,482 | 10,849 | 26.9% |
| iid | 12m | 9,371 | 9,967 | 10,419 | 10,892 | 11,607 | 26.6% |
| block3 | 12m | 9,518 | 10,032 | 10,413 | 10,819 | 11,411 | 23.2% |
| block6 | 12m | 9,517 | 10,047 | 10,439 | 10,830 | 11,326 | 22.4% |
| iid | 24m | 9,345 | 10,209 | 10,857 | 11,560 | 12,643 | 18.4% |
| block3 | 24m | 9,552 | 10,292 | 10,845 | 11,441 | 12,348 | 14.8% |
| block6 | 24m | 9,575 | 10,325 | 10,874 | 11,445 | 12,257 | 13.8% |

Pooled IS+OOS sample (block12 in CSV; close to block6):

| Method | Horizon | p5 | p25 | p50 | p75 | p95 | P(<10,000) |
|---|---:|---:|---:|---:|---:|---:|---:|
| iid | 6m | 9,370 | 9,811 | 10,151 | 10,515 | 11,092 | 38.5% |
| block3 | 6m | 9,414 | 9,827 | 10,146 | 10,488 | 11,053 | 38.0% |
| iid | 12m | 9,197 | 9,830 | 10,321 | 10,843 | 11,665 | 33.2% |
| block3 | 12m | 9,262 | 9,851 | 10,305 | 10,807 | 11,609 | 32.8% |
| iid | 24m | 9,045 | 9,956 | 10,656 | 11,431 | 12,677 | 26.4% |
| block3 | 24m | 9,136 | 9,977 | 10,644 | 11,379 | 12,579 | 25.7% |

Sensitivity read: pooling IS (lower mean, higher vol, worse worst
month) shifts the whole distribution down — median 12m equity
≈110 lower, P(below start at 12m) ≈32–33% vs 20–27% OOS-only, p5
≈250 lower. OOS-only is the optimistic sample (2021–26 crypto/gold
bull regime); pooled is the more conservative planning basis, and
even pooled contains no pre-2015 or truly hostile regime for this
pair at portfolio level.

## Kill criterion 1 detail

P(3 consecutive months each < −2.0874% within horizon):

| Sample / method | 6m | 12m | 24m |
|---|---:|---:|---:|
| OOS iid | 0.34% | 0.85% | 1.86% |
| OOS block3/6/12 | 0%* | 0%* | 0%* |
| Pooled iid | 0.54% | 1.35% | 2.79% |
| Pooled block3 | 0.15% | 0.48% | 1.11% |
| Pooled block6 | 0%* | 0.15% | 0.47% |
| OOS zero-mean stress, iid | 1.01% | 2.44% | 5.25% |
| Pooled zero-mean stress, iid | 1.53% | 3.62% | 7.66% |

\* structural artifact (see above), not an estimate. Note the
threshold is the OOS q10 by construction, so ~10% of OOS months fall
below it; the criterion's rarity comes entirely from requiring
three in a row, and historically below-threshold months were
isolated (P(below | previous below) = 0/7 OOS, 1/16 pooled, vs
~11–12% unconditional). If a future regime clusters bad months
(positive autocorrelation, e.g. a grinding trend reversal against
open positions), this probability can exceed even the iid figure —
resampling cannot rule that out.

## Max drawdown distribution (month-end curve)

| Sample / method | Horizon | p5 (worst) | p25 | median | p75 | P(DD<−5%) | P(DD<−10%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| OOS iid | 6m | −6.6% | −4.1% | −2.7% | −1.7% | 14.9% | 0.3% |
| OOS block3 | 6m | −5.7% | −3.6% | −2.8% | −2.0% | 8.8% | 0.0% |
| OOS iid | 12m | −9.2% | −5.8% | −4.1% | −2.8% | 35.8% | 3.2% |
| OOS block3 | 12m | −7.7% | −5.2% | −3.8% | −3.1% | 27.4% | 0.9% |
| OOS iid | 24m | −12.3% | −8.0% | −5.9% | −4.3% | 63.6% | 12.3% |
| OOS block3 | 24m | −10.2% | −6.9% | −5.2% | −3.9% | 54.1% | 5.6% |
| Pooled iid | 12m | −10.6% | −6.8% | −4.7% | −3.2% | 45.6% | 6.6% |
| Pooled block3 | 12m | −9.9% | −6.5% | −4.6% | −3.3% | 43.8% | 4.9% |
| Pooled iid | 24m | −14.5% | −9.5% | −6.9% | −5.0% | 74.8% | 21.5% |
| Pooled block3 | 24m | −13.5% | −9.0% | −6.6% | −4.9% | 73.3% | 18.1% |

A −5% month-end drawdown sometime in the first year is a ~1-in-3
(OOS) to ~4-in-9 (pooled) event; daily/intramonth DD will look
worse than these month-end figures (Phase 2). This is normal for
this pair, not by itself evidence of failure.

## Worst-decile paths (bottom 10% by horizon equity)

12-month horizon, OOS block3: decile cutoff 9,705, median decile
equity 9,518, 5th percentile within decile 9,074, worst path in
100k = 8,502. Typical worst-decile path: median monthly return
−0.40%, only 4 of 12 months positive (median pos share 33%), median
worst month −2.66%, median 1 month below the kill threshold, median
max DD −7.2%. Under iid the same decile is uglier (cutoff 9,589,
median 9,371, median max DD −8.7%, 4.9% of decile paths contain a
kill triple). Pooled block3 decile: cutoff 9,473, median 9,262,
median pos share 25% (3/12), median worst month −2.89%, median max
DD −9.4%, 2.5% contain a kill triple. 6-month deciles are in
`worst_decile.csv` (OOS block3 cutoff 9,709, median 9,597, typically
1 of 6 months positive). Plain read: a bad first year looks like
ending near 9,300–9,500 with most months slightly negative — a slow
bleed, not a blow-up; the 0.5% risk sizing caps month-end damage in
every resampled path (worst 12m path across all OOS methods
≈8,090 iid / 8,502 block3; pooled iid 7,563).

## Trade-R bootstrap cross-check

| Sample | n | Mean R | Median R | Win | 95% CI mean | P(mean≤0) boot/Bayes | P(mean30<0) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Taken OOS | 411 | +0.126 | −0.51 | 39.7% | [−0.017, +0.274] | 4.1% / 3.7% | 33% |
| Taken IS | 333 | +0.100 | −0.84 | 33.9% | [−0.071, +0.275] | 12.8% / 12.5% | 39% |
| Taken pooled | 744 | +0.114 | −0.66 | 37.1% | [+0.005, +0.227] | 2.1% / 1.8% | 36% |
| Taken OOS W1 leg | 49 | +0.364 | −1.01 | 42.9% | [−0.105, +0.855] | 6.6% / 6.2% | 12% |
| Taken OOS D1 leg | 362 | +0.094 | −0.47 | 39.2% | [−0.055, +0.250] | 11.3% / 11.0% | 38% |
| All signals OOS | 758 | +0.142 | −0.56 | 38.9% | [+0.032, +0.254] | 0.6% / 0.4% | 32% |
| All signals OOS W1 | 108 | +0.463 | −1.01 | 44.4% | [+0.135, +0.801] | 0.3% / 0.2% | 8% |
| All signals OOS D1 | 650 | +0.089 | −0.52 | 38.0% | [−0.025, +0.207] | 6.5% / 6.1% | 40% |

(All-signal rows: entries 2021-01..2026-11 before concurrency/
symbol-busy filtering; taken rows are what the tracker would
actually hold. Concurrency filtering cost the W1 leg expectancy —
only 49 of 108 W1 signals were taken, mean +0.364R taken vs
+0.463R all — while the D1 leg was roughly unchanged.)

Consistency check: monthly mean +0.36% at 0.5% risk implies
≈+0.72R/month of taken-trade P&L; at 5.79 taken entries/month and
+0.126R/trade that is +0.73R/month — the monthly and trade-level
views agree. The expectancy is carried by a minority of large
winners (median trade −0.51R OOS); 30-trade samples routinely miss
the tail, which is exactly why P(mean30 < 0) ≈ 1/3 despite a
positive full-sample mean.

## Months to 30 closed trades (kill-2 timing)

| Sample | Taken | Entries/mo | Exits/mo | Median hold | Hist. months to 30th exit (fresh start) | Steady-state months for 30 exits | Bootstrap months-to-30 p10/p50/p90 |
|---|---:|---:|---:|---:|---:|---:|---:|
| IS 2015–20 | 333 | 4.63 | 4.57 | 12d | 8.4 | 6.6 | 5 / 7 / 9 |
| OOS 2021–26 | 411 | 5.79 | 5.72 | 11d | 4.2 | 5.2 | 4 / 6 / 7 |

Yearly taken entries varied 42–91 (OOS) and 45–71 (IS), so the
arrival of trade 30 is itself regime-dependent. Expected ≈5–7
months from a flat start; do not read anything into expectancy
before then, and little even at 30 (CI of mean30 under OOS
distribution: 5th pct −0.30R, median +0.11R, 95th pct +0.60R).

## Assumptions and limits (plain)

- **Resampling replays history; it cannot create unseen regimes.**
  OOS 2021–26 contains crypto bull/bear/bull and a gold bull; the
  pair's profits are mostly crypto+gold long beta (forex-only OOS
  expectancy ≈0/negative, RESEARCH_REPORT). A future regime with
  no sustained trends in those assets, or clustered bad months,
  sits outside every distribution above. Zero-mean stress rows are
  a crude stand-in, not a worst case.
- **Selection inflation is inherited, not corrected.** This pair
  was chosen as most-balanced from 182 configs (median OOS
  −0.091R, 22% OOS-positive) on top of ~8,000 prior tests. All
  probabilities above condition on the historical distribution
  being the true one; the true mean is plausibly lower (pooled and
  zero-mean rows bracket part of that).
- **Dependence understated.** Monthly block bootstrap preserves
  short-run dependence only within blocks; trade bootstrap treats
  overlapping, regime-sharing trades as independent, so expectancy
  CIs are too narrow and P(mean ≤ 0) too small.
- **Month-end lens.** Equity/DD are month-end MTM; intramonth DD is
  worse (Phase 2 daily DD). Paper fills at opens/stops, no partial
  fills/liquidation, no swap/funding (user instruction) — real
  account outcomes would differ, mostly for the worse on long
  holds.
- **Small samples.** 71 OOS months / 411 taken trades (49 W1). Tail
  percentiles (p5, worst decile) rest on a handful of historical
  months repeated many times; quote them to ~2 significant figures.
- Nothing here changes tracker rules, sizing, or kill criteria, and
  nothing here is a real-money recommendation. Demo/paper only.

## Files

- `TRACK2.md` (this report), `montecarlo.py`, `reconstruct_monthly.py`,
  `mc_meta.json`, `run_log.txt`
- `mc_summary.csv` — all sample × method × horizon metrics
  (incl. zero-mean stress, block12)
- `worst_decile.csv`, `trade_bootstrap.csv`, `trade_rate.csv`,
  `monthly_sample_stats.csv`
- `combined_is_monthly.csv`, `combined_oos_monthly.csv`,
  `taken_trades_is.csv`, `taken_trades_oos.csv`
- `inputs/` — frozen copies of trade lists, monthly files, kill
  derivation script, phase2 DD summary, month-end D1 close snapshot

Reproduce: `python3 reconstruct_monthly.py && python3 montecarlo.py`
in this directory (reconstruction reuses the frozen
`inputs/month_end_d1_closes.csv`; deleting it re-snapshots read-only
from canonical data via `research/engine.py`).
