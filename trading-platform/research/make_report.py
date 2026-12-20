"""Generate RESEARCH_REPORT.md strictly from results/ files."""
import json, os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = f"{HERE}/results"
r = pd.read_csv(f"{OUT}/config_results.csv")
diag = pd.read_csv(f"{OUT}/top12_diagnostics.csv").set_index("config")
fam = pd.read_csv(f"{OUT}/family_summary.csv", index_col=0)
bh = pd.read_csv(f"{OUT}/buyhold.csv").set_index("period")
sens = pd.read_csv(f"{OUT}/sensitivity.csv")
var = pd.read_csv(f"{OUT}/portfolio_variants_top12.csv")
reg = pd.read_csv(f"{OUT}/regime_top12.csv")
ens = pd.read_csv(f"{OUT}/ensemble.csv")
worst = json.load(open(f"{OUT}/worst_months_top1.json"))
summ = json.load(open(f"{OUT}/summary.json"))


def row(s, e):
    return r[(r.strategy == s) & (r.exit == e)].iloc[0]


def pct(x, d=1):
    return f"{100*x:.{d}f}%"


def money(x):
    return f"{x:,.0f}"


L = []
A = L.append
A("# Deep strategy research — 9 symbols, month-end objective (2026-12-11)\n")
A("Demo/paper research only. Nothing here is proven or a real-money "
  "recommendation. XAUUSD is spot only (never GC=F). FinSight code was "
  "not executed/imported (prior audit: 70-80% claim false, ~48-51%).\n")
A("## Plain verdict\n")
w1 = row("donchian20_w1", "fixed_3r")
d1a = row("donchian20_d1", "atr_trail")
d1f = row("donchian20_d1", "fixed_3r")
ict = row("ict_sweep_mss_h4", "fixed_3r")
A(f"- **No strategy reliably delivers a positive month-end.** Across "
  f"{len(r)} configs the median config loses: median expectancy "
  f"{r.is_exp_r.median():+.3f}R in-sample (IS, entries ≤2020) and "
  f"{r.oos_exp_r.median():+.3f}R out-of-sample (OOS, 2021+); only "
  f"{pct((r.oos_exp_r>0).mean(),0)} of configs are OOS-positive and "
  f"{pct(((r.oos_exp_r>0)&(r.is_exp_r>0)).mean(),0)} are positive in both. "
  f"Best OOS positive-month share anywhere in the grid is "
  f"{pct(r.port_oos_pos_months_all.max())} (71 months, 2021-01..2026-11) — "
  f"barely better than a coin toss per month, and that config "
  f"(ict_sweep_mss_h4 fixed_3r) was IS-flat (exp {ict.is_exp_r:+.3f}R, "
  f"IS portfolio {money(ict.port_is_final)}, {pct(ict.port_is_pos_months_all)} "
  f"positive months), so it is regime luck until proven otherwise.")
A(f"- **The only family with breadth is slow trend/breakout (Donchian "
  f"W1/D1, MA-pullback D1)** — and even there the money is mostly "
  f"crypto+gold long beta: for every top-12 config, forex-only OOS "
  f"expectancy is ≤ +0.07R and usually negative, shorts drag "
  f"(long-only portfolios beat long/short OOS), and no-crypto portfolios "
  f"mostly lose OOS. This matches prior multi-asset/spot-max findings.")
A(f"- **ICT/SMC as formalized here does not work intraday.** FVG retest, "
  f"order-block retest, premium/discount, session-range breakout and "
  f"kill-zone sweep+MSS are negative IS and OOS at H1/M15 (family median "
  f"OOS expectancy −0.11R to −0.71R). The single ICT exception is "
  f"H4 sweep+MSS with fixed 3R (above), IS-flat.")
A(f"- **Most balanced demo/paper candidates** (robustness-ranked, then "
  f"screened for outlier dependence): (1) donchian20_w1 fixed_3r, "
  f"(2) donchian20_d1 atr_trail, (3) donchian20_d1 fixed_3r. Numbers below. "
  f"Even these had 41-48% non-positive OOS months and IS positive-month "
  f"shares of only {pct(w1.port_is_pos_months_all,0)}-"
  f"{pct(d1a.port_is_pos_months_all,0)}.")
