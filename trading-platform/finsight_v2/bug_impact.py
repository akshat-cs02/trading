"""Bug-impact illustration ONLY (clean-room, no FinSight code).

Same entries, three exit logics:
  fixed      : first-touch intrabar; same-bar both -> SL first (conservative)
  buggy_tp   : paper_trading_service style - any TP touch in horizon wins,
               even if SL was touched earlier (SL-first ignored)
  close_only : backtesting_service style - exit only when a bar CLOSES
               beyond SL/TP (intrabar wick through SL ignored)
Entries: Donchian20 H1 breakout (close > prior-20 high / < prior-20 low),
entry next bar open, SL = 1.5*ATR14, TP = 2R. Horizon cap 240 H1 bars,
timeout exit at close. No costs. Non-overlapping entries (skip signals
until the fixed-logic exit bar) so the entry set is identical for all three.
"""
import csv
import numpy as np
import pandas as pd

HORIZON = 240
FILES = {
    "EURUSD": "~/workspace/forex-gold/multi-asset/data/EURUSD_H1.csv",
    "GBPUSD": "~/workspace/forex-gold/multi-asset/data/GBPUSD_H1.csv",
    "USDJPY": "~/workspace/forex-gold/multi-asset/data/USDJPY_H1.csv",
    "AUDUSD": "~/workspace/forex-gold/multi-asset/data/AUDUSD_H1.csv",
    "USDCAD": "~/workspace/forex-gold/multi-asset/data/USDCAD_H1.csv",
    "XAUUSD": "~/workspace/forex-gold/spot-max/XAUUSD_H1.csv",
}


def atr14(h, l, c):
    pc = np.roll(c, 1); pc[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    out = np.empty_like(tr); a = 1 / 14
    out[0] = tr[0]
    for i in range(1, len(tr)):
        out[i] = out[i - 1] + a * (tr[i] - out[i - 1])
    return out


def run_symbol(sym, path):
    df = pd.read_csv(path)
    o, h, l, c = (df[x].values.astype(float) for x in ("open", "high", "low", "close"))
    atr = atr14(h, l, c)
    n = len(df)
    hh = pd.Series(h).rolling(20).max().shift(1).values
    ll = pd.Series(l).rolling(20).min().shift(1).values

    trades = []  # dict per entry with R under each logic + outcome labels
    i = 30
    while i < n - 2:
        direction = 1 if c[i] > hh[i] else (-1 if c[i] < ll[i] else 0)
        if direction == 0 or not np.isfinite(atr[i]) or atr[i] <= 0:
            i += 1; continue
        e = i + 1
        entry = o[e]; risk = 1.5 * atr[i]
        sl = entry - direction * risk
        tp = entry + direction * 2 * risk
        end = min(e + HORIZON, n - 1)

        # --- fixed: first touch, SL wins same-bar tie ---
        fixed_r, fixed_out, fixed_exit = None, "TIMEOUT", end
        for k in range(e, end + 1):
            hit_sl = l[k] <= sl if direction == 1 else h[k] >= sl
            hit_tp = h[k] >= tp if direction == 1 else l[k] <= tp
            if hit_sl:
                fixed_r, fixed_out, fixed_exit = -1.0, "SL", k; break
            if hit_tp:
                fixed_r, fixed_out, fixed_exit = 2.0, "TP", k; break
        if fixed_r is None:
            fixed_r = direction * (c[end] - entry) / risk

        # --- buggy: any TP touch in horizon -> TP, else any SL -> SL ---
        seg_h, seg_l = h[e:end + 1], l[e:end + 1]
        any_tp = (seg_h >= tp).any() if direction == 1 else (seg_l <= tp).any()
        any_sl = (seg_l <= sl).any() if direction == 1 else (seg_h >= sl).any()
        if any_tp:
            buggy_r, buggy_out = 2.0, "TP"
        elif any_sl:
            buggy_r, buggy_out = -1.0, "SL"
        else:
            buggy_r, buggy_out = direction * (c[end] - entry) / risk, "TIMEOUT"

        # --- close-only: exit when close crosses level (SL priority) ---
        close_r, close_out = None, "TIMEOUT"
        for k in range(e, end + 1):
            if (direction == 1 and c[k] <= sl) or (direction == -1 and c[k] >= sl):
                close_r, close_out = -1.0, "SL"; break
            if (direction == 1 and c[k] >= tp) or (direction == -1 and c[k] <= tp):
                close_r, close_out = 2.0, "TP"; break
        if close_r is None:
            close_r = direction * (c[end] - entry) / risk

        trades.append(dict(symbol=sym, direction=direction,
                           fixed_r=fixed_r, fixed_out=fixed_out,
                           buggy_r=buggy_r, buggy_out=buggy_out,
                           close_r=close_r, close_out=close_out))
        i = fixed_exit + 1  # non-overlap on fixed logic; same entries for all
    return trades, str(df["datetime_utc"].iloc[0]), str(df["datetime_utc"].iloc[-1])


def summarize(name, trades):
    def stats(key_r, key_out):
        rs = np.array([t[key_r] for t in trades])
        outs = [t[key_out] for t in trades]
        tp = outs.count("TP"); sl = outs.count("SL"); to = outs.count("TIMEOUT")
        return dict(n=len(rs), win_pct=100 * (rs > 0).mean(), net_r=rs.sum(),
                    avg_r=rs.mean(), tp=tp, sl=sl, timeout=to,
                    win_excl_timeout_pct=100 * tp / (tp + sl) if tp + sl else 0.0)
    f = stats("fixed_r", "fixed_out"); b = stats("buggy_r", "buggy_out"); cl = stats("close_r", "close_out")
    flipped = sum(1 for t in trades if t["fixed_out"] == "SL" and t["buggy_out"] == "TP")
    flipped_close = sum(1 for t in trades if t["fixed_out"] == "SL" and t["close_out"] == "TP")
    return dict(symbol=name, n=f["n"],
                fixed_win=f["win_pct"], fixed_net=f["net_r"], fixed_avg=f["avg_r"],
                fixed_tp=f["tp"], fixed_sl=f["sl"], fixed_to=f["timeout"],
                buggy_win=b["win_pct"], buggy_net=b["net_r"], buggy_avg=b["avg_r"],
                buggy_tp=b["tp"], buggy_sl=b["sl"],
                buggy_win_excl_to=b["win_excl_timeout_pct"],
                close_win=cl["win_pct"], close_net=cl["net_r"], close_avg=cl["avg_r"],
                flipped_sl_to_tp=flipped, flipped_close=flipped_close)


rows, all_trades = [], []
for sym, path in FILES.items():
    tr, d0, d1 = run_symbol(sym, path)
    print(sym, d0, "->", d1, "entries", len(tr))
    rows.append(summarize(sym, tr)); all_trades += tr
rows.append(summarize("POOLED", all_trades))

with open("bug_impact.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader()
    for r in rows:
        w.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})

for r in rows:
    print(f"{r['symbol']:7s} n={r['n']:5d} | fixed win {r['fixed_win']:5.1f}% net {r['fixed_net']:+8.1f}R avg {r['fixed_avg']:+.3f} "
          f"(TP{r['fixed_tp']}/SL{r['fixed_sl']}/TO{r['fixed_to']}) | buggy win {r['buggy_win']:5.1f}% net {r['buggy_net']:+8.1f}R avg {r['buggy_avg']:+.3f} "
          f"exclTO {r['buggy_win_excl_to']:.1f}% flipped {r['flipped_sl_to_tp']} | close-only win {r['close_win']:5.1f}% net {r['close_net']:+8.1f}R flipped {r['flipped_close']}")
