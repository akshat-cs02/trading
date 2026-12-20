#!/usr/bin/env python3
"""
NEW ENTRY FAMILIES — freestyle track.
RAW calculation only (no fees/spread/swap). Demo/paper research only.
IS tune (<2021-01-01), OOS judge (2021-01-01..end), walk-forward yearly re-selection.
Entry: next bar open after signal bar close. Exit: first-touch TP/SL on M15 bars,
same-bar both-hit => SL first, forced same-day exit at 21:00 UTC (close of 20:45 bar).
RR grid 0.5/1/2/3, IS-best per family. Portfolio cap: max 3 trades/day (best score)
except F10 (top-1/top-2/day by design).
Sizing reported two ways:
  (a) risk-normalised 1% of equity per trade (comparable across families)
  (b) actual lot: 0.01 lot per $100 equity, scaled with equity
      (forex 0.01=1000 units, XAU 0.01=1oz, crypto 0.01 coin)
"""
import os, itertools, warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
OUT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.expanduser("~/workspace/trading-platform/data")
MA = os.path.expanduser("~/workspace/forex-gold/multi-asset/data")
SPOT = os.path.expanduser("~/workspace/forex-gold/spot-max")
SYMS = ["EURUSD","USDJPY","GBPUSD","AUDUSD","USDCAD","XAUUSD","BTC","ETH","SOL"]
FILE = {"BTC":"BTCUSDT","ETH":"ETHUSDT","SOL":"SOLUSDT"}
RRs = [0.5,1.0,2.0,3.0]
IS_END = pd.Timestamp("2021-01-01")
START = pd.Timestamp("2019-01-01")   # signal start (warmup before)

# ---------------- data ----------------
def load(sym):
    fs = FILE.get(sym, sym)
    if sym == "XAUUSD":
        base = f"{SPOT}/XAUUSD_M15_merged.csv"
    else:
        base = f"{MA}/{fs}_M15.csv"
    df = pd.read_csv(base, parse_dates=["datetime_utc"])
    ref = f"{DATA}/{fs}_M15_refresh_2026-12-13.csv"
    if os.path.exists(ref):
        r = pd.read_csv(ref, parse_dates=["datetime_utc"])
        df = pd.concat([df, r], ignore_index=True)
    df = (df.drop_duplicates("datetime_utc", keep="last")
            .sort_values("datetime_utc").reset_index(drop=True))
    df = df[df.close > 0].reset_index(drop=True)
    return df

def indicators(df):
    c, h, l, v = df.close, df.high, df.low, df.volume.fillna(0)
    pc = c.shift(1)
    tr = pd.concat([h-l, (h-pc).abs(), (l-pc).abs()], axis=1).max(axis=1)
    df["atr"] = tr.rolling(14).mean()
    df["atr_med"] = df["atr"].rolling(960, min_periods=480).median()
    df["atr_ratio"] = df["atr"] / df["atr_med"]
    for n in (20, 50, 200):
        df[f"ema{n}"] = c.ewm(span=n, adjust=False).mean()
    # RSI14 (Wilder-ish via ewm)
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    df["rsi"] = 100 - 100/(1 + up/dn.replace(0, np.nan))
    # Bollinger 20,2
    mid = c.rolling(20).mean(); sd = c.rolling(20).std()
    df["bb_mid"], df["bb_up"], df["bb_lo"] = mid, mid+2*sd, mid-2*sd
    df["bb_width"] = (4*sd) / mid
    df["bb_w_med"] = df["bb_width"].rolling(100, min_periods=50).median()
    df["bb_w_ratio"] = df["bb_width"] / df["bb_w_med"]
    # prior N-bar extremes (shifted, no lookahead)
    for n in (10, 20, 40):
        df[f"hh{n}"] = h.shift(1).rolling(n).max()
        df[f"ll{n}"] = l.shift(1).rolling(n).min()
    # daily VWAP (UTC day) + intraday sigma of typical price around VWAP
    df["date"] = df.datetime_utc.dt.floor("D")
    df["hour"] = df.datetime_utc.dt.hour
    df["minute"] = df.datetime_utc.dt.minute
    df["dow"] = df.datetime_utc.dt.dayofweek
    tp = (h + l + c) / 3
    df["tp"] = tp
    g = df.groupby("date")
    pv = (tp * v).groupby(df["date"]).cumsum()
    vv = v.groupby(df["date"]).cumsum().replace(0, np.nan)
    df["vwap"] = pv / vv
    dev2 = ((tp - df["vwap"])**2 * v).groupby(df["date"]).cumsum() / vv
    df["vwap_sd"] = np.sqrt(dev2.clip(lower=0))
    # day-end index: last bar of same date with hour<21
    return df