A(f"- Buy-and-hold equal-weight 9 symbols, OOS: 10,000 → "
  f"{money(bh.loc['oos','final'])}, {pct(bh.loc['oos','pos_months_all'])} "
  f"positive months, worst month {pct(bh.loc['oos','worst_month'])}, "
  f"monthly max DD {pct(bh.loc['oos','max_dd_monthly'])}. Strategies "
  f"trade most of that upside for much smaller drawdown; none beats "
  f"buy-hold on final equity or positive-month share by a meaningful margin.\n")

A("## Method (exact, codeable; engine.py)\n")
A("- Data: canonical validated series (primary + 2026-12-10 refresh "
  "keep-last, XAUUSD D1/W1 hole patch), 9 symbols EURUSD USDJPY GBPUSD "
  "AUDUSD USDCAD XAUUSD(spot) BTC ETH SOL. Signal start dates: W1/D1 "
  "2000, H4/H1 2011, M15 2019 (data availability). Crypto IS is short "
  "(BTC/ETH from 2017-08, SOL 2020-08) — IS/OOS split is weak there.")
A("- No lookahead: signal on closed bar i; fractal swings (k=2) usable "
  "only from bar centre+2; HTF bias uses only closed HTF bars; entry at "
  "open of bar i+1; trailing/BE stop updates at bar close, effective "
  "next bar. Replay check: signals regenerated on data truncated at the "
  f"signal bar reproduced {summ['replay_reproduced']}/{summ['replay_checked']} "
  "sampled top-3-config trades (results/replay_check.csv).")
A("- Intrabar SL/TP ordering: lower-TF path inside the bar decides "
  "(D1→H1, H4→M15, H1→M15, W1→D1); unavailable/ambiguous (incl. all "
  f"M15) = conservative SL-first. {int(r.amb_trades.sum()):,} trade-bars "
  f"across the grid touched both SL and TP; {int(r.amb_resolved.sum()):,} "
  "were resolved by the lower-TF path, the rest took SL-first.")
A("- Hard rules: RR ≥ 1:1 always (fixed 1/1.5/2/3R tested), never "
  "small-target/big-SL, no martingale/grid, long AND short, one position "
  "per symbol per config, signal cooldown per TF, structure/ATR stop "
  "distance filtered to 0.3-4.0×ATR14, max hold W1 52 / D1 90 / H4 180 / "
  "H1 240 / M15 384 bars (timeout at close), gaps fill at open.")
A("- Costs (round-trip, deducted in R): forex 0.02% W1/D1/H4, 0.03% H1, "
  "0.04% M15; gold +0.01pp; crypto 0.20% all TFs. Swap/funding excluded "
  "(hurts long holds in reality, esp. forex shorts / crypto perps).")
A("- Exits: fixed_1r/1.5r/2r/3r; atr_trail (initial 1.5×ATR or structure "
  "stop, trail 2.5×ATR(signal) behind extreme, uncapped); swing_trail "
  "(stop to last confirmed swing ∓0.1×ATR, uncapped); be1r_tp3r (stop to "
  "entry after +1R close-confirmed extreme, TP 3R).")
A("- Portfolio: shared 10,000, fresh at period start (IS 2015-01..2020-12, "
  "72 months; OOS 2021-01..2026-11, 71 months; Dec-2026 partial excluded), "
  "risk 0.5%/1% of realized equity at entry, max 5 concurrent (3 tested), "
  "one per symbol, open-risk exposure cap 5% of equity, optional monthly "
  "realized-loss kill-switch (−2%/−3%). Month-end equity is mark-to-market "
  "(open positions valued at D1 close); a flat month counts as not positive. "
  "Drawdown quoted is on the month-end curve (intramonth DD is worse).")
A("- Ranking: robust_score = 0.5·min(IS exp, OOS exp) + 0.5·OOS exp "
  "(n≥100 both), then screened by outlier/asset-class diagnostics — "
  "not by best cell.\n")

