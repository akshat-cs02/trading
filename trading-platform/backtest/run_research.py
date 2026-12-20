"""Run all strategy x exit configs across 9 symbols; portfolio monthly sim."""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import SYMBOLS, STRATEGIES, EXITS, Bars, run_config, load

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
os.makedirs(OUT, exist_ok=True)
OOS_START = pd.Timestamp("2021-01-01")


def stats(trades):
    if not trades:
        return dict(n=0, win=np.nan, exp_r=np.nan, pf=np.nan, total_r=0.0)
    r = np.array([t["r"] for t in trades])
    wins, losses = r[r > 0], r[r <= 0]
    pf = wins.sum() / abs(losses.sum()) if len(losses) and losses.sum() != 0 else np.nan
    return dict(n=len(r), win=float((r > 0).mean()), exp_r=float(r.mean()),
                pf=float(pf) if pf == pf else None, total_r=float(r.sum()),
                avg_win=float(wins.mean()) if len(wins) else None,
                avg_loss=float(losses.mean()) if len(losses) else None)


def portfolio_sim(trades, risk_pct=0.01, max_conc=3, kill_switch=None,
                  start=pd.Timestamp("2021-01-01"), end=pd.Timestamp("2026-11-30"),
                  capital=10000.0):
    """Shared-capital sim. Trades entered in window; risk sized on equity at
    entry; P&L realized at exit. Monthly equity marked at month ends using
    realized P&L only (open trades not marked) — stated in report.
    kill_switch: e.g. 0.03 -> skip new entries after month realized <= -3%
    of month-start equity."""
    tr = sorted([t for t in trades if start <= t["entry_time"] <= end],
                key=lambda t: t["entry_time"])
    equity = capital
    open_pos = []  # (exit_time, pnl)
    month_start_eq = {}
    month_realized = {}
    taken, skipped_conc, skipped_kill = 0, 0, 0
    events = []  # (time, equity_after) realized
    for t in tr:
        # realize exits up to this entry
        still = []
        for exit_time, pnl in open_pos:
            if exit_time <= t["entry_time"]:
                equity += pnl
                m = exit_time.to_period("M")
                month_realized[m] = month_realized.get(m, 0.0) + pnl
                events.append((exit_time, equity))
            else:
                still.append((exit_time, pnl))
        open_pos = still
        m_entry = t["entry_time"].to_period("M")
        if m_entry not in month_start_eq:
            month_start_eq[m_entry] = equity
        if kill_switch is not None:
            realized = month_realized.get(m_entry, 0.0)
            if realized <= -kill_switch * month_start_eq[m_entry]:
                skipped_kill += 1
                continue
        if len(open_pos) >= max_conc:
            skipped_conc += 1
            continue
        pnl = risk_pct * equity * t["r"]
        open_pos.append((t["exit_time"], pnl))
        taken += 1
    for exit_time, pnl in sorted(open_pos):
        equity += pnl
        m = exit_time.to_period("M")
        month_realized[m] = month_realized.get(m, 0.0) + pnl
        events.append((exit_time, equity))
    # monthly series over full window
    months = pd.period_range(start.to_period("M"), end.to_period("M"), freq="M")
    eq = capital
    rows = []
    ev = sorted(events)
    ei = 0
    for m in months:
        month_end = m.end_time
        while ei < len(ev) and ev[ei][0] <= month_end:
            eq = ev[ei][1]; ei += 1
        prev = rows[-1]["equity"] if rows else capital
        rows.append(dict(month=str(m), equity=eq,
                         pnl=eq - prev, ret=(eq / prev - 1) if prev else 0.0,
                         active=m in month_realized))
    mdf = pd.DataFrame(rows)
    rets = mdf.ret.values
    peak = np.maximum.accumulate(mdf.equity.values)
    dd = (mdf.equity.values / peak - 1).min() if len(mdf) else np.nan
    active = mdf[mdf.active]
    return dict(
        final_equity=float(equity), total_ret=float(equity / capital - 1),
        months=len(mdf), active_months=int(mdf.active.sum()),
        pos_months_all=float((rets > 0).mean()) if len(rets) else np.nan,
        pos_months_active=float((active.ret > 0).mean()) if len(active) else np.nan,
        median_month_ret=float(np.median(rets)) if len(rets) else np.nan,
        worst_month_ret=float(rets.min()) if len(rets) else np.nan,
        best_month_ret=float(rets.max()) if len(rets) else np.nan,
        max_dd_monthly=float(dd), taken=taken,
        skipped_conc=skipped_conc, skipped_kill=skipped_kill,
        monthly=mdf)


