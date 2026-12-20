#!/usr/bin/env python3
"""Track E analysis: structure-based exits headline, fixed $5 reference.
Vectorized exit simulation over future-bar matrices. SL-first conservative."""
import os, itertools
import numpy as np, pandas as pd
from trackE_engine import load, usd_per_unit, SYMBOLS, OUT, metrics

sig = pd.read_csv(os.path.join(OUT,'signals.csv'), parse_dates=['entry_time'])
sig['date'] = sig.entry_time.dt.date
sig['year'] = sig.entry_time.dt.year

# future bar matrices per (symbol,tf)
FUT = {}
def future(sym, tf, entry_idx):
    key=(sym,tf)
    if key not in FUT:
        df = load(sym,tf)
        FUT[key] = (df.open.values, df.high.values, df.low.values, df.close.values,
                    df.datetime_utc.dt.hour.values, df.datetime_utc.dt.date.values,
                    df.datetime_utc.min(), df.datetime_utc.max())
    o,h,l,c,hours,dates,_,_ = FUT[key]
    W = 56 if tf=='M15' else 14
    idx = entry_idx[:,None] + np.arange(W)[None,:]
    idx_c = np.minimum(idx, len(o)-1)
    valid = (idx < len(o)) & (dates[idx_c]==dates[entry_idx][:,None]) & (hours[idx_c] < 21)
    return o[idx_c], h[idx_c], l[idx_c], c[idx_c], valid

