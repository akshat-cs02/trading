# Phase 3 Track 1 — gross (zero-cost) numbers + shadow variant (2026-12-13)

Demo/paper research only. No profit guarantee, nothing proven, no
real-money recommendation. Paper tracker untouched (read-only; its
rules/params/state were not changed). Charges/swap/funding NOT
calculated (user: small accounts par nahi lagte) — "gross" below means
the old spread/slippage/fee cost model is also set to zero, so gross is
an upper bound, not an executable account. XAUUSD spot only. RR ≥ 1:1,
long+short, month-end objective (% positive months / worst month /
expectancy / DD / OOS).

## Plain verdict (numbers first)

- **Zero costs help a little, they do not change the story.** Trade
  expectancy rises by exactly the old average cost: W1 fixed_3r OOS
  +0.463R→+0.471R (+0.009R), D1 atr_trail +0.088R→+0.111R (+0.023R),
  D1 fixed_3r +0.136R→+0.159R (+0.023R), combined pair (pooled trades)
  +0.141R→+0.162R. Positive-month share is unchanged in most cells
  (W1 59.2%→59.2% OOS at both risks; combined 52.1%→53.5%, i.e. one
  month of 71). Worst month barely moves (combined OOS −3.27%→−3.21%
  at 0.5% risk). Even gross, ~41–48% of OOS months are non-positive
  for the single candidates — month-end-positive is not delivered.
- **Shadow variant (skip weekly shorts needing >50% drop to TP) is not
  clearly better.** Its own OOS numbers: 101 trades (main 108), exp
  +0.478R cost / +0.487R gross (main +0.463/+0.471), but total R is
  *lower* (48.3 vs 50.0 cost) because there are fewer trades. Single-
  strategy OOS portfolio at 0.5% improves on final/pos-months
  (12,159→12,540 cost; 59.2%→62.0%) but worst month and DD get *worse*
  (−1.87%→−3.60%; daily DD −4.7%→−6.3%). In the combined pair the
  shadow leg *lowers* OOS final (12,758→12,649 cost; 13,315→13,178
  gross) with a worse worst month (−3.27%→−3.86%). IS looks better for
  shadow, OOS is mixed — that is not a basis to change the tracker.
- Verification: cost-included rerun reproduces prior reports exactly
  (94/94 checks, details below), so the
  gross delta is trustworthy as arithmetic. The candidates themselves
  remain selection-inflated (182 configs screened, median OOS
  −0.091R) and OOS 2021–26 is a crypto+gold bull-regime sample;
  forex-only OOS was ≈0/negative in the prior report and gross costs
  do not fix that (forex cost was only 0.02%).

## 1) Gross vs cost-included — trade level

IS trades = entry < 2021-01-01 (all history, as in config_results.csv);
OOS trades = entry ≥ 2021-01-01 (includes a few Dec-2026 D1 entries;
portfolios below stop at Nov-2026). Combined rows pool both legs'
trades (not portfolio-taken). Gross trade sets are identical to cost
(costs never change sequencing); only r_net changes, plus tiny win-rate
moves where cost pushed small wins below zero (D1 atr_trail).

### OOS trades

| Config | Basis | Trades | Win | Exp R | Total R | PF | Long n/exp | Short n/exp |
|---|---|---:|---:|---:|---:|---:|---|---|
| W1 fixed_3r (main) | cost | 108 | 44.4% | +0.463 | +50.0 | 1.83 | 67/+0.743 | 41/+0.005 |
| W1 fixed_3r (main) | gross | 108 | 44.4% | +0.471 | +50.9 | 1.86 | 67/+0.753 | 41/+0.012 |
| W1 fixed_3r SHADOW | cost | 101 | 42.6% | +0.478 | +48.3 | 1.83 | 70/+0.668 | 31/+0.050 |
| W1 fixed_3r SHADOW | gross | 101 | 42.6% | +0.487 | +49.2 | 1.86 | 70/+0.678 | 31/+0.058 |
| D1 atr_trail | cost | 654 | 38.1% | +0.088 | +57.5 | 1.17 | 353/+0.200 | 301/-0.044 |
| D1 atr_trail | gross | 654 | 38.4% | +0.111 | +72.5 | 1.22 | 353/+0.224 | 301/-0.022 |
| D1 fixed_3r | cost | 616 | 29.5% | +0.136 | +83.6 | 1.19 | 332/+0.293 | 284/-0.048 |
| D1 fixed_3r | gross | 616 | 29.5% | +0.159 | +97.7 | 1.23 | 332/+0.317 | 284/-0.026 |
| Combined main pair | cost | 762 | 39.0% | +0.141 | +107.5 | 1.27 | 420/+0.287 | 342/-0.038 |
| Combined main pair | gross | 762 | 39.2% | +0.162 | +123.4 | 1.32 | 420/+0.308 | 342/-0.018 |
| Combined shadow pair | cost | 755 | 38.7% | +0.140 | +105.8 | 1.27 | 423/+0.277 | 332/-0.035 |
| Combined shadow pair | gross | 755 | 38.9% | +0.161 | +121.8 | 1.32 | 423/+0.299 | 332/-0.014 |

