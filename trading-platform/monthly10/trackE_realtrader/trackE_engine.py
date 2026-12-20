#!/usr/bin/env python3
"""Track E — real-trader intraday S/R bounce + ICT ablation backtest.
$100 capital, 0.01 lot, 1 trade/day portfolio cap, same-day flat 21:00 UTC.
No lookahead: swing fractal k=3 confirmed 3 bars later; zones from confirmed
swings only; entry next bar open; intrabar SL-first conservative.
Charges not calculated (user rule); spread sensitivity reported separately.
"""
import glob, os, itertools, json
import numpy as np, pandas as pd
from multiprocessing import Pool

OUT = os.path.dirname(os.path.abspath(__file__))
SYMBOLS = ['EURUSD','GBPUSD','AUDUSD','USDCAD','USDJPY','XAUUSD']
PIP = {'EURUSD':0.0001,'GBPUSD':0.0001,'AUDUSD':0.0001,'USDCAD':0.0001,'USDJPY':0.01,'XAUUSD':1.0}
RISK_CAP_USD = 5.0

def load(sym, tf):
    df = pd.read_csv(f'/home/hatch/workspace/forex-gold/forexsb/{sym}_{tf}.csv', parse_dates=['datetime_utc'])
    for f in sorted(glob.glob(f'/home/hatch/workspace/trading-platform/data/{sym}_{tf}_refresh_*.csv')):
        df = pd.concat([df, pd.read_csv(f, parse_dates=['datetime_utc'])])
    df = df.drop_duplicates('datetime_utc', keep='last').sort_values('datetime_utc').reset_index(drop=True)
    return df

def usd_per_unit(sym, price):
    # 0.01 lot: gold 1 oz -> $1 per $1 move; forex 1000 units
    if sym == 'XAUUSD': return 1.0
    if sym in ('USDCAD','USDJPY'): return 1000.0/price
    return 1000.0

def cap_dist(sym, price):
    return RISK_CAP_USD / usd_per_unit(sym, price)

