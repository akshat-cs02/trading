#!/usr/bin/env python3
"""Gold SPOT risk-reward (RR) exit research.

Follow-up to strategies.py / STRATEGY_REPORT.md. Spot only; no futures and
no re-download. Entry signals are reused from the prior report's sensible
families. The new variable is the exit: fixed 1:1..1:5 targets and ladder
partial-booking exits where T1 books part of the position and the stop moves
to entry (breakeven), then trails to prior target levels.

Rules:
- Signal on bar close t; entry at bar t+1 open. One position at a time.
  After an RR exit, a fresh entry event is required (state strategies must
  reset/re-trigger; dip conditions may trigger again after the exit bar).
- Initial risk R = stop distance. ATR stops: 1.0x / 1.5x / 2.0x ATR(14)
  from the signal bar. Swing stop sensitivity: recent swing low minus
  0.1xATR, skipped if the resulting risk is outside 0.5x-3.5x ATR.
- Targets are entry + kR (long only). If a bar touches both current stop
  and next target, stop is assumed first (conservative). Gaps through a
  stop/target fill at the bar open. If a target fills inside a bar and the
  same bar's low is at/below the newly trailed stop, the remainder is
  assumed stopped in that bar.
- Costs: one round-trip cost on full original notional per trade
  (0.02% W1/D1/H4, 0.03% H1); partial exits do not multiply the % cost.
- IS = entry <=2020-12-31; OOS = entry >=2021-01-01; fixed-parameter
  walk-forward folds 2011-14 / 2015-18 / 2019-22 / 2023-26.
- Max holding periods are signal-specific (see SIGNALS) to stop stale
  mean-reversion trades locking the book indefinitely; timeout exits at
  that bar's close. Trades still open at data end are marked at last close.
Output: results_rr.csv (one row per config x window).
"""
import os
import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
SPLIT = pd.Timestamp("2021-01-01")
FOLDS = [("2011-2014", "2011-01-01", "2015-01-01"),
         ("2015-2018", "2015-01-01", "2019-01-01"),
         ("2019-2022", "2019-01-01", "2023-01-01"),
         ("2023-2026", "2023-01-01", "2027-01-01")]
COST = {"W1": 0.0002, "D1": 0.0002, "H4": 0.0002, "H1": 0.0003}


def load(name):
    df = pd.read_csv(os.path.join(BASE, name), parse_dates=["datetime_utc"])
    return df.sort_values("datetime_utc").reset_index(drop=True)


D1 = load("XAUUSD_D1_long.csv")
W1 = load("XAUUSD_W1_from_D1.csv")
H4 = load("XAUUSD_H4_merged.csv")
H1 = load("XAUUSD_H1_merged.csv")
DATA = {"W1": W1, "D1": D1, "H4": H4, "H1": H1}


def sma(s, n):
    return s.rolling(n).mean()