S = {}
for sym in SYMS:
    df = indicators(load(sym))
    S[sym] = df
    print(sym, len(df), df.datetime_utc.iloc[0], "->", df.datetime_utc.iloc[-1], flush=True)

# per-symbol numpy views + day end
NV = {}
for sym, df in S.items():
    dates = df["date"].values.astype("datetime64[D]").astype(np.int64)
    # last index per (date, hour<21): for each bar, searchsorted right on date
    NV[sym] = dict(
        o=df.open.values, h=df.high.values, l=df.low.values, c=df.close.values,
        dates=dates, hour=df.hour.values, ts=df.datetime_utc.values)
    # day_end[i] = max j>=i with dates[j]==dates[i] and hour[j]<21 (or i if none)
    de = np.arange(len(df))
    # compute via reversed scan on boundaries
    bounds = np.where(np.diff(dates) != 0)[0]
    starts = np.concatenate([[0], bounds+1]); ends = np.concatenate([bounds, [len(df)-1]])
    for s_, e_ in zip(starts, ends):
        cand = e_
        while cand > s_ and df.hour.values[cand] >= 21:
            cand -= 1
        de[s_:e_+1] = cand
    NV[sym]["day_end"] = de

# ---------------- exit engine (cached) ----------------
_cache = {}
def outcome(sym, e, sldist):
    """entry at bar e open. Returns (R per RR for long, R per RR for short)."""
    key = (sym, e, float(sldist))
    hit = _cache.get(key)
    if hit is not None:
        return hit
    nv = NV[sym]
    end = nv["day_end"][e]
    entry = nv["o"][e]
    h = nv["h"][e:end+1]; l = nv["l"][e:end+1]
    favL = (h - entry) / sldist; advL = (entry - l) / sldist
    eodL = (nv["c"][end] - entry) / sldist
    def rs(fav, adv, eod):
        sl = np.argmax(adv >= 1.0) if np.any(adv >= 1.0) else 10**9
        out = []
        for rr in RRs:
            tp = np.argmax(fav >= rr) if np.any(fav >= rr) else 10**9
            if sl <= tp and sl != 10**9:
                out.append(-1.0)
            elif tp != 10**9:
                out.append(rr)
            else:
                out.append(float(np.clip(eod, -1.0, rr)))
        return out
    res = (rs(favL, advL, eodL), rs(advL, favL, -eodL))
    _cache[key] = res
    return res

def dollar_risk(sym, entry, sldist):
    """$ risk at 0.01 lot (per $100 equity base)."""
    if sym in ("EURUSD","GBPUSD","AUDUSD"): return 1000.0 * sldist
    if sym in ("USDJPY","USDCAD"): return 1000.0 * sldist / entry
    if sym == "XAUUSD": return 1.0 * sldist
    return 0.01 * sldist  # BTC/ETH/SOL: 0.01 coin

def make_trades(sym, sig_idx, direction, sldist, score, label=""):
    """1 trade/day/symbol (first signal), entry next bar open same day, hour<21."""
    df = S[sym]; nv = NV[sym]
    if len(sig_idx) == 0:
        return []
    order = np.argsort(sig_idx)
    sig_idx = np.asarray(sig_idx)[order]; direction = np.asarray(direction)[order]
    sldist = np.asarray(sldist, dtype=float)[order]; score = np.asarray(score, dtype=float)[order]
    seen = set(); trades = []
    for i, d, sd, sc in zip(sig_idx, direction, sldist, score):
        e = i + 1
        if e >= len(df): continue
        if nv["dates"][e] != nv["dates"][i]: continue
        if nv["hour"][e] >= 21: continue
        if not np.isfinite(sd) or sd <= 0: continue
        day = nv["dates"][i]
        if day in seen: continue
        seen.add(day)
        ts = pd.Timestamp(nv["ts"][e])
        if ts < START: continue
        rlong, rshort = outcome(sym, e, sd)
        R = rlong if d > 0 else rshort
        Rflip = rshort if d > 0 else rlong
        entry = nv["o"][e]
        trades.append(dict(sym=sym, ts=ts, date=ts.floor("D"), dir=int(d),
                           R=R, Rflip=Rflip, score=float(sc), label=label,
                           risk_frac=dollar_risk(sym, entry, sd)/100.0,
                           dow=ts.dayofweek, hour=ts.hour))
    return trades