def signals_for(args):
    sym, tf = args
    df = load(sym, tf)
    t = df.datetime_utc.values
    o,h,l,c,v = [df[x].values.astype(float) for x in ['open','high','low','close','volume']]
    n = len(df)
    hours = df.datetime_utc.dt.hour.values
    dates = df.datetime_utc.dt.date.values
    tr = np.maximum(h-l, np.maximum(np.abs(h-np.roll(c,1)), np.abs(l-np.roll(c,1))))
    tr[0] = h[0]-l[0]
    atr = pd.Series(tr).rolling(14).mean().values
    k = 3
    swl = np.zeros(n, bool); swh = np.zeros(n, bool)
    for i in range(k, n-k):
        if l[i] <= l[i-k:i+k+1].min(): swl[i] = True
        if h[i] >= h[i-k:i+k+1].max(): swh[i] = True
    lookback = 384 if tf=='M15' else 240
    cooldown = 8 if tf=='M15' else 4
    min_buf = 0.30 if sym=='XAUUSD' else 3*PIP[sym]
    recs = []
    last_sig = {}   # (type,dir) -> idx
    # pending ICT states
    pend_fvg = None  # dict dir, expiry_idx, mss_done, mss_idx
    pend_ob = None   # dict dir, zone_lo, zone_hi, expiry_idx
    # active confirmed swings: lists of (confirm_idx, price); prune by age
    act_l, act_h = [], []  # (swing_idx, price)
    def prune(act, i):
        return [(j,p) for (j,p) in act if j >= i-lookback]
    def cluster_zone(act, lo_b, hi_b, tol):
        """candidate zone price in [lo_b,hi_b] with >=2 swings within tol; best count, then nearest to band centre"""
        cand = [(j,p) for (j,p) in act if lo_b <= p <= hi_b]
        if not cand: return None, 0
        prices = np.array([p for _,p in act])
        best, bestcnt = None, 0
        for _,p in cand:
            cnt = int(np.sum(np.abs(prices-p) <= tol))
            if cnt > bestcnt:
                best, bestcnt = p, cnt
        if bestcnt >= 2: return best, bestcnt
        return None, bestcnt
    def next_level(act, entry, direction, tol, atr_i):
        prices = np.array([p for _,p in act]) if act else np.array([])
        if len(prices)==0: return np.inf
        if direction==1:
            cand = prices[(prices > entry+tol) & (prices < entry+4*atr_i)]
            for p in sorted(cand):
                if np.sum(np.abs(prices-p) <= tol) >= 2: return p-entry
        else:
            cand = prices[(prices < entry-tol) & (prices > entry-4*atr_i)]
            for p in sorted(cand, reverse=True):
                if np.sum(np.abs(prices-p) <= tol) >= 2: return entry-p
        return np.inf
    def emit(typ, direction, i, sl_price, vol_ok, conf_ok, zone):
        ei = i+1
        if ei >= n: return
        if dates[ei] != dates[i]: return
        if not (7 <= hours[ei] <= 19): return
        key = (typ, direction)
        if i - last_sig.get(key, -10**9) < cooldown: return
        entry = o[ei]
        dist = (entry-sl_price) if direction==1 else (sl_price-entry)
        if dist <= 0: return
        last_sig[key] = i
        act_opp = act_h if direction==1 else act_l
        recs.append(dict(symbol=sym, tf=tf, type=typ, dir=direction, sig_idx=i, entry_idx=ei,
            entry_time=str(t[ei]), entry=entry, sl=sl_price, sl_dist=dist,
            risk_usd=dist*usd_per_unit(sym, entry), cap_usd_dist=cap_dist(sym, entry),
            next_dist=next_level(act_opp, entry, direction, 0.20*atr[i], atr[i]),
            vol_ok=bool(vol_ok), conf_ok=bool(conf_ok), zone=zone, atr=atr[i]))
    for i in range(30, n-1):
        # confirm swings whose fractal completed at i (swing idx i-k)
        j = i-k
        if swl[j]: act_l.append((j, l[j]))
        if swh[j]: act_h.append((j, h[j]))
        if i % 96 == 0:
            act_l = prune(act_l, i); act_h = prune(act_h, i)
        if np.isnan(atr[i]) or atr[i] <= 0: continue
        if not (6 <= hours[i] <= 19):
            if hours[i] >= 20: pend_fvg = pend_ob = None
            continue
        tol = 0.20*atr[i]
        buf = max(0.08*atr[i], min_buf)
        # volume decline on approach (same formula both dirs: approach-leg volume fading)
        vol_ok = v[i-3:i].mean() < 0.90 * v[i-13:i-3].mean()
        body = abs(c[i]-o[i]); rng = max(h[i]-l[i], 1e-12)
        for direction in (1,-1):
            if direction==1:
                S, cnt = cluster_zone(act_l, l[i]-0.6*atr[i], l[i]+tol, tol)
                if S is None: continue
                approach = c[i-1] > S+tol and l[i-1] > S+tol and c[i-10:i].max() > S+1.0*atr[i]
                if not approach: continue
                touch = l[i] <= S+tol and c[i] > S-0.35*atr[i]
                if not touch: continue
                engulf = c[i]>o[i] and c[i-1]<o[i-1] and c[i]>=o[i-1] and o[i]<=c[i-1]
                pin = (min(o[i],c[i])-l[i]) >= 2*body and (c[i]-l[i])/rng >= 0.6
                reclaim = l[i] < S and c[i] > S+tol
                conf = engulf or pin or reclaim
                sl = min(l[i-2:i+1]) - buf
                emit('base', 1, i, sl, vol_ok, conf, S)
                if l[i] < S-0.05*atr[i] and c[i] > S and l[i] > S-0.8*atr[i]:
                    emit('sweep', 1, i, l[i]-buf, vol_ok, True, S)
                if pend_fvg is None:
                    pend_fvg = dict(dir=1, expiry=i+16, mss=False)
            else:
                R, cnt = cluster_zone(act_h, h[i]-tol, h[i]+0.6*atr[i], tol)
                if R is None: continue
                approach = c[i-1] < R-tol and h[i-1] < R-tol and c[i-10:i].min() < R-1.0*atr[i]
                if not approach: continue
                touch = h[i] >= R-tol and c[i] < R+0.35*atr[i]
                if not touch: continue
                engulf = c[i]<o[i] and c[i-1]>o[i-1] and c[i]<=o[i-1] and o[i]>=c[i-1]
                pin = (h[i]-max(o[i],c[i])) >= 2*body and (h[i]-c[i])/rng >= 0.6
                reclaim = h[i] > R and c[i] < R-tol
                conf = engulf or pin or reclaim
                sl = max(h[i-2:i+1]) + buf
                emit('base', -1, i, sl, vol_ok, conf, R)
                if h[i] > R+0.05*atr[i] and c[i] < R and h[i] < R+0.8*atr[i]:
                    emit('sweep', -1, i, h[i]+buf, vol_ok, True, R)
                if pend_fvg is None:
                    pend_fvg = dict(dir=-1, expiry=i+16, mss=False)
        # --- FVG after MSS (pending from a base touch) ---
        if pend_fvg is not None:
            d = pend_fvg['dir']
            if i > pend_fvg['expiry'] or dates[i] != dates[i-1]:
                pend_fvg = None
            elif not pend_fvg['mss']:
                if d==1 and c[i] > h[i-5:i].max() and c[i] > o[i]:
                    pend_fvg.update(mss=True, mss_idx=i)
                elif d==-1 and c[i] < l[i-5:i].min() and c[i] < o[i]:
                    pend_fvg.update(mss=True, mss_idx=i)
            elif i - pend_fvg['mss_idx'] <= 4:
                if d==1 and l[i] > h[i-2]:  # bullish FVG
                    emit('fvg', 1, i, min(l[i-1], l[i]) - buf, vol_ok, True, h[i-2])
                    pend_fvg = None
                elif d==-1 and h[i] < l[i-2]:
                    emit('fvg', -1, i, max(h[i-1], h[i]) + buf, vol_ok, True, l[i-2])
                    pend_fvg = None
            else:
                pend_fvg = None
        # --- Order block: displacement then retest ---
        if pend_ob is not None:
            d = pend_ob['dir']
            if i > pend_ob['expiry'] or dates[i] != dates[i-1]:
                pend_ob = None
            elif d==1 and l[i] <= pend_ob['hi'] and c[i] > pend_ob['lo'] and c[i] > o[i]:
                emit('ob', 1, i, pend_ob['lo']-buf, vol_ok, True, pend_ob['hi'])
                pend_ob = None
            elif d==-1 and h[i] >= pend_ob['lo'] and c[i] < pend_ob['hi'] and c[i] < o[i]:
                emit('ob', -1, i, pend_ob['hi']+buf, vol_ok, True, pend_ob['lo'])
                pend_ob = None
        if pend_ob is None and body >= 0.8*atr[i]:
            if c[i] > o[i] and c[i] > h[i-5:i].max():
                for j in range(i-1, i-4, -1):
                    if c[j] < o[j]:
                        pend_ob = dict(dir=1, lo=l[j], hi=h[j], expiry=i+(24 if tf=='M15' else 12)); break
            elif c[i] < o[i] and c[i] < l[i-5:i].min():
                for j in range(i-1, i-4, -1):
                    if c[j] > o[j]:
                        pend_ob = dict(dir=-1, lo=l[j], hi=h[j], expiry=i+(24 if tf=='M15' else 12)); break
    return recs