def simulate_batch(S, mode):
    """S: DataFrame of selected signals (one tf). Returns pnl$, R, reason arrays; NaN pnl = skipped."""
    tf = S.tf.iloc[0]
    o,h,l,c,valid = future(S.symbol.iloc[0], tf, S.entry_idx.values) if S.symbol.nunique()==1 else (None,)*5
    # general: build per-symbol and concat in order
    if o is None:
        parts = []
        for sym, g in S.groupby('symbol', sort=False):
            parts.append((g.index.values, future(sym, tf, g.entry_idx.values)))
        W = 56 if tf=='M15' else 14
        o=np.zeros((len(S),W)); h=np.zeros_like(o); l=np.zeros_like(o); c=np.zeros_like(o); valid=np.zeros((len(S),W),bool)
        pos = {idx:i for i,idx in enumerate(S.index.values)}
        for idxs,(oo,hh,ll,cc,vv) in parts:
            rows = [pos[i] for i in idxs]
            o[rows],h[rows],l[rows],c[rows],valid[rows] = oo,hh,ll,cc,vv
    d = S.dir.values.astype(float); entry = S.entry.values; dist = S.sl_dist.values
    risk = S.risk_usd.values; upu = risk/dist
    nextd = S.next_dist.values
    n = len(S); W = o.shape[1]
    pnl = np.full(n, np.nan); reason = np.array(['']*n, dtype=object)
    skip = np.zeros(n, bool)
    # define SL/TP distances per mode
    if mode.startswith('fixed_RR'):
        rr = float(mode[-1]); sl_d = S.cap_usd_dist.values.copy(); tp_d = rr*sl_d
        risk_eff = sl_d*upu
    elif mode.startswith('struct_RR'):
        rr = float(mode[-1]); sl_d = dist.copy(); tp_d = rr*dist; risk_eff = risk.copy()
    elif mode in ('struct_next','struct_next_trail','partial_BE_next'):
        sl_d = dist.copy(); tp_d = np.minimum(nextd, 5*dist); risk_eff = risk.copy()
        skip = ~np.isfinite(nextd) | (nextd < 1.0*dist)   # RR>=1 rule
    elif mode == 'struct_next_any':
        sl_d = dist.copy(); tp_d = np.where(np.isfinite(nextd), np.minimum(nextd,5*dist), 3*dist); risk_eff = risk.copy()
    elif mode in ('trail_only','partial_BE_trail'):
        sl_d = dist.copy(); tp_d = np.full(n, np.inf); risk_eff = risk.copy()
    else:
        raise ValueError(mode)
    sl_price = entry - d*sl_d; tp_price = entry + d*tp_d
    fav = d[:,None]*(np.where(d[:,None]>0, h, l) - entry[:,None])  # favorable extreme distance
    adv = d[:,None]*(np.where(d[:,None]>0, l, h) - entry[:,None])  # adverse extreme (negative)
    active = valid & ~skip[:,None]
    done = skip.copy()
    # state
    stop_d = -sl_d.copy()          # current stop in favorable-distance coords (negative = loss side)
    partial_done = np.zeros(n, bool)
    banked = np.zeros(n)           # $ banked from partial
    max_fav = np.full(n, -np.inf)
    trail = mode in ('struct_next_trail','trail_only','partial_BE_trail')
    partial = mode in ('partial_BE_next','partial_BE_trail')
    last_close_pnl = np.zeros(n)
    for j in range(W):
        act = active[:,j] & ~done
        if not act.any(): 
            # still update time-exit close for active rows below
            pass
        # gap at open vs stop/tp (only first bar matters mostly, apply all)
        gap = d*(o[:,j]-entry)
        hit_stop = act & (adv[:,j] <= stop_d)
        hit_tp = act & (fav[:,j] >= tp_d)
        # partial trigger at +1R (dist), SL-first: if stop hit same bar, no partial
        if partial:
            trig = act & ~partial_done & (fav[:,j] >= dist) & ~hit_stop
            if trig.any():
                banked[trig] += 0.5*risk_eff[trig]
                partial_done[trig] = True
                stop_d[trig] = 0.0  # breakeven for remainder, effective next bar check below uses adv of same bar? exclude same bar
                hit_stop = hit_stop & ~trig
                hit_tp = hit_tp & ~trig  # remainder continues even if TP touched same bar (conservative-ish, stated)
        # SL-first
        ex = hit_stop
        if ex.any():
            frac = np.where(partial_done[ex], 0.5, 1.0)
            pnl[ex] = banked[ex] + frac*stop_d[ex]*upu[ex]
            reason[ex] = np.where(partial_done[ex], 'BE/trail', 'SL')
            done[ex] = True
        ex = hit_tp & ~done
        if ex.any():
            frac = np.where(partial_done[ex], 0.5, 1.0)
            pnl[ex] = banked[ex] + frac*tp_d[ex]*upu[ex]
            reason[ex] = 'TP'; done[ex] = True
        # update trailing stop at bar close from favorable extreme
        upd = act & ~done
        max_fav = np.where(upd, np.maximum(max_fav, fav[:,j]), max_fav)
        if trail:
            cand = max_fav - 1.0*dist
            on = upd & (max_fav >= 1.0*dist)
            stop_d = np.where(on, np.maximum(stop_d, cand), stop_d)
        # time exit close tracking
        last_close_pnl = np.where(act, d*(c[:,j]-entry)*upu, last_close_pnl)
    rem = ~done & ~skip
    if rem.any():
        frac = np.where(partial_done[rem], 0.5, 1.0)
        pnl[rem] = banked[rem] + frac*last_close_pnl[rem]
        reason[rem] = 'TIME'
    R = pnl/np.where(risk_eff>0, risk_eff, np.nan)
    return pnl, R, reason, risk_eff

TYPE_FILTERS = {
 'd_base':        lambda s: s.type=='base',
 'e_base_vol':    lambda s: (s.type=='base') & s.vol_ok,
 'f_base_conf':   lambda s: (s.type=='base') & s.conf_ok,
 'full_vol_conf': lambda s: (s.type=='base') & s.vol_ok & s.conf_ok,
 'full_goldvolwaived': lambda s: (s.type=='base') & (s.vol_ok | (s.symbol=='XAUUSD')) & s.conf_ok,
 'a_sweep':       lambda s: s.type=='sweep',
 'b_fvg_mss':     lambda s: s.type=='fvg',
 'c_ob_retest':   lambda s: s.type=='ob',
}
MODES = ['struct_next','struct_next_any','struct_next_trail','trail_only',
         'partial_BE_next','partial_BE_trail','struct_RR2','struct_RR3','struct_RR5',
         'fixed_RR2','fixed_RR3','fixed_RR5']
