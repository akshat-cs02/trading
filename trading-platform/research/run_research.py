"""Run all configs, portfolio sims, robustness/regime/sensitivity analyses.
Writes results/*.csv|json. Report numbers must be read from these files."""
import json, os, time
import numpy as np
import pandas as pd
import engine as E

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
os.makedirs(OUT, exist_ok=True)
t0 = time.time()

# ---- load series + regime maps
series, regime = {}, {}
for sym in E.SYMS:
    d1 = E.Series(sym, "D1"); w1 = E.Series(sym, "W1")
    h4 = E.Series(sym, "H4", bias_src=d1)
    h1 = E.Series(sym, "H1", bias_src=d1)
    m15 = E.Series(sym, "M15", bias_src=h4)
    series[sym] = {"W1": w1, "D1": d1, "H4": h4, "H1": h1, "M15": m15}
    trend, vol = E.regime_series(d1)
    regime[sym] = (d1.t, trend, vol)
print("loaded", round(time.time() - t0, 1), "s", flush=True)


def attach_regime(trades):
    for tr in trades:
        t, trend, vol = regime[tr["symbol"]]
        # last D1 bar closed before entry (D1 ts + 1 day <= entry)
        pos = np.searchsorted(t + 86400, tr["entry_time"].timestamp(),
                              side="right") - 1
        tr["regime_trend"] = str(trend[pos]) if pos >= 0 else "unknown"
        tr["regime_vol"] = str(vol[pos]) if pos >= 0 else "unknown"
    return trades


# ---- signals once per strategy/symbol
signals = {}
for name, (tf, fn) in E.STRATEGIES.items():
    for sym in E.SYMS:
        signals[(name, sym)] = fn(series[sym][tf])
print("signals", round(time.time() - t0, 1), "s",
      {k[0]: sum(len(v) for kk, v in signals.items() if kk[0] == k[0])
       for k in list(signals)[:0]}, flush=True)

FOLDS = [(2000, 2004), (2005, 2009), (2010, 2014), (2015, 2018),
         (2019, 2022), (2023, 2026)]


def metrics(df):
    if len(df) == 0:
        return dict(n=0, win=np.nan, exp_r=np.nan, pf=np.nan, total_r=0.0)
    r = df.r_net.values
    pos, neg = r[r > 0].sum(), -r[r < 0].sum()
    return dict(n=int(len(df)), win=float((r > 0).mean()),
                exp_r=float(r.mean()),
                pf=float(pos / neg) if neg > 0 else np.nan,
                total_r=float(r.sum()))


# ---- portfolio simulation (shared 10,000, MTM month-end equity)
d1_close = {sym: (series[sym]["D1"].t, series[sym]["D1"].c) for sym in E.SYMS}