def sig_arrays(df, long_mask, short_mask, sldist, score):
    li = np.where(long_mask.fillna(False).values)[0]
    si = np.where(short_mask.fillna(False).values)[0]
    idx = np.concatenate([li, si])
    direc = np.concatenate([np.ones(len(li), int), -np.ones(len(si), int)])
    sd = sldist.values[idx] if hasattr(sldist, "values") else np.asarray(sldist)[idx]
    sc = score.values[idx] if hasattr(score, "values") else np.asarray(score)[idx]
    return idx, direc, sd, sc

# ---------------- signal pools ----------------
def range_break_pool(range_hour, break_lo, break_hi):
    """Opening-range breakout: range = bars in [range_hour, range_hour+1),
    break = close beyond range in [break_lo, break_hi). Returns trades all syms."""
    all_t = []
    for sym, df in S.items():
        rng = df[df.hour == range_hour].groupby("date").agg(rh=("high","max"), rl=("low","min"))
        rh = df["date"].map(rng["rh"]); rl = df["date"].map(rng["rl"])
        width = rh - rl
        inwin = (df.hour >= break_lo) & (df.hour < break_hi)
        lm = inwin & (df.close > rh); sm = inwin & (df.close < rl)
        sd = width.clip(lower=0.5*df.atr, upper=3.0*df.atr)
        score = ((df.close - rh).abs().where(lm, (rl - df.close).abs())) / df.atr
        idx, direc, sdv, scv = sig_arrays(df, lm, sm, sd, score)
        # attach range width ratio for scoring variants via score2 in label trades
        tr = make_trades(sym, idx, direc, sdv, scv)
        # enrich: width/atr + atr_ratio at signal bar (recompute map by date)
        wmap = (width / df.atr).values; ar = df.atr_ratio.values
        pos = {ts: j for j, ts in enumerate(df.datetime_utc)}
        for t in tr:
            jj = pos.get(t["ts"])
            if jj is not None:
                t["width_ratio"] = float(wmap[jj]) if np.isfinite(wmap[jj]) else 1.0
                t["atr_ratio"] = float(ar[jj]) if np.isfinite(ar[jj]) else 1.0
            else:
                t["width_ratio"] = 1.0; t["atr_ratio"] = 1.0
        all_t += tr
    return all_t

print("building ORB pools...", flush=True)
ORB = range_break_pool(7, 8, 12)          # London ORB vehicle
print("ORB trades", len(ORB), flush=True)

# F2 session pools (label = sym|session)
F2_POOL = []
for sess, (rh_, blo, bhi) in {"ASIA":(0,1,7), "LONDON":(7,8,13), "NY":(13,14,21)}.items():
    pool = range_break_pool(rh_, blo, bhi)
    for t in pool:
        t["label"] = f"{t['sym']}|{sess}"
    F2_POOL += pool
print("F2 pool", len(F2_POOL), flush=True)

def pool_generic(fn):
    out = []
    for sym, df in S.items():
        lm, sm, sd, score = fn(df)
        idx, direc, sdv, scv = sig_arrays(df, lm, sm, sd, score)
        out += make_trades(sym, idx, direc, sdv, scv)
    return out

WIN = lambda df: (df.hour >= 7) & (df.hour < 18)

# F5 pools built in config section

# F6 VWAP bands
def f6_pool(k, filt):
    def fn(df):
        up = df.vwap + k*df.vwap_sd; lo = df.vwap - k*df.vwap_sd
        lm = WIN(df) & (df.close < lo)   # fade: long below lower band
        sm = WIN(df) & (df.close > up)
        if filt == "trend":
            lm &= df.ema50 > df.ema200; sm &= df.ema50 < df.ema200
        elif filt == "vwap_slope":
            slope = df.vwap - df.vwap.shift(4)
            lm &= slope > 0; sm &= slope < 0
        score = (df.close - df.vwap).abs() / df.atr
        return lm, sm, 1.5*df.atr, score
    return pool_generic(fn)