### IS trades

| Config | Basis | Trades | Win | Exp R | Total R | PF | Long n/exp | Short n/exp |
|---|---|---:|---:|---:|---:|---:|---|---|
| W1 fixed_3r (main) | cost | 254 | 32.3% | +0.218 | +55.3 | 1.32 | 137/+0.287 | 117/+0.136 |
| W1 fixed_3r (main) | gross | 254 | 32.3% | +0.225 | +57.2 | 1.33 | 137/+0.295 | 117/+0.143 |
| W1 fixed_3r SHADOW | cost | 251 | 32.7% | +0.241 | +60.6 | 1.36 | 139/+0.298 | 112/+0.172 |
| W1 fixed_3r SHADOW | gross | 251 | 32.7% | +0.249 | +62.4 | 1.37 | 139/+0.305 | 112/+0.178 |
| D1 atr_trail | cost | 1266 | 33.9% | +0.114 | +144.9 | 1.21 | 648/+0.250 | 618/-0.027 |
| D1 atr_trail | gross | 1266 | 34.0% | +0.131 | +165.7 | 1.24 | 648/+0.267 | 618/-0.012 |
| D1 fixed_3r | cost | 1222 | 27.8% | +0.079 | +97.1 | 1.11 | 648/+0.191 | 574/-0.047 |
| D1 fixed_3r | gross | 1222 | 27.8% | +0.096 | +117.3 | 1.13 | 648/+0.209 | 574/-0.031 |
| Combined main pair | cost | 1520 | 33.6% | +0.132 | +200.3 | 1.23 | 785/+0.256 | 735/-0.001 |
| Combined main pair | gross | 1520 | 33.8% | +0.147 | +222.9 | 1.26 | 785/+0.272 | 735/+0.013 |
| Combined shadow pair | cost | 1517 | 33.7% | +0.135 | +205.5 | 1.24 | 787/+0.258 | 730/+0.003 |
| Combined shadow pair | gross | 1517 | 33.8% | +0.150 | +228.1 | 1.27 | 787/+0.274 | 730/+0.018 |

## 2) Gross vs cost-included — portfolio level

Fresh 10,000 at period start; IS entries 2015-01..2020-12 (72 months),
OOS entries 2021-01..2026-11 (71 months); max 5 concurrent, one
position/symbol, 5% open-risk cap, month-end MTM at D1 close. Singles
at 0.5% and 1% (prior report used both); combined tracker pair at
0.5% with tracker tie-break (W1 before D1, symbol A–Z). Daily DD =
daily-close MTM (phase2 convention; still misses intraday extremes,
and W1 positions are marked via D1 closes).

### OOS portfolio

