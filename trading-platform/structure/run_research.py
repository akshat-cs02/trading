"""Research runner: structure counts, S/R validation vs random levels,
and 3 new-idea tests (+ level-freshness split) with RR>=1 exits and costs.
Writes results/*.csv|json and overlays/*.json. Deterministic (seed 42).

Splits: IS = entry/eval date <= 2020-12-31, OOS = >= 2021-01-01.
Costs: prior-work convention (data_loader.cost_frac). Trade entry = open of
bar after signal close; SL-first if both SL/TP touched in one bar; gap
through SL/TP fills at that bar's open; timeout exit at close.
Non-overlapping trades per symbol per variant.
"""
import json
import os

import numpy as np
import pandas as pd

from data_loader import SYMS, load_canonical, cost_frac
from indicators import atr as atr_fn, donchian, ema
from structure_detect import (find_swings, sr_levels, structure_events,
                              fair_value_gaps, fvg_status, order_blocks)
from overlay import write_overlay

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
OVL = os.path.join(HERE, "overlays")
os.makedirs(RES, exist_ok=True)
os.makedirs(OVL, exist_ok=True)
RNG = np.random.default_rng(42)
OOS_START = pd.Timestamp("2021-01-01")


def split_of(ts):
    return "OOS" if ts >= OOS_START else "IS"


# ------------------------------------------------------------ trade sim
def simulate(df, signals, sym, tf, tp_r, timeout):
    """signals: list of dicts {idx (signal close bar), dir (+1/-1),
    sl (price), group}. Returns list of trade dicts with net R after costs."""
    o, h, l, c = (df.open.values, df.high.values, df.low.values,
                  df.close.values)
    trades, busy_until = [], -1
    for s in sorted(signals, key=lambda x: x["idx"]):
        i = s["idx"] + 1
        if i >= len(df) or i <= busy_until:
            continue
        entry = o[i]
        risk = abs(entry - s["sl"])
        if risk <= 0 or (s["dir"] > 0 and s["sl"] >= entry) or \
                (s["dir"] < 0 and s["sl"] <= entry):
            continue
        tp = entry + s["dir"] * tp_r * risk
        exit_price, exit_idx, outcome = None, None, "timeout"
        last = min(i + timeout - 1, len(df) - 1)
        for j in range(i, last + 1):
            if s["dir"] > 0:
                if o[j] <= s["sl"]:
                    exit_price, exit_idx, outcome = o[j], j, "sl_gap"; break
                if o[j] >= tp:
                    exit_price, exit_idx, outcome = o[j], j, "tp_gap"; break
                hit_sl, hit_tp = l[j] <= s["sl"], h[j] >= tp
            else:
                if o[j] >= s["sl"]:
                    exit_price, exit_idx, outcome = o[j], j, "sl_gap"; break
                if o[j] <= tp:
                    exit_price, exit_idx, outcome = o[j], j, "tp_gap"; break
                hit_sl, hit_tp = h[j] >= s["sl"], l[j] <= tp
            if hit_sl:  # SL-first pessimistic if both
                exit_price, exit_idx, outcome = s["sl"], j, "sl"; break
            if hit_tp:
                exit_price, exit_idx, outcome = tp, j, "tp"; break
        if exit_price is None:
            exit_price, exit_idx = c[last], last
        gross_r = s["dir"] * (exit_price - entry) / risk
        cost_r = cost_frac(sym, tf) * entry / risk
        trades.append(dict(symbol=sym, tf=tf, group=s["group"],
                           signal_idx=s["idx"], entry_idx=i, exit_idx=exit_idx,
                           entry_time=str(df.datetime_utc.iloc[i]),
                           split=split_of(df.datetime_utc.iloc[i]),
                           dir=s["dir"], outcome=outcome,
                           gross_r=gross_r, cost_r=cost_r,
                           net_r=gross_r - cost_r))
        busy_until = exit_idx
    return trades