# F7 RSI extremes
def f7_pool(th, mode, trigger):
    def fn(df):
        if trigger == "cross":
            lm0 = (df.rsi.shift(1) < th) & (df.rsi >= th)
            sm0 = (df.rsi.shift(1) > 100-th) & (df.rsi <= 100-th)
        else:
            lm0 = df.rsi < th; sm0 = df.rsi > 100-th
        lm = WIN(df) & lm0; sm = WIN(df) & sm0
        if mode == "trend":
            lm &= df.ema50 > df.ema200; sm &= df.ema50 < df.ema200
        elif mode == "counter":
            lm &= df.ema50 < df.ema200; sm &= df.ema50 > df.ema200
        score = (50 - df.rsi).abs() / 10
        return lm, sm, 1.5*df.atr, score
    return pool_generic(fn)

# F8 BB squeeze breakout
def f8_pool(sq, brk):
    def fn(df):
        squeezed = df.bb_w_ratio.shift(1) < sq
        if brk == "band":
            lm = WIN(df) & squeezed & (df.close > df.bb_up)
            sm = WIN(df) & squeezed & (df.close < df.bb_lo)
        else:
            lm = WIN(df) & squeezed & (df.close > df.hh20)
            sm = WIN(df) & squeezed & (df.close < df.ll20)
        score = (df.close - df.bb_mid).abs() / df.atr
        return lm, sm, 1.5*df.atr, score
    return pool_generic(fn)

# F9 ATR expansion breakout
def f9_pool(th, look, mode):
    def fn(df):
        if mode == "event":
            exp = (df.atr_ratio > th) & (df.atr_ratio.shift(1) <= th)
        else:
            exp = df.atr_ratio > th
        lm = WIN(df) & exp & (df.close > df[f"hh{look}"])
        sm = WIN(df) & exp & (df.close < df[f"ll{look}"])
        return lm, sm, 1.5*df.atr, df.atr_ratio
    return pool_generic(fn)

# F4 range-vs-trend classification: London range break, dir by morning class
def f4_pool(classifier, th):
    all_t = []
    for sym, df in S.items():
        # Asian 00-07 stats per date + prior day range
        asia = df[df.hour < 7].groupby("date").agg(
            ah=("high","max"), al=("low","min"),
            ao=("open","first"), ac=("close","last"))
        day = df.groupby("date").agg(dh=("high","max"), dl=("low","min"))
        prior_range = (day.dh - day.dl).shift(1)
        aw = (asia.ah - asia.al)
        width_ratio = (aw / prior_range.reindex(asia.index)).reindex(df["date"].unique())
        # map by date
        wr = df["date"].map(aw / prior_range)
        overnight = df["date"].map((asia.ac - asia.ao).abs() / aw.replace(0, np.nan))
        rng = df[df.hour == 7].groupby("date").agg(rh=("high","max"), rl=("low","min"))
        rh = df["date"].map(rng["rh"]); rl = df["date"].map(rng["rl"])
        width = rh - rl
        inwin = (df.hour >= 8) & (df.hour < 12)
        brk_up = inwin & (df.close > rh); brk_dn = inwin & (df.close < rl)
        if classifier == "always_break":
            trend_day = pd.Series(True, index=df.index)
        elif classifier == "always_fade":
            trend_day = pd.Series(False, index=df.index)
        elif classifier == "asian_width":
            trend_day = wr < th          # narrow Asian -> trend/breakout day
        elif classifier == "asian_width_rev":
            trend_day = wr > th          # wide Asian -> breakout
        elif classifier == "overnight":
            trend_day = overnight > th   # strong overnight move -> continuation
        lm = (brk_up & trend_day) | (brk_dn & ~trend_day)
        sm = (brk_dn & trend_day) | (brk_up & ~trend_day)
        sd = width.clip(lower=0.5*df.atr, upper=3.0*df.atr)
        score = ((df.close - rh).abs().where(brk_up, (rl - df.close).abs())) / df.atr
        idx, direc, sdv, scv = sig_arrays(df, lm, sm, sd, score)
        all_t += make_trades(sym, idx, direc, sdv, scv)
    return all_t