| Config | Basis | Risk | Taken/skipped | Final | Pos-mo | Median mo | Worst mo | DD month-end | DD daily |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| W1 fixed_3r (main) | cost | 0.5% | 80/28 | 12,159 | 59.2% | +0.22% | -1.87% | -3.8% | -4.7% |
| W1 fixed_3r (main) | cost | 1.0% | 77/31 | 15,006 | 59.2% | +0.48% | -3.63% | -8.7% | -10.1% |
| W1 fixed_3r (main) | gross | 0.5% | 80/28 | 12,200 | 59.2% | +0.24% | -1.87% | -3.7% | -4.6% |
| W1 fixed_3r (main) | gross | 1.0% | 77/31 | 15,105 | 59.2% | +0.49% | -3.63% | -8.6% | -10.1% |
| W1 fixed_3r SHADOW | cost | 0.5% | 83/18 | 12,540 | 62.0% | +0.31% | -3.60% | -5.1% | -6.3% |
| W1 fixed_3r SHADOW | cost | 1.0% | 78/23 | 15,613 | 64.8% | +0.84% | -6.47% | -9.7% | -11.2% |
| W1 fixed_3r SHADOW | gross | 0.5% | 83/18 | 12,587 | 62.0% | +0.32% | -3.60% | -5.0% | -6.3% |
| W1 fixed_3r SHADOW | gross | 1.0% | 79/22 | 16,011 | 64.8% | +0.84% | -6.47% | -9.6% | -11.1% |
| D1 atr_trail | cost | 0.5% | 522/128 | 13,185 | 52.1% | +0.24% | -4.40% | -7.8% | -10.7% |
| D1 atr_trail | cost | 1.0% | 459/191 | 15,140 | 52.1% | +0.36% | -8.65% | -13.6% | -19.1% |
| D1 atr_trail | gross | 0.5% | 522/128 | 13,992 | 53.5% | +0.32% | -4.25% | -7.1% | -10.4% |
| D1 atr_trail | gross | 1.0% | 463/187 | 16,805 | 52.1% | +0.51% | -8.35% | -13.1% | -18.4% |
| D1 fixed_3r | cost | 0.5% | 478/135 | 12,562 | 53.5% | +0.31% | -5.12% | -10.7% | -13.5% |
| D1 fixed_3r | cost | 1.0% | 419/194 | 14,826 | 50.7% | +0.20% | -10.35% | -21.4% | -23.2% |
| D1 fixed_3r | gross | 0.5% | 478/135 | 13,259 | 53.5% | +0.37% | -5.07% | -9.9% | -12.5% |
| D1 fixed_3r | gross | 1.0% | 422/191 | 16,418 | 52.1% | +0.06% | -10.27% | -19.4% | -21.0% |
| Combined main pair | cost | 0.5% | 411/347 | 12,758 | 52.1% | +0.06% | -3.27% | -8.4% | -10.9% |
| Combined main pair | gross | 0.5% | 411/347 | 13,315 | 53.5% | +0.15% | -3.21% | -7.5% | -10.0% |
| Combined shadow pair | cost | 0.5% | 403/348 | 12,649 | 53.5% | +0.30% | -3.86% | -7.1% | -10.3% |
| Combined shadow pair | gross | 0.5% | 403/348 | 13,178 | 54.9% | +0.32% | -3.81% | -6.7% | -9.8% |

### IS portfolio

| Config | Basis | Risk | Taken/skipped | Final | Pos-mo | Median mo | Worst mo | DD month-end | DD daily |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| W1 fixed_3r (main) | cost | 0.5% | 76/7 | 10,431 | 47.2% | -0.05% | -2.19% | -8.3% | -9.0% |
| W1 fixed_3r (main) | cost | 1.0% | 72/11 | 11,050 | 50.0% | -0.00% | -3.87% | -14.1% | -15.1% |
| W1 fixed_3r (main) | gross | 0.5% | 76/7 | 10,463 | 47.2% | -0.04% | -2.19% | -8.2% | -8.9% |
| W1 fixed_3r (main) | gross | 1.0% | 72/11 | 11,114 | 50.0% | +0.00% | -3.87% | -13.8% | -14.8% |
| W1 fixed_3r SHADOW | cost | 0.5% | 77/3 | 10,702 | 47.2% | -0.08% | -2.19% | -5.7% | -6.3% |
| W1 fixed_3r SHADOW | cost | 1.0% | 73/7 | 11,372 | 50.0% | -0.00% | -3.87% | -12.5% | -13.5% |
| W1 fixed_3r SHADOW | gross | 0.5% | 77/3 | 10,736 | 47.2% | -0.07% | -2.19% | -5.6% | -6.1% |
| W1 fixed_3r SHADOW | gross | 1.0% | 73/7 | 11,441 | 50.0% | +0.00% | -3.87% | -12.2% | -13.2% |
| D1 atr_trail | cost | 0.5% | 398/51 | 12,152 | 54.2% | +0.26% | -5.07% | -13.9% | -15.2% |
| D1 atr_trail | cost | 1.0% | 361/88 | 12,123 | 51.4% | +0.13% | -9.94% | -23.9% | -26.5% |
| D1 atr_trail | gross | 0.5% | 398/51 | 12,606 | 54.2% | +0.32% | -5.02% | -13.5% | -14.8% |
| D1 atr_trail | gross | 1.0% | 361/88 | 12,940 | 51.4% | +0.17% | -9.83% | -23.2% | -25.2% |
| D1 fixed_3r | cost | 0.5% | 392/54 | 10,100 | 47.2% | -0.09% | -5.14% | -21.0% | -22.6% |
| D1 fixed_3r | cost | 1.0% | 355/91 | 11,302 | 50.0% | +0.10% | -8.76% | -30.5% | -32.8% |
| D1 fixed_3r | gross | 0.5% | 392/54 | 10,480 | 48.6% | -0.03% | -5.07% | -18.9% | -20.5% |
| D1 fixed_3r | gross | 1.0% | 355/91 | 12,085 | 51.4% | +0.17% | -8.64% | -27.1% | -29.7% |
| Combined main pair | cost | 0.5% | 333/199 | 11,558 | 50.0% | -0.02% | -4.33% | -13.4% | -14.5% |
| Combined main pair | gross | 0.5% | 333/199 | 11,881 | 50.0% | +0.01% | -4.26% | -12.6% | -13.8% |
| Combined shadow pair | cost | 0.5% | 343/186 | 12,025 | 50.0% | -0.04% | -4.33% | -10.5% | -13.0% |
| Combined shadow pair | gross | 0.5% | 343/186 | 12,386 | 50.0% | +0.01% | -4.26% | -10.0% | -12.4% |