# ---- main grid
rows, per_sym_rows, all_trades = [], [], {}
for name, (tf, fn) in E.STRATEGIES.items():
    lower_tf = E.LOWER[tf]
    for exit_kind in E.EXITS:
        trades = []
        for sym in E.SYMS:
            lower = series[sym][lower_tf] if lower_tf else None
            trades += E.simulate(series[sym][tf], signals[(name, sym)],
                                 exit_kind, lower=lower)
        attach_regime(trades)
        df = pd.DataFrame(trades)
        key = f"{name}|{exit_kind}"
        all_trades[key] = df
        if len(df) == 0:
            continue
        is_df = df[df.entry_time < "2021-01-01"]
        oos_df = df[df.entry_time >= "2021-01-01"]
        mi, mo = metrics(is_df), metrics(oos_df)
        folds = []
        for a, b in FOLDS:
            f = df[(df.entry_time.dt.year >= a) & (df.entry_time.dt.year <= b)]
            folds.append(metrics(f)["exp_r"] if len(f) >= 20 else np.nan)
        folds_pos = int(np.nansum(np.array(folds) > 0))
        folds_n = int(np.sum(~np.isnan(folds)))
        p_oos, mon_oos, _ = E.portfolio(df, "2021-01-01", "2026-12-01", d1_close,
                                      risk_pct=0.01)
        p_oos05, _, _ = E.portfolio(df, "2021-01-01", "2026-12-01", d1_close,
                                  risk_pct=0.005)
        p_is, mon_is, _ = E.portfolio(df, "2015-01-01", "2021-01-01", d1_close,
                                    risk_pct=0.01)
        robust = (0.5 * min(mi["exp_r"], mo["exp_r"]) + 0.5 * mo["exp_r"]
                  if mi["n"] >= 100 and mo["n"] >= 100 else np.nan)
        rows.append(dict(strategy=name, exit=exit_kind, tf=tf,
                         is_n=mi["n"], is_win=mi["win"], is_exp_r=mi["exp_r"],
                         is_pf=mi["pf"], oos_n=mo["n"], oos_win=mo["win"],
                         oos_exp_r=mo["exp_r"], oos_pf=mo["pf"],
                         oos_total_r=mo["total_r"],
                         long_oos_exp=metrics(oos_df[oos_df.direction == 1])["exp_r"],
                         short_oos_exp=metrics(oos_df[oos_df.direction == -1])["exp_r"],
                         folds_pos=folds_pos, folds_n=folds_n,
                         fold_exps=";".join("" if np.isnan(x) else f"{x:.3f}"
                                            for x in folds),
                         robust_score=robust,
                         amb_trades=int((df.ambiguous > 0).sum()),
                         amb_resolved=int(df.amb_resolved.sum()),
                         **{f"port_oos_{k}": v for k, v in p_oos.items()},
                         **{f"port_oos05_{k}": v for k, v in p_oos05.items()
                            if k in ("final", "pos_months_all", "worst_month",
                                     "max_dd_monthly")},
                         **{f"port_is_{k}": v for k, v in p_is.items()
                            if k in ("final", "pos_months_all", "worst_month",
                                     "max_dd_monthly", "taken")}))
        for sym in E.SYMS:
            s_is = metrics(is_df[is_df.symbol == sym])
            s_oos = metrics(oos_df[oos_df.symbol == sym])
            per_sym_rows.append(dict(strategy=name, exit=exit_kind, symbol=sym,
                                     is_n=s_is["n"], is_exp_r=s_is["exp_r"],
                                     oos_n=s_oos["n"], oos_win=s_oos["win"],
                                     oos_exp_r=s_oos["exp_r"], oos_pf=s_oos["pf"]))
    print(name, round(time.time() - t0, 1), "s", flush=True)

res = pd.DataFrame(rows).sort_values("robust_score", ascending=False)
res.to_csv(f"{OUT}/config_results.csv", index=False)
pd.DataFrame(per_sym_rows).to_csv(f"{OUT}/per_symbol_results.csv", index=False)
print(res.head(20)[["strategy", "exit", "is_n", "is_exp_r", "oos_n",
                    "oos_exp_r", "robust_score", "port_oos_final",
                    "port_oos_pos_months_all", "port_oos_worst_month"]]
      .to_string(), flush=True)

# ---- top candidates: monthly tables, trades, variants, regime, filters
top = res.dropna(subset=["robust_score"]).head(12)
variant_rows, regime_rows = [], []
for _, r in top.iterrows():
    key = f"{r.strategy}|{r.exit}"
    df = all_trades[key]
    slug = key.replace("|", "__")
    df.to_csv(f"{OUT}/trades_{slug}.csv", index=False)
    for label, (a, b) in dict([("oos", ("2021-01-01", "2026-12-01")), ("is", ("2015-01-01", "2021-01-01"))]).items():
        _, mon, _ = E.portfolio(df, a, b, d1_close, risk_pct=0.01)
        mon.to_csv(f"{OUT}/monthly_{slug}_{label}_1pct.csv", index=False)
    for risk in (0.005, 0.01):
        for conc in (3, 5):
            for kill in (None, 0.03, 0.02):
                for label, (a, b) in dict([("oos", ("2021-01-01", "2026-12-01")), ("is", ("2015-01-01", "2021-01-01"))]).items():
                    s, _, _ = E.portfolio(df, a, b, d1_close, risk_pct=risk,
                                        max_conc=conc, kill_pct=kill)
                    variant_rows.append(dict(config=key, period=label,
                                             risk_pct=risk, max_conc=conc,
                                             kill_pct=kill or 0, **s))
    # regime-filter variants (post-hoc, flagged as such in report)
    for filt, sub in [("skip_high_vol", df[df.regime_vol != "high_vol"]),
                      ("skip_range", df[df.regime_trend != "range"]),
                      ("trend_aligned_only", df[
                          ((df.direction == 1) & (df.regime_trend == "bull")) |
                          ((df.direction == -1) & (df.regime_trend == "bear"))])]:
        for label, (a, b) in dict([("oos", ("2021-01-01", "2026-12-01")), ("is", ("2015-01-01", "2021-01-01"))]).items():
            s, _, _ = E.portfolio(sub, a, b, d1_close, risk_pct=0.01)
            variant_rows.append(dict(config=key, period=label, risk_pct=0.01,
                                     max_conc=5, kill_pct=0, filter=filt, **s))
    for col in ("regime_trend", "regime_vol"):
        for val, sub in df.groupby(col):
            for label, ssub in [("is", sub[sub.entry_time < "2021-01-01"]),
                                ("oos", sub[sub.entry_time >= "2021-01-01"])]:
                m = metrics(ssub)
                regime_rows.append(dict(config=key, regime_type=col,
                                        regime=val, period=label, **m))
