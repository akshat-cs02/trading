#!/usr/bin/env python3
"""Monte Carlo / bootstrap for the paper-tracker pair.

donchian20_w1 fixed_3r + donchian20_d1 atr_trail, shared 10,000,
0.5% risk/trade. Monthly returns: combined_is_monthly.csv (2015-01..
2020-12, 72m) and combined_oos_monthly.csv (2021-01..2026-11, 71m),
reconstructed by reconstruct_monthly.py with paper-tracker accounting
(OOS verified byte-exact vs paper_tracker copy). Charges: swap/funding
NOT calculated (user instruction); spread/slippage cost already in
r_net from the research engine is kept as-is.

Methods: iid resampling and circular block bootstrap (block 3/6/12
months) of monthly returns, 100,000 paths x 24 months per
sample x method, seed fixed. Kill criterion 1: 3 consecutive months
each below -2.0874% (pre-registered OOS q10). Trade-R bootstrap:
ordinary + Bayesian (Dirichlet-weighted) bootstrap of taken-trade
r_net, plus P(mean of 30 resampled trades < 0) for kill criterion 2.

Demo/paper research only. Resampling replays the historical return
distribution; it cannot create unseen regimes and inherits selection
inflation from the 182-config screen that chose this pair.
"""
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
INP = os.path.join(HERE, "inputs")
SEED = 20261213
N_PATHS = 100_000
HORIZON = 24
KILL_RET = -0.020874  # -2.0874%, paper_tracker/README.md
START_EQ = 10_000.0
PCTS = [5, 25, 50, 75, 95]


def load_monthly():
    is_m = pd.read_csv(os.path.join(HERE, "combined_is_monthly.csv"))
    oos_m = pd.read_csv(os.path.join(HERE, "combined_oos_monthly.csv"))
    return is_m, oos_m


def sample_stats(name, rets):
    r = np.asarray(rets, float)
    return dict(
        sample=name, n_months=len(r),
        mean_pct=100 * r.mean(), median_pct=100 * np.median(r),
        sd_pct=100 * r.std(ddof=1),
        pos_share=float((r > 0).mean()),
        worst_pct=100 * r.min(), best_pct=100 * r.max(),
        q10_pct=100 * np.quantile(r, 0.10),
        share_below_kill=float((r < KILL_RET).mean()),
        lag1_autocorr=float(np.corrcoef(r[:-1], r[1:])[0, 1]),
        lag2_autocorr=float(np.corrcoef(r[:-2], r[2:])[0, 1]),
        lag3_autocorr=float(np.corrcoef(r[:-3], r[3:])[0, 1]),
        hist_3consec_below_kill=bool(np.any(
            (r[:-2] < KILL_RET) & (r[1:-1] < KILL_RET) & (r[2:] < KILL_RET))),
        n_below_kill=int((r < KILL_RET).sum()),
        adjacent_below_kill_pairs=int(
            ((r[:-1] < KILL_RET) & (r[1:] < KILL_RET)).sum()),
        p_below_given_prev_below=float(
            (r[1:] < KILL_RET)[r[:-1] < KILL_RET].mean())
        if (r[:-1] < KILL_RET).any() else np.nan,
        p_below_given_prev_not=float(
            (r[1:] < KILL_RET)[~(r[:-1] < KILL_RET)].mean()),
        growth_10000=float(START_EQ * np.prod(1 + r)),
    )


def draw_paths(rng, rets, method, n_paths=N_PATHS, horizon=HORIZON):
    n = len(rets)
    if method == "iid":
        idx = rng.integers(0, n, size=(n_paths, horizon))
    else:
        block = int(method.replace("block", ""))
        n_blocks = int(np.ceil(horizon / block))
        starts = rng.integers(0, n, size=(n_paths, n_blocks))
        idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % n
        idx = idx.reshape(n_paths, n_blocks * block)[:, :horizon]
    return rets[idx]


def path_metrics(paths, horizon):
    """paths: (n_paths, >=horizon) monthly returns."""
    p = paths[:, :horizon]
    eq = START_EQ * np.cumprod(1 + p, axis=1)
    final = eq[:, -1]
    eq_full = np.concatenate(
        [np.full((len(p), 1), START_EQ), eq], axis=1)
    peak = np.maximum.accumulate(eq_full, axis=1)
    maxdd = (eq_full / peak - 1).min(axis=1)
    below = p < KILL_RET
    kill = (below[:, :-2] & below[:, 1:-1] & below[:, 2:]).any(axis=1) \
        if horizon >= 3 else np.zeros(len(p), bool)
    out = dict(
        horizon_m=horizon,
        p_pos_month=float((p > 0).mean()),
        mean_pos_months=float((p > 0).sum(axis=1).mean()),
        p_majority_pos_months=float(((p > 0).sum(axis=1) > horizon / 2).mean()),
        p_all_pos_months=float(((p > 0).all(axis=1)).mean()),
        p_kill_3consec=float(kill.mean()),
        mean_equity=float(final.mean()),
        p_below_start=float((final < START_EQ).mean()),
        p_dd_below_5pct=float((maxdd < -0.05).mean()),
        p_dd_below_10pct=float((maxdd < -0.10).mean()),
        mean_maxdd_pct=float(100 * maxdd.mean()),
    )
    for q in PCTS:
        out[f"equity_p{q}"] = float(np.quantile(final, q / 100))
        out[f"maxdd_p{q}_pct"] = float(100 * np.quantile(maxdd, q / 100))
    return out


