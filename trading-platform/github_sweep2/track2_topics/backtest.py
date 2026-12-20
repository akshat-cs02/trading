#!/usr/bin/env python3
"""Clean reimplementations (own code, no third-party code executed/imported).
Raw only: no fees/spread/swap. $100 start, lot=max(0.01,floor(eq/100)*0.01),
1R risk = $3 per 0.01 lot (30-pip SL equivalent), SL=TP=1.5*ATR14(M15) => RR 1:1.
Intraday: flat by UTC day end. One open position globally, stop day after 2 SL.
OOS window 2021-01-01..end; params fixed from repo descriptions, no tuning."""
import pandas as pd, numpy as np, os, json, math
BASE=os.path.expanduser('~/workspace/forex-gold')
SYMS={'EURUSD':f'{BASE}/forexsb/EURUSD_M15.csv','GBPUSD':f'{BASE}/forexsb/GBPUSD_M15.csv',
'USDJPY':f'{BASE}/forexsb/USDJPY_M15.csv','AUDUSD':f'{BASE}/forexsb/AUDUSD_M15.csv',
'USDCAD':f'{BASE}/forexsb/USDCAD_M15.csv','XAUUSD':f'{BASE}/forexsb/XAUUSD_M15.csv',
'BTCUSDT':f'{BASE}/multi-asset/data/BTCUSDT_M15.csv','ETHUSDT':f'{BASE}/multi-asset/data/ETHUSDT_M15.csv',
'SOLUSDT':f'{BASE}/multi-asset/data/SOLUSDT_M15.csv'}
def load(p):
    d=pd.read_csv(p,parse_dates=['datetime_utc']).sort_values('datetime_utc').reset_index(drop=True)
    c=d['close']; h=d['high']; l=d['low']
    tr=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1)
    d['atr']=tr.ewm(alpha=1/14,adjust=False).mean()
    delta=c.diff(); up=delta.clip(lower=0).ewm(alpha=1/14,adjust=False).mean()
    dn=(-delta.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean()
    d['rsi']=100-100/(1+up/dn.replace(0,np.nan))
    for n in (5,10,20,50): d[f'ema{n}']=c.ewm(span=n,adjust=False).mean()
    d['ma30']=c.rolling(30).mean()
    d['hh20']=h.shift(1).rolling(20).max(); d['ll20']=l.shift(1).rolling(20).min()
    d['hh48']=h.shift(1).rolling(48).max(); d['ll48']=l.shift(1).rolling(48).min()
    d['volavg']=d['volume'].shift(1).rolling(96).mean()
    d['green20']=(c>d['open']).rolling(20).mean()
    d['ret5d']=c/c.shift(480)-1; d['ret20d']=c/c.shift(1920)-1
    d['ret4']=c/c.shift(4)-1
    return d
DATA={s:load(p) for s,p in SYMS.items()}
for s,d in DATA.items(): print(s,d.datetime_utc.min(),d.datetime_utc.max(),len(d))

def candidates(kind):
    out=[]  # (time, sym, idx, dir)
    if kind=='rotation':  # martex adapt: daily 08:00 UTC rank prior-5d return, long top short bottom
        days=pd.date_range('2021-01-01','2026-12-02',freq='D')
        idx={s:d.set_index('datetime_utc') for s,d in DATA.items()}
        pos={s:{t:i for i,t in enumerate(d.datetime_utc)} for s,d in DATA.items()}
        for day in days:
            t=day+pd.Timedelta(hours=8); scores={}
            for s in DATA:
                i=pos[s].get(t)
                if i is not None and i>500 and np.isfinite(DATA[s].ret5d.iloc[i-1]): scores[s]=DATA[s].ret5d.iloc[i-1]
            if len(scores)>=6:
                ranked=sorted(scores,key=scores.get)
                out.append((t,ranked[-1],pos[ranked[-1]][t],1)); out.append((t,ranked[0],pos[ranked[0]][t],-1))
        return out
    for s,d in DATA.items():
        m=np.zeros(len(d),bool); direc=np.zeros(len(d),int)
        if kind=='breakout':  # jahanzaib filters
            long=(d.close>d.hh20)&d.rsi.between(50,80)&(d.ema5>d.ema10)&(d.ema10>d.ma30)&(d.volume>=1.5*d.volavg)&(d.green20>=0.6)
            short=(d.close<d.ll20)&d.rsi.between(20,50)&(d.ema5<d.ema10)&(d.ema10<d.ma30)&(d.volume>=1.5*d.volavg)&(d.green20<=0.4)
        elif kind=='kronos':  # trend 20/50 + 5d momentum floor, entry only 08:00 bar
            at8=d.datetime_utc.dt.hour.eq(8)&d.datetime_utc.dt.minute.eq(0)
            long=at8&(d.ema20>d.ema50)&(d.ret5d>0.005); short=at8&(d.ema20<d.ema50)&(d.ret5d<-0.005)
        elif kind=='trend48':  # hl-agent trend sleeve, long+short
            long=(d.close>d.hh48)&(d.ema20>d.ema50); short=(d.close<d.ll48)&(d.ema20<d.ema50)
        elif kind=='volmom':  # Kalshi vol-model proxy, crypto only
            if 'USDT' not in s: continue
            thr=1.5*d.atr/d.close
            long=(d.ret4>thr)&(d.volume>=1.5*d.volavg); short=(d.ret4<-thr)&(d.volume>=1.5*d.volavg)
        long=long.fillna(False).values; short=short.fillna(False).values
        for i in np.where(long|short)[0]:
            if d.datetime_utc.iloc[i]>=pd.Timestamp('2021-01-01'):
                score=abs(d.ret5d.iloc[i]) if kind=='kronos' else 0
                out.append((d.datetime_utc.iloc[i],s,int(i),1 if long[i] else -1,score))
    if kind=='kronos':
        best={}
        for t,sym,i,dr,sc in out:
            if t not in best or sc>best[t][4]: best[t]=(t,sym,i,dr,sc)
        out=list(best.values())
    return [x[:4] for x in sorted(out,key=lambda x:(x[0],x[1]))]

def simulate(cands,max_conc=1):
    eq=100.0; trades=[]; busy=[]; sl_day={}
    for t,s,i,direc in cands:
        busy=[b for b in busy if b>t]
        if len(busy)>=max_conc: continue
        day=t.date()
        if sl_day.get(day,0)>=2: continue
        d=DATA[s]
        if i+1>=len(d) or not np.isfinite(d.atr.iloc[i]) or d.atr.iloc[i]<=0: continue
        entry=d.open.iloc[i+1]; risk_dist=1.5*d.atr.iloc[i]
        sl=entry-direc*risk_dist; tp=entry+direc*risk_dist
        lot=max(0.01,math.floor(eq/100)*0.01) if eq>0 else 0.01
        risk_usd=3.0*(lot/0.01)
        if eq<=0: break
        r=None; exit_t=None
        j=i+1
        while j<len(d) and d.datetime_utc.iloc[j].date()==day:
            hi,lo=d.high.iloc[j],d.low.iloc[j]
            hit_sl = lo<=sl if direc==1 else hi>=sl
            hit_tp = hi>=tp if direc==1 else lo<=tp
            if hit_sl and hit_tp: r=-1.0  # conservative: SL first
            elif hit_sl: r=-1.0
            elif hit_tp: r=1.0
            if r is not None: exit_t=d.datetime_utc.iloc[j]; break
            j+=1
        if r is None:
            j=min(j,len(d)-1); exit_px=d.close.iloc[j]; exit_t=d.datetime_utc.iloc[j]
            r=direc*(exit_px-entry)/risk_dist
        pnl=r*risk_usd; eq+=pnl
        if r<=-0.99: sl_day[day]=sl_day.get(day,0)+1
        busy.append(exit_t)
        trades.append(dict(time=str(t),sym=s,dir=direc,r=round(float(r),3),pnl=round(float(pnl),2),eq=round(float(eq),2)))
    return trades

def stats(trades):
    if not trades: return {}
    df=pd.DataFrame(trades); df['time']=pd.to_datetime(df.time)
    df['month']=df.time.dt.to_period('M')
    # monthly % on month-start equity
    months=pd.period_range('2021-01',df.month.max(),freq='M')
    eq=100.0; mp=[]
    for m in months:
        if eq<=0: break
        pnl=df[df.month==m].pnl.sum(); mp.append(pnl/eq*100); eq+=pnl
    curve=np.concatenate([[100],df['eq'].values]); peak=np.maximum.accumulate(curve)
    dd=((curve-peak)/peak*100).min()
    return dict(trades=len(df),win_pct=round((df.r>0).mean()*100,1),exp_r=round(df.r.mean(),3),
      final=round(df['eq'].iloc[-1],2),avg_month_pct=round(float(np.mean(mp)),2),
      pos_months_pct=round(float(np.mean(np.array(mp)>0)*100),1),worst_month_pct=round(float(np.min(mp)),1),
      max_dd_pct=round(float(dd),1),peak=round(float(curve.max()),2),months_counted=len(mp),per_sym=df.groupby('sym').pnl.sum().round(1).to_dict())

res={}
for kind in ['breakout','rotation','kronos','trend48','volmom']:
    tr=simulate(candidates(kind),max_conc=2 if kind=='rotation' else 1); res[kind]=stats(tr)
    pd.DataFrame(tr).to_csv(f'{os.path.dirname(os.path.abspath(__file__))}/trades_{kind}.csv',index=False)
    print(kind,json.dumps(res[kind]))
json.dump(res,open(f'{os.path.dirname(os.path.abspath(__file__))}/results.json','w'),indent=1)
