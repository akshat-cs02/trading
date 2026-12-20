"""Clean reimplementation of asavinov/intelligent-trading-bot core logic.
NOT using/importing third-party code. Logic read from repo (read-only audit):
 features: close SMA / LINEARREG_SLOPE / STDDEV (talib, raw price) windows
 labels highlow2: first-cross triple-barrier-like: high label true if price
   rises +thr% (high) before falling -tol*thr% (low) within horizon bars;
   low label symmetric. (tol = fraction, e.g. 0.2 -> opposite barrier 0.2*thr)
 two classifiers (high, low), score = p_high - p_low (combine=difference)
 buy if score>=buy_thr, sell if score<=-sell_thr, alternating flip (backtesting.py)
Walk-forward: expanding/rolling train, purge=label horizon, retrain per chunk.
Raw calc, no fees/spread. $100 start, lot=0.01 per $100 equity (scale).
Intraday: forced flat at UTC day end (deviation from repo, per task scope).
"""
import os, json, time, itertools
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score

BASE = os.path.expanduser("~/workspace/trading-platform")
MA = os.path.expanduser("~/workspace/forex-gold/multi-asset/data")
SM = os.path.expanduser("~/workspace/forex-gold/spot-max")
OUT = os.path.join(BASE, "github_sweep2/track1_intelligent")
os.makedirs(os.path.join(OUT, "scores"), exist_ok=True)

def load(sym, tf):
    frames = []
    if sym == "BTCUSDT" and tf == "M5":
        frames.append(f"{BASE}/data/BTCUSDT_M5.csv")
    elif sym == "XAUUSD":
        frames.append(f"{SM}/XAUUSD_{tf}_merged.csv")
    else:
        frames.append(f"{MA}/{sym}_{tf}.csv")
    for d in ["2026-12-10", "2026-12-13"]:
        p = f"{BASE}/data/{sym}_{tf}_refresh_{d}.csv"
        if os.path.exists(p): frames.append(p)
    dfs = [pd.read_csv(p, parse_dates=["datetime_utc"]) for p in frames]
    df = pd.concat(dfs).drop_duplicates("datetime_utc", keep="last").sort_values("datetime_utc").reset_index(drop=True)
    return df

def features(close, windows):
    """SMA, slope, pop-std of raw close per window (talib equivalents)."""
    c = close.astype(float); n = len(c)
    cs = np.concatenate([[0], np.cumsum(c)]); cs2 = np.concatenate([[0], np.cumsum(c*c)])
    idx = np.arange(n, dtype=float); ci = np.concatenate([[0], np.cumsum(idx*c)])
    cols = []
    for w in windows:
        sma = np.full(n, np.nan); slope = np.full(n, np.nan); sd = np.full(n, np.nan)
        if w == 1:
            sma[:] = c
        else:
            s = cs[w:] - cs[:-w]; sma[w-1:] = s / w
            var = (cs2[w:] - cs2[:-w]) / w - (s/w)**2
            sd[w-1:] = np.sqrt(np.maximum(var, 0))
            # slope: x=0..w-1 local; sum((x-xbar)*y)/sum((x-xbar)^2)
            xbar = (w-1)/2; denom = w*(w*w-1)/12
            sy = s; sxy = (ci[w:] - ci[:-w]) - (np.arange(w-1, n)-(w-1))*sy  # local x = global-(start)
            slope[w-1:] = (sxy - xbar*sy) / denom
        cols += [sma, slope, sd]
    X = np.column_stack(cols)
    # drop slope/sd of w=1 (all-nan) -> keep sma1 only, like repo train_features
    keep = [i for i in range(X.shape[1]) if not np.all(np.isnan(X[:, i]))]
    return X[:, keep]