def main():
    cache = {}
    all_trades = {}  # (strategy, exit) -> trades pooled
    per_symbol_rows = []
    for strategy in STRATEGIES:
        for exit_kind in EXITS:
            pooled = []
            for sym in SYMBOLS:
                trades = run_config(sym, strategy, exit_kind, cache)
                pooled.extend(trades)
                is_t = [t for t in trades if t["entry_time"] < OOS_START]
                oos_t = [t for t in trades if t["entry_time"] >= OOS_START]
                si, so = stats(is_t), stats(oos_t)
                per_symbol_rows.append(dict(
                    strategy=strategy, exit_kind=exit_kind, symbol=sym,
                    is_n=si["n"], is_exp_r=si["exp_r"],
                    oos_n=so["n"], oos_win=so["win"], oos_exp_r=so["exp_r"],
                    oos_pf=so["pf"], oos_total_r=so["total_r"]))
            all_trades[(strategy, exit_kind)] = pooled
            print(f"{strategy} {exit_kind}: {len(pooled)} trades", flush=True)

    rows = []
    fold_bounds = [(2011, 2014), (2015, 2018), (2019, 2022), (2023, 2026)]
    for (strategy, exit_kind), trades in all_trades.items():
        is_t = [t for t in trades if t["entry_time"] < OOS_START]
        oos_t = [t for t in trades if t["entry_time"] >= OOS_START]
        si, so = stats(is_t), stats(oos_t)
        folds = []
        for y0, y1 in fold_bounds:
            ft = [t for t in trades if y0 <= t["entry_time"].year <= y1]
            folds.append(stats(ft)["exp_r"] if len(ft) >= 20 else np.nan)
        port = portfolio_sim(trades, risk_pct=0.01, max_conc=3)
        port05 = portfolio_sim(trades, risk_pct=0.005, max_conc=3)
        rows.append(dict(
            strategy=strategy, exit_kind=exit_kind, tf=STRATEGIES[strategy][0],
            is_n=si["n"], is_win=si["win"], is_exp_r=si["exp_r"], is_pf=si["pf"],
            oos_n=so["n"], oos_win=so["win"], oos_exp_r=so["exp_r"],
            oos_pf=so["pf"], oos_total_r=so["total_r"],
            fold1_exp=folds[0], fold2_exp=folds[1], fold3_exp=folds[2],
            fold4_exp=folds[3],
            folds_positive=int(np.nansum([f > 0 for f in folds])),
            port_final_1pct=port["final_equity"], port_ret_1pct=port["total_ret"],
            pos_months_all=port["pos_months_all"],
            pos_months_active=port["pos_months_active"],
            active_months=port["active_months"],
            median_month_ret=port["median_month_ret"],
            worst_month_ret=port["worst_month_ret"],
            max_dd_monthly=port["max_dd_monthly"],
            port_taken=port["taken"],
            port_final_05pct=port05["final_equity"],
            pos_months_active_05=port05["pos_months_active"],
            worst_month_05=port05["worst_month_ret"],
            max_dd_05=port05["max_dd_monthly"]))
    res = pd.DataFrame(rows)
    # robustness score: OOS pos-month rate + expectancy, penalize DD; require n>=50 OOS
    res["robust_score"] = (
        res.pos_months_active.fillna(0) * 2
        + res.oos_exp_r.clip(-0.5, 0.5)
        + res.max_dd_monthly.fillna(-1) * 1.0
        + res.folds_positive * 0.1)
    res.loc[res.oos_n < 50, "robust_score"] -= 10
    res = res.sort_values("robust_score", ascending=False)
    res.to_csv(f"{OUT}/config_results.csv", index=False)
    pd.DataFrame(per_symbol_rows).to_csv(f"{OUT}/per_symbol_results.csv", index=False)

    # save trades for top 10 configs + monthly tables
    top = res.head(10)
    monthly_all = {}
    for _, r in top.iterrows():
        trades = all_trades[(r.strategy, r.exit_kind)]
        tdf = pd.DataFrame([{k: v for k, v in t.items() if not k.startswith("_")}
                            for t in trades])
        tdf.to_csv(f"{OUT}/trades_{r.strategy}_{r.exit_kind}.csv", index=False)
        for label, kw in [("1pct", dict(risk_pct=0.01)),
                          ("05pct", dict(risk_pct=0.005)),
                          ("1pct_kill3", dict(risk_pct=0.01, kill_switch=0.03)),
                          ("1pct_conc5", dict(risk_pct=0.01, max_conc=5))]:
            p = portfolio_sim(trades, **kw)
            monthly_all[f"{r.strategy}|{r.exit_kind}|{label}"] = p["monthly"]
            p["monthly"].to_csv(
                f"{OUT}/monthly_{r.strategy}_{r.exit_kind}_{label}.csv", index=False)
    # variant comparison for top 10
    var_rows = []
    for _, r in top.iterrows():
        trades = all_trades[(r.strategy, r.exit_kind)]
        for label, kw in [("1pct_conc3", dict(risk_pct=0.01)),
                          ("05pct_conc3", dict(risk_pct=0.005)),
                          ("1pct_kill3", dict(risk_pct=0.01, kill_switch=0.03)),
                          ("1pct_conc5", dict(risk_pct=0.01, max_conc=5)),
                          ("1pct_unlimited", dict(risk_pct=0.01, max_conc=99))]:
            p = portfolio_sim(trades, **kw)
            var_rows.append(dict(strategy=r.strategy, exit_kind=r.exit_kind,
                                 variant=label, final=p["final_equity"],
                                 pos_active=p["pos_months_active"],
                                 pos_all=p["pos_months_all"],
                                 worst_month=p["worst_month_ret"],
                                 max_dd=p["max_dd_monthly"], taken=p["taken"],
                                 skipped_kill=p["skipped_kill"]))
    pd.DataFrame(var_rows).to_csv(f"{OUT}/portfolio_variants_top10.csv", index=False)

    # buy-and-hold comparison OOS window
    bh_rows = []
    for sym in SYMBOLS:
        d1 = load(sym, "D1")
        d1 = d1[(d1.time >= "2021-01-01") & (d1.time <= "2026-11-30")]
        if len(d1) < 10:
            continue
        ret = d1.close.iloc[-1] / d1.close.iloc[0] - 1
        monthly = d1.set_index("time").close.resample("M").last().pct_change().dropna()
        bh_rows.append(dict(symbol=sym, bh_ret_oos=float(ret),
                            bh_pos_months=float((monthly > 0).mean()),
                            bh_worst_month=float(monthly.min()),
                            start=str(d1.time.iloc[0].date()),
                            end=str(d1.time.iloc[-1].date())))
    pd.DataFrame(bh_rows).to_csv(f"{OUT}/buy_hold_oos.csv", index=False)

    pd.set_option("display.width", 250)
    cols = ["strategy", "exit_kind", "oos_n", "oos_win", "oos_exp_r", "oos_pf",
            "is_exp_r", "folds_positive", "pos_months_active", "pos_months_all",
            "median_month_ret", "worst_month_ret", "max_dd_monthly",
            "port_final_1pct", "robust_score"]
    print("\nTOP 20 by robust score:\n", res[cols].head(20).to_string(index=False))
    print("\nBOTTOM 10:\n", res[cols].tail(10).to_string(index=False))
    print("\nBuy-hold OOS:\n", pd.DataFrame(bh_rows).to_string(index=False))
    print("\nMedian OOS exp_r all configs:", res.oos_exp_r.median(),
          "| share OOS exp>0:", (res.oos_exp_r > 0).mean(),
          "| share IS&OOS exp>0:", ((res.is_exp_r > 0) & (res.oos_exp_r > 0)).mean())


if __name__ == "__main__":
    main()
