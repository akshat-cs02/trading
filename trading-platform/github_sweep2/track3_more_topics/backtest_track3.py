#!/usr/bin/env python3
"""Clean reimplementations only. No third-party code executed/imported.
Raw PnL, no fees/spread/swap. $100 start, risk 1% equity/trade (lot scales with equity:
$100->base lot, $200->2x, $1000->10x equivalent), intraday same-UTC-day flat,
long+short, M15, entry next bar open, SL checked before TP intrabar (conservative).
OOS = 2021-01-01..end, equity reset $100 at OOS start; earlier data = indicator warmup only.
"""
import os, numpy as np, pandas as pd
HOME=os.path.expanduser("~")
FILES={}
for s in ["EURUSD","USDJPY","GBPUSD","AUDUSD","USDCAD","XAUUSD"]:
    FILES[s]=f"{HOME}/workspace/forex-gold/forexsb/{s}_M15.csv"
for s in ["BTCUSDT","ETHUSDT","SOLUSDT"]:
    FILES[s]=f"{HOME}/workspace/forex-gold/multi-asset/data/{s}_M15.csv"

def load(p):
    d=pd.read_csv(p,parse_dates=["datetime_utc"]).sort_values("datetime_utc").drop_duplicates("datetime_utc")
    return d.reset_index(drop=True)
def atr(d,n=14):
    pc=d.close.shift(1); tr=pd.concat([d.high-d.low,(d.high-pc).abs(),(d.low-pc).abs()],axis=1).max(axis=1)
    return tr.ewm(alpha=1/n,adjust=False,min_periods=n).mean()
