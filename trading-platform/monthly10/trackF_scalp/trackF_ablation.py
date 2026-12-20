#!/usr/bin/env python3
"""Ablations around base: SL swing, BE/trail, TP=S/R, sessions, caps, daily loss/target,
spread variants, SMA vs EMA, gold-only vs forex-only, per-symbol & yearly of best."""
import pandas as pd, numpy as np, os
from trackF import DATA,SYMS,candidates,simulate,portfolio,metrics,OUT
CACHE={}
def cand(s,ma,align,mt='ema',sess=(7,20.5)):
    k=(s,ma,align,mt,sess)
    if k not in CACHE: CACHE[k]=candidates(s,ma,align,ma_type=mt,session=sess)
    return CACHE[k]
def run(label,ma=0,align='full',rr=1.5,syms=SYMS,sl='ma',exitm='fixed',tpm='rr',
        sess=(7,20.5),cap=5,dloss=-10,dtarget=None,sm=1.0,mt='ema'):
    trades=[]
    for s in syms: trades+=simulate(s,cand(s,ma,align,mt,sess),rr=rr,sl_mode=sl,exit_mode=exitm,tp_mode=tpm)
    kept=portfolio(trades,cap=cap,dloss=dloss,dtarget=dtarget,spread_mult=sm)
    return metrics(kept,label),kept

if __name__=='__main__':
    rows=[]; kept_store={}
    def add(*a,**k):
        r,kept=run(*a,**k); rows.append(r); kept_store[r['config']]=kept
        print(r['config'],r.get('trades'),r.get('exp_usd'),r.get('month_avg_pct'),flush=True)
    # reference base (any-MA, full align, RR1.5) gross/spread/half
    for sm,tag in [(0,'gross'),(0.5,'halfspread'),(1,'spread')]:
        add(f'REF_any_full_RR1.5_{tag}',sm=sm)
    # exit / SL / TP variants (spread-adjusted)
    add('REF_sl_swing',sl='swing')
    add('REF_be_at_1R',exitm='be')
    add('REF_trail_1ATR',exitm='trail')
    add('REF_tp_SR',tpm='sr')
    add('REF_sma',mt='sma')
    # sessions
    add('REF_london_7_12',sess=(7,12))
    add('REF_ny_13_20.5',sess=(13,20.5))
    add('REF_allday_0_20.5',sess=(0,20.5))
    # caps / daily limits
    add('REF_cap3',cap=3); add('REF_cap_none',cap=None)
    add('REF_dloss_-5',dloss=-5); add('REF_dloss_none',dloss=None)
    add('REF_dtarget_+5',dtarget=5); add('REF_dtarget_+10',dtarget=10)
    add('REF_cap3_dloss-5_dtarget+5',cap=3,dloss=-5,dtarget=5)
    # symbol subsets
    add('REF_gold_only',syms=['XAUUSD'])
    add('REF_forex_only',syms=SYMS[1:])
    for s in SYMS: add(f'REF_only_{s}',syms=[s],cap=None,dloss=None)
    # uncapped raw expectancy per MA x align (RR1.5, spread) — cap binds at 5/day, ye asli signal quality hai
    for ma in (9,50,200,0):
        for align in ('full','950','p200','none'):
            add(f'UNCAP_MA{ma or "any"}_{align}_RR1.5',ma=ma,align=align,cap=None,dloss=None)
    pd.DataFrame(rows).to_csv(f'{OUT}/ablation.csv',index=False)
    # per-symbol + yearly for REF spread
    kept=kept_store['REF_any_full_RR1.5_spread']
    df=pd.DataFrame(kept); df['entry_time']=pd.to_datetime(df.entry_time)
    df.to_csv(f'{OUT}/ref_trades.csv',index=False)
    ps=df.groupby('sym').agg(n=('pnl','size'),win=('pnl',lambda x:(x>0).mean()*100),
        exp=('pnl','mean'),total=('pnl','sum'),gross_total=('gross','sum'),
        spread_total=('spread','sum'),avg_risk=('risk_usd','mean')).round(3)
    ps.to_csv(f'{OUT}/ref_per_symbol.csv'); print(ps)
    df['year']=df.entry_time.dt.year
    yr=df.groupby('year').agg(n=('pnl','size'),win=('pnl',lambda x:(x>0).mean()*100),
        exp=('pnl','mean'),total=('pnl','sum')).round(3)
    yr.to_csv(f'{OUT}/ref_yearly.csv'); print(yr)
    df['month']=df.entry_time.dt.to_period('M').astype(str)
    df.groupby('month').pnl.agg(['sum','count']).round(2).to_csv(f'{OUT}/ref_monthly.csv')
    print(df.groupby(['sym','ma']).agg(n=('pnl','size'),exp=('pnl','mean'),total=('pnl','sum')).round(3))
    print(df.groupby('reason').agg(n=('pnl','size'),exp=('pnl','mean')).round(3))