def summarize_trades(trades):
    rows = []
    if not trades:
        return rows
    df = pd.DataFrame(trades)
    for (group, tf, split), g in df.groupby(["group", "tf", "split"]):
        rows.append(dict(group=group, tf=tf, split=split, trades=len(g),
                         win_rate=float((g.net_r > 0).mean()),
                         exp_r=float(g.net_r.mean()),
                         median_r=float(g.net_r.median()),
                         total_r=float(g.net_r.sum()),
                         avg_cost_r=float(g.cost_r.mean()),
                         tp_rate=float(g.outcome.str.startswith("tp").mean()),
                         timeout_rate=float((g.outcome == "timeout").mean())))
    # pooled ALL tf row per group/split
    for (group, split), g in df.groupby(["group", "split"]):
        rows.append(dict(group=group, tf="D1+H4", split=split, trades=len(g),
                         win_rate=float((g.net_r > 0).mean()),
                         exp_r=float(g.net_r.mean()),
                         median_r=float(g.net_r.median()),
                         total_r=float(g.net_r.sum()),
                         avg_cost_r=float(g.cost_r.mean()),
                         tp_rate=float(g.outcome.str.startswith("tp").mean()),
                         timeout_rate=float((g.outcome == "timeout").mean())))
    return rows


def fwd_return_atr(df, signals, horizon=10):
    """Mean signed forward return (close[t+h]-close[t])/(dir*ATR[t])."""
    c = df.close.values
    a = atr_fn(df.high.values, df.low.values, c, 14)
    vals = []
    for s in signals:
        t = s["idx"]
        if t + horizon < len(df) and not np.isnan(a[t]) and a[t] > 0:
            vals.append((s["group"], split_of(df.datetime_utc.iloc[t]),
                         s["dir"] * (c[t + horizon] - c[t]) / a[t]))
    return vals


# ------------------------------------------------------------- S/R eval
def eval_level(h, l, c, t, level, atr_t, horizon=60, resolve=30):
    """Touch/bounce/break for one level known at bar t. Returns dict or
    None if level is too close (<=0.5 ATR) or too far (>6 ATR)."""
    dist = (level - c[t]) / atr_t
    if abs(dist) <= 0.5 or abs(dist) > 6:
        return None
    side = "resistance" if dist > 0 else "support"
    tol = 0.25 * atr_t
    end = min(t + horizon, len(c) - 1)
    touch = None
    for j in range(t + 1, end + 1):
        if (side == "support" and l[j] <= level + tol) or \
                (side == "resistance" and h[j] >= level - tol):
            touch = j
            break
    if touch is None:
        return dict(side=side, dist_atr=abs(dist), touched=0,
                    result="untouched")
    rend = min(touch + resolve, len(c) - 1)
    for j in range(touch + 1, rend + 1):
        if side == "support":
            if c[j] < level - 0.5 * atr_t:
                return dict(side=side, dist_atr=abs(dist), touched=1,
                            result="break")
            if h[j] >= level + 1.0 * atr_t:
                return dict(side=side, dist_atr=abs(dist), touched=1,
                            result="bounce")
        else:
            if c[j] > level + 0.5 * atr_t:
                return dict(side=side, dist_atr=abs(dist), touched=1,
                            result="break")
            if l[j] <= level - 1.0 * atr_t:
                return dict(side=side, dist_atr=abs(dist), touched=1,
                            result="bounce")
    return dict(side=side, dist_atr=abs(dist), touched=1, result="unresolved")


def sr_validation(symbols, tf, k=2, tol_atr=0.25, step=60):
    rows = []
    for sym in symbols:
        df = load_canonical(sym, tf)
        h, l, c = df.high.values, df.low.values, df.close.values
        a = atr_fn(h, l, c, 14)
        swings = find_swings(df, k=k)
        for t in range(600, len(df) - 61, step):
            if np.isnan(a[t]) or a[t] <= 0:
                continue
            levels = sr_levels(df, t, k=k, tol_atr=tol_atr,
                               swings=swings, atr_arr=a)
            for z in levels:
                ev = eval_level(h, l, c, t, z["level"], a[t])
                if ev is None:
                    continue
                # matched random level: shift 1..4 ATR either way
                shift = RNG.uniform(1.0, 4.0) * RNG.choice([-1, 1]) * a[t]
                ev_r = eval_level(h, l, c, t, z["level"] + shift, a[t])
                base = dict(symbol=sym, tf=tf, eval_idx=t,
                            eval_time=str(df.datetime_utc.iloc[t]),
                            split=split_of(df.datetime_utc.iloc[t]),
                            touches=z["touches"], strength=z["strength"],
                            age_bars=z["age_bars"], k=k, tol_atr=tol_atr)
                rows.append({**base, "kind": "real", **ev})
                if ev_r is not None:
                    rows.append({**base, "kind": "random", **ev_r})
    return pd.DataFrame(rows)