# ---------------- config registry ----------------
# Each config: (family, name, trades) ; trades carry R list per RR.
CONFIGS = []
def _cap(trades, k=3):
    by={}
    for t in trades: by.setdefault(t["date"],[]).append(t)
    out=[]
    for d,ts_ in by.items():
        out += sorted(ts_, key=lambda t: t["score"], reverse=True)[:k]
    return sorted(out, key=lambda t: t["ts"])
def add(fam, name, trades):
    trades = _cap(trades, 2 if fam=="F10_portfolio_best" else 3)
    CONFIGS.append((fam, name, trades))
    print(fam, name, len(trades), flush=True)

# F1 volatility regime on ORB vehicle
for name, lo, hi in [("low<0.8",0,0.8),("mid0.8-1.2",0.8,1.2),("high>1.2",1.2,99),
                     ("low+mid<1.2",0,1.2),("mid+high>0.8",0.8,99),("all_ref",0,99)]:
    add("F1_vol_regime", name, [t for t in ORB if lo <= t["atr_ratio"] < hi])
add("F1_vol_regime", "high>1.2_FADE",
    [dict(t, R=t["Rflip"], dir=-t["dir"]) for t in ORB if t["atr_ratio"] >= 1.2])
add("F1_vol_regime", "low<0.8_FADE",
    [dict(t, R=t["Rflip"], dir=-t["dir"]) for t in ORB if t["atr_ratio"] < 0.8])

# F3 DOW / time filters on ORB
add("F3_dow_time", "Mon", [t for t in ORB if t["dow"]==0])
add("F3_dow_time", "TueThu", [t for t in ORB if t["dow"] in (1,2,3)])
add("F3_dow_time", "Fri", [t for t in ORB if t["dow"]==4])
add("F3_dow_time", "exMon", [t for t in ORB if t["dow"]!=0])
add("F3_dow_time", "exFri", [t for t in ORB if t["dow"]!=4])
add("F3_dow_time", "entry08-09", [t for t in ORB if t["hour"]==8])
add("F3_dow_time", "entry09-11", [t for t in ORB if t["hour"] in (9,10)])
add("F3_dow_time", "entry11-12", [t for t in ORB if t["hour"]==11])
add("F3_dow_time", "all_ref", list(ORB))

# F4
add("F4_range_trend_day", "always_break_ref", f4_pool("always_break", 0))
add("F4_range_trend_day", "always_fade", f4_pool("always_fade", 0))
for th in (0.3, 0.45, 0.6):
    add("F4_range_trend_day", f"asian_width<{th}_break_else_fade", f4_pool("asian_width", th))
for th in (0.45,):
    add("F4_range_trend_day", f"asian_width>{th}_break_else_fade", f4_pool("asian_width_rev", th))
for th in (0.3, 0.5, 0.7):
    add("F4_range_trend_day", f"overnight>{th}_break_else_fade", f4_pool("overnight", th))

# F5 opening drive (score=|move|/atr, dir=continuation; fade = flip)
# Flip needs opposite R: store both sides in make_trades? R only chosen.
# Workaround: fade pools built by negating direction at generation is needed.
# We rebuild fade by re-running generation with dir flipped via pool copy:
# outcome cache keyed by (sym,e,sd) but trades don't store e/sd. So generate
# fade pools directly below instead of flipping.
def f5_pool(sess, mins, mode, th):
    hh, mm = (7,0) if sess=="LONDON" else (13,30)
    nb = mins//15; pool=[]
    for sym, df in S.items():
        start = np.where((df.hour.values==hh)&(df.minute.values==mm))[0]
        endb = start+nb-1; ok = endb < len(df); start,endb = start[ok],endb[ok]
        same = NV[sym]["dates"][endb]==NV[sym]["dates"][start]
        start,endb = start[same],endb[same]
        move = df.close.values[endb]-df.open.values[start]
        atr = df.atr.values[endb]
        direc = np.sign(move).astype(int)
        if mode=="fade": direc = -direc
        keep = (direc!=0) & (np.abs(move)/atr >= th)
        pool += make_trades(sym, endb[keep], direc[keep], 1.5*atr[keep],
                            np.abs(move[keep])/atr[keep])
    return pool
for sess in ("LONDON","NY"):
    for mins in (15,30):
        for mode in ("cont","fade"):
            for th in (0.5,1.0):
                add("F5_opening_drive", f"{sess}_{mins}m_{mode}_th{th}",
                    f5_pool(sess, mins, mode, th))

