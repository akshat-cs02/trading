#!/usr/bin/env python3
"""Track F: M5 9/50/200 EMA retest scalping. No lookahead: signal at bar i close,
entry bar i+1 open. SL-first if both hit same bar. Flat 21:00 UTC."""
import pandas as pd, numpy as np, itertools, json, os
OUT=os.path.dirname(os.path.abspath(__file__))
SYMS=['XAUUSD','EURUSD','GBPUSD','USDJPY','AUDUSD','USDCAD']
PIP={'EURUSD':1e-4,'GBPUSD':1e-4,'AUDUSD':1e-4,'USDCAD':1e-4,'USDJPY':1e-2}

def load(s):
    a=pd.read_csv(f'/home/hatch/workspace/forex-gold/forexsb/{s}_M5.csv',parse_dates=['datetime_utc'])
    b=pd.read_csv(f'/home/hatch/workspace/trading-platform/data/{s}_M5_refresh_2026-12-13.csv',parse_dates=['datetime_utc'])
    d=pd.concat([a,b]).drop_duplicates('datetime_utc').sort_values('datetime_utc').reset_index(drop=True)
    d=d[(d.open>0)&(d.high>=d.low)].reset_index(drop=True)
    for p in (9,50,200):
        d[f'ema{p}']=d.close.ewm(span=p,adjust=False).mean()
        d[f'sma{p}']=d.close.rolling(p).mean()
    tr=pd.concat([d.high-d.low,(d.high-d.close.shift()).abs(),(d.low-d.close.shift()).abs()],axis=1).max(axis=1)
    d['atr']=tr.ewm(alpha=1/14,adjust=False).mean()
    return d
DATA={s:load(s) for s in SYMS}
for s,d in DATA.items(): print(s,len(d),d.datetime_utc.iloc[0],d.datetime_utc.iloc[-1])

def candidates(s, ma_period, align, ma_type='ema', session=(7,20.5)):
    """Return list of (i, direction) signal bar index i (entry i+1). ma_period 0=any of 9/50/200 (first match, prefer 50,9,200 order recorded)."""
    d=DATA[s]; c=d.close.values;o=d.open.values;h=d.high.values;l=d.low.values;atr=d.atr.values
    e={p:d[f'{ma_type}{p}'].values for p in (9,50,200)}
    hour=d.datetime_utc.dt.hour.values+d.datetime_utc.dt.minute.values/60
    periods=[ma_period] if ma_period else [50,9,200]
    cs=pd.Series(c); prior_max=cs.shift(1).rolling(6).max().values; prior_min=cs.shift(1).rolling(6).min().values
    base=(hour>=session[0])&(hour<session[1])&(atr>0)
    base[:210]=False; base[-1]=False
    out=[]
    for direc in (1,-1):
        if align=='full': ok=(e[9]>e[50])&(e[50]>e[200]) if direc==1 else (e[9]<e[50])&(e[50]<e[200])
        elif align=='950': ok=e[9]>e[50] if direc==1 else e[9]<e[50]
        elif align=='p200': ok=c>e[200] if direc==1 else c<e[200]
        else: ok=np.ones(len(c),bool)
        conf=c>o if direc==1 else c<o
        claimed=np.zeros(len(c),bool)
        for p in periods:
            ma=e[p]
            if direc==1:
                m=base&ok&conf&(l<=ma+0.1*atr)&(l>=ma-0.5*atr)&(c>ma)&(prior_max>ma+0.5*atr)
            else:
                m=base&ok&conf&(h>=ma-0.1*atr)&(h<=ma+0.5*atr)&(c<ma)&(prior_min<ma-0.5*atr)
            m&=~claimed; claimed|=m
            out+=[(int(i),direc,p) for i in np.where(m)[0]]
    return sorted(out)

