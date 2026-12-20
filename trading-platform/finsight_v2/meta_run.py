"""Task C: intraday meta-labeling addon. Clean-room code, no FinSight code used.
Signals (M15/H1, 5 forex + XAUUSD spot): Donchian20 breakout, EMA pullback,
session (Asian) range breakout. SL=1.5*ATR14, TP=2R baseline, same-UTC-day exit,
SL-first on same bar. Entry = next bar open after signal-bar close (no lookahead).
Meta-labeling: logreg + HistGB (+XGB check), train<=2020 (embargo last 5d of 2020),
test 2021+, threshold chosen IS-only via inner time split (train<=2018, val 2019-20).
$ frame: 0.01 lot. EUR/GBP/AUD $0.10/pip; USDJPY/USDCAD pnl$=dir*diff*1000/price;
XAUUSD 0.01 lot = 1oz, $1 per $1. No charges (user rule). Demo/paper only.
"""
import numpy as np, pandas as pd, json, itertools
from pathlib import Path
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score

ROOT = Path.home() / "workspace/trading-platform/finsight_v2"
SYMS = ["EURUSD","USDJPY","GBPUSD","AUDUSD","USDCAD","XAUUSD"]
TFS = ["M15","H1"]
RR_LIST = [0.5, 1.0, 1.5, 2.0, 3.0]
rng = np.random.default_rng(42)

def load(sym, tf):
    if sym == "XAUUSD":
        p = Path.home() / f"workspace/forex-gold/spot-max/XAUUSD_{tf}_merged.csv"
    else:
        p = Path.home() / f"workspace/forex-gold/multi-asset/data/{sym}_{tf}.csv"
    df = pd.read_csv(p, parse_dates=["datetime_utc"])
    df = df.sort_values("datetime_utc").drop_duplicates("datetime_utc").reset_index(drop=True)
    return df

