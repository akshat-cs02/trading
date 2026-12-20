#!/usr/bin/env python3
"""Paper-trading tracker (demo/paper only, no real money, no live run).

Strategies (exactly as coded in ../research/engine.py):
  - donchian20_w1 fixed_3r : W1 close first-crosses prior-20-bar high/low,
    stop 1.5xATR14(signal bar), take-profit 3R, entry next bar open.
  - donchian20_d1 atr_trail: D1 same signal, initial stop 1.5xATR14,
    then trail 2.5xATR(signal) behind the extreme, updated at bar close,
    effective next bar; no fixed TP; entry next bar open.
Long and short as coded. RR >= 1 always (3R fixed / uncapped trail,
never a small target with a big stop).

Shared paper capital 10,000, 0.5% risk/trade (of realized equity at
entry), max 5 concurrent positions, one position per symbol across both
strategies. Tie-break for entries on the same date: W1 strategy first,
then D1, then symbol A-Z. Entries are taken at the open before that
date's exits are processed, so a position exiting intraday still blocks
a same-symbol entry at that open.

Starts FRESH 2026-12-11: only signals on bars dated >= 2026-12-11 are
eligible. Backtest positions / timeout closes at data end
(2026-12-04 W1, 2026-12-09 D1 canonical) are NOT inherited. Earlier
signals still count for the engine cooldown (W1 2 bars, D1 5 bars,
per direction), exactly as engine.sig_donchian dedupes them.

Costs as in engine.cost_frac, deducted in R: forex 0.02% round-trip
(W1/D1), gold (XAUUSD spot only, never GC=F) +0.01pp, crypto 0.20%.
Swap/funding NOT calculated (user instruction 2026-12-11); this makes
long holds look better than a real account would.

Data: canonical series via research/engine.load_canonical (primary +
../data/*_refresh_2026-12-10.csv, XAUUSD hole patch) merged keep-last
with own refresh copies in ./data/{SYM}_D1_paper_refresh.csv.
W1 bars after the canonical tail are derived from merged D1 by the
W-FRI aggregation that reproduces canonical W1 exactly over the last
52 weeks for all 9 symbols (checked 2026-12-11); a derived week is
used only once its Friday D1 bar is present (complete bars only).

Operational deviations from the backtest engine (all conservative /
realistic, stated in README): W1 positions are monitored on D1 bars
for stop/TP touches (engine checked W1 bars and resolved ambiguous
bars on the D1 path); a D1 bar touching both stop and TP exits at the
stop (SL-first, no lower-TF data in the tracker); gaps fill at the
D1 open. D1 atr_trail management is bar-for-bar as in the engine.

The tracker is a deterministic replay from the start date over all
available data: rerunning with unchanged data rewrites byte-identical
state.json / trades.csv / monthly.csv / signals_log.csv /
CURRENT_SIGNALS.md (no run timestamps are stored).

Usage:
  python3 paper_tracker.py              # update state files
  python3 paper_tracker.py --dry-run    # compute + print, write nothing
  python3 paper_tracker.py --refresh    # fetch new complete D1 bars into
                                        # ./data/ first, then update
  python3 paper_tracker.py --verify     # cross-check signal math vs engine

Pre-registered kill criteria (checked every run, printed + in state):
  * 3 consecutive FULL calendar months each with return below the OOS
    10th-percentile month, KILL_MONTH_Q10 = -2.0874% (see README for
    derivation: reconstructed combined 0.5%-risk OOS monthly series,
    2021-01..2026-11, 71 months), OR
  * expectancy (mean r_net of closed trades) < 0 after >= 30 closed
    trades.
Judge after >= 6 months on positive-month share + worst month,
not win rate. No profit is guaranteed; top-config backtest numbers
are selection-inflated (182 configs screened, see RESEARCH_REPORT.md).
"""
import argparse
import csv
import gzip
import io
import json
import math
import os
import struct
import sys
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
TP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TP, "research"))
import engine as E  # noqa: E402  (canonical data, ATR, costs, cooldowns)

SYMS = E.SYMS
START_DATE = pd.Timestamp("2026-12-11")  # setup date; signals >= this eligible
CAPITAL = 10000.0
RISK_PCT = 0.005
MAX_CONC = 5
EXPOSURE_CAP = 0.05
KILL_MONTH_Q10 = -0.020873960058906803  # -2.0874%, derivation in README
STRATEGIES = [
    # (name, tf, exit_kind, entry tie-break priority)
    ("donchian20_w1_fixed_3r", "W1", "fixed_3r", 0),
    ("donchian20_d1_atr_trail", "D1", "atr_trail", 1),
]