def worst_decile(paths, horizon):
    p = paths[:, :horizon]
    final = START_EQ * np.prod(1 + p, axis=1)
    cutoff = np.quantile(final, 0.10)
    sel = final <= cutoff
    q = p[sel]
    eq_full = np.concatenate(
        [np.full((sel.sum(), 1), START_EQ),
         START_EQ * np.cumprod(1 + q, axis=1)], axis=1)
    maxdd = (eq_full / np.maximum.accumulate(eq_full, axis=1) - 1).min(axis=1)
    below = q < KILL_RET
    kill = (below[:, :-2] & below[:, 1:-1] & below[:, 2:]).any(axis=1)
    return dict(
        horizon_m=horizon, decile_cutoff_equity=float(cutoff),
        median_equity=float(np.median(final[sel])),
        p5_equity=float(np.quantile(final[sel], 0.05)),
        min_equity=float(final[sel].min()),
        median_monthly_ret_pct=float(100 * np.median(q.mean(axis=1))),
        median_pos_share=float(np.median((q > 0).mean(axis=1))),
        median_worst_month_pct=float(100 * np.median(q.min(axis=1))),
        median_n_months_below_kill=float(np.median(below.sum(axis=1))),
        p_kill_3consec_in_decile=float(kill.mean()),
        median_maxdd_pct=float(100 * np.median(maxdd)),
    )


def trade_bootstrap(rng, name, r, n_boot=50_000):
    r = np.asarray(r, float)
    n = len(r)
    idx = rng.integers(0, n, size=(n_boot, n))
    means = r[idx].mean(axis=1)
    # Bayesian bootstrap: Dirichlet(1..1) weights -> posterior of mean
    # under a noninformative prior (approx; ignores dependence).
    w = rng.dirichlet(np.ones(n), size=20_000)
    bb_means = w @ r
    idx30 = rng.integers(0, n, size=(n_boot, 30))
    means30 = r[idx30].mean(axis=1)
    # kill criterion 2 if checked after every close from trade 30 on:
    # P(cumulative mean ever < 0 at some n in [30, N])
    seq = r[rng.integers(0, n, size=(n_boot, 200))]
    cum_mean = np.cumsum(seq, axis=1) / np.arange(1, 201)
    ever = {f"p_mean_ever_below_0_30_to_{N}":
            float((cum_mean[:, 29:N] < 0).any(axis=1).mean())
            for N in (60, 100, 200)}
    return dict(
        sample=name, n_trades=n, mean_r=float(r.mean()),
        median_r=float(np.median(r)), sd_r=float(r.std(ddof=1)),
        win_share=float((r > 0).mean()),
        se_r=float(r.std(ddof=1) / np.sqrt(n)),
        boot_mean_p2_5=float(np.quantile(means, 0.025)),
        boot_mean_p5=float(np.quantile(means, 0.05)),
        boot_mean_p95=float(np.quantile(means, 0.95)),
        boot_mean_p97_5=float(np.quantile(means, 0.975)),
        p_boot_mean_le_0=float((means <= 0).mean()),
        p_bayes_mean_le_0=float((bb_means <= 0).mean()),
        p_mean30_below_0=float((means30 < 0).mean()),
        mean30_p5=float(np.quantile(means30, 0.05)),
        mean30_p50=float(np.quantile(means30, 0.50)),
        mean30_p95=float(np.quantile(means30, 0.95)),
        **ever,
    )


def trade_rate(rng):
    rows = []
    for name, start in [("is", "2015-01-01"), ("oos", "2021-01-01")]:
        t = pd.read_csv(os.path.join(HERE, f"taken_trades_{name}.csv"),
                        parse_dates=["entry_time", "exit_time"])
        months = 72 if name == "is" else 71
        exits_in = t[t.exit_time < pd.Timestamp(start) +
                     pd.DateOffset(months=months)]
        exits_sorted = np.sort(t.exit_time.values)
        d30 = (exits_sorted[29] - np.datetime64(start)) \
            / np.timedelta64(1, "D")
        hold_days = (t.exit_time - t.entry_time).dt.days
        # monthly exit counts (calendar months in window) -> bootstrap
        # months to accumulate 30 exits, steady-state (no start-flat lag)
        per = exits_in.exit_time.dt.to_period("M").value_counts()
        idx = pd.period_range(start, periods=months, freq="M")
        counts = per.reindex(idx, fill_value=0).values.astype(float)
        draws = rng.choice(counts, size=(50_000, 36))
        cum = np.cumsum(draws, axis=1)
        m30 = (cum < 30).sum(axis=1) + 1
        rows.append(dict(
            sample=name, months=months, taken=len(t),
            taken_w1=int((t.tf == "W1").sum()),
            taken_d1=int((t.tf == "D1").sum()),
            entries_per_month=len(t) / months,
            exits_in_window=len(exits_in),
            exits_per_month=len(exits_in) / months,
            median_hold_days=float(hold_days.median()),
            mean_hold_days=float(hold_days.mean()),
            hist_days_to_30th_exit=float(d30),
            hist_months_to_30th_exit=float(d30) / 30.4375,
            expected_months_30_exits_steady=30 / (len(exits_in) / months),
            boot_months30_p10=float(np.quantile(m30, 0.10)),
            boot_months30_p50=float(np.quantile(m30, 0.50)),
            boot_months30_p90=float(np.quantile(m30, 0.90)),
        ))
    return rows


