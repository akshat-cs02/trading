#!/usr/bin/env python3
"""Generate TRACK1.md from results/*.csv (no hand-typed result numbers
in tables; narrative numbers checked against the same CSVs)."""
import os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "results")
trade = pd.read_csv(os.path.join(R, "trade_summary.csv"))
port = pd.read_csv(os.path.join(R, "portfolio_summary.csv"))
delta = pd.read_csv(os.path.join(R, "gross_delta.csv"))
decomp = pd.read_csv(os.path.join(R, "shadow_decomposition.csv"))
verify = pd.read_csv(os.path.join(R, "verification.csv"))

NAMES = {
    "donchian20_w1|fixed_3r": "W1 fixed_3r (main)",
    "donchian20_w1_shadow|fixed_3r": "W1 fixed_3r SHADOW",
    "donchian20_d1|atr_trail": "D1 atr_trail",
    "donchian20_d1|fixed_3r": "D1 fixed_3r",
    "combined_main": "Combined main pair",
    "combined_shadow": "Combined shadow pair",
}
ORDER = list(NAMES)


def split_cfg(c):
    base, basis = c.rsplit("|", 1)
    return NAMES[base], basis


def trade_table(period):
    lines = ["| Config | Basis | Trades | Win | Exp R | Total R | PF | "
             "Long n/exp | Short n/exp |",
             "|---|---|---:|---:|---:|---:|---:|---|---|"]
    sub = trade[trade.period == period].copy()
    sub["ord"] = sub.config.map(lambda c: ORDER.index(c.rsplit("|", 1)[0]))
    sub["bord"] = sub.config.map(lambda c: 0 if c.endswith("cost") else 1)
    for _, r in sub.sort_values(["ord", "bord"]).iterrows():
        name, basis = split_cfg(r.config)
        lines.append(
            f"| {name} | {basis} | {int(r.n)} | {r.win:.1%} | "
            f"{r.exp_r:+.3f} | {r.total_r:+.1f} | {r.pf:.2f} | "
            f"{int(r.long_n)}/{r.long_exp_r:+.3f} | "
            f"{int(r.short_n)}/{r.short_exp_r:+.3f} |")
    return "\n".join(lines)


def port_table(period):
    lines = ["| Config | Basis | Risk | Taken/skipped | Final | Pos-mo | "
             "Median mo | Worst mo | DD month-end | DD daily |",
             "|---|---|---:|---|---:|---:|---:|---:|---:|---:|"]
    sub = port[port.period == period].copy()
    sub["ord"] = sub.config.map(lambda c: ORDER.index(c.rsplit("|", 1)[0]))
    sub["bord"] = sub.config.map(lambda c: 0 if c.endswith("cost") else 1)
    for _, r in sub.sort_values(["ord", "bord", "risk_pct"]).iterrows():
        name, basis = split_cfg(r.config)
        lines.append(
            f"| {name} | {basis} | {r.risk_pct:.1%} | "
            f"{int(r.taken)}/{int(r.skipped)} | {r.final:,.0f} | "
            f"{r.pos_months:.1%} | {r.median_month:+.2%} | "
            f"{r.worst_month:+.2%} | {r.max_dd_monthly:.1%} | "
            f"{r.daily_dd:.1%} |")
    return "\n".join(lines)


def delta_table():
    lines = ["| Config | Period | Risk | Exp R cost→gross (Δ) | "
             "Taken cost→gross | Final cost→gross (Δ) | Pos-mo cost→gross |",
             "|---|---|---:|---|---|---|---|"]
    d = delta.copy()
    d["ord"] = d.config.map(lambda c: ORDER.index(c))
    for _, r in d.sort_values(["ord", "period", "risk_pct"],
                              ascending=[True, False, True]).iterrows():
        lines.append(
            f"| {NAMES[r.config]} | {r.period.upper()} | {r.risk_pct:.1%} | "
            f"{r.exp_r_cost:+.3f}→{r.exp_r_gross:+.3f} "
            f"({r.exp_r_delta:+.3f}) | {int(r.taken_cost)}→"
            f"{int(r.taken_gross)} | {r.final_cost:,.0f}→"
            f"{r.final_gross:,.0f} ({r.final_delta:+,.0f}) | "
            f"{r.pos_months_cost:.1%}→{r.pos_months_gross:.1%} |")
    return "\n".join(lines)


def decomp_table():
    lines = ["| Period | Main trades | Shadow trades | Rule-skipped "
             "signals | Main trades w/ TP<½entry | Main absent in shadow "
             "(exp) | New in shadow (exp) |",
             "|---|---:|---:|---:|---:|---|---|"]
    for _, r in decomp.iterrows():
        lines.append(
            f"| {r.period.upper()} | {int(r.main_trades)} | "
            f"{int(r.shadow_trades)} | {int(r.rule_skipped_signals)} | "
            f"{int(r.main_trades_with_tp_below_half_entry)} | "
            f"{int(r.main_trades_absent_in_shadow)} "
            f"({r.removed_exp_r:+.3f}R) | {int(r.new_trades_in_shadow)} "
            f"({r.added_exp_r:+.3f}R) |")
    return "\n".join(lines)


md = f"""# Phase 3 Track 1 — gross (zero-cost) numbers + shadow variant (2026-12-13)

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
  ({int(verify.ok.sum())}/{len(verify)} checks, details below), so the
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

{trade_table("oos")}

### IS trades

{trade_table("is")}

## 2) Gross vs cost-included — portfolio level

Fresh 10,000 at period start; IS entries 2015-01..2020-12 (72 months),
OOS entries 2021-01..2026-11 (71 months); max 5 concurrent, one
position/symbol, 5% open-risk cap, month-end MTM at D1 close. Singles
at 0.5% and 1% (prior report used both); combined tracker pair at
0.5% with tracker tie-break (W1 before D1, symbol A–Z). Daily DD =
daily-close MTM (phase2 convention; still misses intraday extremes,
and W1 positions are marked via D1 closes).

### OOS portfolio

{port_table("oos")}

### IS portfolio

{port_table("is")}

### Gross − cost delta

{delta_table()}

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

{decomp_table()}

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

{int(verify.ok.sum())}/{len(verify)} checks pass (`results/verification.csv`):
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
"""

with open(os.path.join(HERE, "TRACK1.md"), "w") as f:
    f.write(md)
print("wrote TRACK1.md", len(md), "bytes")