def labels(close, high, low, thr_pct, tol, horizon):
    """highlow2 first-cross. Returns y_high, y_low bool arrays (nan tail handled by purge)."""
    n = len(close)
    up = close*(1+thr_pct/100); dn = close*(1-thr_pct/100)
    up_tol = close*(1+tol*thr_pct/100); dn_tol = close*(1-tol*thr_pct/100)
    yh = np.zeros(n, bool); yl = np.zeros(n, bool)
    H = horizon; chunk = 40000
    from numpy.lib.stride_tricks import sliding_window_view
    for s in range(0, n-1, chunk):
        e = min(s+chunk, n-1)
        # future windows for rows s..e-1: bars i+1..i+H (clip at end)
        hi = sliding_window_view(np.pad(high, (0, H), constant_values=-np.inf), H)[s+1:e+1]
        lo = sliding_window_view(np.pad(low, (0, H), constant_values=np.inf), H)[s+1:e+1]
        def first(mask):
            idx = np.argmax(mask, axis=1); hit = mask[np.arange(len(mask)), idx]
            return np.where(hit, idx, 10**9)
        fh = first(hi > up[s:e, None]); fl_tol = first(lo < dn_tol[s:e, None])
        fl = first(lo < dn[s:e, None]); fh_tol = first(hi > up_tol[s:e, None])
        yh[s:e] = (fh < 10**9) & (fh <= fl_tol)   # repo: first nan->False; same-bar tie -> true
        yl[s:e] = (fl < 10**9) & (fl <= fh_tol)
    return yh, yl

def make_model(kind):
    if kind == "lc": return LogisticRegression(C=1.0, solver="lbfgs", max_iter=200)
    if kind == "svc": return SVC(C=1.0, probability=True)
    if kind == "gb": return HistGradientBoostingClassifier(max_iter=200, learning_rate=0.06, max_depth=3)
    raise ValueError(kind)

def walk_forward(df, windows, thr, tol, horizon, kind="lc",
                 train_cap=60000, step=1, test_months=6, min_train_years=2.0):
    close = df.close.values; X = features(close, windows)
    yh, yl = labels(close, df.high.values, df.low.values, thr, tol, horizon)
    t = df.datetime_utc.values
    valid = ~np.isnan(X).any(axis=1)
    start_test = t[0] + np.timedelta64(int(min_train_years*365.25), "D")
    score = np.full(len(df), np.nan); ph = np.full(len(df), np.nan); pl = np.full(len(df), np.nan)
    cur = start_test; folds = 0
    while cur < t[-1]:
        nxt = cur + np.timedelta64(int(test_months*30.44), "D")
        te = np.where((t >= cur) & (t < nxt) & valid)[0]
        if len(te) == 0: cur = nxt; continue
        tr_end = te[0] - horizon - 1  # purge label horizon (repo predict_rolling)
        tr = np.where(valid[:tr_end])[0]
        tr = tr[::step][-train_cap:]
        if len(tr) < 5000 or yh[tr].sum() < 30 or yl[tr].sum() < 30:
            cur = nxt; continue
        for y, out in [(yh, ph), (yl, pl)]:
            sc = StandardScaler().fit(X[tr])
            m = make_model(kind).fit(sc.transform(X[tr]), y[tr].astype(int))
            out[te] = m.predict_proba(sc.transform(X[te]))[:, 1]
        folds += 1; cur = nxt
    score = ph - pl
    oos = ~np.isnan(score)
    acc = {}
    for name, y, p in [("high", yh, ph), ("low", yl, pl)]:
        m = oos & ~np.isnan(p)
        acc[name] = dict(base=float(y[m].mean()), acc=float(((p[m] > .5) == y[m]).mean()),
                         auc=float(roc_auc_score(y[m], p[m])) if 0 < y[m].mean() < 1 else np.nan)
    return dict(score=score, ph=ph, pl=pl, yh=yh, yl=yl, acc=acc, folds=folds,
                oos_start=str(pd.Timestamp(t[oos][0])) if oos.any() else None,
                oos_end=str(pd.Timestamp(t[oos][-1])) if oos.any() else None, n_oos=int(oos.sum()))