# F6
for k in (1.5,2.0,2.5):
    for filt in ("none","trend","vwap_slope"):
        add("F6_vwap_bands_mr", f"k{k}_{filt}", f6_pool(k,filt))
# F7
for th in (20,25,30):
    for mode in ("trend","counter","none"):
        add("F7_rsi_extremes", f"rsi{th}_{mode}_cross", f7_pool(th,mode,"cross"))
for th in (25,30):
    add("F7_rsi_extremes", f"rsi{th}_trend_immediate", f7_pool(th,"trend","immediate"))
# F8
for sq in (0.7,0.85):
    for brk in ("band","donch20"):
        add("F8_bb_squeeze", f"sq{sq}_{brk}", f8_pool(sq,brk))
# F9
for th in (1.2,1.5):
    for look in (10,20,40):
        add("F9_atr_expansion", f"state{th}_hh{look}", f9_pool(th,look,"state"))
    add("F9_atr_expansion", f"event{th}_hh20", f9_pool(th,20,"event"))

# F10 portfolio best-signal (from ORB pool, top-K/day by score variant)
def topk_day(trades, k, score_fn):
    by = {}
    for t in trades:
        by.setdefault(t["date"], []).append(t)
    out=[]
    for d, ts_ in by.items():
        out += sorted(ts_, key=score_fn, reverse=True)[:k]
    return out
for sname, fn in [("break_strength", lambda t: t["score"]),
                  ("compression", lambda t: -t.get("width_ratio",1.0)),
                  ("atr_ratio", lambda t: t.get("atr_ratio",1.0)),
                  ("combo", lambda t: t["score"]+t.get("atr_ratio",1.0))]:
    for k in (1,2):
        add("F10_portfolio_best", f"top{k}_{sname}", topk_day(ORB,k,fn))

# ---------------- evaluation ----------------
def cap_day(trades, k=3):
    by={}
    for t in trades: by.setdefault(t["date"],[]).append(t)
    out=[]
    for d,ts_ in by.items():
        out += sorted(ts_, key=lambda t: t["score"], reverse=True)[:k]
    return sorted(out, key=lambda t: t["ts"])

def stats(trades, rr_i, t0=None, t1=None, cap=3):
    tr=[t for t in trades if (t0 is None or t["ts"]>=t0) and (t1 is None or t["ts"]<t1)]
    tr=sorted(tr,key=lambda t:t['ts'])  # pre-capped at registration
    if not tr:
        return dict(n=0,win=np.nan,exp=np.nan,final1=100.,final_lot=100.,
                    monthly=np.nan,monthly_lot=np.nan,worst=np.nan,dd=np.nan,dd_lot=np.nan)
    R=np.array([t["R"][rr_i] for t in tr])
    # equity paths
    eq1=100*np.cumprod(1+0.01*R)
    rf=np.array([t["risk_frac"] for t in tr])
    eql=100*np.cumprod(np.maximum(1+R*rf,0.001))
    def dd(eq):
        peak=np.maximum.accumulate(np.concatenate([[100],eq]))
        return float(np.min(np.concatenate([[100],eq])/peak-1)*100)
    # monthly returns (1% risk and lot), calendar months in span
    s=pd.Series(eq1,index=[t["ts"] for t in tr])
    sl=pd.Series(eql,index=[t["ts"] for t in tr])
    def monthly(ser):
        if t0 is not None and t1 is not None:
            months=pd.period_range(t0,t1-pd.Timedelta(days=1),freq="M")
        else:
            months=pd.period_range(ser.index.min(),ser.index.max(),freq="M")
        last=ser.groupby(ser.index.to_period("M")).last().reindex(months).ffill().fillna(100.0)
        prev=np.concatenate([[100.0],last.values[:-1]])
        rets=last.values/prev-1
        return float(np.mean(rets)*100), float(np.min(rets)*100)
    m1,w1=monthly(s); ml,wl=monthly(sl)
    return dict(n=len(tr),win=float(np.mean(R>0)*100),exp=float(np.mean(R)),
                final1=float(eq1[-1]),final_lot=float(eql[-1]),
                monthly=m1,monthly_lot=ml,worst=w1,worst_lot=wl,
                dd=dd(eq1),dd_lot=dd(eql), totalR=float(np.sum(R)))