pd.DataFrame(variant_rows).to_csv(f"{OUT}/portfolio_variants_top12.csv",
                                  index=False)
pd.DataFrame(regime_rows).to_csv(f"{OUT}/regime_top12.csv", index=False)

# ---- sensitivity: SL ATR multiple + double costs
sens_rows = []
for name in ("donchian20_d1", "ma_pullback_d1", "donchian20_h4",
             "vol_squeeze_d1", "donchian20_h1"):
    tf = E.STRATEGIES[name][0]
    for mult in (1.0, 1.5, 2.0):
        for exit_kind in ("fixed_2r", "atr_trail"):
            trades = []
            for sym in E.SYMS:
                lower = series[sym][E.LOWER[tf]] if E.LOWER[tf] else None
                trades += E.simulate(series[sym][tf], signals[(name, sym)],
                                     exit_kind, lower=lower,
                                     atr_mult_override=mult)
            df = pd.DataFrame(trades)
            mi = metrics(df[df.entry_time < "2021-01-01"])
            mo = metrics(df[df.entry_time >= "2021-01-01"])
            sens_rows.append(dict(test="atr_mult", strategy=name, exit=exit_kind,
                                  value=mult, is_n=mi["n"], is_exp_r=mi["exp_r"],
                                  oos_n=mo["n"], oos_exp_r=mo["exp_r"]))
for _, r in top.iterrows():
    tf = E.STRATEGIES[r.strategy][0]
    trades = []
    for sym in E.SYMS:
        lower = series[sym][E.LOWER[tf]] if E.LOWER[tf] else None
        trades += E.simulate(series[sym][tf], signals[(r.strategy, sym)],
                             r.exit, lower=lower, cost_mult=2.0)
    attach_regime(trades)
    df = pd.DataFrame(trades)
    mi = metrics(df[df.entry_time < "2021-01-01"])
    mo = metrics(df[df.entry_time >= "2021-01-01"])
    p, _, _ = E.portfolio(df, "2021-01-01", "2026-12-01", d1_close, risk_pct=0.01)
    sens_rows.append(dict(test="double_cost", strategy=r.strategy, exit=r.exit,
                          value=2.0, is_n=mi["n"], is_exp_r=mi["exp_r"],
                          oos_n=mo["n"], oos_exp_r=mo["exp_r"],
                          port_oos_final=p["final"],
                          port_oos_pos_months=p["pos_months_all"]))
pd.DataFrame(sens_rows).to_csv(f"{OUT}/sensitivity.csv", index=False)

# ---- buy-and-hold equal weight (9 symbols, no rebalance)
bh_rows = []
for label, (a, b) in {"oos": ("2021-01-01", "2026-12-01"),
                      "is": ("2015-01-01", "2021-01-01"),
                      "since2018": ("2018-01-01", "2026-12-01")}.items():
    mes = month_ends(a, pd.Timestamp(b) - pd.Timedelta(days=1))
    start_px = {}
    for sym in E.SYMS:
        t, c = d1_close[sym]
        pos = np.searchsorted(t, pd.Timestamp(a).timestamp(), side="right") - 1
        start_px[sym] = c[max(pos, 0)]
    eqs = []
    for me in mes:
        eq = 0.0
        for sym in E.SYMS:
            t, c = d1_close[sym]
            pos = np.searchsorted(t, me.timestamp(), side="right") - 1
            eq += (10000 / 9) * c[max(pos, 0)] / start_px[sym]
        eqs.append(eq)
    eqs = np.array(eqs)
    rets = np.diff(np.concatenate([[10000], eqs])) / \
        np.concatenate([[10000], eqs[:-1]])
    peak = np.maximum.accumulate(np.concatenate([[10000], eqs]))
    bh_rows.append(dict(period=label, final=float(eqs[-1]),
                        pos_months_all=float((rets > 0).mean()),
                        median_month=float(np.median(rets)),
                        worst_month=float(rets.min()),
                        max_dd_monthly=float(np.min(
                            np.concatenate([[10000], eqs]) / peak - 1)),
                        months=len(mes)))
    pd.DataFrame(dict(month=[str(m.date())[:7] for m in mes], equity=eqs,
                      ret=rets)).to_csv(f"{OUT}/monthly_buyhold_{label}.csv",
                                         index=False)