def simulate(s,cands,rr=1.5,sl_mode='ma',exit_mode='fixed',tp_mode='rr'):
    """One position per symbol, cooldown 3 bars after exit. Returns trade dicts (gross $)."""
    d=DATA[s]; c=d.close.values;o=d.open.values;h=d.high.values;l=d.low.values;atr=d.atr.values
    ts=d.datetime_utc.values; hour=d.datetime_utc.dt.hour.values+d.datetime_utc.dt.minute.values/60
    date=d.datetime_utc.dt.date.values
    e={p:d[f'ema{p}'].values for p in (9,50,200)}
    trades=[]; busy_until=-1
    for (i,direc,p) in cands:
        j=i+1
        if j<=busy_until: continue
        if date[j]!=date[i] or hour[j]>=21: continue
        entry=o[j]
        if sl_mode=='ma': sl=e[p][i]-direc*0.25*atr[i]
        else: # swing: extreme of last 5 bars incl signal
            sl=(l[i-4:i+1].min()-0.1*atr[i]) if direc==1 else (h[i-4:i+1].max()+0.1*atr[i])
        dist=direc*(entry-sl)
        if dist<0.3*atr[i] or dist>2.0*atr[i]: continue
        if tp_mode=='sr':
            # prior swing extreme 48 bars excl last 3
            lvl=h[i-48:i-2].max() if direc==1 else l[i-48:i-2].min()
            tpdist=direc*(lvl-entry)
            if tpdist<1.0*dist: continue
            tpdist=min(tpdist,3*dist); tp=entry+direc*tpdist
        else:
            tp=entry+direc*rr*dist
        exit_px=None; exit_j=None; reason=None; cur_sl=sl; be_done=False
        for k in range(j,min(len(d),j+288)):
            if date[k]!=date[j] or hour[k]>=21:
                exit_px=o[k] if date[k]==date[j] else c[k-1]; exit_j=k-1; reason='flat21'; break
            hit_sl = l[k]<=cur_sl if direc==1 else h[k]>=cur_sl
            hit_tp = h[k]>=tp if direc==1 else l[k]<=tp
            if hit_sl: exit_px=cur_sl; exit_j=k; reason='sl' if not be_done else 'be/trail'; break
            if hit_tp: exit_px=tp; exit_j=k; reason='tp'; break
            # management effective next bar (decided at this bar close / intrabar touch of +1R)
            if exit_mode=='be' and not be_done:
                if (direc==1 and h[k]>=entry+dist) or (direc==-1 and l[k]<=entry-dist):
                    cur_sl=entry; be_done=True
            elif exit_mode=='trail':
                cand=c[k]-direc*1.0*atr[k]
                if direc==1: cur_sl=max(cur_sl,cand)
                else: cur_sl=min(cur_sl,cand)
                if cur_sl!=sl: be_done=True
        if exit_px is None: continue
        # $ conversion, 0.01 lot
        if s=='XAUUSD': mult=1.0; spread_full=0.35
        elif s in ('USDJPY','USDCAD'): mult=1000.0/entry; spread_full=PIP[s]*mult
        else: mult=1000.0; spread_full=PIP[s]*mult
        gross=direc*(exit_px-entry)*mult
        trades.append(dict(sym=s,entry_time=ts[j],exit_time=ts[exit_j],dir=direc,ma=p,
            entry=entry,exit=exit_px,sl=sl,tp=tp,reason=reason,gross=gross,
            spread=spread_full,risk_usd=dist*mult,bars=exit_j-j+1))
        busy_until=exit_j+3
    return trades

def portfolio(trades,cap=5,dloss=-10,dtarget=None,spread_mult=1.0):
    """Chronological daily cap / loss / target filter (portfolio-wide).
    Daily P&L counted from trades closed before entry (realized), same UTC date."""
    t=sorted(trades,key=lambda x:x['entry_time'])
    kept=[]; per_day={}
    for tr in t:
        day=pd.Timestamp(tr['entry_time']).date()
        st=per_day.setdefault(day,dict(n=0,closed=[]))
        if cap and st['n']>=cap: continue
        realized=sum(p for (et,p) in st['closed'] if et<=tr['entry_time'])
        if dloss is not None and realized<=dloss: continue
        if dtarget is not None and realized>=dtarget: continue
        pnl=tr['gross']-spread_mult*tr['spread']
        tr2=dict(tr); tr2['pnl']=pnl
        kept.append(tr2); st['n']+=1
        st['closed'].append((tr['exit_time'],pnl))
    return kept

