#!/usr/bin/env python3
"""Phase 3 Track 1: gross (zero-cost) rerun + shadow variant.

Demo/paper only. No profit guarantee. Paper tracker untouched (read-only
inputs copied into inputs/ at start, 2026-12-13; canonical data snapshot in
inputs/data_snapshot/ so a parallel data refresh cannot move these numbers).

Method = RESEARCH_REPORT.md / research/engine.py exactly:
- donchian20 W1/D1 signal (first cross of prior-20 channel, cooldown
  W1 2 / D1 5 bars), entry next bar open, stop 1.5xATR14(signal bar),
  exits fixed_3r (TP 3R) / atr_trail (2.5xATR trail, uncapped),
  max hold W1 52 / D1 90 bars, lower-TF ambiguous-bar resolution,
  one position per symbol per config, long+short, RR>=1.
- Cost-included basis: engine.cost_frac (forex 0.02% RT W1/D1, gold
  0.03%, crypto 0.20%), deducted in R. Gross basis: cost_mult=0.
  Swap/funding/charges NOT calculated (user instruction).
- Trade-level IS = entry < 2021-01-01 (all history), OOS = entry >=
  2021-01-01 (incl. a few Dec-2026 entries), as in config_results.csv.
- Portfolio IS = fresh 10,000, entries 2015-01..2020-12 (72 months);
  OOS = fresh 10,000, entries 2021-01..2026-11 (71 months); max 5
  concurrent, one/symbol, 5% open-risk cap, month-end MTM at D1 close.
  Singles use engine.portfolio verbatim. Combined pair uses the paper
  tracker's tie-break (entry_time, W1 before D1, symbol A-Z), as in
  paper_tracker/derive_kill_threshold.py, generalised to IS/OOS + daily MTM.
- Daily DD: phase2/intramonth_dd.py daily-close MTM convention, copied.

Shadow variant: weekly Donchian fixed_3r skipping shorts whose TP needs
a >50% drop: TP = entry - 3*risk_dist = entry - 4.5xATR(signal);
skip if TP < 0.5*entry, checked at entry open with signal-bar ATR (the
same inputs the engine uses to set TP). A skipped signal opens no
position and does not set busy_until, so later signals that the main
config missed while busy can be taken -- this is a re-simulation, not a
filter of the main trade list. Cooldown dedupe is unchanged (applied in
signal generation, before the skip).

simulate_local below is engine.simulate copied verbatim plus the one
shadow-skip check; the verification block proves the cost-included rerun
reproduces the prior trade files / config_results / monthly files /
combined reconstruction / intramonth DD before any gross delta is read.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "inputs"))
import engine_research_copy as E  # noqa: E402

SNAP = os.path.join(HERE, "inputs", "data_snapshot")
PRIOR = os.path.join(HERE, "inputs", "prior_results")
OUT = os.path.join(HERE, "results")
os.makedirs(OUT, exist_ok=True)
CAPITAL = 10000.0
PERIODS = {"is": ("2015-01-01", "2021-01-01"),
           "oos": ("2021-01-01", "2026-12-01")}


def load_snapshot(sym, tf):
    return pd.read_csv(os.path.join(SNAP, f"{sym}_{tf}.csv"),
                       parse_dates=["datetime_utc"])


# ---- series from snapshot only (never canonical paths)
series, regime, d1_close = {}, {}, {}
for sym in E.SYMS:
    series[sym] = {tf: E.Series(sym, tf, df=load_snapshot(sym, tf))
                   for tf in ("W1", "D1", "H1")}
    trend, vol = E.regime_series(series[sym]["D1"])
    regime[sym] = (series[sym]["D1"].t, trend, vol)
    d1_close[sym] = (series[sym]["D1"].t, series[sym]["D1"].c)


def attach_regime(trades):
    for tr in trades:
        t, trend, vol = regime[tr["symbol"]]
        pos = np.searchsorted(t + 86400, tr["entry_time"].timestamp(),
                              side="right") - 1
        tr["regime_trend"] = str(trend[pos]) if pos >= 0 else "unknown"
        tr["regime_vol"] = str(vol[pos]) if pos >= 0 else "unknown"
    return trades


def simulate_local(s, signals, exit_kind, lower=None, cost_mult=1.0,
                   shadow_skip=False, skip_log=None):
    """engine.simulate verbatim + optional shadow skip (marked SHADOW)."""
    trades, busy_until = [], -1
    start_ts = pd.Timestamp(E.START[s.tf]).timestamp()
    cf = E.cost_frac(s.sym, s.tf) * cost_mult
    for (i, d, sl_abs, atr_mult) in signals:
        e = i + 1
        if e >= s.n or e <= busy_until or s.t[i] < start_ts:
            continue
        entry = s.o[e]; a = s.atr[i]
        sl = sl_abs if sl_abs is not None else entry - d * atr_mult * a
        risk = d * (entry - sl)
        if risk < 0.3 * a or risk > 4.0 * a or risk <= 0:
            continue
        rr = {"fixed_1r": 1.0, "fixed_1.5r": 1.5, "fixed_2r": 2.0,
              "fixed_3r": 3.0, "be1r_tp3r": 3.0}.get(exit_kind)
        tp = entry + d * rr * risk if rr else None
        # SHADOW: skip short whose TP requires >50% drop from entry
        if shadow_skip and d == -1 and tp is not None and tp < 0.5 * entry:
            if skip_log is not None:
                skip_log.append(dict(
                    symbol=s.sym, signal_time=pd.Timestamp(s.t[i], unit="s"),
                    entry_time=pd.Timestamp(s.t[e], unit="s"),
                    entry=float(entry), atr=float(a), tp=float(tp),
                    tp_drop_pct=float(1 - tp / entry)))
            continue
        stop, extreme, be_done = sl, entry, False
        exit_px = exit_i = None; reason = "timeout"; amb = resolved = 0
        last = min(s.n - 1, e + E.MAX_HOLD[s.tf])
        for j in range(e, last + 1):
            o, h, l, c = s.o[j], s.h[j], s.l[j], s.c[j]
            if d == 1 and o <= stop: exit_px, exit_i, reason = o, j, "gap_sl"; break
            if d == -1 and o >= stop: exit_px, exit_i, reason = o, j, "gap_sl"; break
            if tp is not None and d == 1 and o >= tp: exit_px, exit_i, reason = o, j, "gap_tp"; break
            if tp is not None and d == -1 and o <= tp: exit_px, exit_i, reason = o, j, "gap_tp"; break
            hit_sl = l <= stop if d == 1 else h >= stop
            hit_tp = tp is not None and (h >= tp if d == 1 else l <= tp)
            if hit_sl and hit_tp:
                amb += 1
                r = E._resolve_ambiguous(lower, s.t[j],
                                         s.t[j] + E.TF_MIN[s.tf] * 60,
                                         d, stop, tp)
                if r == "tp":
                    resolved += 1; exit_px, exit_i, reason = tp, j, "tp"
                else:
                    if r == "sl": resolved += 1
                    exit_px, exit_i, reason = stop, j, "sl"
                break
            if hit_sl:
                exit_px, exit_i, reason = stop, j, "sl"; break
            if hit_tp:
                exit_px, exit_i, reason = tp, j, "tp"; break
            extreme = max(extreme, h) if d == 1 else min(extreme, l)
            if exit_kind == "atr_trail":
                cand = extreme - d * 2.5 * a
                stop = max(stop, cand) if d == 1 else min(stop, cand)
            elif exit_kind == "swing_trail":
                sw = s.last_sl[j] if d == 1 else s.last_sh[j]
                if np.isfinite(sw):
                    cand = sw - d * 0.1 * a
                    stop = max(stop, cand) if d == 1 else min(stop, cand)
            elif exit_kind == "be1r_tp3r" and not be_done:
                if d * (extreme - entry) >= risk:
                    stop, be_done = entry, True
            if j == last:
                exit_px, exit_i, reason = c, j, "timeout"
        if exit_px is None:
            continue
        busy_until = exit_i
        r_gross = d * (exit_px - entry) / risk
        cost_r = cf * entry / risk
        trades.append(dict(
            symbol=s.sym, tf=s.tf, direction=d,
            signal_time=pd.Timestamp(s.t[i], unit="s"),
            entry_time=pd.Timestamp(s.t[e], unit="s"),
            exit_time=pd.Timestamp(s.t[exit_i], unit="s"),
            entry=float(entry), exit=float(exit_px), sl=float(sl),
            risk_dist=float(risk), atr=float(a),
            r_gross=float(r_gross), cost_r=float(cost_r),
            r_net=float(r_gross - cost_r), reason=reason,
            ambiguous=int(amb), amb_resolved=int(resolved),
            bars_held=int(exit_i - e)))
    return trades


def run_config(strategy, exit_kind, cost_mult, shadow_skip=False):
    tf, fn = E.STRATEGIES[strategy]
    trades, skips = [], []
    for sym in E.SYMS:
        lower = series[sym][E.LOWER[tf]]
        trades += simulate_local(series[sym][tf], fn(series[sym][tf]),
                                 exit_kind, lower=lower,
                                 cost_mult=cost_mult,
                                 shadow_skip=shadow_skip, skip_log=skips)
    attach_regime(trades)
    # Keep symbol-loop order exactly as run_research.py: engine.portfolio
    # sorts by entry_time only, so same-date tie order (hence which trades
    # are taken when concurrency binds) depends on input order. Sorting
    # here broke reproduction of prior portfolio finals (verified).
    df = pd.DataFrame(trades)
    return df, pd.DataFrame(skips)


def trade_metrics(df):
    out = {}
    for label, sub in (("is", df[df.entry_time < "2021-01-01"]),
                       ("oos", df[df.entry_time >= "2021-01-01"])):
        r = sub.r_net.values
        pos, neg = r[r > 0].sum(), -r[r < 0].sum()
        out[label] = dict(
            n=int(len(sub)),
            win=float((r > 0).mean()) if len(r) else np.nan,
            exp_r=float(r.mean()) if len(r) else np.nan,
            total_r=float(r.sum()),
            pf=float(pos / neg) if neg > 0 else np.nan,
            avg_cost_r=float(sub.cost_r.mean()) if len(sub) else np.nan,
            long_n=int((sub.direction == 1).sum()),
            long_exp_r=float(sub[sub.direction == 1].r_net.mean()),
            short_n=int((sub.direction == -1).sum()),
            short_exp_r=float(sub[sub.direction == -1].r_net.mean()))
    return out


# ---- combined portfolio: tracker tie-break (derive_kill_threshold.py,
# generalised). Same accounting as engine.portfolio otherwise.
def portfolio_explicit(trades, start, end, risk_pct=0.005):
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    df = trades[(trades.entry_time >= start) &
                (trades.entry_time < end)].copy()
    df = df.sort_values(["entry_time", "prio", "symbol"], kind="stable")
    equity, open_pos, taken = CAPITAL, [], []
    for tr in df.itertuples():
        still = []
        for p in open_pos:
            if p["exit_time"] <= tr.entry_time:
                equity += p["risk_amt"] * p["r_net"]
            else:
                still.append(p)
        open_pos = still
        if len(open_pos) >= 5:
            continue
        if any(p["symbol"] == tr.symbol for p in open_pos):
            continue
        risk_amt = risk_pct * equity
        if sum(p["risk_amt"] for p in open_pos) + risk_amt > \
                0.05 * equity + 1e-9:
            continue
        p = dict(symbol=tr.symbol, direction=tr.direction,
                 entry_time=tr.entry_time, exit_time=tr.exit_time,
                 entry=tr.entry, risk_dist=tr.risk_dist,
                 cost_r=tr.cost_r, r_net=tr.r_net, risk_amt=risk_amt,
                 prio=int(tr.prio))
        open_pos.append(p); taken.append(p)
    mes = pd.date_range(start, end - pd.Timedelta(days=1), freq="M")
    eq_curve = []
    for me in mes:
        eq = CAPITAL + sum(p["risk_amt"] * p["r_net"] for p in taken
                           if p["exit_time"] <= me)
        for p in taken:
            if p["entry_time"] <= me < p["exit_time"]:
                t, c = d1_close[p["symbol"]]
                pos = np.searchsorted(t, me.timestamp(), side="right") - 1
                px = c[max(pos, 0)]
                eq += p["risk_amt"] * (
                    p["direction"] * (px - p["entry"]) / p["risk_dist"]
                    - p["cost_r"])
        eq_curve.append(eq)
    eq_curve = np.array(eq_curve)
    rets = np.diff(np.concatenate([[CAPITAL], eq_curve])) / \
        np.concatenate([[CAPITAL], eq_curve[:-1]])
    peak = np.maximum.accumulate(np.concatenate([[CAPITAL], eq_curve]))
    monthly = pd.DataFrame(dict(month=[str(m.date())[:7] for m in mes],
                                equity=eq_curve, ret=rets))
    summ = dict(final=float(eq_curve[-1]), months=int(len(monthly)),
                pos_months_all=float((monthly.ret > 0).mean()),
                median_month=float(np.median(rets)),
                worst_month=float(np.min(rets)),
                best_month=float(np.max(rets)),
                max_dd_monthly=float(np.min(
                    np.concatenate([[CAPITAL], eq_curve]) / peak - 1)),
                taken=int(len(taken)), skipped=int(len(df) - len(taken)))
    return summ, monthly, taken


# ---- daily MTM (phase2/intramonth_dd.py convention, copied)
def daily_dd(taken, start, end):
    dates = pd.date_range(start, pd.Timestamp(end) - pd.Timedelta(days=1),
                          freq="D")
    ts = dates.values.astype("datetime64[s]").astype(np.int64)
    px = {}
    for sym, (t, c) in d1_close.items():
        pos = np.searchsorted(t, ts, side="right") - 1
        px[sym] = c[np.maximum(pos, 0)]
    realized = np.full(len(dates), CAPITAL)
    unrealized = np.zeros(len(dates))
    for p in taken:
        entry_ts = int(pd.Timestamp(p["entry_time"]).timestamp())
        exit_ts = int(pd.Timestamp(p["exit_time"]).timestamp())
        realized[ts >= exit_ts] += p["risk_amt"] * p["r_net"]
        m = (ts >= entry_ts) & (ts < exit_ts)
        if m.any():
            unrealized[m] += p["risk_amt"] * (
                p["direction"] * (px[p["symbol"]][m] - p["entry"])
                / p["risk_dist"] - p["cost_r"])
    equity = realized + unrealized
    pts = [(str((pd.Timestamp(start) - pd.Timedelta(days=1)).date()), CAPITAL)]
    pts += list(zip(dates.strftime("%Y-%m-%d"), equity))
    peak_val, peak_date = pts[0][1], pts[0][0]
    best = dict(dd=0.0, peak_date=peak_date, trough_date=peak_date)
    for dt, eq in pts:
        if eq > peak_val:
            peak_val, peak_date = eq, dt
        if eq / peak_val - 1.0 < best["dd"]:
            best = dict(dd=float(eq / peak_val - 1.0),
                        peak_date=peak_date, trough_date=dt)
    return best


def portfolio_rows(name, trades, risks, combined=False):
    rows, monthly_frames = [], {}
    for period, (a, b) in PERIODS.items():
        for risk in risks:
            if combined:
                summ, monthly, taken = portfolio_explicit(
                    trades, a, b, risk_pct=risk)
            else:
                summ, monthly, taken = E.portfolio(
                    trades, a, b, d1_close, risk_pct=risk)
            dd = daily_dd(taken, a, b)
            taken_r = [p["r_net"] for p in taken]
            rows.append(dict(
                config=name, period=period, risk_pct=risk,
                taken=summ["taken"], skipped=summ["skipped"],
                taken_exp_r=float(np.mean(taken_r)) if taken_r else np.nan,
                final=summ["final"], months=summ["months"],
                pos_months=summ["pos_months_all"],
                median_month=summ["median_month"],
                worst_month=summ["worst_month"],
                best_month=summ["best_month"],
                max_dd_monthly=summ["max_dd_monthly"],
                daily_dd=dd["dd"], daily_dd_peak=dd["peak_date"],
                daily_dd_trough=dd["trough_date"]))
            monthly_frames[(period, risk)] = monthly
    return rows, monthly_frames


def main():
    singles = [("donchian20_w1", "fixed_3r"),
               ("donchian20_d1", "atr_trail"),
               ("donchian20_d1", "fixed_3r")]
    # config name -> (trades df, combined?, risks)
    configs = {}
    shadow_skips = None
    for strat, exit_kind in singles:
        for basis, cm in (("cost", 1.0), ("gross", 0.0)):
            df, _ = run_config(strat, exit_kind, cm)
            configs[f"{strat}|{exit_kind}|{basis}"] = (df, False, [0.005, 0.01])
    for basis, cm in (("cost", 1.0), ("gross", 0.0)):
        df, skips = run_config("donchian20_w1", "fixed_3r", cm,
                               shadow_skip=True)
        configs[f"donchian20_w1_shadow|fixed_3r|{basis}"] = \
            (df, False, [0.005, 0.01])
        if basis == "cost":
            shadow_skips = skips
    for label, w1key in (("combined_main", "donchian20_w1|fixed_3r"),
                         ("combined_shadow", "donchian20_w1_shadow|fixed_3r")):
        for basis in ("cost", "gross"):
            w = configs[f"{w1key}|{basis}"][0].copy(); w["prio"] = 0
            d = configs[f"donchian20_d1|atr_trail|{basis}"][0].copy()
            d["prio"] = 1
            configs[f"{label}|{basis}"] = (
                pd.concat([w, d], ignore_index=True), True, [0.005])

    # ---- trade-level + portfolio summaries
    trade_rows, port_rows = [], []
    for name, (df, combined, risks) in configs.items():
        df.to_csv(os.path.join(
            OUT, "trades_" + name.replace("|", "__") + ".csv"), index=False)
        tm = trade_metrics(df)
        for period in ("is", "oos"):
            trade_rows.append(dict(config=name, period=period, **tm[period]))
        rows, monthly_frames = portfolio_rows(name, df, risks, combined)
        port_rows += rows
        for (period, risk), monthly in monthly_frames.items():
            tag = "0.5pct" if risk == 0.005 else "1pct"
            monthly.to_csv(os.path.join(
                OUT, f"monthly_{name.replace('|', '__')}_{period}_{tag}.csv"),
                index=False)
    trade_df = pd.DataFrame(trade_rows)
    port_df = pd.DataFrame(port_rows)
    trade_df.to_csv(os.path.join(OUT, "trade_summary.csv"), index=False)
    port_df.to_csv(os.path.join(OUT, "portfolio_summary.csv"), index=False)
    shadow_skips.to_csv(os.path.join(OUT, "shadow_skipped_signals.csv"),
                        index=False)

    # ---- shadow decomposition vs main weekly (cost basis; gross identical
    # trade sets -- costs do not change sequencing)
    main_w = configs["donchian20_w1|fixed_3r|cost"][0]
    shad_w = configs["donchian20_w1_shadow|fixed_3r|cost"][0]
    main_keys = set(zip(main_w.symbol, main_w.entry_time))
    shad_keys = set(zip(shad_w.symbol, shad_w.entry_time))
    removed = main_w[[k not in shad_keys for k in
                      zip(main_w.symbol, main_w.entry_time)]]
    added = shad_w[[k not in main_keys for k in
                    zip(shad_w.symbol, shad_w.entry_time)]]
    removed.to_csv(os.path.join(OUT, "shadow_main_trades_removed.csv"),
                   index=False)
    added.to_csv(os.path.join(OUT, "shadow_new_trades_added.csv"),
                 index=False)
    main_w_tp = main_w.assign(tp=main_w.entry +
                              main_w.direction * 3 * main_w.risk_dist)
    infeasible = main_w_tp[(main_w_tp.direction == -1) &
                           (main_w_tp.tp < 0.5 * main_w_tp.entry)]
    decomp = []
    for period, lo, hi in (("is", None, "2021-01-01"),
                           ("oos", "2021-01-01", None),
                           ("all", None, None)):
        def sel(df):
            if lo: df = df[df.entry_time >= lo]
            if hi: df = df[df.entry_time < hi]
            return df
        decomp.append(dict(
            period=period,
            main_trades=len(sel(main_w)), shadow_trades=len(sel(shad_w)),
            rule_skipped_signals=len(sel(shadow_skips)),
            main_trades_with_tp_below_half_entry=len(sel(infeasible)),
            main_trades_absent_in_shadow=len(sel(removed)),
            new_trades_in_shadow=len(sel(added)),
            removed_exp_r=float(sel(removed).r_net.mean())
            if len(sel(removed)) else np.nan,
            added_exp_r=float(sel(added).r_net.mean())
            if len(sel(added)) else np.nan))
    decomp_df = pd.DataFrame(decomp)
    decomp_df.to_csv(os.path.join(OUT, "shadow_decomposition.csv"),
                     index=False)

    # ================= verification vs prior reports =================
    verify = []

    def chk(check, expected, got, tol=1e-9):
        ok = abs(float(expected) - float(got)) <= tol
        verify.append(dict(check=check, expected=float(expected),
                           got=float(got), diff=float(got) - float(expected),
                           ok=bool(ok)))
        return ok

    cfg = pd.read_csv(os.path.join(PRIOR, "config_results.csv"))
    for strat, exit_kind in singles:
        slug = f"{strat}__{exit_kind}"
        prior_trades = pd.read_csv(
            os.path.join(PRIOR, f"trades_{slug}.csv"),
            parse_dates=["signal_time", "entry_time", "exit_time"])
        mine = configs[f"{strat}|{exit_kind}|cost"][0]
        chk(f"{slug} trades n", len(prior_trades), len(mine), 0)
        m = prior_trades.merge(
            mine, on=["symbol", "direction", "signal_time", "entry_time",
                      "exit_time"], suffixes=("_prior", "_mine"))
        chk(f"{slug} trades matched rows", len(prior_trades), len(m), 0)
        chk(f"{slug} r_net max abs diff", 0.0,
            (m.r_net_prior - m.r_net_mine).abs().max(), 1e-12)
        crow = cfg[(cfg.strategy == strat) & (cfg.exit == exit_kind)].iloc[0]
        tm = trade_metrics(mine)
        chk(f"{slug} is_n", crow.is_n, tm["is"]["n"], 0)
        chk(f"{slug} is_exp_r", crow.is_exp_r, tm["is"]["exp_r"], 1e-12)
        chk(f"{slug} oos_n", crow.oos_n, tm["oos"]["n"], 0)
        chk(f"{slug} oos_exp_r", crow.oos_exp_r, tm["oos"]["exp_r"], 1e-12)
        for period, (a, b) in PERIODS.items():
            for risk in (0.005, 0.01):
                summ, monthly, taken = E.portfolio(
                    mine, a, b, d1_close, risk_pct=risk)
                if period == "oos" and risk == 0.01:
                    chk(f"{slug} port_oos_final", crow.port_oos_final,
                        summ["final"], 1e-6)
                    chk(f"{slug} port_oos_pos", crow.port_oos_pos_months_all,
                        summ["pos_months_all"], 1e-12)
                    chk(f"{slug} port_oos_worst", crow.port_oos_worst_month,
                        summ["worst_month"], 1e-12)
                    chk(f"{slug} port_oos_dd", crow.port_oos_max_dd_monthly,
                        summ["max_dd_monthly"], 1e-12)
                    chk(f"{slug} port_oos_taken", crow.port_oos_taken,
                        summ["taken"], 0)
                if period == "oos" and risk == 0.005:
                    chk(f"{slug} port_oos05_final", crow.port_oos05_final,
                        summ["final"], 1e-6)
                    chk(f"{slug} port_oos05_pos",
                        crow.port_oos05_pos_months_all,
                        summ["pos_months_all"], 1e-12)
                    chk(f"{slug} port_oos05_worst",
                        crow.port_oos05_worst_month, summ["worst_month"],
                        1e-12)
                    chk(f"{slug} port_oos05_dd",
                        crow.port_oos05_max_dd_monthly,
                        summ["max_dd_monthly"], 1e-12)
                if period == "is" and risk == 0.01:
                    chk(f"{slug} port_is_final", crow.port_is_final,
                        summ["final"], 1e-6)
                    chk(f"{slug} port_is_pos", crow.port_is_pos_months_all,
                        summ["pos_months_all"], 1e-12)
                    chk(f"{slug} port_is_taken", crow.port_is_taken,
                        summ["taken"], 0)
                if risk == 0.01:
                    ref = pd.read_csv(os.path.join(
                        PRIOR, f"monthly_{slug}_{period}_1pct.csv"))
                    chk(f"{slug} monthly {period} 1pct max abs diff", 0.0,
                        np.max(np.abs(ref.equity.values -
                                      monthly.equity.values)), 1e-6)
    # intramonth daily DD (phase2 summary, cost basis)
    intra = pd.read_csv(os.path.join(PRIOR, "intramonth_dd_summary.csv"))
    for _, r in intra.iterrows():
        name = r.candidate.replace("__", "|") + "|cost"
        got = port_df[(port_df.config == name) &
                      (port_df.period == r.period) &
                      (port_df.risk_pct == r.risk_pct)].iloc[0]
        chk(f"daily_dd {r.candidate} {r.period} {r.risk_pct}",
            r.daily_dd, got.daily_dd, 1e-12)
        chk(f"daily final {r.candidate} {r.period} {r.risk_pct}",
            r.final_equity, got.final, 1e-6)
    # combined OOS cost 0.5% vs paper_tracker README reconstruction
    comb = configs["combined_main|cost"][0]
    summ, monthly, taken = portfolio_explicit(
        comb, *PERIODS["oos"], risk_pct=0.005)
    ref = pd.read_csv(os.path.join(
        PRIOR, "combined_oos_monthly_reconstructed.csv"))
    chk("combined oos taken (README 411)", 411, summ["taken"], 0)
    chk("combined oos final (README 12758)", 12758, summ["final"], 1.0)
    chk("combined oos pos (README 52.1%)", 0.521, summ["pos_months_all"],
        0.001)
    chk("combined oos worst (README -3.27%)", -0.0327, summ["worst_month"],
        0.0005)
    chk("combined monthly max abs diff vs reconstructed", 0.0,
        np.max(np.abs(ref.equity.values - monthly.equity.values)), 1e-6)
    # TP audit counts on main weekly trades
    chk("audit shorts TP<=0.5entry all (15)", 15, len(infeasible), 0)
    chk("audit shorts TP<=0.5entry oos (10)", 10,
        len(infeasible[infeasible.entry_time >= "2021-01-01"]), 0)

    # ---- gross-minus-cost delta table (same config/period/risk)
    delta_rows = []
    for name in sorted({c.rsplit("|", 1)[0] for c in configs}):
        for period in ("is", "oos"):
            tc = trade_df[(trade_df.config == f"{name}|cost") &
                          (trade_df.period == period)].iloc[0]
            tg = trade_df[(trade_df.config == f"{name}|gross") &
                          (trade_df.period == period)].iloc[0]
            for risk in sorted(port_df[port_df.config ==
                                       f"{name}|cost"].risk_pct.unique()):
                pc = port_df[(port_df.config == f"{name}|cost") &
                             (port_df.period == period) &
                             (port_df.risk_pct == risk)].iloc[0]
                pg = port_df[(port_df.config == f"{name}|gross") &
                             (port_df.period == period) &
                             (port_df.risk_pct == risk)].iloc[0]
                delta_rows.append(dict(
                    config=name, period=period, risk_pct=risk,
                    n_cost=int(tc.n), n_gross=int(tg.n),
                    exp_r_cost=tc.exp_r, exp_r_gross=tg.exp_r,
                    exp_r_delta=tg.exp_r - tc.exp_r,
                    taken_cost=int(pc.taken), taken_gross=int(pg.taken),
                    final_cost=pc.final, final_gross=pg.final,
                    final_delta=pg.final - pc.final,
                    pos_months_cost=pc.pos_months,
                    pos_months_gross=pg.pos_months,
                    worst_month_cost=pc.worst_month,
                    worst_month_gross=pg.worst_month,
                    max_dd_monthly_cost=pc.max_dd_monthly,
                    max_dd_monthly_gross=pg.max_dd_monthly,
                    daily_dd_cost=pc.daily_dd, daily_dd_gross=pg.daily_dd))
    pd.DataFrame(delta_rows).to_csv(
        os.path.join(OUT, "gross_delta.csv"), index=False)

    verify_df = pd.DataFrame(verify)
    verify_df.to_csv(os.path.join(OUT, "verification.csv"), index=False)
    print(verify_df.to_string())
    print("\nALL OK:", bool(verify_df.ok.all()),
          f"({verify_df.ok.sum()}/{len(verify_df)})")
    print("\nTRADE SUMMARY\n", trade_df.to_string())
    print("\nPORTFOLIO SUMMARY\n", port_df.to_string())
    print("\nSHADOW DECOMPOSITION\n", decomp_df.to_string())
    print("\nshadow skipped by symbol:\n",
          shadow_skips.groupby("symbol").size().to_string())
    return verify_df, trade_df, port_df, decomp_df


if __name__ == "__main__":
    main()
