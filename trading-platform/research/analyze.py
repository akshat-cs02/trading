"""Second-stage analysis on results/: outliers, asset-class split,
long-only vs long/short, no-crypto portfolio, ensemble, monthly
distribution, family/exit/TF summaries, replay-visibility check."""
import json, os
import numpy as np
import pandas as pd
import engine as E

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
res = pd.read_csv(f"{OUT}/config_results.csv")
top = res.head(12)

# family / exit / tf summaries
for col, name in [("strategy", "family_summary"), ("exit", "exit_summary"),
                  ("tf", "tf_summary")]:
    g = res.groupby(col).agg(
        configs=("oos_exp_r", "size"), median_is_exp=("is_exp_r", "median"),
        median_oos_exp=("oos_exp_r", "median"),
        oos_pos_share=("oos_exp_r", lambda x: (x > 0).mean()),
        best_robust=("robust_score", "max")).sort_values(
            "median_oos_exp", ascending=False)
    g.to_csv(f"{OUT}/{name}.csv")

# d1 closes for portfolio MTM
d1_close = {}
for sym in E.SYMS:
    d = E.load_canonical(sym, "D1")
    d1_close[sym] = (d.datetime_utc.values.astype("datetime64[s]").astype(np.int64),
                     d.close.values.astype(float))

rows = []
for _, r in top.iterrows():
    slug = f"{r.strategy}__{r.exit}"
    df = pd.read_csv(f"{OUT}/trades_{slug}.csv", parse_dates=[
        "signal_time", "entry_time", "exit_time"])
    oos = df[df.entry_time >= "2021-01-01"].sort_values("r_net", ascending=False)
    is_ = df[df.entry_time < "2021-01-01"].sort_values("r_net", ascending=False)
    def ex_top(d, k):
        return float(d.r_net.iloc[k:].mean()) if len(d) > k else np.nan
    rec = dict(config=f"{r.strategy}|{r.exit}",
               oos_max_r=float(oos.r_net.iloc[0]),
               oos_top5_share=float(oos.r_net.iloc[:5].sum() / oos.r_net.sum())
               if oos.r_net.sum() > 0 else np.nan,
               oos_exp_ex_top1=ex_top(oos, 1), oos_exp_ex_top5=ex_top(oos, 5),
               is_exp_ex_top5=ex_top(is_, 5),
               oos_median_r=float(oos.r_net.median()))
    for cls, syms in [("forex", E.SYMS[:5]), ("gold", ["XAUUSD"]),
                      ("crypto", ["BTC", "ETH", "SOL"])]:
        for lab, d in [("is", is_), ("oos", oos)]:
            sub = d[d.symbol.isin(syms)]
            rec[f"{cls}_{lab}_n"] = len(sub)
            rec[f"{cls}_{lab}_exp"] = float(sub.r_net.mean()) if len(sub) else np.nan
    # portfolios: long-only, no-crypto, forex+gold only
    for lab, sub in [("long_only", df[df.direction == 1]),
                     ("no_crypto", df[~df.symbol.isin(E.CRYPTO)]),
                     ("crypto_only", df[df.symbol.isin(E.CRYPTO)])]:
        for per, (a, b) in [("oos", ("2021-01-01", "2026-12-01")),
                            ("is", ("2015-01-01", "2021-01-01"))]:
            s, _, _ = E.portfolio(sub, a, b, d1_close, risk_pct=0.01)
            rec[f"{lab}_{per}_final"] = s["final"]
            rec[f"{lab}_{per}_pos_months"] = s["pos_months_all"]
            rec[f"{lab}_{per}_worst"] = s["worst_month"]
    # monthly distribution (base 1%)
    mon = pd.read_csv(f"{OUT}/monthly_{slug}_oos_1pct.csv")
    rec.update(month_q10=float(mon.ret.quantile(0.1)),
               month_q25=float(mon.ret.quantile(0.25)),
               month_q75=float(mon.ret.quantile(0.75)),
               month_q90=float(mon.ret.quantile(0.9)),
               month_std=float(mon.ret.std()))
    rows.append(rec)
pd.DataFrame(rows).to_csv(f"{OUT}/top12_diagnostics.csv", index=False)
print(pd.DataFrame(rows).round(3).to_string(index=False))

# ensemble: donchian20_d1 swing + donchian20_w1 fixed_3r (post-hoc, flagged)
parts = []
for slug in ("donchian20_d1__swing_trail", "donchian20_w1__fixed_3r",
             "ma_pullback_d1__swing_trail"):
    parts.append(pd.read_csv(f"{OUT}/trades_{slug}.csv", parse_dates=[
        "signal_time", "entry_time", "exit_time"]))
ens_rows = []
for lab, combo in [("d1swing+w1fixed3", parts[:2]),
                   ("d1swing+w1fixed3+mapull", parts)]:
    df = pd.concat(combo)
    for per, (a, b) in [("oos", ("2021-01-01", "2026-12-01")),
                        ("is", ("2015-01-01", "2021-01-01"))]:
        for risk in (0.005, 0.01):
            s, mon, _ = E.portfolio(df, a, b, d1_close, risk_pct=risk)
            ens_rows.append(dict(ensemble=lab, period=per, risk_pct=risk, **s))
            if per == "oos" and risk == 0.01:
                mon.to_csv(f"{OUT}/monthly_ensemble_{lab}_oos_1pct.csv",
                           index=False)
pd.DataFrame(ens_rows).to_csv(f"{OUT}/ensemble.csv", index=False)
print(pd.DataFrame(ens_rows).round(3).to_string(index=False))

# replay-visibility: truncate at signal bar (+1 so it is not last), regen
replay = []
for _, r in top.head(3).iterrows():
    tf, fn = E.STRATEGIES[r.strategy]
    df = pd.read_csv(f"{OUT}/trades_{r.strategy}__{r.exit}.csv",
                     parse_dates=["signal_time", "entry_time", "exit_time"])
    for tr in df.sample(min(12, len(df)), random_state=7).itertuples():
        s_full = E.Series(tr.symbol, tf)
        idx = int(np.searchsorted(s_full.t, tr.signal_time.timestamp()))
        assert s_full.t[idx] == int(tr.signal_time.timestamp())
        s_trunc = E.Series(tr.symbol, tf, df=s_full.df.iloc[:idx + 2])
        sigs = fn(s_trunc)
        match = [x for x in sigs if x[0] == idx and x[1] == tr.direction]
        replay.append(dict(config=f"{r.strategy}|{r.exit}", symbol=tr.symbol,
                           signal_time=str(tr.signal_time),
                           direction=int(tr.direction),
                           reproduced=bool(match)))
pd.DataFrame(replay).to_csv(f"{OUT}/replay_check.csv", index=False)
print("replay", sum(x["reproduced"] for x in replay), "/", len(replay))
with open(f"{OUT}/summary.json") as f:
    summ = json.load(f)
summ["replay_checked"] = len(replay)
summ["replay_reproduced"] = int(sum(x["reproduced"] for x in replay))
with open(f"{OUT}/summary.json", "w") as f:
    json.dump(summ, f, indent=1)