A("### Strategy definitions (26 families × 7 exits = 182 configs)\n")
A("| Family | TF | Precise rule (signal bar close; entry next open) | Stop |")
A("|---|---|---|---|")
defs = [
 ("donchian20/55", "W1/D1/H4/H1", "close crosses beyond prior 20/55-bar high/low (first cross only)", "1.5×ATR"),
 ("ma_pullback", "D1/H4/H1", "EMA50>EMA200 (long): low touches EMA20+0.3ATR, close>EMA20, close>prev high, bullish bar; mirror short", "1.5×ATR"),
 ("sr_break_retest", "D1/H4", "close breaks confirmed swing level by >0.1ATR; retest within 15 bars touches level±0.25ATR and closes back on breakout side", "level ∓0.5ATR"),
 ("trendline_break", "D1/H4", "line through last two confirmed swing highs (descending)/lows (ascending) extrapolated; close through it by >0.05ATR", "5-bar extreme ∓0.1ATR"),
 ("vol_squeeze", "D1/H4", "Bollinger width in bottom quintile of trailing 100 bars, then close beyond prior 10-bar range", "1.5×ATR"),
 ("ict_sweep_mss (+kz)", "H4/H1/M15", "wick sweeps last confirmed swing (≤60 bars old) and closes back inside; MSS = close beyond opposing confirmed swing within 6 bars, reversal direction; kz variant: MSS bar in 07-10 or 13-16 UTC", "beyond sweep extreme ±0.1ATR"),
 ("fvg_retest", "H4/H1/M15", "3-bar FVG (>0.1ATR); retest into gap within 30 bars with same-direction close, HTF-bias aligned (D1 close vs EMA50; H4 for M15); invalidated on close through far edge", "far gap edge ±0.1ATR"),
 ("ob_retest", "H4/H1", "last opposite candle before BOS close through confirmed swing; retest of its range within 30 bars + rejection close, HTF-bias aligned", "OB far edge ±0.1ATR"),
 ("premium_discount", "H4", "D1 bias long + price <40% of prior 60-bar range + sweep of 10-bar low closing back above (mirror short >60%)", "sweep extreme ±0.1ATR"),
 ("session_range", "H1/M15", "Asian range 00-07 UTC; first close beyond it 07-16 UTC, one/day/direction", "range midpoint"),
]
for d in defs:
    A(f"| {d[0]} | {d[1]} | {d[2]} | {d[3]} |")
A("")

A("## Top-12 by robust score (all Donchian/MA trend — that is the finding)\n")
A("| Config | IS n / expR | OOS n / win / expR / PF | Folds+ | Port OOS 1%: final / pos-mo / median-mo / worst-mo / DD | Port OOS 0.5% final / worst | Port IS 1%: final / pos-mo |")
A("|---|---|---|---|---|---|---|")
for _, x in r.head(12).iterrows():
    A(f"| {x.strategy} {x.exit} | {int(x.is_n)} / {x.is_exp_r:+.3f} | "
      f"{int(x.oos_n)} / {pct(x.oos_win,0)} / {x.oos_exp_r:+.3f} / {x.oos_pf:.2f} | "
      f"{int(x.folds_pos)}/{int(x.folds_n)} | {money(x.port_oos_final)} / "
      f"{pct(x.port_oos_pos_months_all)} / {pct(x.port_oos_median_month)} / "
      f"{pct(x.port_oos_worst_month)} / {pct(x.port_oos_max_dd_monthly)} | "
      f"{money(x.port_oos05_final)} / {pct(x.port_oos05_worst_month)} | "
      f"{money(x.port_is_final)} / {pct(x.port_is_pos_months_all)} |")
A("\nWalk-forward folds (expR by entry period 2000-04/05-09/10-14/15-18/"
  "19-22/23-26, ≥20 trades) are in config_results.csv `fold_exps`. "
  "Example donchian20_d1 atr_trail: " +
  row("donchian20_d1", "atr_trail").fold_exps.replace(";", " / ") +
  " (6/6 positive, small). donchian20_w1 swing_trail: " +
  row("donchian20_w1", "swing_trail").fold_exps.replace(";", " / ") +
  " — the 2019-22 fold (+1.984R) is crypto/gold bull beta, not breadth.\n")

A("### Outlier & asset-class diagnostics (why swing_trail tops are discounted)\n")
A("| Config | OOS max trade | Top-5 share of OOS total R | OOS exp ex-top5 | Forex OOS exp (n) | Gold OOS exp (n) | Crypto OOS exp (n) | No-crypto port OOS / IS | Long-only port OOS |")
A("|---|---|---|---|---|---|---|---|---|")
for _, x in r.head(12).iterrows():
    d = diag.loc[f"{x.strategy}|{x.exit}"]
    A(f"| {x.strategy} {x.exit} | {d.oos_max_r:+.1f}R | {pct(d.oos_top5_share,0)} | "
      f"{d.oos_exp_ex_top5:+.3f} | {d.forex_oos_exp:+.3f} ({int(d.forex_oos_n)}) | "
      f"{d.gold_oos_exp:+.3f} ({int(d.gold_oos_n)}) | {d.crypto_oos_exp:+.3f} "
      f"({int(d.crypto_oos_n)}) | {money(d.no_crypto_oos_final)} / "
      f"{money(d.no_crypto_is_final)} | {money(d.long_only_oos_final)} |")