def sr_summary(df):
    rows = []
    for keys, g in df.groupby(["tf", "split", "kind"]):
        touched = g[g.touched == 1]
        resolved = touched[touched.result.isin(["bounce", "break"])]
        rows.append(dict(tf=keys[0], split=keys[1], kind=keys[2],
                         levels=len(g), touch_rate=float(g.touched.mean()),
                         resolved=len(resolved),
                         bounce_rate=float((resolved.result == "bounce").mean())
                         if len(resolved) else None,
                         unresolved_rate=float(
                             (touched.result == "unresolved").mean())
                         if len(touched) else None))
    return pd.DataFrame(rows)


# --------------------------------------------------------- novel ideas
def idea1_compression(df, sym, tf):
    """Donchian20 breakout, split by causal ATR% percentile (trailing 252)."""
    h, l, c = df.high.values, df.low.values, df.close.values
    a = atr_fn(h, l, c, 14)
    up, lo = donchian(h, l, 20)
    atr_pct = a / c
    sigs = {"donchian_all": [], "donchian_compressed": [],
            "donchian_mid": [], "donchian_expanded": []}
    for t in range(252, len(df) - 1):
        if np.isnan(up[t]) or np.isnan(a[t]) or a[t] <= 0:
            continue
        direction = 0
        if c[t] > up[t] and c[t - 1] <= up[t - 1]:
            direction = 1
        elif c[t] < lo[t] and c[t - 1] >= lo[t - 1]:
            direction = -1
        if direction == 0:
            continue
        window = atr_pct[t - 251:t + 1]
        window = window[~np.isnan(window)]
        pctile = float((window <= atr_pct[t]).mean() * 100)
        grp = ("donchian_compressed" if pctile <= 33 else
               "donchian_expanded" if pctile >= 67 else "donchian_mid")
        sig = dict(idx=t, dir=direction, sl=c[t] - direction * 1.5 * a[t])
        sigs["donchian_all"].append({**sig, "group": "donchian_all"})
        sigs[grp].append({**sig, "group": grp})
    trades, fwd = [], []
    for grp, ss in sigs.items():
        trades += simulate(df, ss, sym, tf, tp_r=2.0, timeout=60)
        fwd += fwd_return_atr(df, ss)
    return trades, fwd


def idea2_sweep(df, sym, tf):
    """Sweep-reclaim reversal vs BOS continuation (same 1.5R exit)."""
    h, l, c = df.high.values, df.low.values, df.close.values
    a = atr_fn(h, l, c, 14)
    events, sweeps = structure_events(df, k=2)
    sigs = {"sweep_reversal": [], "bos_continuation": []}
    for s in sweeps:
        t = s["idx"]
        if np.isnan(a[t]) or a[t] <= 0:
            continue
        if s["type"] == "sweep_high":
            direction, sl = -1, h[t] + 0.25 * a[t]
        else:
            direction, sl = 1, l[t] - 0.25 * a[t]
        risk_atr = abs(c[t] - sl) / a[t]
        if risk_atr < 0.3 or risk_atr > 2.5:
            continue
        sigs["sweep_reversal"].append(
            dict(idx=t, dir=direction, sl=sl, group="sweep_reversal"))
    for e in events:
        t = e["idx"]
        if np.isnan(a[t]) or a[t] <= 0:
            continue
        direction = 1 if e["type"].endswith("_up") else -1
        sigs["bos_continuation"].append(
            dict(idx=t, dir=direction, sl=c[t] - direction * 1.5 * a[t],
                 group="bos_continuation"))
    trades, fwd = [], []
    for grp, ss in sigs.items():
        trades += simulate(df, ss, sym, tf, tp_r=1.5, timeout=30)
        fwd += fwd_return_atr(df, ss)
    return trades, fwd