OOS0, OOS1 = IS_END, pd.Timestamp("2027-01-01")
rows=[]; selected={}
families=sorted(set(f for f,_,_ in CONFIGS))
for fam in families:
    best=None
    for f,name,trades in CONFIGS:
        if f!=fam: continue
        cap = 2 if fam=="F10_portfolio_best" else 3
        for i,rr in enumerate(RRs):
            is_=stats(trades,i,START,IS_END,cap)
            oos=stats(trades,i,OOS0,OOS1,cap)
            rows.append(dict(family=fam,config=name,rr=rr,
                is_n=is_["n"],is_win=is_["win"],is_exp=is_["exp"],
                oos_n=oos["n"],oos_win=oos["win"],oos_exp=oos["exp"],
                oos_monthly=oos["monthly"],oos_worst=oos["worst"],oos_dd=oos["dd"],
                oos_final1=oos["final1"],oos_final_lot=oos["final_lot"],
                oos_monthly_lot=oos["monthly_lot"],oos_dd_lot=oos["dd_lot"],
                oos_worst_lot=oos["worst_lot"]))
            if is_["n"]>=60 and (best is None or is_["exp"]>best[0]):
                best=(is_["exp"],name,rr,i,trades,is_,oos)
    selected[fam]=best
    print("SEL",fam,best[1],"RR",best[2],"ISexp",round(best[0],4),
          "OOSexp",round(best[6]["exp"],4),"OOSn",best[6]["n"],flush=True)

# ---- F2 session-symbol selection (special: cell selection on train) ----
def f2_select(train_end):
    """Returns dict (K,rr_i)->(selected cells, train stats, trades of selected)."""
    train=[t for t in F2_POOL if START<=t["ts"]<train_end]
    cells=sorted(set(t["label"] for t in train))
    out={}
    for i,rr in enumerate(RRs):
        cell_exp={}
        for c in cells:
            tr=cap_day([t for t in train if t["label"]==c],3)
            if len(tr)>=30:
                cell_exp[c]=np.mean([t["R"][i] for t in tr])
        ranked=sorted(cell_exp,key=cell_exp.get,reverse=True)
        for K in (3,5,9):
            sel=ranked[:K]
            trades=[t for t in F2_POOL if t["label"] in sel]
            out[(K,i)]=(sel,_cap(trades,3))
        # best per session
        sel=[]
        for sess in ("ASIA","LONDON","NY"):
            cand=[c for c in ranked if c.endswith(sess)]
            if cand: sel.append(cand[0])
        out[("persess",i)]=(sel,_cap([t for t in F2_POOL if t["label"] in sel],3))
    return out

f2_is=f2_select(IS_END)
best=None
for (K,i),(sel,trades) in f2_is.items():
    is_=stats(trades,i,START,IS_END,3); oos=stats(trades,i,OOS0,OOS1,3)
    rows.append(dict(family="F2_session_symbol",config=f"K{K}:"+",".join(sel),rr=RRs[i],
        is_n=is_["n"],is_win=is_["win"],is_exp=is_["exp"],oos_n=oos["n"],
        oos_win=oos["win"],oos_exp=oos["exp"],oos_monthly=oos["monthly"],
        oos_worst=oos["worst"],oos_dd=oos["dd"],oos_final1=oos["final1"],
        oos_final_lot=oos["final_lot"],oos_monthly_lot=oos["monthly_lot"],
        oos_dd_lot=oos["dd_lot"],oos_worst_lot=oos["worst_lot"]))
    if is_["n"]>=60 and (best is None or is_["exp"]>best[0]):
        best=(is_["exp"],f"K{K}:"+",".join(sel),RRs[i],i,trades,is_,oos)
selected["F2_session_symbol"]=best
print("SEL F2",best[1],"RR",best[2],"ISexp",round(best[0],4),"OOSexp",round(best[6]["exp"],4),flush=True)

allres=pd.DataFrame(rows)
allres.to_csv(f"{OUT}/results_all_configs.csv",index=False)