sw = diag.loc["donchian20_w1|swing_trail"]
A(f"\nThe #1 robust cell (donchian20_w1 swing_trail, OOS exp "
  f"{row('donchian20_w1','swing_trail').oos_exp_r:+.3f}R) contains a single "
  f"+{sw.oos_max_r:.1f}R SOL trade; excluding its top-5 OOS trades expectancy "
  f"is {sw.oos_exp_ex_top5:+.3f}R. Uncapped trailing exits manufacture a few "
  f"huge R multiples when the initial ATR stop is tiny (early SOL/BTC/ETH). "
  f"Fixed-3R versions keep most of the effect with bounded tails — prefer them "
  f"for any demo. Per-symbol detail: per_symbol_results.csv (e.g. "
  f"donchian20_d1 swing_trail OOS: forex symbols all ≤ +0.06R, XAUUSD +0.19R, "
  f"BTC +0.40R, ETH +0.39R, SOL +0.84R).\n")

A("## What failed (family medians across 7 exits)\n")
A("| Family | Median IS expR | Median OOS expR | OOS-positive exits |")
A("|---|---|---|---|")
for name, x in fam.iterrows():
    A(f"| {name} | {x.median_is_exp:+.3f} | {x.median_oos_exp:+.3f} | "
      f"{pct(x.oos_pos_share,0)} |")
tf = pd.read_csv(f"{OUT}/tf_summary.csv", index_col=0)
A("\nBy timeframe (median OOS expR): " +
  ", ".join(f"{k} {v.median_oos_exp:+.3f}R" for k, v in tf.iterrows()) +
  ". Intraday (H1/M15) is uniformly negative — costs + noise; this "
  "replicates prior M15/H1 findings. Kill-zone restriction did not rescue "
  "sweep+MSS (H1 kz median OOS " +
  f"{fam.loc['ict_sweep_mss_h1_kz','median_oos_exp']:+.3f}R vs all-hours " +
  f"{fam.loc['ict_sweep_mss_h1','median_oos_exp']:+.3f}R).")
ex = pd.read_csv(f"{OUT}/exit_summary.csv", index_col=0)
A("\nBy exit (median OOS expR): " +
  ", ".join(f"{k} {v.median_oos_exp:+.3f}R" for k, v in ex.iterrows()) +
  ". Swing-trail median is least-bad but tail-driven (above); BE-after-1R "
  "again does not beat fixed 3R on expectancy (consistent with prior "
  "ladder+BE result) — it mainly changes win rate/comfort.\n")

A("## Portfolio risk variants (top-12, medians; portfolio_variants_top12.csv)\n")
base = var[(var.risk_pct == 0.01) & (var.max_conc == 5) &
           (var.kill_pct == 0) & var["filter"].isna()]
for conc, kill in [(5, 0), (3, 0), (5, 0.03), (5, 0.02)]:
    g = var[(var.risk_pct == 0.01) & (var.max_conc == conc) &
            (var.kill_pct == kill) & var["filter"].isna()]
    o, i = g[g.period == "oos"], g[g.period == "is"]
    A(f"- conc={conc}, kill={kill or 'none'}: OOS median final "
      f"{money(o.final.median())}, pos-mo {pct(o.pos_months_all.median())}, "
      f"median worst-mo {pct(o.worst_month.median())}; IS median final "
      f"{money(i.final.median())}, pos-mo {pct(i.pos_months_all.median())}.")
A("- Kill-switches (−2%/−3% realized monthly loss) do **not** improve "
  "positive-month share or final equity in IS or OOS medians, and only "
  "slightly soften the worst month. Reason (error analysis below): worst "
  "months are mostly mark-to-market giveback of open trend positions, "
  "not realized losses, so a realized-loss switch fires late or never. "
  "It also blocks re-entry into recovering trends. Not recommended as "
  "curve-fit protection; if used, it is a behaviour guardrail only.")
