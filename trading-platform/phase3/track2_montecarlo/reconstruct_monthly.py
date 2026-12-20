#!/usr/bin/env python3
"""Reconstruct combined tracker-pair monthly returns IS + OOS, 0.5% risk.

Same accounting as paper_tracker/derive_kill_threshold.py (copied to
inputs/): shared 10,000 fresh at period start, max 5 concurrent, one
position/symbol, 5% open-risk cap, entry tie-break W1 before D1 then
symbol A-Z, month-end MTM at D1 close, costs already in r_net
(swap/funding NOT calculated, per user instruction).

Trade lists are the frozen copies in inputs/. D1 month-end closes are
snapshotted once from research/engine.py load_canonical (read-only)
into inputs/month_end_d1_closes.csv so the Monte Carlo itself only
reads this directory. OOS output is verified against the copied
paper_tracker combined_oos_monthly_reconstructed.csv.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
INP = os.path.join(HERE, "inputs")
TP = os.path.dirname(os.path.dirname(HERE))
SYMS = ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD", "XAUUSD",
        "BTC", "ETH", "SOL"]


def snapshot_month_end_closes():
    path = os.path.join(INP, "month_end_d1_closes.csv")
    if os.path.exists(path):
        return pd.read_csv(path, parse_dates=["month_end"])
    sys.path.insert(0, os.path.join(TP, "research"))
    import engine as E  # read-only canonical loader
    mes = pd.date_range("2015-01-01", "2026-11-30", freq="M")
    rows = []
    for sym in SYMS:
        s = E.Series(sym, "D1")
        for me in mes:
            pos = np.searchsorted(s.t, me.timestamp(), side="right") - 1
            rows.append(dict(month_end=me, symbol=sym,
                             close=float(s.c[max(pos, 0)])))
    df = pd.DataFrame(rows)
    df.to_csv(path, index=False)
    print(f"wrote {path} ({len(df)} rows)")
    return df


def portfolio(trades, closes, start, end, risk_pct=0.005):
    """closes: dict (month_end Timestamp, symbol) -> D1 close."""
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
        p = dict(symbol=tr.symbol, tf=tr.tf, direction=tr.direction,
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
                px = closes[(me, p["symbol"])]
                eq += p["risk_amt"] * (
                    p["direction"] * (px - p["entry"]) / p["risk_dist"]
                    - p["cost_r"])
        eq_curve.append(eq)
    eq_curve = np.array(eq_curve)
    rets = np.diff(np.concatenate([[10000.0], eq_curve])) / \
        np.concatenate([[10000.0], eq_curve[:-1]])
    monthly = pd.DataFrame(dict(
        month=[str(m.date())[:7] for m in mes], equity=eq_curve, ret=rets))
    return monthly, pd.DataFrame(taken)


def main():
    closes_df = snapshot_month_end_closes()
    closes = {(r.month_end, r.symbol): r.close
              for r in closes_df.itertuples()}
    w = pd.read_csv(os.path.join(INP, "trades_donchian20_w1__fixed_3r.csv"),
                    parse_dates=["signal_time", "entry_time", "exit_time"])
    w["prio"] = 0
    d = pd.read_csv(os.path.join(INP, "trades_donchian20_d1__atr_trail.csv"),
                    parse_dates=["signal_time", "entry_time", "exit_time"])
    d["prio"] = 1
    trades = pd.concat([w, d], ignore_index=True)

    for name, start, end in [
            ("is", pd.Timestamp("2015-01-01"), pd.Timestamp("2021-01-01")),
            ("oos", pd.Timestamp("2021-01-01"), pd.Timestamp("2026-12-01"))]:
        monthly, taken = portfolio(trades, closes, start, end)
        monthly.to_csv(os.path.join(HERE, f"combined_{name}_monthly.csv"),
                       index=False)
        taken.to_csv(os.path.join(HERE, f"taken_trades_{name}.csv"),
                     index=False)
        print(f"{name}: months={len(monthly)} taken={len(taken)} "
              f"final={monthly.equity.iloc[-1]:.2f} "
              f"pos={(monthly.ret > 0).mean():.3f} "
              f"median={monthly.ret.median():.4%} "
              f"mean={monthly.ret.mean():.4%} sd={monthly.ret.std():.4%} "
              f"worst={monthly.ret.min():.4%} best={monthly.ret.max():.4%} "
              f"q10={monthly.ret.quantile(0.1):.6%} "
              f"taken_expR={taken.r_net.mean():.4f} "
              f"taken_win={(taken.r_net > 0).mean():.3f}")

    # verify OOS against copied paper_tracker file
    ref = pd.read_csv(os.path.join(
        INP, "combined_oos_monthly_reconstructed.csv"))
    mine = pd.read_csv(os.path.join(HERE, "combined_oos_monthly.csv"))
    assert (ref.month == mine.month).all()
    print(f"OOS verify vs paper_tracker copy: max|dEquity|="
          f"{(ref.equity - mine.equity).abs().max():.3e} "
          f"max|dRet|={(ref.ret - mine.ret).abs().max():.3e}")


if __name__ == "__main__":
    main()