def idea3_fvg(df, sym, tf):
    """FVG first-retest entry (within 30 bars) vs entering at formation."""
    h, l, c = df.high.values, df.low.values, df.close.values
    a = atr_fn(h, l, c, 14)
    sigs = {"fvg_retest": [], "fvg_formation": []}
    for f in fair_value_gaps(df):
        t0 = f["idx"]
        if np.isnan(a[t0]) or a[t0] <= 0:
            continue
        direction = 1 if f["kind"] == "bullish" else -1
        sl = (f["zone_low"] - 0.25 * a[t0]) if direction > 0 \
            else (f["zone_high"] + 0.25 * a[t0])
        if 0.2 <= abs(c[t0] - sl) / a[t0] <= 3.0:
            sigs["fvg_formation"].append(
                dict(idx=t0, dir=direction, sl=sl, group="fvg_formation"))
        # first retest: price enters zone, close still on origin side
        for t in range(t0 + 1, min(t0 + 31, len(df) - 1)):
            if np.isnan(a[t]) or a[t] <= 0:
                continue
            entered = (l[t] <= f["zone_high"] and c[t] > f["zone_low"]) \
                if direction > 0 else \
                (h[t] >= f["zone_low"] and c[t] < f["zone_high"])
            broken = c[t] < f["zone_low"] if direction > 0 \
                else c[t] > f["zone_high"]
            if broken:
                break
            if entered:
                sl_r = (f["zone_low"] - 0.25 * a[t]) if direction > 0 \
                    else (f["zone_high"] + 0.25 * a[t])
                if 0.2 <= abs(c[t] - sl_r) / a[t] <= 3.0:
                    sigs["fvg_retest"].append(
                        dict(idx=t, dir=direction, sl=sl_r,
                             group="fvg_retest"))
                break
    trades, fwd = [], []
    for grp, ss in sigs.items():
        trades += simulate(df, ss, sym, tf, tp_r=1.5, timeout=30)
        fwd += fwd_return_atr(df, ss)
    return trades, fwd