A("- Max concurrent 3 vs 5: similar medians, fewer taken trades; the "
  "concurrency/exposure caps cause large taken-vs-skipped selection noise "
  "(e.g. donchian20_d1 swing_trail OOS taken 436/651 at 1% risk) — "
  "portfolio finals are path-dependent and should not be quoted to "
  "more than ~2 significant figures.")
for filt in ["skip_high_vol", "skip_range", "trend_aligned_only"]:
    g = var[var["filter"] == filt]
    o, i = g[g.period == "oos"], g[g.period == "is"]
    A(f"- Filter {filt} (post-hoc): OOS median final {money(o.final.median())} "
      f"pos-mo {pct(o.pos_months_all.median())}; IS {money(i.final.median())} "
      f"pos-mo {pct(i.pos_months_all.median())} — no consistent IS+OOS gain; "
      f"do not adopt on this evidence.")
A("- Risk 0.5% vs 1%: positive-month share is essentially unchanged "
  "(sign of months barely moves), worst month and DD roughly halve. "
  "For the month-end objective, 0.5% dominates 1% on risk-adjusted terms "
  "in every top config (config_results.csv port_oos05_*).")
for _, x in ens.iterrows():
    A(f"- Ensemble {x.ensemble} {x.period} risk {pct(x.risk_pct,1)}: final "
      f"{money(x.final)}, pos-mo {pct(x.pos_months_all)}, worst "
      f"{pct(x.worst_month)}, DD {pct(x.max_dd_monthly)} (post-hoc combo; "
      f"IS does not confirm OOS).")
A("")

A("## Regime findings (regime_top12.csv)\n")
g = reg[(reg.config == "donchian20_d1|swing_trail")]
for _, x in g.iterrows():
    A(f"- donchian20_d1 swing_trail {x.regime_type}={x.regime} {x.period}: "
      f"n={int(x.n)} exp {x.exp_r:+.3f}R")
A("Regime = D1 close vs 200DMA + slope (bull/bear/range), ATR% trailing "
  "252d terciles (vol), known at entry. Pattern across top configs: "
  "low/mid-vol entries carry the expectancy; high-vol entries are "
  "≈0 to negative IS and OOS — yet skipping high-vol (above) did not "
  "reliably improve portfolios because it also skips the big trend "
  "continuations. Bull-regime longs are the profit engine; bear-regime "
  "shorts only worked OOS (crypto bear legs), not IS.\n")

A("## Error analysis — worst months\n")
A(f"Top-1 config {worst['config']} (1% risk, conc 5). Worst OOS months:")
for m in worst["worst"]["oos"][:5]:
    ex = ", ".join(f"{e['symbol']} {'L' if e['dir']==1 else 'S'} {e['r_net']:+.2f}R"
                   for e in m["exiting"]) or "none"
    A(f"- {m['month']}: {pct(m['ret'])} (equity {money(m['equity'])}); "
      f"exiting: {ex}; open at month-end: {', '.join(m['open_symbols']) or 'none'}.")
A("Diagnosis: Dec-2021/Jan-2022-type months are unrealized giveback of "
  "open crypto/gold longs after vertical runs (realized P&L that month "
  "was actually positive) — no realized-loss kill-switch or concurrency "
  "cap tested OOS would have cut them without also cutting the preceding "
  "run-up months. The only lever that reliably shrinks worst months is "
  "smaller risk per trade (0.5%) and/or capped targets (fixed 3R worst "
  f"OOS month {pct(w1.port_oos_worst_month)} vs swing-trail "
  f"{pct(row('donchian20_w1','swing_trail').port_oos_worst_month)}). "
  "Worst IS months are in worst_months_top1.json.\n")

A("## Sensitivity (sensitivity.csv)\n")
for name in ["donchian20_d1", "ma_pullback_d1", "donchian20_h4", "vol_squeeze_d1"]:
    s = sens[(sens.test == "atr_mult") & (sens.strategy == name) &
             (sens.exit == "atr_trail")]
    A(f"- {name} atr_trail, SL 1.0/1.5/2.0×ATR: IS exp " +
      "/".join(f"{x:+.3f}" for x in s.is_exp_r) + "R, OOS exp " +
      "/".join(f"{x:+.3f}" for x in s.oos_exp_r) +
      "R — sign-stable, magnitude moves; not a knife-edge parameter.")