def metrics(kept,label):
    if not kept: return dict(config=label,trades=0)
    df=pd.DataFrame(kept); df['entry_time']=pd.to_datetime(df.entry_time)
    days=df.entry_time.dt.date.nunique()
    # trading days in sample (weekdays with data, approx from EURUSD)
    alldays=DATA['EURUSD'].datetime_utc.dt.date
    span_days=alldays.nunique()
    df['month']=df.entry_time.dt.to_period('M').astype(str)
    # full month range
    months=pd.period_range(df.entry_time.min(),df.entry_time.max(),freq='M').astype(str)
    m=df.groupby('month').pnl.sum().reindex(months,fill_value=0)
    # drop partial first/last month for distribution
    mfull=m.iloc[1:-1] if len(m)>2 else m
    eq=df.sort_values('exit_time').pnl.cumsum()
    dd=(eq-eq.cummax()).min()
    rng=np.random.default_rng(7)
    mv=mfull.values
    paths=rng.choice(mv,size=(20000,12),replace=True).cumsum(axis=1)
    is_=df[df.entry_time<'2025-01-01']; oos=df[df.entry_time>='2025-01-01']
    return dict(config=label,trades=len(df),trades_per_day=round(len(df)/span_days,2),
        win_rate=round((df.pnl>0).mean()*100,1),exp_usd=round(df.pnl.mean(),3),
        avg_day_usd=round(df.pnl.sum()/span_days,3),total_usd=round(df.pnl.sum(),1),
        month_avg_pct=round(mfull.mean(),2),month_med_pct=round(mfull.median(),2),
        pct_months_ge10=round((mfull>=10).mean()*100,1),pct_months_pos=round((mfull>0).mean()*100,1),
        worst_month_usd=round(mfull.min(),1),best_month_usd=round(mfull.max(),1),
        max_dd_usd=round(dd,1),mc_halve_12m_pct=round((paths.min(axis=1)<=-50).mean()*100,1),
        mc_ruin_12m_pct=round((paths.min(axis=1)<=-100).mean()*100,1),
        is_exp=round(is_.pnl.mean(),3) if len(is_) else None,is_n=len(is_),
        oos_exp=round(oos.pnl.mean(),3) if len(oos) else None,oos_n=len(oos),
        oos_total=round(oos.pnl.sum(),1) if len(oos) else None,
        avg_risk_usd=round(df.risk_usd.mean(),2),avg_spread_usd=round(df.spread.mean(),3))

if __name__=='__main__':
    rows=[]; store={}
    # BASE GRID: MA x align x RR, session 07-20:30, cap5, dloss-10, spread full; gross twin
    CC={}
    for ma,align,rr in itertools.product([9,50,200,0],['full','950','p200','none'],[1.0,1.5,2.0]):
        trades=[]
        for s in SYMS:
            if (s,ma,align) not in CC: CC[(s,ma,align)]=candidates(s,ma,align)
            trades+=simulate(s,CC[(s,ma,align)],rr=rr)
        for sm,tag in [(0,'gross'),(1,'spread')]:
            kept=portfolio(trades,cap=5,dloss=-10,spread_mult=sm)
            lab=f"MA{ma or 'any'}_{align}_RR{rr}_{tag}"
            rows.append(metrics(kept,lab)); store[lab]=kept
        print(lab, rows[-1]['trades'], rows[-1].get('exp_usd'), rows[-2].get('exp_usd'), flush=True)
    pd.DataFrame(rows).to_csv(f'{OUT}/base_grid.csv',index=False)
    json.dump({k:[{kk:str(vv) for kk,vv in t.items()} for t in v] for k,v in store.items()},open(f'{OUT}/_store.json','w'))
    print(pd.DataFrame(rows).sort_values('exp_usd',ascending=False).head(15).to_string())