pd.DataFrame(bh_rows).to_csv(f"{OUT}/buyhold.csv", index=False)

# ---- worst months for #1 robust config (base 1% / conc5 / no kill)
best = top.iloc[0]
key = f"{best.strategy}|{best.exit}"
df = all_trades[key]
worst = {}
for label, (a, b) in dict([("oos", ("2021-01-01", "2026-12-01")), ("is", ("2015-01-01", "2021-01-01"))]).items():
    s, mon, taken = E.portfolio(df, a, b, d1_close, risk_pct=0.01)
    wm = mon.nsmallest(8, "ret")
    detail = []
    for _, mrow in wm.iterrows():
        mstart = pd.Timestamp(mrow.month + "-01")
        mend = mstart + pd.offsets.MonthEnd(1)
        exiting = [p for p in taken if mstart <= p["exit_time"] <= mend]
        open_at_end = [p for p in taken
                       if p["entry_time"] <= mend < p["exit_time"]]
        detail.append(dict(
            month=mrow.month, ret=float(mrow.ret), equity=float(mrow.equity),
            n_exiting=len(exiting),
            exiting_pnl=float(sum(p["risk_amt"] * p["r_net"] for p in exiting)),
            exiting=[dict(symbol=p["symbol"], dir=int(p["direction"]),
                          r_net=round(float(p["r_net"]), 2),
                          regime=p["regime_trend"], vol=p["regime_vol"])
                     for p in sorted(exiting, key=lambda x: x["r_net"])],
            n_open_at_end=len(open_at_end),
            open_symbols=[p["symbol"] for p in open_at_end]))
    worst[label] = detail
with open(f"{OUT}/worst_months_top1.json", "w") as f:
    json.dump(dict(config=key, worst=worst), f, indent=1)

# ---- replay-visibility check: truncate data at signal bar, regenerate
replay = []
rng = np.random.default_rng(7)
for _, r in top.head(3).iterrows():
    tf, fn = E.STRATEGIES[r.strategy]
    dft = all_trades[f"{r.strategy}|{r.exit}"]
    sample = dft.sample(min(12, len(dft)), random_state=7)
    for tr in sample.itertuples():
        s_full = series[tr.symbol][tf]
        idx = int(np.searchsorted(s_full.t, tr.signal_time.timestamp()))
        assert s_full.t[idx] == int(tr.signal_time.timestamp())
        bias_tf = {"H4": "D1", "H1": "D1", "M15": "H4"}.get(tf)
        bias_src = None
        if bias_tf:
            b = series[tr.symbol][bias_tf]
            cut = np.searchsorted(b.t + E.TF_MIN[bias_tf] * 60,
                                  s_full.t[idx], side="right")
            bias_src = E.Series(tr.symbol, bias_tf, df=b.df.iloc[:cut])
        s_trunc = E.Series(tr.symbol, tf, bias_src=bias_src,
                           df=s_full.df.iloc[:idx + 2])  # +1 bar so signal bar is not last; generators are causal
        sigs = fn(s_trunc)
        match = [x for x in sigs if x[0] == idx and x[1] == tr.direction]
        replay.append(dict(config=f"{r.strategy}|{r.exit}", symbol=tr.symbol,
                           signal_time=str(tr.signal_time),
                           direction=int(tr.direction),
                           reproduced=bool(match)))
pd.DataFrame(replay).to_csv(f"{OUT}/replay_check.csv", index=False)

summary = dict(
    configs_tested=int(len(res)),
    strategies=list(E.STRATEGIES), exits=E.EXITS,
    top12=top[["strategy", "exit"]].values.tolist(),
    replay_checked=len(replay),
    replay_reproduced=int(sum(x["reproduced"] for x in replay)),
    runtime_s=round(time.time() - t0, 1))
with open(f"{OUT}/summary.json", "w") as f:
    json.dump(summary, f, indent=1)
print(json.dumps(summary, indent=1))
print("DONE", round(time.time() - t0, 1), "s")