def rsi(c,n=7):
    dif=c.diff(); up=dif.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); dn=(-dif.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean()
    return 100-100/(1+up/dn.replace(0,np.nan))
def ema(s,n): return s.ewm(span=n,adjust=False,min_periods=n).mean()
def sma(s,n): return s.rolling(n).mean()

def signals(name,d):
    """return arrays side(+1/-1/0 at signal bar), sl_dist (price units, nan=default 1.5ATR), rr"""
    n=len(d); side=np.zeros(n); sld=np.full(n,np.nan); rr=np.full(n,1.5); a=atr(d).values; c=d.close.values
    if name=="dual_thrust":
        day=d.datetime_utc.dt.floor("D")
        g=d.groupby(day).agg(o=("open","first"),h=("high","max"),l=("low","min"),c=("close","last"))
        rng=np.maximum(g.h-g.c,g.c-g.l).shift(1)  # classic Dual Thrust range, prev day only
        up=(g.o+0.5*rng); dn=(g.o-0.5*rng)
        um=day.map(up).values; dm=day.map(dn).values
        pc=np.roll(c,1); pc[0]=np.nan
        buy=(pc<=um)&(c>um); sell=(pc>=dm)&(c<dm)
        # first break per day only
        seen=set(); days=day.values
        for i in range(n):
            if days[i] in seen: continue
            if buy[i]: side[i]=1; seen.add(days[i])
            elif sell[i]: side[i]=-1; seen.add(days[i])
        sld[:]=1.0*a
    elif name=="bbrsi_nogrid":
        mid=sma(d.close,500); sd=d.close.rolling(500).std(); up=(mid+2*sd).values; lo=(mid-2*sd).values; mid=mid.values
        r=rsi(d.close,7).values; pc=np.roll(c,1); pr=np.roll(r,1); plo=np.roll(lo,1); pup=np.roll(up,1)
        buy=(pr<30)&(pc<plo)&(r>30)&(c>lo)&(r<50)&(c<mid)
        sell=(pr>70)&(pc>pup)&(r<70)&(c<up)&(r>50)&(c>mid)
        side[buy]=1; side[sell]=-1; rr[:]=1.0
        # original SL: beyond band by 0.9*(mid-band); distance from close approx (entry next open)
        sld=np.where(side>0, c-(lo-0.9*(mid-lo)), (up+0.9*(up-mid))-c)
    elif name=="psar_flip":
        # Wilder PSAR, step .02 max .2, computed causally bar by bar
        h=d.high.values; l=d.low.values; sar=np.full(n,np.nan); trend=1; ep=h[0]; af=0.02; cur=l[0]
        flips=np.zeros(n)
        for i in range(1,n):
            cur=cur+af*(ep-cur)
            if trend>0:
                cur=min(cur,l[i-1],l[i-2] if i>1 else l[i-1])
                if l[i]<cur: trend=-1; cur=ep; ep=l[i]; af=0.02; flips[i]=-1
                elif h[i]>ep: ep=h[i]; af=min(af+0.02,0.2)
            else:
                cur=max(cur,h[i-1],h[i-2] if i>1 else h[i-1])
                if h[i]>cur: trend=1; cur=ep; ep=h[i]; af=0.02; flips[i]=1
                elif l[i]<ep: ep=l[i]; af=min(af+0.02,0.2)
            sar[i]=cur
        side=flips
    elif name=="awesome_zero":
        med=(d.high+d.low)/2; ao=(sma(med,5)-sma(med,34)).values; pao=np.roll(ao,1)
        side[(pao<=0)&(ao>0)]=1; side[(pao>=0)&(ao<0)]=-1
    elif name=="cezlsma_proxy":
        # Heikin-Ashi close, ZLSMA(50)=2*EMA - EMA(EMA) style zero-lag, Chandelier(22,3) direction
        ha_c=(d.open+d.high+d.low+d.close)/4
        e1=ema(ha_c,50); zl=(2*e1-ema(e1,50)).values; hac=ha_c.values
        hh=d.high.rolling(22).max().values; ll=d.low.rolling(22).min().values
        long_ok=hac>hh-3*a; short_ok=hac<ll+3*a
        pc=np.roll(hac,1); pzl=np.roll(zl,1)
        side[(pc<=pzl)&(hac>zl)&long_ok]=1
        side[(pc>=pzl)&(hac<zl)&short_ok]=-1
    return side,sld,rr,a

def trades_for(name,sym,d):
    side,sld,rr,a=signals(name,d)
    o,h,l,c=d.open.values,d.high.values,d.low.values,d.close.values
    t=d.datetime_utc.values; day=d.datetime_utc.dt.floor("D").values
    out=[]; busy_until=-1
    for i in np.where(side!=0)[0]:
        if i<=busy_until or i+1>=len(d): continue
        sd=sld[i] if np.isfinite(sld[i]) else 1.5*a[i]
        if not np.isfinite(sd) or sd<=0: continue
        entry=o[i+1]; s=side[i]; sl=entry-s*sd; tp=entry+s*rr[i]*sd
        # sanity: SL distance not absurd vs ATR
        if sd>6*a[i] or sd<0.2*a[i]: continue
        r=None; exit_i=None
        j=i+1
        while j<len(d) and day[j]==day[i+1]:
            if s>0:
                if l[j]<=sl: r=-1.0; exit_i=j; break
                if h[j]>=tp: r=rr[i]; exit_i=j; break
            else:
                if h[j]>=sl: r=-1.0; exit_i=j; break
                if l[j]<=tp: r=rr[i]; exit_i=j; break
            j+=1
        if r is None:
            exit_i=min(j-1,len(d)-1)
            if exit_i<i+1: continue
            r=s*(c[exit_i]-entry)/sd
        busy_until=exit_i
        out.append(dict(strategy=name,symbol=sym,entry_time=t[i+1],exit_time=t[exit_i],side=int(s),r=float(r),rr=float(rr[i])))
    return out

def summarize(tr):
    tr=tr.sort_values("exit_time").reset_index(drop=True)
    eq=100.0; peak=100.0; maxdd=0.0; eqs=[]; ruined=False
    for _,row in tr.iterrows():
        if ruined: eqs.append(eq); continue
        eq+=eq*0.01*row.r  # 1% risk, lot scales with equity
        if eq<=1: eq=max(eq,0.0); ruined=True
        peak=max(peak,eq); maxdd=min(maxdd,eq/peak-1 if peak>0 else -1); eqs.append(eq)
    tr["equity"]=eqs
    tr["month"]=pd.to_datetime(tr.exit_time).dt.to_period("M")
    # monthly % from equity at month ends (incl. flat months in span)
    if len(tr):
        me=tr.groupby("month").equity.last()
        full=pd.period_range("2021-01",me.index.max(),freq="M")
        me=me.reindex(full).ffill().fillna(100.0)
        prev=me.shift(1).fillna(100.0); mret=(me/prev-1)*100
    else:
        mret=pd.Series(dtype=float)
    wins=tr[tr.r>0]
    return dict(trades=len(tr),win_pct=round(100*len(wins)/len(tr),1) if len(tr) else 0,
        exp_r=round(tr.r.mean(),3) if len(tr) else 0, final=round(eq,2),
        avg_month_pct=round(mret.mean(),2) if len(mret) else 0,
        worst_month_pct=round(mret.min(),2) if len(mret) else 0,
        pos_months_pct=round(100*(mret>0).mean(),1) if len(mret) else 0,
        max_dd_pct=round(100*maxdd,1), months=len(mret)),tr,mret

if __name__=="__main__":
    names=["dual_thrust","bbrsi_nogrid","psar_flip","awesome_zero","cezlsma_proxy"]
    data={s:load(p) for s,p in FILES.items()}
    for s,d in data.items(): print(s,len(d),d.datetime_utc.min(),d.datetime_utc.max())
    rows=[]; alltr=[]
    for name in names:
        trs=[]
        for sym,d in data.items(): trs+=trades_for(name,sym,d)
        tr=pd.DataFrame(trs); tr.to_csv(f"{os.path.dirname(__file__)}/trades_{name}_full.csv",index=False)
        oos=tr[pd.to_datetime(tr.entry_time)>="2021-01-01"].sort_values("entry_time")
        # portfolio: 1 position at a time ($100 account), user 2-SL/day rule
        acc=[]; last=None; sl_day={}
        for _,r in oos.iterrows():
            if sl_day.get(pd.Timestamp(r.entry_time).date(),0)>=2: continue
            if last is None or r.entry_time>=last:
                acc.append(r); last=r.exit_time
                if r.r<=-0.99:
                    k=pd.Timestamp(r.exit_time).date(); sl_day[k]=sl_day.get(k,0)+1
        oos=pd.DataFrame(acc)
        summ,tr2,mret=summarize(oos); summ["strategy"]=name; rows.append(summ); alltr.append(tr2)
        mret.rename("month_pct").to_csv(f"{os.path.dirname(__file__)}/monthly_{name}.csv")
        # per-symbol OOS exp
        ps=oos.groupby("symbol").agg(n=("r","size"),win=("r",lambda x:round(100*(x>0).mean(),1)),exp_r=("r","mean")).round(3)
        ps.to_csv(f"{os.path.dirname(__file__)}/persymbol_{name}.csv")
        print(name,summ); print(ps.to_string())
    pd.DataFrame(rows).to_csv(f"{os.path.dirname(__file__)}/results_summary.csv",index=False)
    pd.concat(alltr).to_csv(f"{os.path.dirname(__file__)}/trades_oos_all.csv",index=False)
