#!/usr/bin/env python3
"""Multi-entry + 2-SL day-stop backtest (user rule, 14 Dec 2026).

Rule: din me jitni entries milein saari lo (koi 1-trade/day rule nahi),
lekin din me 2 stop-loss hit ho jayein to uske baad us din ek bhi naya
trade nahi. Open trades normally close honge.

RAW calculation only (koi fees/brokerage/spread/swap nahi, $1 = $1).
$100 start, lot = max(0.01, floor(equity/100)*0.01) equity ke saath scale.
Intraday forex+gold (+ICT crypto symbols jahan original config me the),
long+short, same-day exit, demo/paper only, koi guarantee nahi.

Sequencing: candidates ke outcomes pehle se simulate (fixed exits, outcome
acceptance se independent hai), phir chronological portfolio simulator:
entry time order me entries, exits entry se pehle process (SL count exit
time par badhta hai), trigger ke baad naye entries block, open close hote
rahenge. Ek symbol par ek samay me ek position. Margin check: open margin
(1:100 approx) <= realized equity. Exit time = exit bar ka end approx.
"""
import os, sys, math, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
sys.path.insert(0, "/home/hatch/workspace/trading-platform/research")
from engine import load_canonical

OUT = os.path.dirname(os.path.abspath(__file__))
FG = "/home/hatch/workspace/forex-gold"; TP = "/home/hatch/workspace/trading-platform"
FX6 = ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD", "XAUUSD"]
PIP = {"USDJPY": 0.01, "XAUUSD": 1.0}
LIQ = {s: k for k, s in enumerate(["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "XAUUSD"])}
CUT = pd.Timestamp("2026-12-01")  # complete months through Nov 2026

def pip(sym): return PIP.get(sym, 0.0001)
def pnl01(sym, entry, px, d):
    if sym in ("USDJPY", "USDCAD"): return 1000.0 * (px - entry) * d / px
    if sym == "XAUUSD": return 1.0 * (px - entry) * d
    if sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT"): return 0.01 * (px - entry) * d
    return 1000.0 * (px - entry) * d
def risk01(sym, entry, sl_dist):
    if sym == "XAUUSD": return sl_dist
    if sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT"): return sl_dist * 0.01
    if sym in ("USDJPY", "USDCAD"): return sl_dist * 1000.0 / entry
    return sl_dist * 1000.0
def margin01(sym, entry):
    if sym == "XAUUSD": return entry / 100.0          # 1 oz, 1:100
    if sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT"): return entry * 0.01 / 100.0
    return 10.0                                        # 1000 units notional /100
def atr(h, l, c, n=14):
    pc = np.roll(c, 1); pc[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    return pd.Series(tr).ewm(alpha=1/n, adjust=False).mean().values

# ---------------- ORB candidates (shadow definition, all crossings) ----------------
def orb_candidates(rr):
    rows = []
    for sym in FX6:
        df = load_canonical(sym, "M15")
        df = df[df.datetime_utc >= "2019-01-01"].reset_index(drop=True)
        t = df.datetime_utc; o, h, l, c = (df[x].values.astype(float) for x in ("open", "high", "low", "close"))
        a = atr(h, l, c)
        day = t.dt.normalize(); hour = t.dt.hour.values; wd = t.dt.weekday.values
        sub = pd.DataFrame({"day": day, "h": h, "l": l, "hour": hour})
        agg = sub[(sub.hour >= 7) & (sub.hour < 8)].groupby("day").agg(hi=("h", "max"), lo=("l", "min"))
        hi = day.map(agg.hi).values; lo = day.map(agg.lo).values
        eod = {}
        for i in np.where(hour < 21)[0]: eod[day.iloc[i]] = int(i)
        seen_dir, seen_sym = set(), set()
        for i in range(1, len(df) - 1):
            if not (8 <= hour[i] < 16 and wd[i] < 5 and np.isfinite(hi[i])): continue
            d = 0
            if c[i] > hi[i] + 0.05 * a[i] and c[i-1] <= hi[i] + 0.05 * a[i-1]: d = 1
            elif c[i] < lo[i] - 0.05 * a[i] and c[i-1] >= lo[i] - 0.05 * a[i-1]: d = -1
            if not d: continue
            e = i + 1
            if day.iloc[e] != day.iloc[i]: continue
            entry = o[e]; dist = 3.0 if sym == "XAUUSD" else 30 * pip(sym)
            sl, tp = entry - d * dist, entry + d * rr * dist
            last = eod.get(day.iloc[e], e)
            if last < e: continue
            oo, hh, ll = o[e:last+1], h[e:last+1], l[e:last+1]
            if d == 1: g_sl, g_tp, h_sl, h_tp = oo <= sl, oo >= tp, ll <= sl, hh >= tp
            else:      g_sl, g_tp, h_sl, h_tp = oo >= sl, oo <= tp, hh >= sl, ll <= tp
            ev = g_sl | g_tp | h_sl | h_tp
            if ev.any():
                j = int(np.argmax(ev)); jj = e + j
                if g_sl[j]: px, reason = oo[j], "sl"
                elif g_tp[j]: px, reason = oo[j], "tp"
                elif h_sl[j]: px, reason = sl, "sl"
                else: px, reason = tp, "tp"
            else:
                jj, px, reason = last, c[last], "eod"
            dy = day.iloc[i]
            pool = "all_cross"
            if (dy, sym) not in seen_sym: pool = "first_sym"
            if (dy, sym, d) not in seen_dir and pool == "all_cross": pool = "first_dir_only"
            seen_sym.add((dy, sym)); seen_dir.add((dy, sym, d))
            rows.append(dict(symbol=sym, entry_time=t.iloc[e],
                             exit_time=t.iloc[jj] + pd.Timedelta(minutes=15),
                             pnl01=pnl01(sym, entry, px, d), risk01=risk01(sym, entry, dist),
                             is_sl=(reason == "sl"), margin01=margin01(sym, entry),
                             pool=pool, prio=LIQ[sym], weight=1.0))
    return pd.DataFrame(rows)

# ---------------- M5 scalp candidates (EMA9 retest, trail 0.5/0.5) ----------------
def load_m5(sym):
    df = pd.read_csv(f"{FG}/forexsb/{sym}_M5.csv", parse_dates=["datetime_utc"])
    ref = f"{TP}/data/{sym}_M5_refresh_2026-12-13.csv"
    if os.path.exists(ref):
        df = pd.concat([df, pd.read_csv(ref, parse_dates=["datetime_utc"])], ignore_index=True)
    return df.sort_values("datetime_utc").drop_duplicates("datetime_utc", keep="last").reset_index(drop=True)

def scalp_candidates():
    rows = []
    for sym in FX6:
        df = load_m5(sym)
        c, h, l, o = df.close.values, df.high.values, df.low.values, df.open.values
        cs = pd.Series(c)
        e9 = cs.ewm(span=9, adjust=False).mean().values
        e50 = cs.ewm(span=50, adjust=False).mean().values
        e200 = cs.ewm(span=200, adjust=False).mean().values
        a = atr(h, l, c)
        t = df.datetime_utc; day = t.dt.normalize()
        hm = (t.dt.hour * 60 + t.dt.minute).values
        eod = {}
        for i in np.where(t.dt.hour.values < 21)[0]: eod[day.iloc[i]] = int(i)
        last_sig = -10**9
        for i in range(210, len(df) - 1):
            if not (420 <= hm[i] <= 1230): continue
            for d in (1, -1):
                if d > 0 and not (e9[i] > e50[i] > e200[i]): continue
                if d < 0 and not (e9[i] < e50[i] < e200[i]): continue
                ema = e9[i]
                if d > 0:
                    touch = l[i] <= ema + 0.1*a[i] and l[i] >= ema - 0.5*a[i] and c[i] > ema and c[i] > o[i]
                    away = np.max(c[i-6:i] - e9[i-6:i]) >= 0.5*a[i]; sl = ema - 0.25*a[i]
                else:
                    touch = h[i] >= ema - 0.1*a[i] and h[i] <= ema + 0.5*a[i] and c[i] < ema and c[i] < o[i]
                    away = np.max(e9[i-6:i] - c[i-6:i]) >= 0.5*a[i]; sl = ema + 0.25*a[i]
                if not (touch and away): continue
                entry = o[i+1]; dist = abs(entry - sl)
                if not (0.3*a[i] <= dist <= 2.0*a[i]): continue
                if i - last_sig < 18: continue
                last_sig = i
                e = i + 1; last = eod.get(day.iloc[e], e)
                if last < e or day.iloc[e] != day.iloc[i]: break
                fav = (d * ((h[e:last+1] if d > 0 else l[e:last+1]) - entry) / dist)
                adv = (d * ((l[e:last+1] if d > 0 else h[e:last+1]) - entry) / dist)
                cls = (d * (c[e:last+1] - entry) / dist)
                stop, peak, R, jj = -1.0, -np.inf, None, last
                for k in range(len(fav)):
                    if adv[k] <= stop: R, jj = stop, e + k; break
                    peak = max(peak, fav[k])
                    if peak >= 0.5: stop = max(stop, peak - 0.5)
                    if adv[k] <= stop: R, jj = stop, e + k; break
                if R is None: R, jj = float(cls[-1]), last
                rows.append(dict(symbol=sym, entry_time=t.iloc[e],
                                 exit_time=t.iloc[jj] + pd.Timedelta(minutes=5),
                                 pnl01=R * risk01(sym, entry, dist), risk01=risk01(sym, entry, dist),
                                 is_sl=(R <= -0.999), margin01=margin01(sym, entry),
                                 pool="all", prio=LIQ[sym], weight=1.0))
                break
    return pd.DataFrame(rows)

# ---------------- ICT sweep+FVG + ML meta RR2 take-set (WF recompute) ----------------
def ict_candidates():
    from sklearn.ensemble import HistGradientBoostingClassifier
    ALL = pd.read_pickle(f"{TP}/freestyle/ml_meta/all_signals.pkl")
    D = ALL[(ALL.family == "ict_sweep_fvg") & (ALL.tf == "M15")].copy()
    D["entry_time"] = pd.to_datetime(D.entry_time); D["exit_2.0"] = pd.to_datetime(D["exit_2.0"])
    FEATS = [c for c in ALL.columns if c not in
             ["entry_time", "exit_time_max", "entry", "sl_dist", "symbol", "tf", "family",
              "direction", "signal_time", "usd_per_R_001"]
             and not c.startswith("R_") and not c.startswith("exit_")]
    D["y"] = (D["R_2.0"] > 0).astype(int)
    def make(): return HistGradientBoostingClassifier(max_iter=150, learning_rate=0.05,
                        max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=1.0, random_state=7)
    def pick_th(prob, R):
        best = (None, -9)
        for th in np.quantile(prob, np.linspace(0.05, 0.9, 35)):
            m = prob >= th
            if m.sum() < 150 or m.mean() < 0.08 or m.mean() > 0.75: continue
            if R[m].mean() > best[1]: best = (float(th), float(R[m].mean()))
        return best[0] if best[0] is not None else float(np.median(prob))
    probs = np.full(len(D), np.nan); th_row = np.full(len(D), np.nan)
    for Y in [2021, 2022, 2023, 2024, 2025, 2026]:
        tr = (D.entry_time < pd.Timestamp(f"{Y}-01-01") - pd.Timedelta(days=5)).values
        te = (D.entry_time.dt.year == Y).values
        if tr.sum() < 500 or te.sum() < 50: continue
        Xtr, ytr, Rtr = D.loc[tr, FEATS].values, D.loc[tr, "y"].values, D.loc[tr, "R_2.0"].values
        cut = int(len(Xtr) * 0.8)
        m0 = make(); m0.fit(Xtr[:cut], ytr[:cut])
        th = pick_th(m0.predict_proba(Xtr[cut:])[:, 1], Rtr[cut:])
        m = make(); m.fit(Xtr, ytr)
        probs[te] = m.predict_proba(D.loc[te, FEATS].values)[:, 1]; th_row[te] = th
    D["prob"], D["th"] = probs, th_row
    sel = D[D.prob.notna() & (D.prob >= D.th)].copy()
    print(f"ICT take-set n={len(sel)} win={(sel['R_2.0']>0).mean()*100:.1f} expR={sel['R_2.0'].mean():.3f}")
    rows = []
    for _, r in sel.iterrows():
        rk = risk01(r.symbol, r.entry, r.sl_dist)
        rows.append(dict(symbol=r.symbol, entry_time=r.entry_time,
                         exit_time=r["exit_2.0"] + pd.Timedelta(minutes=15),
                         pnl01=r["R_2.0"] * rk, risk01=rk, is_sl=(r["R_2.0"] <= -0.999),
                         margin01=margin01(r.symbol, r.entry), pool="all",
                         prio=LIQ.get(r.symbol, 6), weight=1.0))
    return pd.DataFrame(rows)

# ---------------- chronological portfolio simulator ----------------
def simulate(cand, start, max_per_day=None, sl_stop=None, daily_target_pct=None,
             conc_cap=5, margin_on=True, fixed_unit=False):
    df = cand[(cand.entry_time >= start) & (cand.entry_time < CUT)].copy()
    df = df.sort_values(["entry_time", "prio"], kind="stable").reset_index(drop=True)
    eq = 100.0; open_pos = []  # dicts: exit, symbol, margin, pnl_scaled, is_sl, day
    taken, curve = [], [(start, 100.0)]
    sl_count, day_pnl, day_start_eq, day_n = {}, {}, {}, {}
    blocked = {"daystop": 0, "target": 0, "conc": 0, "symbol": 0, "margin": 0, "cap": 0}
    trigger_days = set()
    def process_exits(upto):
        nonlocal eq
        still = []
        for p in sorted(open_pos, key=lambda x: x["exit"]):
            if p["exit"] <= upto:
                eq += p["pnl_scaled"]; curve.append((p["exit"], eq))
                day_pnl[p["day"]] = day_pnl.get(p["day"], 0.0) + p["pnl_scaled"]
                if p["is_sl"]:
                    sl_count[p["day"]] = sl_count.get(p["day"], 0) + 1
                    if sl_stop and sl_count[p["day"]] >= sl_stop: trigger_days.add(p["day"])
            else: still.append(p)
        open_pos[:] = still
    for _, r in df.iterrows():
        t = r.entry_time; day = t.normalize()
        process_exits(t)
        if day not in day_start_eq: day_start_eq[day] = eq
        if not fixed_unit and eq < 20.0: break  # ruin stop (shadow rule)
        if max_per_day and day_n.get(day, 0) >= max_per_day:
            blocked["cap"] += 1; continue
        if sl_stop and sl_count.get(day, 0) >= sl_stop:
            blocked["daystop"] += 1; continue
        if daily_target_pct and day_pnl.get(day, 0.0) >= daily_target_pct * day_start_eq[day]:
            blocked["target"] += 1; continue
        if any(p["symbol"] == r.symbol for p in open_pos):
            blocked["symbol"] += 1; continue
        if conc_cap and len(open_pos) >= conc_cap:
            blocked["conc"] += 1; continue
        units = r.weight if fixed_unit else max(1, math.floor(eq / 100.0)) * r.weight
        marg = r.margin01 * units
        if margin_on and sum(p["margin"] for p in open_pos) + marg > eq:
            blocked["margin"] += 1; continue
        pnl_scaled = r.pnl01 * units
        open_pos.append(dict(exit=r.exit_time, symbol=r.symbol, margin=marg,
                             pnl_scaled=pnl_scaled, is_sl=bool(r.is_sl), day=day))
        day_n[day] = day_n.get(day, 0) + 1
        taken.append(dict(entry_time=t, exit_time=r.exit_time, symbol=r.symbol,
                          pnl01=r.pnl01 * r.weight, pnl_scaled=pnl_scaled,
                          is_sl=bool(r.is_sl), units=units, day=day))
    process_exits(pd.Timestamp("2100-01-01"))
    return taken, curve, blocked, trigger_days

def metrics(label, taken, curve, start, blocked, trigger_days, fixed_unit=False):
    months = pd.period_range(start.to_period("M"), "2026-11", freq="M")
    C = pd.DataFrame(curve, columns=["t", "equity"]).sort_values("t")
    eqm, prev, mrets = [], 100.0, []
    for m in months:
        e = C[C.t <= m.end_time].equity.iloc[-1] if (C.t <= m.end_time).any() else prev
        mrets.append((e - prev) if fixed_unit else ((e / prev - 1) * 100 if prev > 0 else np.nan)); prev = e; eqm.append(e)
    mrets = np.array(mrets, float)
    peak = np.maximum.accumulate(C.equity.values)
    dd = (C.equity.values - peak) / np.maximum(peak, 1e-9) * 100
    T = pd.DataFrame(taken)
    ndays = max((CUT - start).days * 5 / 7, 1)
    daily = T.groupby("day").pnl_scaled.sum() if len(T) else pd.Series(dtype=float)
    yearly = {}
    if len(T):
        for y, g in T.groupby(T.entry_time.dt.year):
            yearly[int(y)] = dict(n=len(g), win=float((g.pnl_scaled > 0).mean() * 100),
                                  pnl01=float(g.pnl01.sum()))
    return dict(label=label, n=len(T), trades_day=len(T) / ndays,
                win=float((T.pnl_scaled > 0).mean() * 100) if len(T) else np.nan,
                exp01=float(T.pnl01.mean()) if len(T) else np.nan,
                total01=float(T.pnl01.sum()) if len(T) else 0.0,
                final=float(C.equity.iloc[-1]), avg_mo=float(np.nanmean(mrets)),
                med_mo=float(np.nanmedian(mrets)), ge10=float(np.nanmean(mrets >= 10) * 100),
                pos_mo=float(np.nanmean(mrets > 0) * 100), worst_mo=float(np.nanmin(mrets)),
                maxdd=float(dd.min()), worst_day=float(daily.min()) if len(daily) else np.nan,
                best_day=float(daily.max()) if len(daily) else np.nan,
                trigger_days=len(trigger_days), blocked_daystop=blocked["daystop"],
                blocked_margin=blocked["margin"], blocked_conc=blocked["conc"],
                blocked_symbol=blocked["symbol"], n_months=len(months),
                years_pos=sum(1 for v in yearly.values() if v["pnl01"] > 0),
                years_total=len(yearly)), yearly, T

def rule_effect_b(taken_b, k=2):
    """b run me wo trades jo 2nd SL exit ke baad enter hue — rule unhe kaat-ta."""
    T = pd.DataFrame(taken_b)
    if not len(T): return 0, 0.0, 0
    n_cut, pnl_cut, days = 0, 0.0, 0
    for day, g in T.groupby("day"):
        sl_exits = sorted(g[g.is_sl].exit_time)
        if len(sl_exits) < k: continue
        days += 1; trig = sl_exits[k - 1]
        cut = g[g.entry_time >= trig]
        n_cut += len(cut); pnl_cut += cut.pnl01.sum()
    return n_cut, float(pnl_cut), days

def run_config(name, cand, start, old_kwargs, pools):
    """pools: dict variant->candidate df (a pool alag ho sakta hai)."""
    rows, yearlies, takens = [], {}, {}
    variants = [
        ("a_old", pools["a"], old_kwargs),
        ("b_all", pools["multi"], dict(conc_cap=5)),
        ("c_2sl", pools["multi"], dict(conc_cap=5, sl_stop=2)),
        ("d_3sl", pools["multi"], dict(conc_cap=5, sl_stop=3)),
        ("e_2sl_target5", pools["multi"], dict(conc_cap=5, sl_stop=2, daily_target_pct=0.05)),
        ("c_2sl_conc3", pools["multi"], dict(conc_cap=3, sl_stop=2)),
        ("c_2sl_unlim", pools["multi"], dict(conc_cap=None, sl_stop=2)),
    ]
    variants += [
        ("a_fixed", pools["a"], dict(old_kwargs, fixed_unit=True, margin_on=False)),
        ("b_fixed", pools["multi"], dict(conc_cap=5, fixed_unit=True, margin_on=False)),
        ("c_fixed", pools["multi"], dict(conc_cap=5, sl_stop=2, fixed_unit=True, margin_on=False)),
    ]
    if "reentry" in pools:
        variants.append(("b_reentry", pools["reentry"], dict(conc_cap=5)))
        variants.append(("c_reentry_2sl", pools["reentry"], dict(conc_cap=5, sl_stop=2)))
    for vname, pool, kw in variants:
        taken, curve, blocked, trig = simulate(pool, start, **kw)
        m, yearly, T = metrics(f"{name}|{vname}", taken, curve, start, blocked, trig, fixed_unit=kw.get("fixed_unit", False))
        m["config"], m["variant"] = name, vname
        rows.append(m); yearlies[f"{name}|{vname}"] = yearly; takens[vname] = taken
        print(f"{name:14s} {vname:16s} n={m['n']:5d} t/d={m['trades_day']:.2f} win={m['win']:.1f} "
              f"avgmo={m['avg_mo']:+.2f} worst={m['worst_mo']:.1f} dd={m['maxdd']:.1f} final={m['final']:.0f}")
    n_cut, pnl_cut, d_trig = rule_effect_b(takens["b_all"], 2)
    print(f"  -> 2SL rule effect (b ke andar): trigger days={d_trig}, cut trades={n_cut}, "
          f"unka pnl01=${pnl_cut:+.2f} (negative = rule ne bachaya)")
    return rows, yearlies, dict(cut_n=n_cut, cut_pnl01=pnl_cut, trigger_days_b=d_trig)

def main():
    all_rows, all_yearly, effects = [], {}, {}
    orb1, orb3, orb2 = orb_candidates(1), orb_candidates(3), orb_candidates(2)
    for rr, cand in [(1, orb1), (3, orb3)]:
        a_pool = cand[cand.pool.isin(["first_sym", "first_dir_only"])].copy()
        # a_old: din ka pehla signal overall (liquidity tie-break) — simulator cap se
        pools = dict(a=a_pool, multi=cand[cand.pool == "first_sym"].copy(),
                     reentry=cand.copy())
        r, y, eff = run_config(f"ORB_RR{rr}", cand, pd.Timestamp("2021-01-01"),
                               dict(max_per_day=1, conc_cap=5), pools)
        all_rows += r; all_yearly.update(y); effects[f"ORB_RR{rr}"] = eff
    scalp = scalp_candidates()
    print("scalp candidates", len(scalp), scalp.entry_time.min(), scalp.entry_time.max())
    r, y, eff = run_config("SCALP_trail", scalp, pd.Timestamp("2025-01-01"),
                           dict(max_per_day=5, conc_cap=5), dict(a=scalp, multi=scalp))
    all_rows += r; all_yearly.update(y); effects["SCALP_trail"] = eff
    ict = ict_candidates()
    r, y, eff = run_config("ICT_meta_RR2", ict, pd.Timestamp("2022-01-01"),
                           dict(max_per_day=6, conc_cap=3), dict(a=ict, multi=ict))
    all_rows += r; all_yearly.update(y); effects["ICT_meta_RR2"] = eff
    # portfolio mix: ORB RR2 multi + ICT meta, split weight 1/2
    mix_multi = pd.concat([orb2[orb2.pool == "first_sym"].assign(weight=0.5),
                           ict.assign(weight=0.5)], ignore_index=True)
    orb_a = orb2[orb2.pool.isin(["first_sym", "first_dir_only"])].copy()
    # a pool: ORB din ka pehla (cap simulator se nahi lag sakta mix me) -> prefilter
    orb_a = orb_a.sort_values(["entry_time", "prio"]).copy()
    orb_a["d"] = orb_a.entry_time.dt.normalize()
    orb_a = orb_a.groupby("d").head(1).drop(columns="d")
    mix_a = pd.concat([orb_a.assign(weight=0.5), ict.assign(weight=0.5)], ignore_index=True)
    r, y, eff = run_config("MIX_ORB2_ICT", mix_multi, pd.Timestamp("2022-01-01"),
                           dict(conc_cap=5), dict(a=mix_a, multi=mix_multi))
    all_rows += r; all_yearly.update(y); effects["MIX_ORB2_ICT"] = eff

    R = pd.DataFrame(all_rows)
    R.to_csv(f"{OUT}/results.csv", index=False)
    pd.DataFrame(effects).T.to_csv(f"{OUT}/rule_effect.csv")
    yrows = [dict(config=k.split("|")[0], variant=k.split("|")[1], year=yr, **v)
             for k, yy in all_yearly.items() for yr, v in yy.items()]
    pd.DataFrame(yrows).to_csv(f"{OUT}/yearly.csv", index=False)
    orb1.to_csv(f"{OUT}/cand_orb_rr1.csv", index=False)
    scalp.to_csv(f"{OUT}/cand_scalp.csv", index=False)
    ict.to_csv(f"{OUT}/cand_ict.csv", index=False)
    print(R[["config", "variant", "n", "trades_day", "win", "avg_mo", "ge10", "worst_mo",
             "maxdd", "final", "worst_day", "trigger_days"]].to_string(index=False))
    print(effects)

if __name__ == "__main__":
    main()