### Gross − cost delta

| Config | Period | Risk | Exp R cost→gross (Δ) | Taken cost→gross | Final cost→gross (Δ) | Pos-mo cost→gross |
|---|---|---:|---|---|---|---|
| W1 fixed_3r (main) | OOS | 0.5% | +0.463→+0.471 (+0.009) | 80→80 | 12,159→12,200 (+42) | 59.2%→59.2% |
| W1 fixed_3r (main) | OOS | 1.0% | +0.463→+0.471 (+0.009) | 77→77 | 15,006→15,105 (+99) | 59.2%→59.2% |
| W1 fixed_3r (main) | IS | 0.5% | +0.218→+0.225 (+0.007) | 76→76 | 10,431→10,463 (+32) | 47.2%→47.2% |
| W1 fixed_3r (main) | IS | 1.0% | +0.218→+0.225 (+0.007) | 72→72 | 11,050→11,114 (+64) | 50.0%→50.0% |
| W1 fixed_3r SHADOW | OOS | 0.5% | +0.478→+0.487 (+0.009) | 83→83 | 12,540→12,587 (+47) | 62.0%→62.0% |
| W1 fixed_3r SHADOW | OOS | 1.0% | +0.478→+0.487 (+0.009) | 78→79 | 15,613→16,011 (+398) | 64.8%→64.8% |
| W1 fixed_3r SHADOW | IS | 0.5% | +0.241→+0.249 (+0.007) | 77→77 | 10,702→10,736 (+34) | 47.2%→47.2% |
| W1 fixed_3r SHADOW | IS | 1.0% | +0.241→+0.249 (+0.007) | 73→73 | 11,372→11,441 (+69) | 50.0%→50.0% |
| D1 atr_trail | OOS | 0.5% | +0.088→+0.111 (+0.023) | 522→522 | 13,185→13,992 (+807) | 52.1%→53.5% |
| D1 atr_trail | OOS | 1.0% | +0.088→+0.111 (+0.023) | 459→463 | 15,140→16,805 (+1,665) | 52.1%→52.1% |
| D1 atr_trail | IS | 0.5% | +0.114→+0.131 (+0.016) | 398→398 | 12,152→12,606 (+454) | 54.2%→54.2% |
| D1 atr_trail | IS | 1.0% | +0.114→+0.131 (+0.016) | 361→361 | 12,123→12,940 (+817) | 51.4%→51.4% |
| D1 fixed_3r | OOS | 0.5% | +0.136→+0.159 (+0.023) | 478→478 | 12,562→13,259 (+697) | 53.5%→53.5% |
| D1 fixed_3r | OOS | 1.0% | +0.136→+0.159 (+0.023) | 419→422 | 14,826→16,418 (+1,592) | 50.7%→52.1% |
| D1 fixed_3r | IS | 0.5% | +0.079→+0.096 (+0.017) | 392→392 | 10,100→10,480 (+380) | 47.2%→48.6% |
| D1 fixed_3r | IS | 1.0% | +0.079→+0.096 (+0.017) | 355→355 | 11,302→12,085 (+783) | 50.0%→51.4% |
| Combined main pair | OOS | 0.5% | +0.141→+0.162 (+0.021) | 411→411 | 12,758→13,315 (+557) | 52.1%→53.5% |
| Combined main pair | IS | 0.5% | +0.132→+0.147 (+0.015) | 333→333 | 11,558→11,881 (+323) | 50.0%→50.0% |
| Combined shadow pair | OOS | 0.5% | +0.140→+0.161 (+0.021) | 403→403 | 12,649→13,178 (+530) | 53.5%→54.9% |
| Combined shadow pair | IS | 0.5% | +0.135→+0.150 (+0.015) | 343→343 | 12,025→12,386 (+361) | 50.0%→50.0% |