# ------------------------------------------------------------------ data
def own_refresh_path(sym):
    return os.path.join(HERE, "data", f"{sym}_D1_paper_refresh.csv")


def load_d1(sym):
    df = E.load_canonical(sym, "D1")
    p = own_refresh_path(sym)
    if os.path.exists(p):
        r = pd.read_csv(p, parse_dates=["datetime_utc"])
        if len(r):
            df = pd.concat([df, r], ignore_index=True)
    df = df.sort_values("datetime_utc", kind="stable")
    df = df.drop_duplicates("datetime_utc", keep="last").reset_index(drop=True)
    return df[["datetime_utc", "open", "high", "low", "close", "volume"]]


def load_w1(sym, d1):
    """Canonical W1 + derived complete weeks (W-FRI agg of merged D1)."""
    df = E.load_canonical(sym, "W1")
    last = df.datetime_utc.max()
    agg = (d1.set_index("datetime_utc")
           .resample("W-FRI", label="right", closed="right")
           .agg(open=("open", "first"), high=("high", "max"),
                low=("low", "min"), close=("close", "last"),
                volume=("volume", "sum")).dropna().reset_index())
    # complete week only: its Friday D1 bar must be present in the data
    d1_dates = set(d1.datetime_utc)
    add = agg[(agg.datetime_utc > last) &
              (agg.datetime_utc.isin(d1_dates))]
    if len(add):
        df = pd.concat([df, add], ignore_index=True)
    df = df.sort_values("datetime_utc", kind="stable")
    df = df.drop_duplicates("datetime_utc", keep="last").reset_index(drop=True)
    return df[["datetime_utc", "open", "high", "low", "close", "volume"]]


def load_all():
    data = {}
    for sym in SYMS:
        d1 = load_d1(sym)
        data[sym] = {"D1": d1, "W1": load_w1(sym, d1)}
    return data


# --------------------------------------------------------------- signals
def donchian_signals(sym, tf, df):
    """First-cross Donchian-20 signals for ALL bars incl. the last one.

    Identical formula to engine.sig_donchian (close crosses prior-20-bar
    high/low, previous close not already beyond the prior channel,
    cooldown dedupe per direction); engine's version stops at n-2
    because a backtest entry needs bar i+1, the tracker also reports a
    signal on the last closed bar as pending (entry = next open).
    ATR14 from engine.Series so the math cannot drift.
    """
    s = E.Series(sym, tf, df=df)
    hs = pd.Series(s.h).rolling(20).max().shift(1).values
    ls = pd.Series(s.l).rolling(20).min().shift(1).values
    raw = []
    for i in range(21, s.n):
        if s.c[i] > hs[i] and s.c[i - 1] <= hs[i - 1]:
            raw.append((i, 1))
        elif s.c[i] < ls[i] and s.c[i - 1] >= ls[i - 1]:
            raw.append((i, -1))
    out, last = [], {}
    for i, d in raw:  # engine._dedupe with COOLDOWN[tf]
        if i - last.get(d, -10 ** 9) >= E.COOLDOWN[tf]:
            out.append(dict(idx=i, direction=d,
                            date=df.datetime_utc.iloc[i],
                            atr=float(s.atr[i]),
                            channel_high=float(hs[i]),
                            channel_low=float(ls[i]),
                            close=float(s.c[i])))
            last[d] = i
    return out, s, hs, ls


def current_signal_row(sym, name, tf, df):
    sigs, s, hs, ls = donchian_signals(sym, tf, df)
    i = s.n - 1
    fired = [g for g in sigs if g["idx"] == i]
    close = float(s.c[i])
    row = dict(symbol=sym, strategy=name, tf=tf,
               last_bar=str(df.datetime_utc.iloc[i].date()),
               close=close,
               channel_high=float(hs[i]), channel_low=float(ls[i]),
               dist_long_pct=(float(hs[i]) / close - 1) * 100,
               dist_short_pct=(1 - float(ls[i]) / close) * 100,
               atr14=float(s.atr[i]),
               atr_pct=float(s.atr[i]) / close * 100,
               signal=(("LONG" if fired[0]["direction"] == 1 else "SHORT")
                       if fired else "none"),
               eligible=bool(df.datetime_utc.iloc[i] >= START_DATE))
    if fired:
        d = fired[0]["direction"]
        row["indicative_stop_at_close"] = close - d * 1.5 * row["atr14"]
        row["indicative_tp_at_close"] = (
            close + d * 4.5 * row["atr14"] if tf == "W1" else None)
    return row