def rsi(close, n=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def atr(df, n=14):
    pc = df.close.shift(1)
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(),
                    (df.low - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def stoch(df, n=14, k=3):
    ll = df.low.rolling(n).min()
    hh = df.high.rolling(n).max()
    raw = 100 * (df.close - ll) / (hh - ll).replace(0, np.nan)
    return raw.rolling(k).mean()


def state_entries(state):
    """Entry events where a 0/1 state switches on."""
    s = pd.Series(np.asarray(state, dtype=float)).fillna(0).values > 0
    prev = np.r_[False, s[:-1]]
    return s & ~prev


def stateful_entries(entry_cond, exit_cond):
    """Entry events from a flat/long state machine (prior-report style)."""
    entry_cond = np.asarray(entry_cond, dtype=bool)
    exit_cond = np.asarray(exit_cond, dtype=bool)
    events = np.zeros(len(entry_cond), dtype=bool)
    cur = 0
    for t in range(len(entry_cond)):
        if cur == 0 and entry_cond[t]:
            cur = 1
            events[t] = True
        elif cur == 1 and exit_cond[t]:
            cur = 0
    return events


# --------------------------------------------------------------- entry signals
# name -> (timeframe, event array, max_hold_bars, description)
SIGNALS = {}

c = W1.close
SIGNALS["w_trend20"] = ("W1", state_entries(c > sma(c, 20)), 104,
                        "Weekly close crosses above 20-week MA")
SIGNALS["w_trend10"] = ("W1", state_entries(c > sma(c, 10)), 104,
                        "Weekly close crosses above 10-week MA")

c = D1.close
st = stoch(D1)
SIGNALS["d_stoch_rev"] = (
    "D1",
    stateful_entries((st < 20) & (c > sma(c, 200)), st > 80),
    30, "Daily stochastic <20 in uptrend (close>200DMA); reset >80")
r2 = rsi(c, 2)
SIGNALS["d_rsi2_rev"] = (
    "D1",
    stateful_entries((r2 < 10) & (c > sma(c, 200)), r2 > 70),
    30, "Daily RSI(2)<10 in uptrend; reset RSI(2)>70")
hi20 = D1.high.rolling(20).max().shift(1)
lo10 = D1.low.rolling(10).min().shift(1)
SIGNALS["d_donchian"] = (
    "D1", stateful_entries(c > hi20, c < lo10), 120,
    "Daily 20-day Donchian breakout; reset on 10-day low break")
SIGNALS["d_dip_uptrend"] = (
    "D1", ((c > sma(c, 200)) & (r2 < 15)).fillna(False).values, 30,
    "Daily dip-buy: close>200DMA and RSI(2)<15 (repeatable condition)")
SIGNALS["d_ma50_200"] = (
    "D1", state_entries(sma(c, 50) > sma(c, 200)), 120,
    "Daily 50DMA crosses above 200DMA (long only)")

c = H4.close
rh4 = rsi(c, 14)
d_trend = (D1.close > sma(D1.close, 50))
trend_map = pd.Series(d_trend.values, index=D1.datetime_utc.dt.normalize())
daily_trend_prev = trend_map.shift(1)  # prior calendar day: no same-day lookahead
h4_trend = H4.datetime_utc.dt.normalize().map(daily_trend_prev).fillna(False).values
SIGNALS["h4_mtf_pullback"] = (
    "H4",
    stateful_entries(h4_trend & (rh4 < 40).values,
                     ((rh4 > 65).values | ~h4_trend)),
    120, "H4 pullback RSI<40 while prior-day daily close>50DMA; reset RSI>65/trend off")

c = H1.close
r1 = rsi(c, 14)
SIGNALS["h1_dip_uptrend"] = (
    "H1", ((c > sma(c, 200)) & (r1 < 35)).fillna(False).values, 72,
    "H1 dip-buy: close>200HMA and RSI(14)<35 (repeatable condition)")

ATR = {tf: atr(df).values for tf, df in DATA.items()}
SWING_LOOKBACK = {"W1": 8, "D1": 10, "H4": 20, "H1": 24}
SWING_LOW = {tf: df.low.rolling(SWING_LOOKBACK[tf]).min().values
             for tf, df in DATA.items()}

# --------------------------------------------------------------- exit variants
# label -> list of (target_R, fraction_of_original_position)
EXITS = {f"fixed_{k}r": [(float(k), 1.0)] for k in range(1, 6)}
EXITS["ladder_1_2"] = [(1.0, 0.5), (2.0, 0.5)]
EXITS["ladder_1_2_3"] = [(1.0, 1 / 3), (2.0, 1 / 3), (3.0, 1 / 3)]
EXITS["ladder_1_to_5"] = [(float(k), 0.2) for k in range(1, 6)]

SL_VARIANTS = ["atr1.0", "atr1.5", "atr2.0", "swing"]


def simulate(df, events, tf, sl_variant, targets, max_hold):
    """Long-only RR simulation. Returns list of trade dicts."""
    o, h, l, cl = (df.open.values, df.high.values, df.low.values,
                   df.close.values)
    dts = df.datetime_utc
    a = ATR[tf]
    swing = SWING_LOW[tf]
    n = len(df)
    trades = []
    next_signal_ok = 0  # earliest signal index allowed (one position at a time)

    for t in np.flatnonzero(events):
        if t < next_signal_ok or t >= n - 1:
            continue
        if np.isnan(a[t]) or a[t] <= 0:
            continue
        entry_i = t + 1
        entry = o[entry_i]
        if sl_variant == "swing":
            if np.isnan(swing[t]):
                continue
            stop_px = swing[t] - 0.1 * a[t]
            risk = entry - stop_px
            if risk < 0.5 * a[t] or risk > 3.5 * a[t]:
                continue  # structure too tight/far: skip, sample is filtered
        else:
            mult = float(sl_variant[3:])
            risk = mult * a[t]
            stop_px = entry - risk
        if risk <= 0:
            continue

        remaining = 1.0
        gross_ret = 0.0
        gross_r = 0.0
        next_target = 0           # index into targets
        stop_r = -1.0             # current stop in R units vs entry
        hit = [False] * 5  # reached 1R..5R levels (filled or passed)
        be_stop = False
        initial_stop = False
        timeout = False
        exit_i = None
        last_i = min(n - 1, entry_i + max_hold - 1)

        def fill(frac, px):
            nonlocal gross_ret, gross_r, remaining
            gross_ret += frac * (px / entry - 1)
            gross_r += frac * (px - entry) / risk
            remaining -= frac

        for i in range(entry_i, last_i + 1):
            # --- gap handling at the open ---
            if o[i] <= stop_px:
                fill(remaining, o[i])
                if stop_r == 0.0 and hit[0]:
                    be_stop = True
                elif stop_r < 0:
                    initial_stop = True
                exit_i = i
                break
            while (next_target < len(targets)
                   and o[i] >= entry + targets[next_target][0] * risk):
                k_r, frac = targets[next_target]
                fill(frac, o[i])  # gapped beyond target: fill at open
                for lvl in range(1, 6):
                    if o[i] >= entry + lvl * risk:
                        hit[lvl - 1] = True
                next_target += 1
                if remaining <= 1e-12:
                    break
                # trail stop to previous target level (0R = breakeven)
                stop_r = targets[next_target - 2][0] if next_target >= 2 else 0.0
                stop_px = entry + stop_r * risk
            if remaining <= 1e-12:
                exit_i = i
                break
            # --- intrabar: stop first if both touched (conservative) ---
            if l[i] <= stop_px:
                fill(remaining, stop_px)
                if stop_r == 0.0 and hit[0]:
                    be_stop = True
                elif stop_r < 0:
                    initial_stop = True
                exit_i = i
                break
            stopped_after_partial = False
            while (next_target < len(targets)
                   and h[i] >= entry + targets[next_target][0] * risk):
                k_r, frac = targets[next_target]
                fill(frac, entry + k_r * risk)
                next_target += 1
                if remaining <= 1e-12:
                    break
                stop_r = targets[next_target - 2][0] if next_target >= 2 else 0.0
                stop_px = entry + stop_r * risk
                # Conservative ordering: if this bar's low also reached the
                # newly trailed stop, remainder stops before any higher
                # target in the same bar is assumed filled.
                if l[i] <= stop_px:
                    fill(remaining, stop_px)
                    if stop_r == 0.0:
                        be_stop = True
                    stopped_after_partial = True
                    break
            # reached levels (only up to what was actually filled/passed
            # before any same-bar trailed-stop exit)
            max_reached_r = (targets[next_target - 1][0]
                             if next_target > 0 else 0.0)
            if not stopped_after_partial:
                max_reached_r = max(max_reached_r,
                                    min(5.0, (h[i] - entry) / risk))
            for lvl in range(1, 6):
                if max_reached_r >= lvl:
                    hit[lvl - 1] = True
            if remaining <= 1e-12:
                exit_i = i
                break
            if i == last_i:
                fill(remaining, cl[i])
                timeout = last_i < n - 1
                exit_i = i
                break

        if exit_i is None:  # pragma: no cover - loop always exits
            exit_i = last_i
        trades.append(dict(
            entry_dt=dts.iloc[entry_i], exit_dt=dts.iloc[exit_i],
            gross_ret=gross_ret, gross_r=gross_r, risk_pct=risk / entry * 100,
            hold_bars=exit_i - entry_i + 1, hit=hit, be_stop=be_stop,
            initial_stop=initial_stop, timeout=timeout))
        next_signal_ok = exit_i  # signal at exit bar close may re-enter next open
    return trades


def metrics(trades, cost):
    if not trades:
        return dict(trades=0, win_rate=np.nan, net_pct=0.0, max_dd_pct=0.0,
                    profit_factor=np.nan, avg_win_pct=np.nan,
                    avg_loss_pct=np.nan, avg_win_r=np.nan, avg_loss_r=np.nan,
                    expectancy_r=np.nan, expectancy_pct=np.nan,
                    hit_t1_pct=np.nan, hit_t2_pct=np.nan, hit_t3_pct=np.nan,
                    hit_t4_pct=np.nan, hit_t5_pct=np.nan, be_stop_pct=np.nan,
                    initial_stop_pct=np.nan, timeout_pct=np.nan,
                    avg_hold_bars=np.nan, worst_pct=np.nan)
    gross = np.array([t["gross_ret"] for t in trades])
    net = gross - cost
    net_r = np.array([t["gross_r"] - cost / (t["risk_pct"] / 100)
                      for t in trades])
    eq = np.cumprod(1 + net)
    dd = (eq / np.maximum.accumulate(eq) - 1).min() * 100
    wins, losses = net > 0, net <= 0

    def hit_pct(level_idx):
        # only meaningful if the exit structure has that target level;
        # caller blanks it otherwise
        return float(np.mean([len(t["hit"]) > level_idx and t["hit"][level_idx]
                              for t in trades]) * 100)

    return dict(
        trades=len(net), win_rate=float(wins.mean() * 100),
        net_pct=float((eq[-1] - 1) * 100), max_dd_pct=float(dd),
        profit_factor=float(net[wins].sum() / -net[losses].sum())
        if losses.any() and net[losses].sum() < 0 else np.inf,
        avg_win_pct=float(net[wins].mean() * 100) if wins.any() else np.nan,
        avg_loss_pct=float(net[losses].mean() * 100) if losses.any() else np.nan,
        avg_win_r=float(net_r[wins].mean()) if wins.any() else np.nan,
        avg_loss_r=float(net_r[losses].mean()) if losses.any() else np.nan,
        expectancy_r=float(net_r.mean()),
        expectancy_pct=float(net.mean() * 100),
        hit_t1_pct=hit_pct(0), hit_t2_pct=hit_pct(1), hit_t3_pct=hit_pct(2),
        hit_t4_pct=hit_pct(3), hit_t5_pct=hit_pct(4),
        be_stop_pct=float(np.mean([t["be_stop"] for t in trades]) * 100),
        initial_stop_pct=float(np.mean([t["initial_stop"] for t in trades]) * 100),
        timeout_pct=float(np.mean([t["timeout"] for t in trades]) * 100),
        avg_hold_bars=float(np.mean([t["hold_bars"] for t in trades])),
        worst_pct=float(net.min() * 100))


def windows(trades):
    out = {"IS_<=2020": [t for t in trades if t["entry_dt"] < SPLIT],
           "OOS_2021+": [t for t in trades if t["entry_dt"] >= SPLIT],
           "ALL": trades}
    for name, a, b in FOLDS:
        out[f"WF_{name}"] = [t for t in trades
                             if pd.Timestamp(a) <= t["entry_dt"] < pd.Timestamp(b)]
    return out


RESULTS = []
ALL_TRADES = {}
for sig_name, (tf, events, max_hold, desc) in SIGNALS.items():
    df = DATA[tf]
    for sl in SL_VARIANTS:
        for exit_name, targets in EXITS.items():
            trades = simulate(df, events, tf, sl, targets, max_hold)
            cfg = f"{sig_name}__{sl}__{exit_name}"
            ALL_TRADES[cfg] = trades
            for wname, wt in windows(trades).items():
                m = metrics(wt, COST[tf])
                # blank hit rates for target levels this exit does not have
                for lvl in range(1, 6):
                    if lvl > max(k for k, _ in targets):
                        m[f"hit_t{lvl}_pct"] = np.nan
                if exit_name.startswith("fixed"):
                    m["be_stop_pct"] = np.nan
                RESULTS.append(dict(config=cfg, entry=sig_name, timeframe=tf,
                                    sl=sl, exit=exit_name, window=wname,
                                    cost_rt_pct=COST[tf] * 100,
                                    max_hold_bars=max_hold, **m))

res = pd.DataFrame(RESULTS)
res.to_csv(os.path.join(BASE, "results_rr.csv"), index=False)
print(f"{res.config.nunique()} configs, {len(res)} rows -> results_rr.csv")
for name, (tf, events, mh, desc) in SIGNALS.items():
    print(f"{name:18s} {tf:3s} raw entry events={int(events.sum()):5d} "
          f"max_hold={mh}  {desc}")

oos = res[res.window == "OOS_2021+"].copy()
pd.set_option("display.width", 250)
cols = ["config", "trades", "win_rate", "expectancy_r", "net_pct",
        "max_dd_pct", "profit_factor", "avg_win_r", "avg_loss_r",
        "hit_t1_pct", "hit_t2_pct", "hit_t3_pct", "be_stop_pct"]
print("\n=== OOS top 20 by expectancy_r (trades>=10) ===")
print(oos[oos.trades >= 10].sort_values("expectancy_r", ascending=False)
      [cols].head(20).to_string(index=False, float_format=lambda x: f"{x:.3f}"))
print("\n=== OOS top 20 by net_pct (trades>=10) ===")
print(oos[oos.trades >= 10].sort_values("net_pct", ascending=False)
      [cols].head(20).to_string(index=False, float_format=lambda x: f"{x:.3f}"))
print("\n=== OOS bottom 10 by net_pct (trades>=10) ===")
print(oos[oos.trades >= 10].sort_values("net_pct")
      [cols].head(10).to_string(index=False, float_format=lambda x: f"{x:.3f}"))

# paired ladder vs fixed comparison (same entry + SL), OOS, trades>=10 both
print("\n=== Paired ladder vs fixed (OOS, same entry+SL) ===")
idx = oos.set_index(["entry", "sl", "exit"])
for ladder, fixed in [("ladder_1_2", "fixed_2r"),
                      ("ladder_1_2_3", "fixed_3r"),
                      ("ladder_1_to_5", "fixed_5r"),
                      ("ladder_1_2", "fixed_1r")]:
    rows = []
    for (entry, sl), _ in oos.groupby(["entry", "sl"]):
        try:
            a, b = idx.loc[(entry, sl, ladder)], idx.loc[(entry, sl, fixed)]
        except KeyError:
            continue
        if a.trades >= 10 and b.trades >= 10:
            rows.append((a.expectancy_r - b.expectancy_r,
                         a.net_pct - b.net_pct, a.win_rate - b.win_rate,
                         a.max_dd_pct - b.max_dd_pct))
    if rows:
        r = np.array(rows)
        print(f"{ladder} vs {fixed}: pairs={len(rows)} "
              f"median dExpR={np.median(r[:,0]):+.3f} "
              f"mean dExpR={r[:,0].mean():+.3f} "
              f"exp improved {int((r[:,0]>0).sum())}/{len(rows)} | "
              f"median dNet={np.median(r[:,1]):+.1f}pp "
              f"net improved {int((r[:,1]>0).sum())}/{len(rows)} | "
              f"median dWin={np.median(r[:,2]):+.1f}pp | "
              f"median dDD={np.median(r[:,3]):+.1f}pp")

# fixed-RR ladder of breakeven win rates + realised OOS medians by exit type
print("\n=== OOS median by exit type (configs with trades>=10) ===")
print(oos[oos.trades >= 10].groupby("exit")
      [["trades", "win_rate", "expectancy_r", "net_pct", "max_dd_pct"]]
      .median().to_string(float_format=lambda x: f"{x:.3f}"))
print("\n=== OOS median by SL type (configs with trades>=10) ===")
print(oos[oos.trades >= 10].groupby("sl")
      [["trades", "win_rate", "expectancy_r", "net_pct", "max_dd_pct"]]
      .median().to_string(float_format=lambda x: f"{x:.3f}"))