Reading the delta honestly: at 0.5% risk taken counts never change,
so the final-equity delta is pure cost saving + compounding (e.g.
combined OOS +557 on 10,000 over 71 months). At 1% risk a few cells
take 1–4 extra trades gross (D1 atr_trail OOS 459→463, D1 fixed_3r
419→422, shadow W1 78→79) because the higher equity path relaxes the
5% exposure cap — part of those 1% final deltas (+1,665 / +1,592) is
taken-selection noise, not cost saving. Positive-month share moves by
at most one month in any cell; worst month improves by ≤0.30pp
anywhere. Costs were never the binding problem at W1/D1 — consistent
with the prior double-cost sensitivity (OOS exp −0.009…−0.023R).

## 3) Shadow variant — own numbers, honest comparison

Rule: weekly Donchian fixed_3r, skip a short at entry if
TP = entry − 4.5×ATR14(signal) < 0.5×entry (TP needs >50% drop).
Checked with the same entry-open/signal-ATR inputs the engine uses to
set TP. This is a re-simulation, not a filter: a skipped signal opens
nothing and does not block the symbol, so later signals the main
config missed while busy can be taken (and those can in turn block
later main trades). Cooldown dedupe unchanged.

| Period | Main trades | Shadow trades | Rule-skipped signals | Main trades w/ TP<½entry | Main absent in shadow (exp) | New in shadow (exp) |
|---|---:|---:|---:|---:|---|---|
| IS | 254 | 251 | 8 | 5 | 5 (-0.652R) | 2 (+0.989R) |
| OOS | 108 | 101 | 23 | 10 | 12 (+0.383R) | 5 (+0.588R) |
| ALL | 362 | 352 | 31 | 15 | 17 (+0.079R) | 7 (+0.702R) |

- All 31 rule-skipped signals are crypto (ETH 14, SOL 10, BTC 7);
  no forex/gold weekly short ever needs a >50% drop. Skipped count
  (31) exceeds main-config infeasible trades (15, matching the TP
  audit: 10 OOS) because freeing the symbol exposes later infeasible
  shorts the main config was busy through.