def indicators(df):
    c, h, l = df.close, df.high, df.low
    pc = c.shift(1)
    tr = pd.concat([h-l, (h-pc).abs(), (l-pc).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1/14, adjust=False).mean()
    ema20 = c.ewm(span=20, adjust=False).mean()
    ema50 = c.ewm(span=50, adjust=False).mean()
    ema200 = c.ewm(span=200, adjust=False).mean()
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    rsi = 100 - 100/(1 + up/dn.replace(0, np.nan))
    hh20 = h.shift(1).rolling(20).max(); ll20 = l.shift(1).rolling(20).min()
    atr_pct = atr.rolling(500).rank(pct=True)
    out = pd.DataFrame(dict(atr=atr, ema20=ema20, ema50=ema50, ema200=ema200,
                            rsi=rsi, hh20=hh20, ll20=ll20, atr_pct=atr_pct))
    return out

def signals(df, ind, strat):
    """Return arrays idx (signal bar), direction (+1/-1). Signal known at bar close."""
    c = df.close.values; h = df.high.values; l = df.low.values
    hour = df.datetime_utc.dt.hour.values
    sig = np.zeros(len(df), dtype=int)
    if strat == "donchian":
        sig = np.where(c > ind.hh20.values, 1, np.where(c < ind.ll20.values, -1, 0))
        sig = np.where((hour >= 6) & (hour <= 20), sig, 0)
    elif strat == "ema_pullback":
        e20, e50 = ind.ema20.values, ind.ema50.values
        prev_touch_long = np.r_[False, l[:-1] <= e20[:-1]]
        prev_touch_short = np.r_[False, h[:-1] >= e20[:-1]]
        prev_below = np.r_[False, c[:-1] <= e20[:-1]]
        prev_above = np.r_[False, c[:-1] >= e20[:-1]]
        long_ = (e20 > e50) & (c > e50) & prev_touch_long & prev_below & (c > e20)
        short_ = (e20 < e50) & (c < e50) & prev_touch_short & prev_above & (c < e20)
        sig = np.where(long_, 1, np.where(short_, -1, 0))
        sig = np.where((hour >= 6) & (hour <= 20), sig, 0)
    elif strat == "session_range":
        dates = df.datetime_utc.dt.date.values
        s = pd.DataFrame(dict(date=dates, hour=hour, h=h, l=l, c=c))
        asian = s[s.hour < 7].groupby("date").agg(ah=("h","max"), al=("l","min"), n=("h","size"))
        ah = s.date.map(asian.ah).values; al = s.date.map(asian.al).values
        an = s.date.map(asian.n).values
        ok = (hour >= 7) & (hour <= 16) & (an >= 4)
        sig = np.where(ok & (c > ah), 1, np.where(ok & (c < al), -1, 0))
        # first breakout per day only
        seen = set(); keep = np.zeros(len(df), dtype=int)
        for i in np.flatnonzero(sig):
            if dates[i] not in seen:
                seen.add(dates[i]); keep[i] = sig[i]
        sig = keep
    idx = np.flatnonzero(sig)
    idx = idx[(idx >= 600) & (idx < len(df)-1)]  # warmup for EMA200/ATR pctile
    idx = idx[np.isfinite(ind.atr.values[idx]) & (ind.atr.values[idx] > 0)]
    return idx, sig[idx]

def simulate(df, ind, idx, dirs, sym, tf, strat):
    """One position at a time per series; exit SL/TP (SL-first) or same-day last close.
    Records exit price for every RR in RR_LIST (same entry/SL)."""
    o, h, l, c = df.open.values, df.high.values, df.low.values, df.close.values
    dates = df.datetime_utc.dt.date.values
    atr = ind.atr.values
    # last bar index of each bar's UTC day (vectorized)
    chg = np.flatnonzero(dates[1:] != dates[:-1])
    bounds = np.r_[chg, len(df)-1]
    day_end_arr = np.repeat(bounds, np.diff(np.r_[-1, bounds]))
    rows = []; busy_until = -1
    for i, dirc in zip(idx, dirs):
        e = i + 1
        if e <= busy_until or dates[e] != dates[i]:
            continue
        entry = o[e]; risk = 1.5 * atr[i]
        sl = entry - dirc * risk
        day_end = int(day_end_arr[e])
        hs, ls = h[e:day_end+1], l[e:day_end+1]
        hit_sl_arr = (ls <= sl) if dirc == 1 else (hs >= sl)
        first_sl = int(np.argmax(hit_sl_arr)) if hit_sl_arr.any() else 10**9
        exits = {}
        for rr in RR_LIST:
            tp = entry + dirc * rr * risk
            hit_tp_arr = (hs >= tp) if dirc == 1 else (ls <= tp)
            first_tp = int(np.argmax(hit_tp_arr)) if hit_tp_arr.any() else 10**9
            if first_sl <= first_tp and first_sl < 10**9:  # SL-first conservative
                exits[rr] = (sl, e+first_sl, "sl")
            elif first_tp < 10**9:
                exits[rr] = (tp, e+first_tp, "tp")
            else:
                exits[rr] = (c[day_end], day_end, "eod")
        # occupancy based on baseline 2R exit
        busy_until = exits[2.0][1]
        row = dict(sym=sym, tf=tf, strat=strat, sig_idx=i, entry_time=df.datetime_utc.iloc[e],
                   sig_time=df.datetime_utc.iloc[i], dir=int(dirc), entry=entry, risk=risk,
                   atr=atr[i])
        for rr in RR_LIST:
            px, xi, rs = exits[rr]
            row[f"R_{rr}"] = dirc * (px - entry) / risk
            row[f"exit_{rr}"] = px; row[f"reason_{rr}"] = rs
        rows.append(row)
    return rows

def pnl_usd(row, rr=2.0):
    diff = row["dir"] * (row[f"exit_{rr}"] - row["entry"])
    if row["sym"] in ("EURUSD","GBPUSD","AUDUSD"):
        return diff * 1000.0          # $0.10/pip, pip=0.0001
    if row["sym"] in ("USDJPY","USDCAD"):
        return diff * 1000.0 / row["entry"]
    return diff * 1.0                 # XAUUSD 0.01 lot = 1 oz

def add_features(trades, store):
    """Features at signal bar only (known at its close), vectorized per series."""
    parts = []
    for (sym, tf), g in trades.groupby(["sym","tf"], sort=False):
        df, ind = store[(sym, tf)]
        i = g.sig_idx.values.astype(int)
        atr = ind.atr.values[i]; c = df.close.values[i]
        hour = df.datetime_utc.dt.hour.values[i] + df.datetime_utc.dt.minute.values[i]/60
        hh, ll = ind.hh20.values[i], ind.ll20.values[i]
        parts.append(pd.DataFrame(dict(
            atr_pct=ind.atr_pct.values[i], atr_rel=atr/c, rsi=ind.rsi.values[i],
            dist_ema20=(c-ind.ema20.values[i])/atr, dist_ema50=(c-ind.ema50.values[i])/atr,
            htf_trend=(ind.ema50.values[i]-ind.ema200.values[i])/atr,
            dist_ema200=(c-ind.ema200.values[i])/atr,
            donch_pos=(c-(hh+ll)/2)/np.maximum(hh-ll, 1e-12), donch_range_atr=(hh-ll)/atr,
            bar_range_atr=(df.high.values[i]-df.low.values[i])/atr,
            body_atr=(c-df.open.values[i])/atr * g.dir.values,
            hour_sin=np.sin(2*np.pi*hour/24), hour_cos=np.cos(2*np.pi*hour/24),
            dow=df.datetime_utc.dt.dayofweek.values[i], dir=g.dir.values,
            risk_usd=g.pnl_risk_usd.values), index=g.index))
    return pd.concat(parts).reindex(trades.index)

def weekly_stats(t):
    """ISO-week $ sums across full OOS span (zero weeks included)."""
    if len(t) == 0: return dict(pct_weeks_ge5=np.nan, worst_week=np.nan, n_weeks=0)
    s = t.set_index("entry_time")["pnl"].sort_index()
    wk = s.groupby([s.index.isocalendar().year.values, s.index.isocalendar().week.values]).sum()
    # build complete week index Mon-anchored
    mondays = pd.date_range(s.index.min().normalize() - pd.Timedelta(days=s.index.min().dayofweek),
                            s.index.max().normalize(), freq="W-MON")
    full = pd.Series(0.0, index=mondays)
    m = s.index.normalize() - pd.to_timedelta(s.index.dayofweek, unit="D")
    full = full.add(s.groupby(m).sum(), fill_value=0)
    return dict(pct_weeks_ge5=float((full >= 5).mean()*100), worst_week=float(full.min()),
                n_weeks=len(full), median_week=float(full.median()))

def metrics(t, label, oos_start, oos_end):
    if len(t) == 0:
        return dict(variant=label, n=0)
    days = max((oos_end - oos_start).days, 1)
    cum = t.sort_values("entry_time")["pnl"].cumsum()
    dd = float((cum - cum.cummax()).min())
    w = weekly_stats(t)
    return dict(variant=label, n=len(t), win_rate=float((t.R > 0).mean()*100),
                exp_R=float(t.R.mean()), total_pnl=float(t.pnl.sum()),
                pnl_per_day=float(t.pnl.sum()/days), pnl_per_week=float(t.pnl.sum()/days*7),
                trades_per_day=len(t)/days, dd_usd=dd, **w)

def one_per_day(t):
    return t.sort_values("entry_time").groupby(t.entry_time.dt.date).head(1)

def main():
    store, all_rows = {}, []
    for sym, tf in itertools.product(SYMS, TFS):
        df = load(sym, tf); ind = indicators(df); store[(sym, tf)] = (df, ind)
        for strat in ["donchian","ema_pullback","session_range"]:
            idx, dirs = signals(df, ind, strat)
            rows = simulate(df, ind, idx, dirs, sym, tf, strat)
            all_rows += rows
            print(sym, tf, strat, "signals", len(idx), "trades", len(rows), flush=True)
    T = pd.DataFrame(all_rows)
    T["R"] = T["R_2.0"]
    mult = np.where(T.sym.isin(["EURUSD","GBPUSD","AUDUSD"]), 1000.0,
           np.where(T.sym.isin(["USDJPY","USDCAD"]), 1000.0/T.entry, 1.0))
    T["pnl"] = T.dir * (T["exit_2.0"] - T.entry) * mult
    T["pnl_risk_usd"] = T.risk * mult  # $ risk of 1R
    T = T.sort_values("entry_time").reset_index(drop=True)
    T.to_pickle(ROOT / "meta_trades.pkl")
    print("total trades", len(T), T.entry_time.min(), T.entry_time.max())
    print(T.groupby(["strat","tf"]).size())

    IS = T[T.entry_time <= "2020-12-31"]; OOS = T[T.entry_time >= "2021-01-01"]
    oos_start, oos_end = pd.Timestamp("2021-01-01"), T.entry_time.max()
    results = []

    # ---- 1) baseline per strat/tf + pooled, OOS ----
    for (strat, tf), g in OOS.groupby(["strat","tf"]):
        results.append({**metrics(g, f"base_{strat}_{tf}", oos_start, oos_end), "group":"baseline"})
    results.append({**metrics(OOS, "base_ALL", oos_start, oos_end), "group":"baseline"})
    results.append({**metrics(one_per_day(OOS), "base_ALL_1perday", oos_start, oos_end), "group":"baseline"})
    for sym, g in OOS.groupby("sym"):
        results.append({**metrics(g, f"base_sym_{sym}", oos_start, oos_end), "group":"baseline_sym"})

    # ---- RR sweep (accuracy question), OOS unfiltered pooled + per strat ----
    rr_rows = []
    for rr in RR_LIST:
        for name, g in [("ALL", OOS)] + [(s, OOS[OOS.strat==s]) for s in OOS.strat.unique()]:
            R = g[f"R_{rr}"]
            rr_rows.append(dict(rr=rr, scope=name, n=len(g), win_rate=float((R>0).mean()*100),
                                exp_R=float(R.mean()), tp_rate=float((g[f"reason_{rr}"]=="tp").mean()*100)))
    pd.DataFrame(rr_rows).to_csv(ROOT/"meta_rr_sweep.csv", index=False)
    print(pd.DataFrame(rr_rows).to_string())

    # ---- 2) meta-labeling ----
    F = add_features(T, store)
    X = pd.concat([F, pd.get_dummies(T[["sym","tf","strat"]], drop_first=False).astype(float)], axis=1)
    y = (T.R > 0).astype(int)
    is_mask = (T.entry_time <= "2020-12-26").values   # embargo: drop last 5 days of 2020
    oos_mask = (T.entry_time >= "2021-01-01").values
    inner_tr = (T.entry_time <= "2018-12-31").values
    inner_val = ((T.entry_time >= "2019-01-01") & (T.entry_time <= "2020-12-26")).values
    print("IS", is_mask.sum(), "OOS", oos_mask.sum(), "inner_tr", inner_tr.sum(), "inner_val", inner_val.sum())

    def make_model(kind):
        if kind == "logreg":
            return make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, C=0.1))
        if kind == "histgb":
            return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05,
                                                  max_leaf_nodes=15, min_samples_leaf=100,
                                                  l2_regularization=1.0, random_state=42)
        from xgboost import XGBClassifier
        return XGBClassifier(n_estimators=300, learning_rate=0.05, max_depth=3,
                             subsample=0.8, colsample_bytree=0.8, reg_lambda=2.0,
                             eval_metric="logloss", random_state=42, n_jobs=4)

    placebo = {}
    for kind in ["logreg","histgb","xgb"]:
        # threshold IS-only: inner split
        m_in = make_model(kind); m_in.fit(X[inner_tr], y[inner_tr])
        p_val = m_in.predict_proba(X[inner_val])[:,1]
        val = T[inner_val]
        best = None
        for th in np.quantile(p_val, np.linspace(0.3, 0.9, 25)):
            keep = p_val >= th
            if keep.sum() < 200: continue
            exp = val.R.values[keep].mean()
            if best is None or exp > best[1]: best = (float(th), float(exp), float(keep.mean()))
        th, val_exp, val_keep = best
        # retrain full IS, apply OOS
        m = make_model(kind); m.fit(X[is_mask], y[is_mask])
        p_oos = m.predict_proba(X[oos_mask])[:,1]
        auc = roc_auc_score(y[oos_mask], p_oos)
        oos = OOS.copy(); oos["p"] = p_oos
        filt = oos[oos.p >= th]
        print(f"{kind}: th={th:.3f} inner_val_exp={val_exp:.3f}R keep={val_keep:.2%} "
              f"OOS AUC={auc:.3f} keep={len(filt)/len(oos):.2%}")
        for name, g in [(f"meta_{kind}", filt), (f"meta_{kind}_1perday", one_per_day(filt))]:
            r = {**metrics(g, name, oos_start, oos_end), "group":"meta", "threshold":th,
                 "auc_oos":float(auc), "keep_rate":len(filt)/len(oos)*100}
            results.append(r)
        # per-strat filtered breakdown
        for strat, g in filt.groupby("strat"):
            results.append({**metrics(g, f"meta_{kind}_{strat}", oos_start, oos_end), "group":"meta_strat"})
        # placebo: random keep same count, expectancy + $/week
        Rv = oos.R.values; Pv = oos.pnl.values; k = len(filt)
        obs_exp, obs_pnl = filt.R.mean(), filt.pnl.sum()
        cnt_e = cnt_p = 0; B = 2000
        for _ in range(B):
            sel = rng.choice(len(oos), k, replace=False)
            if Rv[sel].mean() >= obs_exp: cnt_e += 1
            if Pv[sel].sum() >= obs_pnl: cnt_p += 1
        placebo[kind] = dict(p_exp=(cnt_e+1)/(B+1), p_pnl=(cnt_p+1)/(B+1), k=int(k))
        print(" placebo", placebo[kind])
        oos.to_pickle(ROOT / f"meta_oos_{kind}.pkl")

    R = pd.DataFrame(results)
    R.to_csv(ROOT/"meta_results.csv", index=False)
    with open(ROOT/"meta_summary.json","w") as f:
        json.dump(dict(placebo=placebo, n_trades=len(T),
                       is_n=int(is_mask.sum()), oos_n=int(oos_mask.sum())), f, indent=1)
    pd.set_option("display.width", 250)
    print(R.round(3).to_string())

if __name__ == "__main__":
    main()