# ---------- exit simulation ----------
DATA = {}
def get_data(sym, tf):
    if (sym,tf) not in DATA:
        df = load(sym, tf)
        DATA[(sym,tf)] = (df.datetime_utc.values, df.datetime_utc.dt.hour.values,
                          df.datetime_utc.dt.date.values,
                          df.open.values, df.high.values, df.low.values, df.close.values)
    return DATA[(sym,tf)]

def simulate(sig, rr, target_mode):
    """returns (pnl_usd, R, exit_reason) or None if skipped by target rule"""
    sym, tf = sig.symbol, sig.tf
    t, hours, dates, o,h,l,c = get_data(sym, tf)
    ei, d, entry, sl = sig.entry_idx, sig.dir, sig.entry, sig.sl
    dist = sig.sl_dist
    tp_dist = rr*dist
    if target_mode == 'A':  # next level or fixed RR, whichever first; skip if level <1R
        if np.isfinite(sig.next_dist):
            if sig.next_dist < 1.0*dist: return None
            tp_dist = min(tp_dist, sig.next_dist)
    tp = entry + d*tp_dist
    upu = usd_per_unit(sym, entry)
    day = dates[ei]
    j = ei
    while j < len(o) and dates[j] == day and hours[j] < 21:
        # gap at open
        if d==1 and o[j] <= sl: return (o[j]-entry)*upu, (o[j]-entry)/dist, 'SLgap'
        if d==-1 and o[j] >= sl: return (entry-o[j])*upu, (entry-o[j])/dist, 'SLgap'
        if d==1 and o[j] >= tp: return (o[j]-entry)*upu, (o[j]-entry)/dist, 'TPgap'
        if d==-1 and o[j] <= tp: return (entry-o[j])*upu, (entry-o[j])/dist, 'TPgap'
        hit_sl = l[j] <= sl if d==1 else h[j] >= sl
        hit_tp = h[j] >= tp if d==1 else l[j] <= tp
        if hit_sl:  # SL-first conservative
            return -sig.risk_usd, -1.0, 'SL'
        if hit_tp:
            pnl = tp_dist*upu
            return pnl, tp_dist/dist, 'TP'
        j += 1
    # flat 21:00: exit at close of last bar before 21:00
    j -= 1
    if j < ei: return None
    pnl = d*(c[j]-entry)*upu
    return pnl, pnl/sig.risk_usd, 'TIME'