- The trades shadow removes were *profitable* OOS on average
  (12 absent, +0.383R each, via timeouts — incl. two +2.98R long TPs
  in Nov-2023 that shadow's added Mar-2023 longs blocked) and losing
  IS (5 absent, −0.652R). Added trades: 5 OOS at +0.588R, 2 IS at
  +0.989R. Net OOS total R falls despite higher per-trade expectancy.
- Portfolio: shadow single OOS 0.5% cost final 12,540 vs main 12,159,
  pos-mo 62.0% vs 59.2%, median +0.31% vs +0.22%, but worst month
  −3.60% vs −1.87%, month-end DD −5.1% vs −3.8%, daily DD −6.3% vs
  −4.7%. At 1%: final 15,613 vs 15,006, pos-mo 64.8% vs 59.2%, worst
  −6.47% vs −3.63%, daily DD −11.2% vs −10.1%. IS shadow is better on
  final/DD at both risks with pos-mo unchanged (47.2% / 50.0%).
- Combined pair with shadow leg: OOS final lower (above), pos-mo
  53.5% vs 52.1% cost, worst month worse, DD shallower
  (month-end −7.1% vs −8.4%, daily −10.3% vs −10.9%); IS final higher
  (12,025 vs 11,558 cost), pos-mo same 50.0%.
- Verdict: expectancy per trade up ~+0.016R OOS / +0.023R IS, but
  total R, combined final, worst month and single-strategy DD do not
  confirm. The variant was designed post-hoc after seeing the TP
  audit on this same OOS sample, so even the favourable cells are
  in-sample-flavoured. Keep it as a shadow log only; do not change
  the running tracker on this evidence. Main-candidate numbers must
  not be quoted for the variant (and vice versa).

## Verification (cost rerun vs prior reports)

94/94 checks pass (`results/verification.csv`):
trade files row-for-row identical (n and r_net, max diff ~1e-15) for
all 3 candidates; IS/OOS n/exp, OOS 1% + 0.5% and IS 1% portfolio
final/pos/worst/DD/taken vs config_results.csv; monthly equity files
max diff ~1e-11; phase2 daily-DD summary reproduced; combined OOS
0.5% = 411 taken, final 12,758, 52.1% pos, worst −3.27%, monthly
curve identical to paper_tracker reconstruction; TP-audit counts
15 / 10 reproduced. No mismatch to state. One implementation note:
engine.portfolio sorts by entry_time only, so same-date tie order
depends on input order — trades are kept in run_research.py's
symbol-loop order; sorting them changed taken selection and broke
reproduction (caught by this verification, then fixed).

## Method / inputs

- Engine/logic: research/engine.py + run_research.py conventions
  (copied to `inputs/engine_research_copy.py`; shared files unmodified).
  Donchian20 first-cross, entry next open, stop 1.5×ATR14(signal),
  fixed_3r / atr_trail (2.5×ATR trail), max hold W1 52 / D1 90,
  lower-TF ambiguous-bar resolution (W1→D1, D1→H1), one position per
  symbol per config, long+short.
- Cost basis: forex 0.02% round-trip W1/D1, gold 0.03%, crypto 0.20%,
  deducted in R. Gross basis: cost_mult=0. Swap/funding/charges not
  calculated in either basis (user instruction).
- Data snapshot copied at start (2026-12-13) into
  `inputs/data_snapshot/` (9 symbols × W1/D1/H1 canonical merged
  series; W1 to 2026-12-04, D1 to 2026-12-09; hashes in
  `inputs/data_snapshot/MANIFEST.csv`) so parallel canonical refresh
  cannot move these numbers. Prior result inputs in
  `inputs/prior_results/`.
- Script: `run_track1.py` (simulate copied verbatim + shadow-skip
  check; combined portfolio = tracker tie-break accounting; daily DD
  = phase2 convention). Report tables generated by `make_report.py`
  from the CSVs.

## Caveats

- Selection inflation stands: top candidates from 182 configs on top
  of ~8,000 prior tests; median config OOS −0.091R, 22% OOS-positive.
  Gross/shadow numbers inherit that inflation; shadow adds post-hoc
  design on the same sample.
- OOS 2021–26 = crypto bull/bear/bull + gold bull; money is mostly
  crypto+gold long beta, shorts drag (see long/short exp above),
  forex-only ≈0/negative. W1 OOS n=108 pooled is small; a handful of
  trades (e.g. the two blocked +2.98R longs) swing shadow comparisons.
- Gross = zero spread/slippage/fees: an upper bound no real account
  achieves, even if swap/charges are nil on the user's small account.
  Paper fills at opens/stops are accounting conventions.
- Daily DD is a lower bound (daily closes, W1 marked via D1);
  month-end DD understates intramonth DD. Portfolio finals are
  path-dependent (concurrency/tie selection) — quote ~2 sig figs.
- Demo/paper only; judge the running tracker on its pre-registered
  ≥6-month window and kill criteria, not on these backtests. No
  month-end-positive guarantee: best gross cell still fails ~35–41%
  of OOS months (shadow W1 1% 64.8% pos-mo is the highest here and is
  post-hoc).

## Files

- `TRACK1.md` (this file), `run_track1.py`, `make_report.py`
- `results/trade_summary.csv`, `results/portfolio_summary.csv`,
  `results/gross_delta.csv`, `results/verification.csv`
- `results/shadow_decomposition.csv`,
  `results/shadow_skipped_signals.csv`,
  `results/shadow_main_trades_removed.csv`,
  `results/shadow_new_trades_added.csv`
- `results/trades_<config>__<basis>.csv` (12),
  `results/monthly_<config>__<basis>_<is|oos>_<0.5pct|1pct>.csv` (40),
  `results/run_log.txt`
- `inputs/data_snapshot/` (+MANIFEST.csv), `inputs/prior_results/`,
  `inputs/engine_research_copy.py`