def main():
    # ---- structure counts (D1/H4/W1)
    count_rows = []
    for sym in SYMS:
        for tf in ("W1", "D1", "H4"):
            df = load_canonical(sym, tf)
            sw = find_swings(df, k=2)
            ev, sweeps = structure_events(df, k=2)
            fvg = fair_value_gaps(df)
            ob = order_blocks(df)
            yrs = len(df) / {"W1": 52, "D1": 260, "H4": 1500}[tf]
            count_rows.append(dict(
                symbol=sym, tf=tf, bars=len(df), first=str(df.datetime_utc.iloc[0].date()),
                last=str(df.datetime_utc.iloc[-1].date()),
                swings=len(sw), swings_per_100bars=round(100 * len(sw) / len(df), 1),
                bos=sum(1 for e in ev if e["type"].startswith("BOS")),
                choch=sum(1 for e in ev if e["type"].startswith("CHoCH")),
                sweeps=len(sweeps), fvg=len(fvg), order_blocks=len(ob)))
            print(count_rows[-1])
    pd.DataFrame(count_rows).to_csv(f"{RES}/structure_counts.csv", index=False)

    # ---- FVG touch/fill descriptive (D1 pooled, 30-bar window)
    fvg_stats = []
    for sym in SYMS:
        df = load_canonical(sym, "D1")
        for f in fair_value_gaps(df):
            if f["idx"] + 30 >= len(df):
                continue
            status, ft = fvg_status(df, f, f["idx"] + 30)
            fvg_stats.append(dict(symbol=sym, kind=f["kind"], status=status,
                                  split=split_of(df.datetime_utc.iloc[f["idx"]]),
                                  size_atr=f["size_atr"]))
    fvg_df = pd.DataFrame(fvg_stats)
    fvg_df.to_csv(f"{RES}/fvg_descriptive.csv", index=False)
    print(fvg_df.groupby(["split", "status"]).size())

    # ---- S/R validation D1 + H4, sensitivity on D1
    sr_frames = []
    for tf in ("D1", "H4"):
        d = sr_validation(SYMS, tf)
        sr_frames.append(d)
        print(tf, len(d))
    sr = pd.concat(sr_frames, ignore_index=True)
    sr.to_csv(f"{RES}/sr_validation_levels.csv", index=False)
    summ = sr_summary(sr)
    summ.to_csv(f"{RES}/sr_validation_summary.csv", index=False)
    print(summ.to_string())

    sens_rows = []
    for k in (2, 3, 5):
        for tol in (0.15, 0.25, 0.40):
            d = sr_validation(SYMS, "D1", k=k, tol_atr=tol)
            s = sr_summary(d)
            s["k"], s["tol_atr"] = k, tol
            sens_rows.append(s)
            print("sens", k, tol)
    pd.concat(sens_rows, ignore_index=True).to_csv(
        f"{RES}/sr_sensitivity.csv", index=False)

    # freshness split (idea 4): real levels, D1+H4 pooled
    real = sr[(sr.kind == "real") & (sr.touched == 1) &
              sr.result.isin(["bounce", "break"])].copy()
    real["age_bucket"] = pd.cut(real.age_bars, [-1, 50, 150, 10 ** 9],
                                labels=["<=50", "51-150", ">150"])
    real["touch_bucket"] = pd.cut(real.touches, [1, 2, 3, 10 ** 9],
                                  labels=["2", "3", "4+"])
    fresh = []
    for col in ("age_bucket", "touch_bucket"):
        for (split, bucket), g in real.groupby(["split", col], observed=True):
            fresh.append(dict(split=split, dimension=col, bucket=str(bucket),
                              resolved=len(g),
                              bounce_rate=float((g.result == "bounce").mean())))
    pd.DataFrame(fresh).to_csv(f"{RES}/sr_freshness.csv", index=False)
    print(pd.DataFrame(fresh).to_string())

    # ---- novel ideas D1 + H4
    all_trades, all_fwd = [], []
    for sym in SYMS:
        for tf in ("D1", "H4"):
            df = load_canonical(sym, tf)
            for fn in (idea1_compression, idea2_sweep, idea3_fvg):
                tr, fw = fn(df, sym, tf)
                all_trades += tr
                all_fwd += [(sym, tf, g, sp, v) for g, sp, v in fw]
            print("ideas", sym, tf)
    trades_df = pd.DataFrame(all_trades)
    trades_df.to_csv(f"{RES}/idea_trades.csv", index=False)
    summ_i = pd.DataFrame(summarize_trades(all_trades))
    summ_i.to_csv(f"{RES}/idea_summary.csv", index=False)
    print(summ_i.to_string())
    fwd_df = pd.DataFrame(all_fwd, columns=["symbol", "tf", "group", "split",
                                            "fwd10_atr"])
    fwd_summ = (fwd_df.groupby(["group", "tf", "split"])
                .agg(n=("fwd10_atr", "size"), mean_fwd10_atr=("fwd10_atr", "mean"),
                     median_fwd10_atr=("fwd10_atr", "median"))
                .reset_index())
    fwd_summ.to_csv(f"{RES}/idea_forward_returns.csv", index=False)
    print(fwd_summ.to_string())

    # per-symbol OOS expectancy for the three headline variants (breadth)
    head = trades_df[(trades_df.split == "OOS") & (trades_df.tf == "D1")]
    breadth = (head.groupby(["group", "symbol"])
               .agg(trades=("net_r", "size"), exp_r=("net_r", "mean"))
               .reset_index())
    breadth.to_csv(f"{RES}/idea_breadth_oos_d1.csv", index=False)

    # ---- sample overlays
    for sym, tf in [("XAUUSD", "D1"), ("EURUSD", "H4"), ("BTC", "D1"),
                    ("USDJPY", "W1"), ("GBPUSD", "D1")]:
        df = load_canonical(sym, tf)
        ov = write_overlay(sym, tf, df, f"{OVL}/{sym}_{tf}_overlay.json",
                           window=500)
        print("overlay", sym, tf, "levels", len(ov["sr_levels"]),
              "trendlines", len(ov["trendlines"]), "swings", len(ov["swings"]),
              "events", len(ov["structure_events"]),
              "fvg", len(ov["fvg_zones"]), "ob", len(ov["order_blocks"]))

    meta = dict(seed=42, oos_start="2021-01-01",
                note="IS<=2020, OOS>=2021; costs per data_loader.cost_frac; "
                     "SL-first intrabar; non-overlapping per variant")
    with open(f"{RES}/run_meta.json", "w") as f:
        json.dump(meta, f, indent=1)


if __name__ == "__main__":
    main()
