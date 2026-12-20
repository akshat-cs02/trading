#!/usr/bin/env python3
"""EXIT FRONTIER: exit engineering grid on 4 entry families.
RAW calculation only: no fees/spread/swap/brokerage deducted ($1 profit = $1).
$100 start, lot = max(0.01, floor(equity/100)*0.01). Demo/paper only.
First-touch exit resolution, same-bar SL+TP -> SL first, no lookahead
(signal on closed bar, entry next bar open).
Families:
 A london_orb  M15 OR 07-08 UTC, breakout close 08-12, SL 30pip/$3, 1/day portfolio
 B m5_scalp    M5 EMA9 retest full alignment 9/50/200, cap5/day (data 2024-03+ only)
 C sr_bounce   M15 24h S/R level touch + confirmation, swing SL, 1/day portfolio
 D donchian_d1 D1 Donchian20 breakout, SL 1.5ATR, 9 symbols
"""
import os, sys, math, itertools
import numpy as np, pandas as pd
sys.path.insert(0, "/home/hatch/workspace/trading-platform/research")
from engine import load_canonical  # canonical merged series, XAUUSD spot

OUT = os.path.dirname(os.path.abspath(__file__))
FG = "/home/hatch/workspace/forex-gold"; TP = "/home/hatch/workspace/trading-platform"
FX6 = ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD", "XAUUSD"]
ALL9 = FX6 + ["BTC", "ETH", "SOL"]
PIP = {"USDJPY": 0.01, "XAUUSD": 1.0}
def pip(sym): return PIP.get(sym, 0.0001)
def risk_usd(sym, entry, sl_dist):
    """$ risk at 0.01 lot."""
    if sym == "XAUUSD": return sl_dist * 1.0          # 1 oz
    if sym in ("BTC", "ETH", "SOL"): return sl_dist * 0.01  # 0.01 coin
    if sym in ("USDJPY", "USDCAD"): return sl_dist * 1000.0 / entry
    return sl_dist * 1000.0                            # EUR/GBP/AUD quote USD