# ---------------------------------------------------------------- replay
def replay(data):
    """Deterministic paper replay from START_DATE. Returns dict with
    closed trades, open positions, pending/skipped signals, monthly."""
    # candidate entries from eligible signals
    candidates, pending, signal_log = [], [], []
    for sym in SYMS:
        d1 = data[sym]["D1"]
        for name, tf, exit_kind, prio in STRATEGIES:
            sigs, _, _, _ = donchian_signals(sym, tf, data[sym][tf])
            for g in sigs:
                if g["date"] < START_DATE:
                    continue  # fresh start; pre-start signals never taken
                if tf == "D1":
                    e_idx = g["idx"] + 1
                    entry_date = (d1.datetime_utc.iloc[e_idx]
                                  if e_idx < len(d1) else None)
                else:  # W1: first D1 bar after the signal Friday
                    later = d1[d1.datetime_utc > g["date"]]
                    e_idx = int(later.index[0]) if len(later) else None
                    entry_date = (d1.datetime_utc.iloc[e_idx]
                                  if e_idx is not None else None)
                rec = dict(symbol=sym, strategy=name, tf=tf,
                           exit_kind=exit_kind, prio=prio,
                           direction=g["direction"],
                           signal_date=g["date"], atr=g["atr"],
                           signal_close=g["close"],
                           entry_idx=e_idx, entry_date=entry_date)
                if entry_date is None:
                    pending.append(rec)
                    signal_log.append({**rec, "status": "pending_next_open"})
                else:
                    candidates.append(rec)
    candidates.sort(key=lambda r: (r["entry_date"], r["prio"], r["symbol"]))

    d1_by_date = {}
    for sym in SYMS:
        df = data[sym]["D1"]
        for idx, row in df.iterrows():
            if row.datetime_utc >= START_DATE:
                d1_by_date.setdefault(row.datetime_utc, []).append((sym, idx))
    cand_by_date = {}
    for rec in candidates:
        cand_by_date.setdefault(rec["entry_date"], []).append(rec)

    open_pos, closed = [], []
    realized = CAPITAL
    for date in sorted(d1_by_date):
        # 1) entries at today's open (tie-break order already applied)
        for rec in cand_by_date.get(date, []):
            sym = rec["symbol"]
            df = data[sym]["D1"]
            entry = float(df.open.iloc[rec["entry_idx"]])
            risk_dist = 1.5 * rec["atr"]
            reason = None
            if any(p["symbol"] == sym for p in open_pos):
                reason = "skipped_symbol_busy"
            elif len(open_pos) >= MAX_CONC:
                reason = "skipped_max_concurrent"
            risk_amt = RISK_PCT * realized
            if reason is None and \
                    sum(p["risk_amt"] for p in open_pos) + risk_amt \
                    > EXPOSURE_CAP * realized + 1e-9:
                reason = "skipped_exposure_cap"
            if reason:
                signal_log.append({**rec, "status": reason})
                continue
            d = rec["direction"]
            stop = entry - d * risk_dist
            tp = entry + d * 3 * risk_dist if rec["exit_kind"] == "fixed_3r" \
                else None
            if rec["tf"] == "D1":
                timeout_idx = rec["entry_idx"] + E.MAX_HOLD["D1"]
                timeout_date = (df.datetime_utc.iloc[timeout_idx]
                                if timeout_idx < len(df) else None)
            else:
                label = rec["signal_date"] + pd.Timedelta(
                    days=7 * (1 + E.MAX_HOLD["W1"]))
                upto = df[df.datetime_utc <= label]
                timeout_date = upto.datetime_utc.iloc[-1] if len(upto) else None
                # only a real timeout if that week is complete in data
                if timeout_date is not None and \
                        df.datetime_utc.max() < label:
                    timeout_date = None
            pos = dict(symbol=sym, strategy=rec["strategy"], tf=rec["tf"],
                       exit_kind=rec["exit_kind"], direction=d,
                       signal_date=rec["signal_date"], entry_date=date,
                       entry_idx=rec["entry_idx"], entry=entry, stop=stop,
                       initial_stop=stop, tp=tp, atr=rec["atr"],
                       risk_dist=risk_dist, risk_amt=risk_amt,
                       cost_r=E.cost_frac(sym, rec["tf"]) * entry / risk_dist,
                       extreme=entry, timeout_date=timeout_date,
                       bars_held=0)
            open_pos.append(pos)
            signal_log.append({**rec, "status": "entered"})
        # 2) manage open positions on today's D1 bars
        for sym, idx in sorted(d1_by_date[date]):
            df = data[sym]["D1"]
            o, h, l, c = (float(df[x].iloc[idx])
                          for x in ("open", "high", "low", "close"))
            for pos in [p for p in open_pos if p["symbol"] == sym]:
                d, stop, tp = pos["direction"], pos["stop"], pos["tp"]
                exit_px = reason = None
                if (d == 1 and o <= stop) or (d == -1 and o >= stop):
                    exit_px, reason = o, "gap_sl"
                elif tp is not None and ((d == 1 and o >= tp) or
                                         (d == -1 and o <= tp)):
                    exit_px, reason = o, "gap_tp"
                else:
                    hit_sl = l <= stop if d == 1 else h >= stop
                    hit_tp = tp is not None and (h >= tp if d == 1
                                                 else l <= tp)
                    if hit_sl:  # both touched -> SL-first (conservative)
                        exit_px, reason = stop, "sl"
                    elif hit_tp:
                        exit_px, reason = tp, "tp"
                if exit_px is None and pos["timeout_date"] is not None \
                        and date >= pos["timeout_date"]:
                    exit_px, reason = c, "timeout"
                pos["bars_held"] = int(idx - pos["entry_idx"])
                if exit_px is not None:
                    r_gross = d * (exit_px - pos["entry"]) / pos["risk_dist"]
                    r_net = r_gross - pos["cost_r"]
                    pnl = pos["risk_amt"] * r_net
                    realized += pnl
                    closed.append({**pos, "exit_date": date, "exit": exit_px,
                                   "reason": reason, "r_gross": r_gross,
                                   "r_net": r_net, "pnl": pnl,
                                   "status": "closed"})
                    open_pos.remove(pos)
                else:
                    # close-of-bar trail update, effective next bar
                    pos["extreme"] = max(pos["extreme"], h) if d == 1 \
                        else min(pos["extreme"], l)
                    if pos["exit_kind"] == "atr_trail":
                        cand = pos["extreme"] - d * 2.5 * pos["atr"]
                        pos["stop"] = max(pos["stop"], cand) if d == 1 \
                            else min(pos["stop"], cand)
                    pos["last_close"] = c
                    pos["last_date"] = date
    monthly = monthly_table(data, closed, open_pos)
    return dict(closed=closed, open=open_pos, pending=pending,
                signal_log=signal_log, monthly=monthly, realized=realized)