# ---- walk-forward: yearly re-selection on expanding train ----
wf_rows=[]; wf_agg={}
for fam in sorted(selected):
    cap = 2 if fam=="F10_portfolio_best" else 3
    wf_trades=[]  # (ts,R,risk_frac)
    for yr in range(2021,2027):
        t0=pd.Timestamp(f"{yr}-01-01"); t1=pd.Timestamp(f"{yr+1}-01-01")
        if fam=="F2_session_symbol":
            cand=f2_select(t0)
            bb=None
            for (K,i),(sel,trades) in cand.items():
                tr=stats(trades,i,START,t0,3)
                if tr["n"]>=60 and (bb is None or tr["exp"]>bb[0]):
                    bb=(tr["exp"],f"K{K}",i,trades)
            _,cname,ri,trades=bb
        else:
            bb=None
            for f,name,tr in CONFIGS:
                if f!=fam: continue
                for i in range(4):
                    s_=stats(tr,i,START,t0,cap)
                    if s_["n"]>=60 and (bb is None or s_["exp"]>bb[0]):
                        bb=(s_["exp"],name,i,tr)
            _,cname,ri,trades=bb
        yr_tr=cap_day([t for t in trades if t0<=t["ts"]<t1],cap)
        R=[t["R"][ri] for t in yr_tr]
        wf_rows.append(dict(family=fam,year=yr,chosen=cname,rr=RRs[ri],n=len(yr_tr),
                            win=float(np.mean(np.array(R)>0)*100) if R else np.nan,
                            exp=float(np.mean(R)) if R else np.nan,totalR=float(np.sum(R))))
        wf_trades += [(t["ts"],t["R"][ri],t["risk_frac"]) for t in yr_tr]
    wf_trades.sort()
    fake=[dict(ts=ts,R=[r]*4,risk_frac=rf,score=1.0,date=ts.floor("D")) for ts,r,rf in wf_trades]
    # stats with cap large (already capped per year)
    agg=stats(fake,0,OOS0,OOS1,cap=99)
    wf_agg[fam]=agg
    print("WF",fam,"n",agg["n"],"exp",round(agg["exp"],4),"win",round(agg["win"],1),
          "monthly",round(agg["monthly"],3),"final1",round(agg["final1"],1),flush=True)
pd.DataFrame(wf_rows).to_csv(f"{OUT}/walkforward_yearly.csv",index=False)

# ---- selected summary + OOS trades + yearly OOS for selected ----
sel_rows=[]; trade_rows=[]; yr_rows=[]
for fam,best in sorted(selected.items()):
    isexp,name,rr,i,trades,is_,oos=best
    cap = 2 if fam=="F10_portfolio_best" else 3
    wf=wf_agg[fam]
    sel_rows.append(dict(family=fam,config=name,rr=rr,
        is_n=is_["n"],is_win=is_["win"],is_exp=is_["exp"],
        oos_n=oos["n"],oos_win=oos["win"],oos_exp=oos["exp"],oos_totalR=oos["totalR"],
        oos_monthly=oos["monthly"],oos_worst=oos["worst"],oos_dd=oos["dd"],
        oos_final1=oos["final1"],oos_monthly_lot=oos["monthly_lot"],
        oos_worst_lot=oos["worst_lot"],oos_dd_lot=oos["dd_lot"],
        oos_final_lot=oos["final_lot"],
        wf_n=wf["n"],wf_win=wf["win"],wf_exp=wf["exp"],wf_monthly=wf["monthly"],
        wf_worst=wf["worst"],wf_dd=wf["dd"],wf_final1=wf["final1"],
        wf_final_lot=wf["final_lot"]))
    otr=cap_day([t for t in trades if OOS0<=t["ts"]<OOS1],cap)
    for t in otr:
        trade_rows.append(dict(family=fam,config=name,rr=rr,ts=t["ts"],sym=t["sym"],
                               dir=t["dir"],R=t["R"][i],risk_frac=t["risk_frac"]))
    for yr in range(2021,2027):
        s_=stats(trades,i,pd.Timestamp(f"{yr}-01-01"),pd.Timestamp(f"{yr+1}-01-01"),cap)
        yr_rows.append(dict(family=fam,year=yr,n=s_["n"],win=s_["win"],exp=s_["exp"]))
sel=pd.DataFrame(sel_rows); sel.to_csv(f"{OUT}/selected_oos.csv",index=False)
pd.DataFrame(trade_rows).to_csv(f"{OUT}/trades_selected_oos.csv",index=False)
pd.DataFrame(yr_rows).to_csv(f"{OUT}/selected_yearly_oos.csv",index=False)
print(sel.to_string())
print("configs total (entry x RR):",len(allres))