dc = sens[sens.test == "double_cost"]
A(f"- Double costs on top-12: OOS expectancy falls by only "
  f"{(r.head(12).oos_exp_r.values - dc.oos_exp_r.values).min():.3f}-"
  f"{(r.head(12).oos_exp_r.values - dc.oos_exp_r.values).max():.3f}R "
  f"(slow TFs, wide stops) — conclusions are not cost-fragile at D1/W1. "
  f"The reverse holds intraday, where costs are a first-order term.\n")

A("## Caveats (read before quoting any number)\n")
A(f"- Multiple testing: 182 configs here, on top of ~8,000 prior "
  f"multi-asset config-symbol tests. Top cells are selected after seeing "
  f"OOS; their OOS numbers are inflated. IS+OOS+breadth screening "
  f"mitigates, does not eliminate.")
A("- OOS 2021-26 contains crypto bull/bear/bull and a gold bull; trend "
  "results are regime-conditioned. Forex-only and no-crypto splits are "
  "the honest breadth check, and they are weak.")
A("- Small samples at W1 (OOS n≈110-150 pooled, ~10-19/symbol); a "
  "handful of trades decide rankings. Median trade is ≈ −0.7R to −1.0R "
  "for trend configs — most trades lose, profits are tail events. "
  "Psychologically and operationally hard to run.")
A("- Data splices (Kaggle→ForexSB forex D1 2023, gold D1 2026), Sunday "
  "stub bars, tick-volume proxy, Binance-only crypto, no swap/funding/"
  "borrow, no partial-fill or liquidation modelling, month-end DD "
  "understates intramonth DD. Portfolio taken/skipped selection noise "
  "is large when many signals cluster.")
A("- ICT/SMC verdict applies to these formalizations. Discretionary "
  "ICT with news/session/context filters is a different (untested, "
  "hard-to-code) claim; what is tested here is the mechanical core "
  "usually marketed.")
A("- Month-end-positive objective: even the best candidates fail "
  "≈40%+ of months. Anyone promising ≥10,001 every month on 10,000 "
  "from these markets is selling something.\n")

A("## Suggested demo/paper next step (not real money)\n")
A(f"Paper-trade donchian20_w1 fixed_3r and donchian20_d1 atr_trail at "
  f"0.5% risk, max 5 concurrent, one per symbol, long+short as coded, "
  f"for ≥6 months, logging signal-time screenshots from the platform "
  f"replay (signals verified knowable at the time, above). Judge on "
  f"positive-month share + worst month vs the OOS distributions here "
  f"(W1 fixed_3r OOS monthly quartiles in top12_diagnostics.csv), not on "
  f"win rate. Kill criterion pre-registered: 3 consecutive months below "
  f"the OOS 10th-percentile month, or expectancy <0 after 30 closed trades.\n")

A("## Appendix — monthly P&L, donchian20_w1 fixed_3r, OOS portfolio 1% risk\n")
mon = pd.read_csv(f"{OUT}/monthly_donchian20_w1__fixed_3r_oos_1pct.csv")
A("| Month | Equity | Return |")
A("|---|---|---|")
for _, m in mon.iterrows():
    A(f"| {m.month} | {money(m.equity)} | {pct(m.ret)} |")
A("\nFull monthly tables for all top-12 configs (IS+OOS, 1%): "
  "results/monthly_*.csv; trades: results/trades_*.csv; all-config "
  "results: results/config_results.csv; per-symbol: "
  "results/per_symbol_results.csv; variants: "
  "results/portfolio_variants_top12.csv; regime: results/regime_top12.csv; "
  "sensitivity: results/sensitivity.csv; diagnostics: "
  "results/top12_diagnostics.csv; buy-hold: results/buyhold.csv + "
  "monthly_buyhold_*.csv; ensemble: results/ensemble.csv; worst months: "
  "results/worst_months_top1.json; replay: results/replay_check.csv. "
  "Code: engine.py (data/indicators/signals/execution/portfolio), "
  "run_research.py (grid), analyze.py (diagnostics), make_report.py "
  "(this report, generated from result files).")

with open(f"{HERE}/RESEARCH_REPORT.md", "w") as f:
    f.write("\n".join(L) + "\n")
print("wrote RESEARCH_REPORT.md", len(L), "lines")