def monthly_table(data, closed, open_pos):
    """Month-end MTM equity (engine.portfolio convention). Dec-2026 is
    a partial start month; full_month flags complete calendar months."""
    latest = max(data[s]["D1"].datetime_utc.max() for s in SYMS)
    months = pd.period_range(START_DATE, latest, freq="M")
    rows, prev_eq = [], CAPITAL
    for per in months:
        me = per.end_time.normalize()
        full = me <= latest
        asof = me if full else latest
        eq = CAPITAL + sum(p["pnl"] for p in closed
                           if p["exit_date"] <= asof)
        for p in list(closed) + list(open_pos):
            exit_date = p.get("exit_date")
            if p["entry_date"] <= asof and \
                    (exit_date is None or asof < exit_date):
                df = data[p["symbol"]]["D1"]
                upto = df[df.datetime_utc <= asof]
                px = float(upto.close.iloc[-1])
                eq += p["risk_amt"] * (
                    p["direction"] * (px - p["entry"]) / p["risk_dist"]
                    - p["cost_r"])
        rows.append(dict(month=str(per), equity=eq,
                         ret=eq / prev_eq - 1, full_month=bool(full),
                         asof=str(asof.date())))
        prev_eq = eq
    return rows


def kill_check(monthly, closed):
    full = [m for m in monthly if m["full_month"]]
    last3 = full[-3:]
    month_kill = len(last3) == 3 and all(
        m["ret"] < KILL_MONTH_Q10 for m in last3)
    expectancy = (float(np.mean([t["r_net"] for t in closed]))
                  if closed else None)
    exp_kill = len(closed) >= 30 and expectancy is not None \
        and expectancy < 0
    return dict(month_q10_threshold=KILL_MONTH_Q10,
                full_months=len(full),
                last3_full_month_rets=[m["ret"] for m in last3],
                month_kill=bool(month_kill),
                closed_trades=len(closed), expectancy_r=expectancy,
                expectancy_kill=bool(exp_kill),
                kill=bool(month_kill or exp_kill))