# ---- trading: flip on opposite signal, flat at UTC day end, lot scale ----
def pnl_usd(sym, entry, exit_, direction, equity):
    lot = 0.01 * equity / 100.0
    d = direction * (exit_ - entry)
    if sym in ("EURUSD", "GBPUSD", "AUDUSD"): return d * lot * 100000
    if sym in ("USDJPY", "USDCAD"): return d * lot * 100000 / exit_
    if sym == "XAUUSD": return d * lot * 100          # 0.01 lot = 1 oz
    if sym == "BTCUSDT": return d * lot               # 0.01 BTC per 0.01 lot
    raise ValueError(sym)

def trade(df, score, sym, sig_thr, intraday=True):
    t = df.datetime_utc.values; close = df.close.values
    day = t.astype("datetime64[D]")
    eq = 100.0; peak = 100.0; maxdd = 0.0; pos = 0; entry = None; entry_i = None
    trades = []
    idx = np.where(~np.isnan(score))[0]
    for k, i in enumerate(idx):
        s = score[i]
        want = 1 if s >= sig_thr else (-1 if s <= -sig_thr else 0)
        last_of_day = intraday and (k == len(idx)-1 or day[idx[k+1]] != day[i])
        if pos != 0 and (want == -pos or last_of_day):
            p = pnl_usd(sym, entry, close[i], pos, eq)
            trades.append(dict(t=str(pd.Timestamp(t[entry_i])), month=str(pd.Timestamp(t[i]))[:7],
                               dir=pos, entry=float(entry), exit=float(close[i]), pnl=float(p), eq_before=float(eq)))
            eq += p; pos = 0
            peak = max(peak, eq); maxdd = min(maxdd, eq/peak - 1 if peak > 0 else -1)
            if eq <= 0: break
        if pos == 0 and want != 0 and not last_of_day:
            pos = want; entry = close[i]; entry_i = i
    if pos != 0 and eq > 0:
        i = idx[-1]; p = pnl_usd(sym, entry, close[i], pos, eq)
        trades.append(dict(t=str(pd.Timestamp(t[entry_i])), month=str(pd.Timestamp(t[i]))[:7],
                           dir=pos, entry=float(entry), exit=float(close[i]), pnl=float(p), eq_before=float(eq)))
        eq += p; peak = max(peak, eq); maxdd = min(maxdd, eq/peak - 1 if peak > 0 else -1)
    return trades, eq, maxdd

def summarize(trades, eq, maxdd):
    if not trades: return dict(trades=0, win=0, final=eq, monthly_pct=0, worst_month_pct=0, dd=maxdd, pos_months=0, months=0)
    tr = pd.DataFrame(trades)
    # monthly %: equity at month start (first trade eq_before) -> month end
    months = []
    for m, g in tr.groupby("month"):
        start = g.eq_before.iloc[0]; end = start + g.pnl.sum()
        months.append((m, (end/start - 1)*100 if start > 0 else -100, len(g), (g.pnl > 0).mean()*100, start, g.pnl.sum(), end))
    mp = np.array([x[1] for x in months])
    return dict(trades=len(tr), win=float((tr.pnl > 0).mean()*100), final=float(eq),
                monthly_pct=float(mp.mean()), median_month_pct=float(np.median(mp)),
                worst_month_pct=float(mp.min()), best_month_pct=float(mp.max()),
                dd=float(maxdd*100), pos_months=float((mp > 0).mean()*100), months=len(months),
                month_rows=months, long_trades=int((tr.dir > 0).sum()), short_trades=int((tr.dir < 0).sum()))

if __name__ == "__main__":
    import sys
    # smoke timing
    df = load("BTCUSDT", "H1"); print(df.shape, df.datetime_utc.iloc[0], df.datetime_utc.iloc[-1])
    t0 = time.time()
    r = walk_forward(df, [1,3,6,12,24,168], 3.0, 0.05, 24, "lc", train_cap=26280)
    print("BTC H1 faithful-ish LC", r["acc"], r["folds"], r["oos_start"], f"{time.time()-t0:.1f}s")
    for st in [0.0, 0.015, 0.03, 0.05, 0.08]:
        tr, eq, dd = trade(df, r["score"], "BTCUSDT", st)
        print(" sig", st, summarize(tr, eq, dd))
