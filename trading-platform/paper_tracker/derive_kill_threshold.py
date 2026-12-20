#!/usr/bin/env python3
"""Derive the pre-registered kill threshold (OOS 10th-percentile month).

No combined monthly file for donchian20_w1 fixed_3r + donchian20_d1
atr_trail exists in ../research/results/ (the ensemble files there are
d1 swing_trail + w1 fixed_3r, a different pair), and the per-strategy
monthly files are 1% risk, not the tracker's 0.5%. So the combined
series is reconstructed here from the two trade files
(trades_donchian20_w1__fixed_3r.csv, trades_donchian20_d1__atr_trail.csv)
using engine.portfolio's accounting (shared 10,000, fresh 2021-01-01,
entries 2021-01..2026-11, max 5 concurrent, one per symbol, 5%
open-risk cap, month-end MTM at D1 close, costs already in r_net) with
the tracker's explicit entry tie-break (entry_time, then W1 before D1,
then symbol A-Z) instead of engine.portfolio's unspecified tie order.
Writes combined_oos_monthly_reconstructed.csv and prints the q10.
Per-strategy 1%-risk q10 values from the existing monthly files are
printed for context. Read-only on research/results/.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
TP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TP, "research"))
import engine as E  # noqa: E402

RES = os.path.join(TP, "research", "results")


def portfolio_explicit(trades, d1_close, risk_pct=0.005):
    start, end = pd.Timestamp("2021-01-01"), pd.Timestamp("2026-12-01")
    df = trades[(trades.entry_time >= start) &
                (trades.entry_time < end)].copy()
    df = df.sort_values(["entry_time", "prio", "symbol"], kind="stable")
    equity, open_pos, taken = 10000.0, [], []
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
        if sum(p["risk_amt"] for p in open_pos) + risk_amt \
                > 0.05 * equity + 1e-9:
            continue
        p = dict(symbol=tr.symbol, direction=tr.direction,
                 entry_time=tr.entry_time, exit_time=tr.exit_time,
                 entry=tr.entry, risk_dist=tr.risk_dist,
                 cost_r=tr.cost_r, r_net=tr.r_net, risk_amt=risk_amt)
        open_pos.append(p)
        taken.append(p)
    mes = pd.date_range(start, end - pd.Timedelta(days=1), freq="M")
    eq_curve = []
    for me in mes:
        eq = 10000.0 + sum(p["risk_amt"] * p["r_net"] for p in taken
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
    rets = np.diff(np.concatenate([[10000.0], eq_curve])) / \
        np.concatenate([[10000.0], eq_curve[:-1]])
    monthly = pd.DataFrame(dict(
        month=[str(m.date())[:7] for m in mes], equity=eq_curve, ret=rets))
    return monthly, taken


def main():
    d1_close = {}
    for sym in E.SYMS:
        s = E.Series(sym, "D1")
        d1_close[sym] = (s.t, s.c)
    w = pd.read_csv(os.path.join(
        RES, "trades_donchian20_w1__fixed_3r.csv"),
        parse_dates=["signal_time", "entry_time", "exit_time"])
    w["prio"] = 0
    d = pd.read_csv(os.path.join(
        RES, "trades_donchian20_d1__atr_trail.csv"),
        parse_dates=["signal_time", "entry_time", "exit_time"])
    d["prio"] = 1
    monthly, taken = portfolio_explicit(
        pd.concat([w, d], ignore_index=True), d1_close, risk_pct=0.005)
    out = os.path.join(HERE, "combined_oos_monthly_reconstructed.csv")
    monthly.to_csv(out, index=False)
    q10 = float(monthly.ret.quantile(0.1))
    print(f"combined 0.5% OOS 2021-01..2026-11: months={len(monthly)} "
          f"taken={len(taken)} final={monthly.equity.iloc[-1]:.2f} "
          f"pos_months={(monthly.ret > 0).mean():.3f} "
          f"median={monthly.ret.median():.4%} "
          f"worst={monthly.ret.min():.4%} q10={q10:.6%}")
    print(f"wrote {out}")
    for f in ("monthly_donchian20_w1__fixed_3r_oos_1pct.csv",
              "monthly_donchian20_d1__atr_trail_oos_1pct.csv"):
        m = pd.read_csv(os.path.join(RES, f))
        print(f"context {f}: months={len(m)} q10={m.ret.quantile(0.1):.4%} "
              f"(1% risk, single strategy)")


if __name__ == "__main__":
    main()