# ---------------------------------------------------------------- output
def fmt(x, nd=6):
    return "" if x is None else f"{x:.{nd}g}"


def write_outputs(data, res, current_rows):
    os.makedirs(HERE, exist_ok=True)
    # trades.csv (closed + open)
    cols = ["status", "strategy", "symbol", "direction", "signal_date",
            "entry_date", "entry", "initial_stop", "stop", "tp", "atr",
            "risk_dist", "risk_amt", "cost_r", "exit_date", "exit",
            "reason", "r_gross", "r_net", "pnl", "bars_held"]
    with open(os.path.join(HERE, "trades.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for t in sorted(res["closed"],
                        key=lambda t: (t["entry_date"], t["symbol"])):
            w.writerow([t["status"], t["strategy"], t["symbol"],
                        t["direction"], t["signal_date"].date(),
                        t["entry_date"].date(), fmt(t["entry"], 10),
                        fmt(t["initial_stop"], 10), fmt(t["stop"], 10),
                        fmt(t["tp"], 10), fmt(t["atr"], 10),
                        fmt(t["risk_dist"], 10), fmt(t["risk_amt"], 10),
                        fmt(t["cost_r"], 10), t["exit_date"].date(),
                        fmt(t["exit"], 10), t["reason"],
                        fmt(t["r_gross"], 10), fmt(t["r_net"], 10),
                        fmt(t["pnl"], 10), t["bars_held"]])
        for p in sorted(res["open"],
                        key=lambda p: (p["entry_date"], p["symbol"])):
            w.writerow(["open", p["strategy"], p["symbol"], p["direction"],
                        p["signal_date"].date(), p["entry_date"].date(),
                        fmt(p["entry"], 10), fmt(p["initial_stop"], 10),
                        fmt(p["stop"], 10), fmt(p["tp"], 10),
                        fmt(p["atr"], 10), fmt(p["risk_dist"], 10),
                        fmt(p["risk_amt"], 10), fmt(p["cost_r"], 10),
                        "", "", "", "", "", "", p["bars_held"]])
    with open(os.path.join(HERE, "monthly.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["month", "equity", "ret", "full_month", "asof"])
        for m in res["monthly"]:
            w.writerow([m["month"], fmt(m["equity"], 10), fmt(m["ret"], 10),
                        str(m["full_month"]).lower(), m["asof"]])
    with open(os.path.join(HERE, "signals_log.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["strategy", "symbol", "direction", "signal_date",
                    "entry_date", "status"])
        for r in sorted(res["signal_log"],
                        key=lambda r: (r["signal_date"], r["prio"],
                                       r["symbol"])):
            w.writerow([r["strategy"], r["symbol"], r["direction"],
                        r["signal_date"].date(),
                        r["entry_date"].date() if r["entry_date"] is not None
                        else "", r["status"]])
    kill = kill_check(res["monthly"], res["closed"])
    state = dict(
        paper_only=True, start_date=str(START_DATE.date()),
        capital=CAPITAL, risk_pct=RISK_PCT, max_concurrent=MAX_CONC,
        strategies=[s[0] for s in STRATEGIES],
        tie_break="same entry date: W1 before D1, then symbol A-Z; "
                  "entries at open before that date's exits",
        data_cutoff={s: {tf: str(data[s][tf].datetime_utc.max().date())
                         for tf in ("D1", "W1")} for s in SYMS},
        realized_equity=res["realized"],
        open_positions=[dict(
            strategy=p["strategy"], symbol=p["symbol"],
            direction=p["direction"],
            signal_date=str(p["signal_date"].date()),
            entry_date=str(p["entry_date"].date()), entry=p["entry"],
            stop=p["stop"], initial_stop=p["initial_stop"], tp=p["tp"],
            atr=p["atr"], risk_amt=p["risk_amt"], cost_r=p["cost_r"],
            bars_held=p["bars_held"]) for p in res["open"]],
        pending_signals=[dict(
            strategy=p["strategy"], symbol=p["symbol"],
            direction=p["direction"],
            signal_date=str(p["signal_date"].date()),
            atr=p["atr"]) for p in res["pending"]],
        closed_trades=len(res["closed"]),
        kill_criteria=kill)
    with open(os.path.join(HERE, "state.json"), "w") as f:
        json.dump(state, f, indent=1, sort_keys=True)
        f.write("\n")
    write_current_signals(data, current_rows, res, kill)
    return state


def write_current_signals(data, rows, res, kill):
    d1_cut = max(data[s]["D1"].datetime_utc.max() for s in SYMS)
    w1_cut = max(data[s]["W1"].datetime_utc.max() for s in SYMS)
    lines = [
        "# Current signals — paper tracker (demo/paper only)",
        "",
        f"Data cutoff: D1 {d1_cut.date()} (all 9 symbols, complete bars "
        f"only), W1 {w1_cut.date()}. Tracker start {START_DATE.date()}: "
        "signals on bars dated before the start are shown for context "
        "only and are NOT taken (no inherited positions). A signal on "
        "the last closed bar would enter at the next bar open; stop/TP "
        "below are indicative at the last close (actual levels use the "
        "actual entry open: stop = entry -/+ 1.5xATR14, W1 TP = entry "
        "+/- 4.5xATR14; D1 atr_trail has no fixed TP).",
        "",
        "| Symbol | Strategy | Last bar | Close | Donchian20 high | "
        "Donchian20 low | To long breakout | To short breakout | ATR14 | "
        "ATR % | Signal on last bar | Indicative stop | Indicative TP |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['symbol']} | {r['strategy']} | {r['last_bar']} | "
            f"{r['close']:.6g} | {r['channel_high']:.6g} | "
            f"{r['channel_low']:.6g} | {r['dist_long_pct']:+.2f}% | "
            f"{r['dist_short_pct']:+.2f}% | {r['atr14']:.6g} | "
            f"{r['atr_pct']:.2f}% | {r['signal']}"
            f"{'' if r['eligible'] else ' (pre-start, not taken)'} | "
            f"{fmt(r.get('indicative_stop_at_close'), 6) or '—'} | "
            f"{fmt(r.get('indicative_tp_at_close'), 6) or '—'} |")
    lines += [
        "",
        "Distance reading: 'to long breakout' = (20-bar high / close - 1); "
        "negative means close already above the channel. 'To short "
        "breakout' = (1 - 20-bar low / close); negative means close "
        "already below the channel. A signal needs a FIRST cross: "
        "previous close not already beyond the previous channel, plus "
        "the engine cooldown (W1 2 bars, D1 5 bars per direction). "
        "An indicative TP at or below zero (high-ATR crypto shorts) is "
        "the literal 3R level and is effectively unreachable; such a "
        "trade would exit by stop or timeout, as in the backtest.",
        "",
        f"Open paper positions: {len(res['open'])}; pending eligible "
        f"signals: {len(res['pending'])}; closed trades: "
        f"{len(res['closed'])}; realized equity: {res['realized']:.2f}. "
        f"Kill criteria triggered: {kill['kill']} "
        f"(month kill {kill['month_kill']}, expectancy kill "
        f"{kill['expectancy_kill']}; threshold month return "
        f"{KILL_MONTH_Q10:.2%}).",
        "",
        "Selection-inflation caveat: these are the top candidates from "
        "182 screened configs; backtest numbers are inflated and no "
        "profit is guaranteed. See README.md.",
        "",
    ]
    with open(os.path.join(HERE, "CURRENT_SIGNALS.md"), "w") as f:
        f.write("\n".join(lines))


# --------------------------------------------------------------- refresh
def _get(url, headers=None):
    req = urllib.request.Request(
        url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        if r.status != 200:
            raise RuntimeError(f"HTTP {r.status} {url}")
        return r.read()


def refresh():
    """Fetch complete D1 bars after the current cutoff into ./data/.

    Forex + XAUUSD spot: ForexSB/Dukascopy M30 aggregated to UTC D1
    (same route as ../data/SOURCE_NOTES.md; overlap days must reproduce
    existing OHLC exactly or the refresh aborts). Crypto: Binance
    public archive daily klines. Only dates < today UTC (complete
    bars), only dates not already present (existing own bars are never
    revised). HTTP 429 aborts everything with no writes.
    """
    today = datetime.now(timezone.utc).date()
    data = load_all()
    new_rows = {s: [] for s in SYMS}
    try:
        head = {"X-Client": "data-app", "User-Agent": "Mozilla/5.0"}
        info = json.loads(gzip.decompress(_get(
            "https://data.forexsb.com/datafeed/info/dukascopy.json.gz",
            head)))
        epoch = datetime(2000, 1, 1, tzinfo=timezone.utc)
        for sym in ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD",
                    "XAUUSD"]:
            raw = gzip.decompress(_get(
                "https://data.forexsb.com/datafeed/data/dukascopy/"
                f"{sym}30.lb.gz", head))
            ps = int(info[sym]["priceScale"])
            vs = int(info[sym].get("volumeScale", 1))
            n = len(raw)
            if n % 28 == 0 and n % 24 != 0:
                rec = 28
            elif n % 24 == 0 and n % 28 != 0:
                rec = 24
            elif n % 28 == 0 and n % 24 == 0:
                t28 = [struct.unpack_from("<i", raw, i * 28)[0]
                       for i in range(min(n // 28, 1000))]
                rec = 28 if all(b > a for a, b in zip(t28, t28[1:])) else 24
            else:
                rec = 24
            fmt_s = "<7i" if rec == 28 else "<6i"
            cutoff = data[sym]["D1"].datetime_utc.max()
            bars = []
            for vals in struct.iter_unpack(fmt_s, raw):
                dt = epoch + timedelta(minutes=vals[0])
                if dt.replace(tzinfo=None) >= cutoff - pd.Timedelta(days=3):
                    bars.append((dt.replace(tzinfo=None), vals[1] / ps,
                                 vals[2] / ps, vals[3] / ps, vals[4] / ps,
                                 math.ceil(vals[5] / vs) if vals[5] else 1))
            df = pd.DataFrame(bars, columns=["datetime_utc", "open", "high",
                                             "low", "close", "volume"])
            d1 = (df.set_index("datetime_utc").resample("1D")
                  .agg(open=("open", "first"), high=("high", "max"),
                       low=("low", "min"), close=("close", "last"),
                       volume=("volume", "sum")).dropna().reset_index())
            have = data[sym]["D1"].set_index("datetime_utc")
            feed_last = d1.datetime_utc.max().date()
            for _, row in d1.iterrows():
                d = row.datetime_utc
                if d in have.index:  # overlap must match exactly
                    ref = have.loc[d]
                    if any(row[k] != ref[k]
                           for k in ("open", "high", "low", "close")):
                        raise RuntimeError(
                            f"{sym} overlap mismatch {d.date()}: "
                            "refresh aborted, nothing written")
                elif d.date() < today and d.date() < feed_last:
                    # Defer the feed's latest date by one run: on
                    # 2026-12-16 the feed tail lagged ~2h, so the
                    # 2026-12-15 bar was captured without its last
                    # M30 bars and then mismatched forever after.
                    # A date is only taken once a later feed date
                    # exists, i.e. its M30 tail is final.
                    new_rows[sym].append(row)
        for sym, pair in [("BTC", "BTCUSDT"), ("ETH", "ETHUSDT"),
                          ("SOL", "SOLUSDT")]:
            cutoff = data[sym]["D1"].datetime_utc.max().date()
            dates = [cutoff] + [cutoff + timedelta(days=k)
                                for k in range(1, 32)
                                if cutoff + timedelta(days=k) < today]
            have = data[sym]["D1"].set_index("datetime_utc")
            for d in dates:
                url = ("https://data.binance.vision/data/spot/daily/klines/"
                       f"{pair}/1d/{pair}-1d-{d.isoformat()}.zip")
                try:
                    raw = _get(url)
                except urllib.error.HTTPError as e:
                    if e.code == 429:
                        raise
                    print(f"{pair} {d}: HTTP {e.code}, skipped")
                    continue
                z = zipfile.ZipFile(io.BytesIO(raw))
                rows = list(csv.reader(io.TextIOWrapper(
                    z.open(z.namelist()[0]))))
                if not rows or not rows[0][0].isdigit():
                    rows = rows[1:]
                r = rows[0]
                row = pd.Series(dict(
                    datetime_utc=pd.Timestamp(d), open=float(r[1]),
                    high=float(r[2]), low=float(r[3]), close=float(r[4]),
                    volume=float(r[5])))
                if row.datetime_utc in have.index:
                    ref = have.loc[row.datetime_utc]
                    if any(row[k] != ref[k]
                           for k in ("open", "high", "low", "close")):
                        raise RuntimeError(
                            f"{sym} overlap mismatch {d}: "
                            "refresh aborted, nothing written")
                else:
                    new_rows[sym].append(row)
    except urllib.error.HTTPError as e:
        print(f"refresh stopped: HTTP {e.code} (no files written)")
        return False
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    for sym in SYMS:
        if not new_rows[sym]:
            print(f"{sym}: no new complete D1 bars")
            continue
        add = pd.DataFrame(new_rows[sym])[
            ["datetime_utc", "open", "high", "low", "close", "volume"]]
        p = own_refresh_path(sym)
        if os.path.exists(p):
            old = pd.read_csv(p, parse_dates=["datetime_utc"])
            add = pd.concat([old, add], ignore_index=True)
        add = add.sort_values("datetime_utc", kind="stable") \
                 .drop_duplicates("datetime_utc", keep="first")
        add.to_csv(p, index=False)
        print(f"{sym}: +{len(new_rows[sym])} D1 bars -> "
              f"{add.datetime_utc.max().date()} ({p})")
    return True


# ---------------------------------------------------------------- verify
def verify(data):
    """Cross-check tracker signal math against engine functions."""
    ok = True
    for sym in SYMS:
        for name, tf, _, _ in STRATEGIES:
            df = data[sym][tf]
            mine, s, hs, ls = donchian_signals(sym, tf, df)
            eng = E.sig_donchian(s, 20)
            mine_pre = [(g["idx"], g["direction"]) for g in mine
                        if g["idx"] < s.n - 1]
            eng_pre = [(i, d) for i, d, _, _ in eng]
            match = mine_pre == eng_pre
            # channel + ATR spot values recomputed independently
            i = s.n - 1
            ch_h = float(df.high.iloc[i - 20:i].max())
            ch_l = float(df.low.iloc[i - 20:i].min())
            chan_ok = ch_h == float(hs[i]) and ch_l == float(ls[i])
            print(f"{sym} {name}: signals(ex-last-bar) tracker="
                  f"{len(mine_pre)} engine={len(eng_pre)} match={match}; "
                  f"channel match={chan_ok}; last ATR14={s.atr[i]:.6g}")
            ok = ok and match and chan_ok
    print("VERIFY", "PASS" if ok else "FAIL")
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true",
                    help="compute and print, write nothing")
    ap.add_argument("--refresh", action="store_true",
                    help="fetch new complete D1 bars into ./data/ first")
    ap.add_argument("--verify", action="store_true",
                    help="cross-check signal math vs research/engine.py")
    args = ap.parse_args()
    if args.refresh and not args.dry_run:
        refresh()
    data = load_all()
    if args.verify:
        return 0 if verify(data) else 1
    rows = [current_signal_row(sym, name, tf, data[sym][tf])
            for sym in SYMS for name, tf, _, _ in STRATEGIES]
    # order: W1 block then D1 block, symbol order within
    rows.sort(key=lambda r: (0 if r["tf"] == "W1" else 1,
                             SYMS.index(r["symbol"])))
    res = replay(data)
    kill = kill_check(res["monthly"], res["closed"])
    for sym in SYMS:
        print(f"{sym}: D1 cutoff {data[sym]['D1'].datetime_utc.max().date()}"
              f"  W1 cutoff {data[sym]['W1'].datetime_utc.max().date()}")
    fired = [r for r in rows if r["signal"] != "none"]
    print("signals on last closed bar:",
          [(r["symbol"], r["strategy"], r["signal"],
            "eligible" if r["eligible"] else "pre-start")
           for r in fired] or "none")
    print(f"open={len(res['open'])} pending={len(res['pending'])} "
          f"closed={len(res['closed'])} "
          f"realized_equity={res['realized']:.2f} kill={kill['kill']}")
    if args.dry_run:
        print("dry-run: nothing written")
        return 0
    write_outputs(data, res, rows)
    print("wrote state.json trades.csv monthly.csv signals_log.csv "
          "CURRENT_SIGNALS.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