def atr(h, l, c, n=14):
    pc = np.roll(c, 1); pc[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    return pd.Series(tr).ewm(alpha=1/n, adjust=False).mean().values

# ---------- entry event container ----------
# each trade: dict(family,sym,dir,entry_time,entry,sl_dist,risk,struct_r,atr_r,
#                  fav[],adv[],cls[] in R units from entry bar to max-hold end)
TRADES = []
def add_trade(fam, sym, d, t, entry, sl_dist, struct_dist, atr_val, bars):
    """bars: (o,h,l,c) arrays starting at entry bar."""
    if sl_dist <= 0 or len(bars[0]) == 0: return
    o, h, l, c = bars
    fav = (d * ((h if d > 0 else l) - entry) / sl_dist).astype(np.float64)
    adv = (d * ((l if d > 0 else h) - entry) / sl_dist).astype(np.float64)
    cls = (d * (c - entry) / sl_dist).astype(np.float64)
    TRADES.append(dict(family=fam, sym=sym, dir=d, time=pd.Timestamp(t),
                       entry=float(entry), sl_dist=float(sl_dist),
                       risk=float(risk_usd(sym, entry, sl_dist)),
                       struct_r=float(struct_dist / sl_dist) if struct_dist and struct_dist > 0 else np.nan,
                       atr_r=float(atr_val / sl_dist) if atr_val else np.nan,
                       fav=fav, adv=adv, cls=cls))

def eod_slice(df, i):
    """bars from i to last bar starting <21:00 same UTC day."""
    day = df.datetime_utc.iloc[i].normalize()
    end = day + pd.Timedelta(hours=21)
    j = i
    times = df.datetime_utc.values
    while j < len(df) and times[j] < np.datetime64(end): j += 1
    s = df.iloc[i:j]
    return (s.open.values, s.high.values, s.low.values, s.close.values)

# ---------- A: London ORB M15 ----------
def gen_orb():
    cand = []
    for sym in FX6:
        df = load_canonical(sym, "M15")
        df = df[df.datetime_utc >= "2019-01-01"].reset_index(drop=True)
        df["date"] = df.datetime_utc.dt.normalize(); df["hm"] = df.datetime_utc.dt.hour*60+df.datetime_utc.dt.minute
        a = atr(df.high.values, df.low.values, df.close.values)
        prev_day_hl = {}
        days = df.groupby("date").indices
        dates = sorted(days.keys())
        for di, date in enumerate(dates):
            idx = days[date]; sub = df.iloc[idx]
            orr = sub[(sub.hm >= 420) & (sub.hm < 480)]
            if len(orr) < 3: continue
            hi, lo = orr.high.max(), orr.low.min()
            brk = sub[(sub.hm >= 480) & (sub.hm < 720)]
            pd_h = pd_l = None
            if di > 0:
                psub = df.iloc[days[dates[di-1]]]; pd_h, pd_l = psub.high.max(), psub.low.min()
            for pos, row in brk.iterrows():
                d = 1 if row.close > hi else (-1 if row.close < lo else 0)
                if d == 0: continue
                ei = pos + 1
                if ei >= len(df) or df.datetime_utc.iloc[ei].normalize() != date: break
                entry = df.open.iloc[ei]
                sl_dist = 30 * pip(sym) if sym != "XAUUSD" else 3.0
                struct = (pd_h - entry) if d > 0 else (entry - pd_l) if pd_l is not None else (hi - lo)
                if struct is None or struct <= 0: struct = hi - lo
                cand.append((df.datetime_utc.iloc[ei], sym, d, ei, entry, sl_dist, struct, a[pos], df))
                break
    cand.sort(key=lambda x: x[0])
    seen = set()
    for t, sym, d, ei, entry, sl_dist, struct, av, df in cand:
        day = t.normalize()
        if day in seen: continue
        seen.add(day)
        add_trade("london_orb", sym, d, t, entry, sl_dist, struct, av, eod_slice(df, ei))

# ---------- B: M5 MA scalping ----------
def load_m5(sym):
    df = pd.read_csv(f"{FG}/forexsb/{sym}_M5.csv", parse_dates=["datetime_utc"])
    ref = f"{TP}/data/{sym}_M5_refresh_2026-12-13.csv"
    if os.path.exists(ref):
        df = pd.concat([df, pd.read_csv(ref, parse_dates=["datetime_utc"])], ignore_index=True)
    return df.sort_values("datetime_utc").drop_duplicates("datetime_utc", keep="last").reset_index(drop=True)

def gen_scalp():
    cand = []
    for sym in FX6:
        df = load_m5(sym)
        c, h, l, o = df.close.values, df.high.values, df.low.values, df.open.values
        cs = pd.Series(c)
        e9 = cs.ewm(span=9, adjust=False).mean().values
        e50 = cs.ewm(span=50, adjust=False).mean().values
        e200 = cs.ewm(span=200, adjust=False).mean().values
        a = atr(h, l, c)
        hm = (df.datetime_utc.dt.hour*60+df.datetime_utc.dt.minute).values
        # prior-48 extreme (struct target), shifted
        ph = pd.Series(h).rolling(48).max().shift(1).values
        pl = pd.Series(l).rolling(48).min().shift(1).values
        last_sig = -10**9
        for i in range(210, len(df)-1):
            if not (420 <= hm[i] <= 1230): continue
            for d in (1, -1):
                if d > 0 and not (e9[i] > e50[i] > e200[i]): continue
                if d < 0 and not (e9[i] < e50[i] < e200[i]): continue
                ema = e9[i]
                if d > 0:
                    touch = l[i] <= ema + 0.1*a[i] and l[i] >= ema - 0.5*a[i] and c[i] > ema and c[i] > o[i]
                    away = np.max(c[i-6:i] - e9[i-6:i]) >= 0.5*a[i]
                    sl = ema - 0.25*a[i]
                else:
                    touch = h[i] >= ema - 0.1*a[i] and h[i] <= ema + 0.5*a[i] and c[i] < ema and c[i] < o[i]
                    away = np.max(e9[i-6:i] - c[i-6:i]) >= 0.5*a[i]
                    sl = ema + 0.25*a[i]
                if not (touch and away): continue
                entry = o[i+1]; sl_dist = abs(entry - sl)
                if not (0.3*a[i] <= sl_dist <= 2.0*a[i]): continue
                if i - last_sig < 18: continue
                last_sig = i
                struct = (ph[i] - entry) if d > 0 else (entry - pl[i])
                cand.append((df.datetime_utc.iloc[i+1], sym, d, i+1, entry, sl_dist, struct, a[i], df))
                break
    cand.sort(key=lambda x: x[0])
    per_day = {}
    for t, sym, d, ei, entry, sl_dist, struct, av, df in cand:
        day = t.normalize()
        if per_day.get(day, 0) >= 5: continue
        per_day[day] = per_day.get(day, 0) + 1
        add_trade("m5_scalp", sym, d, t, entry, sl_dist, struct, av, eod_slice(df, ei))

# ---------- C: S/R bounce M15 (24h level, simplified vs trackE cluster zones) ----------
def gen_sr():
    cand = []
    for sym in FX6:
        df = load_canonical(sym, "M15")
        df = df[df.datetime_utc >= "2019-01-01"].reset_index(drop=True)
        c, h, l, o = df.close.values, df.high.values, df.low.values, df.open.values
        a = atr(h, l, c)
        sup = pd.Series(l).rolling(96).min().shift(4).values   # 24h support, excl last 4 bars
        res = pd.Series(h).rolling(96).max().shift(4).values
        hm = (df.datetime_utc.dt.hour*60+df.datetime_utc.dt.minute).values
        for i in range(110, len(df)-1):
            if not (420 <= hm[i] <= 1200): continue
            for d in (1, -1):
                if d > 0:
                    lvl = sup[i]
                    ok = (l[i] <= lvl + 0.1*a[i] and l[i] >= lvl - 0.5*a[i] and c[i] > lvl
                          and c[i] > o[i] and c[i-6] >= lvl + 0.8*a[i])
                    sl = min(l[i-2:i+1]) - 0.08*a[i]; struct_lvl = res[i]
                else:
                    lvl = res[i]
                    ok = (h[i] >= lvl - 0.1*a[i] and h[i] <= lvl + 0.5*a[i] and c[i] < lvl
                          and c[i] < o[i] and c[i-6] <= lvl - 0.8*a[i])
                    sl = max(h[i-2:i+1]) + 0.08*a[i]; struct_lvl = sup[i]
                if not ok: continue
                entry = o[i+1]; sl_dist = abs(entry - sl)
                r = risk_usd(sym, entry, sl_dist)
                if not (0.5 <= r <= 5.0): continue
                struct = (struct_lvl - entry) if d > 0 else (entry - struct_lvl)
                cand.append((df.datetime_utc.iloc[i+1], sym, d, i+1, entry, sl_dist, struct, a[i], df))
                break
    cand.sort(key=lambda x: x[0])
    seen = set()
    for t, sym, d, ei, entry, sl_dist, struct, av, df in cand:
        day = t.normalize()
        if day in seen: continue
        seen.add(day)
        add_trade("sr_bounce", sym, d, t, entry, sl_dist, struct, av, eod_slice(df, ei))

# ---------- D: Donchian D1 ----------
def gen_donchian():
    for sym in ALL9:
        df = load_canonical(sym, "D1").reset_index(drop=True)
        c, h, l, o = df.close.values, df.high.values, df.low.values, df.open.values
        a = atr(h, l, c)
        ph = pd.Series(h).rolling(20).max().shift(1).values
        pl = pd.Series(l).rolling(20).min().shift(1).values
        last = -10**9
        for i in range(30, len(df)-1):
            if df.datetime_utc.iloc[i] < pd.Timestamp("2015-01-01"): continue
            d = 0
            if c[i] > ph[i] and c[i-1] <= ph[i-1]: d = 1
            elif c[i] < pl[i] and c[i-1] >= pl[i-1]: d = -1
            if d == 0 or i - last < 10: continue
            last = i
            entry = o[i+1]; sl_dist = 1.5 * a[i]
            struct = ph[i] - pl[i]  # 20d range width as structure target distance
            j = min(len(df), i+1+90)
            bars = (o[i+1:j], h[i+1:j], l[i+1:j], c[i+1:j])
            add_trade("donchian_d1", sym, d, df.datetime_utc.iloc[i+1], entry, sl_dist, struct, a[i], bars)

# ---------- exit simulation (R units) ----------
def sim_exit(tr, kind, p):
    fav, adv, cls = tr["fav"], tr["adv"], tr["cls"]
    n = len(fav)
    tcap = p.get("tcap")
    if tcap: n = min(n, tcap)
    if kind == "fixed":
        rr = p["rr"] if p["rr"] is not None else min(max(tr["struct_r"], 0.05), 5.0)
        if np.isnan(rr): return None
        isl = np.argmax(adv[:n] <= -1.0); hsl = adv[isl] <= -1.0
        itp = np.argmax(fav[:n] >= rr); htp = fav[itp] >= rr
        if hsl and (not htp or isl <= itp): return -1.0   # same bar -> SL first
        if htp: return float(rr)
        return float(cls[n-1])
    # loop exits: trail / partial / BE
    stop = -1.0; peak = -np.inf; booked = 0.0; frac = 1.0
    act = p.get("act", 1.0); dist = p.get("dist", 1.0)
    if p.get("dist_atr"): dist = max(tr["atr_r"], 0.1)
    tp = p.get("tp"); part_at = p.get("part_at"); be_at = p.get("be_at")
    for k in range(n):
        # stop check first (same-bar conservative: stop before TP/partial/trail update)
        if adv[k] <= stop:
            return booked + frac * stop
        if tp is not None and fav[k] >= tp:
            return booked + frac * tp
        if part_at is not None and frac == 1.0 and fav[k] >= part_at:
            booked += 0.5 * part_at; frac = 0.5; stop = max(stop, 0.0)
        if be_at is not None and fav[k] >= be_at:
            stop = max(stop, 0.0)
        peak = max(peak, fav[k])
        if kind == "trail" and peak >= act:
            stop = max(stop, peak - dist)
        # same-bar conservative: if this bar's adverse extreme reaches the
        # newly-raised stop (BE/trail), assume favourable extreme came first
        # and the raised stop was hit within the same bar.
        if adv[k] <= stop:
            return booked + frac * stop
    return booked + frac * float(cls[n-1])

def exit_grid(fam):
    g = []
    for rr in [0.25, 0.5, 0.75, 1, 1.5, 2, 3, 5]:
        g.append((f"fixed_RR{rr}", "fixed", dict(rr=rr)))
    g.append(("struct_next_cap5", "fixed", dict(rr=None)))
    g.append(("trail_act1_dist1R", "trail", dict(act=1.0, dist=1.0)))
    g.append(("trail_act0.5_dist0.5R", "trail", dict(act=0.5, dist=0.5)))
    g.append(("trail_act1_dist2R", "trail", dict(act=1.0, dist=2.0)))
    g.append(("trail_act1_distATR", "trail", dict(act=1.0, dist_atr=True)))
    g.append(("partial50@1R_BE_restRR2", "loop", dict(part_at=1.0, tp=2.0)))
    g.append(("partial50@1R_BE_restRR3", "loop", dict(part_at=1.0, tp=3.0)))
    g.append(("partial50@0.5R_BE_restRR2", "loop", dict(part_at=0.5, tp=2.0)))
    g.append(("partial50@1R_BE_restTrail1R", "trail", dict(part_at=1.0, act=1.0, dist=1.0)))
    g.append(("BE@1R_RR2", "loop", dict(be_at=1.0, tp=2.0)))
    g.append(("BE@1R_RR3", "loop", dict(be_at=1.0, tp=3.0)))
    tcaps = {"london_orb": [8, 16], "m5_scalp": [6, 12, 24], "sr_bounce": [8, 16, 32],
             "donchian_d1": [5, 10, 20, 40]}[fam]
    for tc in tcaps:
        for rr in [1, 2]:
            g.append((f"fixed_RR{rr}_time{tc}bars", "fixed", dict(rr=rr, tcap=tc)))
    g.append(("time_only_" + str(tcaps[len(tcaps)//2]) + "bars_SLonly", "fixed", dict(rr=1e9, tcap=tcaps[len(tcaps)//2])))
    return g

# ---------- metrics with scaling lot ----------
def equity_sim(pnl01, times):
    """pnl01: $ pnl at 0.01 lot, chronological. Returns equity path, monthly % series."""
    eq = 100.0; path = [100.0]; ruined = False
    month_pnl = {}; month_start_eq = {}
    for p, t in zip(pnl01, times):
        m = (t.year, t.month)
        if m not in month_start_eq: month_start_eq[m] = eq; month_pnl[m] = 0.0
        if ruined:
            path.append(eq); continue
        factor = max(1, math.floor(eq / 100.0))
        delta = p * factor
        eq += delta; month_pnl[m] += delta
        if eq <= 0: ruined = True
        path.append(eq)
    months = sorted(month_pnl)
    mpct = [max(month_pnl[m] / month_start_eq[m] * 100, -100.0) if month_start_eq[m] > 0 else -100.0 for m in months]
    return np.array(path), np.array(mpct), months

def mc_ruin(pnl01, trades_per_year, seed=7, paths=2000):
    if len(pnl01) < 20: return np.nan, np.nan
    rng = np.random.default_rng(seed)
    steps = max(10, int(round(trades_per_year)))
    draws = rng.choice(pnl01, size=(paths, steps), replace=True)
    eq = np.full(paths, 100.0); alive = np.ones(paths, bool)
    halved = np.zeros(paths, bool); ruined = np.zeros(paths, bool)
    for s in range(steps):
        factor = np.maximum(1, np.floor(np.maximum(eq, 0) / 100.0))
        eq = np.where(alive, eq + draws[:, s] * factor, eq)
        halved |= alive & (eq <= 50); ruined |= alive & (eq <= 0)
        alive &= eq > 0
    return float(ruined.mean()*100), float(halved.mean()*100)

def metrics(trades, R, period_mask, do_mc=False):
    idx = [i for i in range(len(trades)) if period_mask[i] and R[i] is not None]
    if len(idx) < 10: return None
    r = np.array([R[i] for i in idx]); risk = np.array([trades[i]["risk"] for i in idx])
    times = [trades[i]["time"] for i in idx]
    pnl01 = r * risk
    path, mpct, months = equity_sim(pnl01, times)
    peak = np.maximum.accumulate(path); dd = (path - peak) / np.maximum(peak, 1e-9) * 100
    span_days = max((times[-1] - times[0]).days, 1)
    tpy = len(idx) / (span_days / 365.25)
    # fixed-base monthly (0.01 lot, $100 base, non-compounding) - path-independent
    mp = {}
    for p, t in zip(pnl01, times): mp.setdefault((t.year, t.month), 0.0); mp[(t.year, t.month)] += p
    mpv = np.array(list(mp.values()))
    ruin = halve = np.nan
    if do_mc: ruin, halve = mc_ruin(pnl01, tpy)
    return dict(n=len(idx), win=float((r > 0).mean()*100), expR=float(r.mean()),
                avg_winR=float(r[r > 0].mean()) if (r > 0).any() else 0,
                avg_lossR=float(r[r <= 0].mean()) if (r <= 0).any() else 0,
                avg_risk=float(risk.mean()), trades_day=float(len(idx)/max(span_days*5/7,1)),
                avg_month_pct=float(mpct.mean()), med_month_pct=float(np.median(mpct)),
                pct_months_ge10=float((mpct >= 10).mean()*100),
                pct_months_pos=float((mpct > 0).mean()*100),
                worst_month_pct=float(mpct.min()), maxdd_pct=float(dd.min()),
                final_eq=float(path[-1]), ruin12=ruin, halve12=halve,
                avg_month_pct_base=float(mpv.mean()), pct_months_ge10_base=float((mpv>=10).mean()*100),
                worst_month_base=float(mpv.min()), total_pnl01=float(pnl01.sum()))

def main():
    gen_orb(); print("orb done", len(TRADES), flush=True)
    gen_scalp(); print("scalp done", len(TRADES), flush=True)
    gen_sr(); print("sr done", len(TRADES), flush=True)
    gen_donchian(); print("donch done", len(TRADES), flush=True)
    rows = []; trade_store = {}
    for fam in ["london_orb", "m5_scalp", "sr_bounce", "donchian_d1"]:
        trades = sorted([t for t in TRADES if t["family"] == fam], key=lambda x: x["time"])
        if fam == "m5_scalp":
            is_mask = [t["time"] < pd.Timestamp("2025-01-01") for t in trades]
            oos_mask = [not m for m in is_mask]
        else:
            is_mask = [t["time"] < pd.Timestamp("2021-01-01") for t in trades]
            oos_mask = [not m for m in is_mask]
        print(fam, len(trades), "IS", sum(is_mask), "OOS", sum(oos_mask),
              trades[0]["time"], trades[-1]["time"], flush=True)
        for name, kind, p in exit_grid(fam):
            R = [sim_exit(t, kind, p) for t in trades]
            trade_store[(fam, name)] = (trades, R)
            mi = metrics(trades, R, is_mask)
            mo = metrics(trades, R, oos_mask, do_mc=True)
            if mo is None: continue
            folds = {}
            for y in range(2019, 2027):
                m = [t["time"].year == y for t in trades]
                if sum(m) >= 10:
                    rr = [R[i] for i in range(len(trades)) if m[i] and R[i] is not None]
                    folds[y] = float(np.mean(rr))
            oos_years = [y for y in folds if (y >= 2025 if fam == "m5_scalp" else y >= 2021)]
            rows.append(dict(family=fam, exit=name,
                             is_n=mi["n"] if mi else 0, is_expR=mi["expR"] if mi else np.nan,
                             is_win=mi["win"] if mi else np.nan,
                             **{f"oos_{k}": v for k, v in mo.items()},
                             folds_pos=f"{sum(1 for y in oos_years if folds[y]>0)}/{len(oos_years)}",
                             folds=";".join(f"{y}:{folds[y]:+.3f}" for y in sorted(folds))))
    res = pd.DataFrame(rows)
    res.to_csv(f"{OUT}/exit_frontier_results.csv", index=False)
    print(res.groupby("family").size())
    # decomposition for top OOS config per family (by avg_month_pct, n>=100) + sweet spot candidates
    dec = []
    for fam in res.family.unique():
        sub = res[(res.family == fam) & (res.oos_n >= 100)].sort_values("oos_expR", ascending=False)
        for name in list(sub.exit[:2]):
            trades, R = trade_store[(fam, name)]
            oos = [(t, r) for t, r in zip(trades, R)
                   if r is not None and t["time"] >= pd.Timestamp("2025-01-01" if fam == "m5_scalp" else "2021-01-01")]
            for dim, key in [("symbol", lambda t: t["sym"]), ("direction", lambda t: "long" if t["dir"] > 0 else "short"),
                             ("year", lambda t: str(t["time"].year))]:
                groups = {}
                for t, r in oos: groups.setdefault(key(t), []).append((t, r))
                for g, items in sorted(groups.items()):
                    rr = np.array([r for _, r in items]); pnl = np.array([r*t["risk"] for t, r in items])
                    dec.append(dict(family=fam, exit=name, dim=dim, group=g, n=len(items),
                                    win=float((rr > 0).mean()*100), expR=float(rr.mean()),
                                    pnl01=float(pnl.sum())))
            # ex-best-symbol
            bysym = {}
            for t, r in oos: bysym.setdefault(t["sym"], 0.0); bysym[t["sym"]] += r*t["risk"]
            best = max(bysym, key=bysym.get)
            rest = [(t, r) for t, r in oos if t["sym"] != best]
            rr = np.array([r for _, r in rest]); pnl01 = np.array([r*t["risk"] for t, r in rest])
            path, mpct, _ = equity_sim(pnl01, [t["time"] for t, _ in rest])
            dec.append(dict(family=fam, exit=name, dim="ex_best_symbol", group=f"ex-{best}",
                            n=len(rest), win=float((rr > 0).mean()*100), expR=float(rr.mean()),
                            pnl01=float(pnl01.sum()), final_eq=float(path[-1]),
                            avg_month_pct=float(mpct.mean())))
    pd.DataFrame(dec).to_csv(f"{OUT}/decomposition.csv", index=False)
    # dump top-config trades for audit
    top = res[res.family=="london_orb"].sort_values("oos_expR", ascending=False).iloc[0]
    trades, R = trade_store[(top.family, top.exit)]
    pd.DataFrame([dict(family=t["family"], sym=t["sym"], dir=t["dir"], time=t["time"],
                       entry=t["entry"], sl_dist=t["sl_dist"], risk=t["risk"], R=r)
                  for t, r in zip(trades, R)]).to_csv(f"{OUT}/top_config_trades.csv", index=False)
    print(res.sort_values("oos_avg_month_pct", ascending=False).head(15).to_string())

if __name__ == "__main__":
    main()