def metrics(trades, years):
    """trades: DataFrame with entry_time, pnl, R"""
    if len(trades)==0: return dict(n=0)
    pnl = trades.pnl.values; R = trades.R.values
    cum = np.cumsum(pnl); peak = np.maximum.accumulate(np.concatenate([[0],cum]))[1:]
    dd = float((peak-cum).max()) if len(cum) else 0.0
    m = trades.copy(); m['ym'] = pd.to_datetime(m.entry_time).dt.to_period('M')
    allm = pd.period_range(m.ym.min(), m.ym.max(), freq='M')
    monthly = m.groupby('ym').pnl.sum().reindex(allm, fill_value=0.0)
    mpct = monthly.values  # $ on $100 = %
    # Monte Carlo 1-year bootstrap, fixed $ (0.01 lot), start 100
    rng = np.random.default_rng(42)
    nyr = max(1, int(round(len(trades)/max(years,0.1))))
    paths = rng.choice(pnl, size=(2000, nyr), replace=True)
    bal = 100 + np.cumsum(paths, axis=1)
    ruin = float((bal.min(axis=1) <= 0).mean()); half = float((bal.min(axis=1) <= 50).mean())
    return dict(n=len(trades), win=float((pnl>0).mean()*100), expR=float(R.mean()),
        exp_usd=float(pnl.mean()), total=float(pnl.sum()), final=float(100+pnl.sum()),
        usd_day=float(pnl.sum()/(years*252)), usd_week=float(pnl.sum()/(years*52)),
        m_avg=float(mpct.mean()), m_med=float(np.median(mpct)),
        m_ge10=float((mpct>=10).mean()*100), m_pos=float((mpct>0).mean()*100),
        m_worst=float(mpct.min()), m_best=float(mpct.max()), n_months=len(mpct),
        maxdd=dd, ruin1y=ruin*100, half1y=half*100, avg_risk=float(trades.risk_usd.mean()))

if __name__ == '__main__':
    jobs = [(s,tf) for s in SYMBOLS for tf in ['M15','H1']]
    with Pool(4) as p:
        all_recs = p.map(signals_for, jobs)
    sig = pd.DataFrame([r for recs in all_recs for r in recs])
    sig.to_csv(os.path.join(OUT,'signals.csv'), index=False)
    print(sig.groupby(['tf','type']).size())
    print(sig.groupby(['symbol','tf','type']).size().unstack(fill_value=0))
    base = sig[sig.type=='base']
    print('base vol_ok rate by symbol:\n', base.groupby('symbol').vol_ok.mean())
    print('base conf rate by symbol:\n', base.groupby('symbol').conf_ok.mean())
    print('base SL dist vs cap ratio quantiles:\n', (base.sl_dist/base.cap_usd_dist).quantile([0,.25,.5,.75,.9,1]))