CAPS = {'cap5':5.0, 'cap10':10.0, 'nocap':np.inf}
MIN_RISK = 0.50
SPAN = {}
for tf in ['M15','H1']:
    s = sig[sig.tf==tf]
    SPAN[tf] = (s.entry_time.max()-s.entry_time.min()).days/365.25

def select(tf, tname, cap, symbols=None):
    s = sig[(sig.tf==tf) & TYPE_FILTERS[tname](sig)]
    if symbols: s = s[s.symbol.isin(symbols)]
    s = s[(s.risk_usd >= MIN_RISK) & (s.risk_usd <= cap)]
    s = s.sort_values(['entry_time','symbol'])
    return s.groupby('date', as_index=False).first()  # 1 trade/day portfolio cap

rows = []; trades_store = {}
for tf, tname, capname in itertools.product(['M15','H1'], TYPE_FILTERS, CAPS):
    S = select(tf, tname, CAPS[capname]).reset_index(drop=True)
    if len(S) < 30: continue
    for mode in MODES:
        pnl, R, reason, risk_eff = simulate_batch(S, mode)
        T = S.rename(columns={'risk_usd':'risk_swing'}).assign(pnl=pnl, R=R, reason=reason, risk_eff=risk_eff).dropna(subset=['pnl'])
        if len(T) < 30: continue
        m = metrics(T.rename(columns={'risk_eff':'risk_usd'}), SPAN[tf])
        is_m = metrics(T[T.year<2021].rename(columns={'risk_eff':'risk_usd'}), max(SPAN[tf]-(2026.95-2021),0.5)) if (T.year<2021).sum()>=20 else {}
        oos_m = metrics(T[T.year>=2021].rename(columns={'risk_eff':'risk_usd'}), 2026.95-2021) if (T.year>=2021).sum()>=20 else {}
        wins, losses = T.pnl[T.pnl>0], T.pnl[T.pnl<0]
        rows.append(dict(tf=tf, setup=tname, cap=capname, exit=mode,
            avg_win=float(wins.mean()) if len(wins) else 0, avg_loss=float(losses.mean()) if len(losses) else 0,
            realized_RR=float(wins.mean()/-losses.mean()) if len(wins) and len(losses) else np.nan,
            is_n=is_m.get('n',0), is_expR=is_m.get('expR',np.nan), is_win=is_m.get('win',np.nan),
            oos_n=oos_m.get('n',0), oos_expR=oos_m.get('expR',np.nan), oos_win=oos_m.get('win',np.nan),
            oos_total=oos_m.get('total',np.nan), oos_m_ge10=oos_m.get('m_ge10',np.nan),
            **m))
        trades_store[(tf,tname,capname,mode)] = T
res = pd.DataFrame(rows)
res.to_csv(os.path.join(OUT,'configs.csv'), index=False)
pd.set_option('display.width', 250)
cols = ['tf','setup','cap','exit','n','win','expR','exp_usd','total','usd_week','m_ge10','m_pos','m_worst','maxdd','ruin1y','half1y','avg_risk','oos_expR']
print('SPAN', SPAN, 'configs', len(res))
print('\nTOP by OOS expR (n>=200):')
print(res[res.n>=200].sort_values('oos_expR',ascending=False)[cols].head(15).round(3).to_string())
print('\nTOP by total $ (n>=200):')
print(res[res.n>=200].sort_values('total',ascending=False)[cols].head(15).round(3).to_string())
print('\nHEADLINE struct_next cap10 ablation:')
print(res[(res.exit=='struct_next')&(res.cap=='cap10')][cols].round(3).to_string())
import pickle
with open(os.path.join(OUT,'trades_store.pkl'),'wb') as f: pickle.dump(trades_store,f)