def main():
    rng = np.random.default_rng(SEED)
    is_m, oos_m = load_monthly()
    samples = {
        "oos": oos_m.ret.values.astype(float),
        "is": is_m.ret.values.astype(float),
        "pooled_is_oos": np.concatenate(
            [is_m.ret.values, oos_m.ret.values]).astype(float),
    }
    stats = pd.DataFrame([sample_stats(k, v) for k, v in samples.items()])
    stats.to_csv(os.path.join(HERE, "monthly_sample_stats.csv"), index=False)
    print(stats.to_string(index=False))

    # zero-mean stress: OOS months demeaned (edge = 0, same shape/vol)
    samples["oos_zero_mean"] = samples["oos"] - samples["oos"].mean()
    samples["pooled_zero_mean"] = (samples["pooled_is_oos"]
                                   - samples["pooled_is_oos"].mean())
    mc_rows, wd_rows = [], []
    for sname, methods in [("oos", ["iid", "block3", "block6", "block12"]),
                           ("pooled_is_oos",
                            ["iid", "block3", "block6", "block12"]),
                           ("oos_zero_mean", ["iid"]),
                           ("pooled_zero_mean", ["iid"])]:
        for method in methods:
            paths = draw_paths(rng, samples[sname], method)
            for horizon in [6, 12, 24]:
                mc_rows.append(dict(sample=sname, method=method,
                                    n_paths=N_PATHS,
                                    **path_metrics(paths, horizon)))
            for horizon in [6, 12]:
                wd_rows.append(dict(sample=sname, method=method,
                                    **worst_decile(paths, horizon)))
            print(f"done {sname} {method}")
    mc = pd.DataFrame(mc_rows)
    mc.to_csv(os.path.join(HERE, "mc_summary.csv"), index=False)
    wd = pd.DataFrame(wd_rows)
    wd.to_csv(os.path.join(HERE, "worst_decile.csv"), index=False)
    pd.set_option("display.width", 250)
    print(mc.round(4).to_string(index=False))
    print(wd.round(4).to_string(index=False))

    # trade-R bootstrap
    taken_is = pd.read_csv(os.path.join(HERE, "taken_trades_is.csv"))
    taken_oos = pd.read_csv(os.path.join(HERE, "taken_trades_oos.csv"))
    w = pd.read_csv(os.path.join(INP, "trades_donchian20_w1__fixed_3r.csv"),
                    parse_dates=["entry_time"])
    d = pd.read_csv(os.path.join(INP, "trades_donchian20_d1__atr_trail.csv"),
                    parse_dates=["entry_time"])
    oos_mask_w = (w.entry_time >= "2021-01-01") & (w.entry_time < "2026-12-01")
    oos_mask_d = (d.entry_time >= "2021-01-01") & (d.entry_time < "2026-12-01")
    tb = pd.DataFrame([
        trade_bootstrap(rng, "taken_oos", taken_oos.r_net),
        trade_bootstrap(rng, "taken_is", taken_is.r_net),
        trade_bootstrap(rng, "taken_pooled",
                        pd.concat([taken_is.r_net, taken_oos.r_net])),
        trade_bootstrap(rng, "taken_oos_w1",
                        taken_oos[taken_oos.tf == "W1"].r_net),
        trade_bootstrap(rng, "taken_oos_d1",
                        taken_oos[taken_oos.tf == "D1"].r_net),
        trade_bootstrap(rng, "all_signals_oos",
                        pd.concat([w[oos_mask_w].r_net, d[oos_mask_d].r_net])),
        trade_bootstrap(rng, "all_signals_oos_w1", w[oos_mask_w].r_net),
        trade_bootstrap(rng, "all_signals_oos_d1", d[oos_mask_d].r_net),
    ])
    tb.to_csv(os.path.join(HERE, "trade_bootstrap.csv"), index=False)
    print(tb.round(4).to_string(index=False))

    tr = pd.DataFrame(trade_rate(rng))
    tr.to_csv(os.path.join(HERE, "trade_rate.csv"), index=False)
    print(tr.round(3).to_string(index=False))

    meta = dict(seed=SEED, n_paths=N_PATHS, horizon=HORIZON,
                kill_ret=KILL_RET, start_equity=START_EQ)
    with open(os.path.join(HERE, "mc_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)


if __name__ == "__main__":
    main()
