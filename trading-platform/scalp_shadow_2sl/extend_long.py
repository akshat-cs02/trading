#!/usr/bin/env python3
"""Scalping + 2SL rule, long-history extension + monthly table.
Same logic as scalp_shadow_2sl.py, generalized timeframe/symbols.
Raw P&L, $100 start, lot=max(0.01,floor(eq/100)*0.01), conc cap 5,
margin 1:100 approx, ruin eq<20, 2 initial-SL day stop.
"""
import os, math, json
import numpy as np, pandas as pd

FG="/home/hatch/workspace/forex-gold"; TP="/home/hatch/workspace/trading-platform"
FX=["EURUSD","USDJPY","GBPUSD","AUDUSD","USDCAD","XAUUSD"]
LIQ={s:k for k,s in enumerate(["EURUSD","GBPUSD","USDJPY","AUDUSD","USDCAD","XAUUSD","BTCUSDT","ETHUSDT","SOLUSDT"])}

def risk01(sym,entry,dist):
    if sym=="XAUUSD": return dist
    if sym in ("USDJPY","USDCAD"): return dist*1000.0/entry
    if sym.endswith("USDT"): return dist*0.01
    return dist*1000.0
def margin01(sym,entry):
    if sym=="XAUUSD": return entry/100.0
    if sym.endswith("USDT"): return entry*0.01/100.0
    return 10.0
def atr(h,l,c,n=14):
    pc=np.roll(c,1); pc[0]=c[0]
    tr=np.maximum(h-l,np.maximum(np.abs(h-pc),np.abs(l-pc)))
    return pd.Series(tr).ewm(alpha=1/n,adjust=False).mean().values

def load(sym,tf,source="forexsb"):
    if source=="histdata":  # M1 yearly -> M5
        frames=[]
        d=f"{TP}/multi_entry/histdata"
        for yr in range(2018,2025):
            p=f"{d}/{sym}_{yr}_M1.csv.gz"
            if os.path.exists(p): frames.append(pd.read_csv(p,parse_dates=["datetime_utc"]))
        df=pd.concat(frames,ignore_index=True).sort_values("datetime_utc").drop_duplicates("datetime_utc")
        df=df.set_index("datetime_utc").resample("5min").agg(
            open=("open","first"),high=("high","max"),low=("low","min"),
            close=("close","last"),volume=("volume","sum")).dropna().reset_index()
        return df
    if sym.endswith("USDT"):
        df=pd.read_csv(f"{TP}/data/{sym}_M5.csv",parse_dates=["datetime_utc"])
        return df.sort_values("datetime_utc").drop_duplicates("datetime_utc").reset_index(drop=True)
    df=pd.read_csv(f"{FG}/forexsb/{sym}_{tf}.csv",parse_dates=["datetime_utc"])
    if tf=="M5":
        for ref in (f"{TP}/data/{sym}_M5_refresh_2026-12-13.csv",
                    f"{TP}/scalp_shadow_2sl/data/{sym}_M5_shadow_refresh.csv"):
            if os.path.exists(ref):
                df=pd.concat([df,pd.read_csv(ref,parse_dates=["datetime_utc"])],ignore_index=True)
    return df.sort_values("datetime_utc").drop_duplicates("datetime_utc",keep="last").reset_index(drop=True)

def candidates(symbols,tf_min,source="forexsb",ema=(9,50,200),spacing_min=90):
    rows=[]; spacing=max(1,round(spacing_min/tf_min))
    for sym in symbols:
        df=load(sym,f"M{tf_min}",source)
        c,h,l,o=df.close.values,df.high.values,df.low.values,df.open.values
        cs=pd.Series(c)
        e9=cs.ewm(span=ema[0],adjust=False).mean().values
        e50=cs.ewm(span=ema[1],adjust=False).mean().values
        e200=cs.ewm(span=ema[2],adjust=False).mean().values
        a=atr(h,l,c); t=df.datetime_utc; day=t.dt.normalize()
        hm=(t.dt.hour*60+t.dt.minute).values
        eod={}
        idx=np.where(t.dt.hour.values<21)[0]
        for i in idx: eod[day.iloc[i]]=int(i)
        # vectorized signal masks
        long_align=(e9>e50)&(e50>e200); short_align=(e9<e50)&(e50<e200)
        win=(hm>=420)&(hm<=1230)
        last_sig=-10**9
        away_l=np.full(len(df),False); away_s=np.full(len(df),False)
        dl=c-e9; ds=e9-c
        for k in range(1,7):
            away_l[k:]|=dl[:-k]>=0.5*a[k:]; away_s[k:]|=ds[:-k]>=0.5*a[k:]
        touch_l=(l<=e9+0.1*a)&(l>=e9-0.5*a)&(c>e9)&(c>o)
        touch_s=(h>=e9-0.1*a)&(h<=e9+0.5*a)&(c<e9)&(c<o)
        sig=np.where(win&((long_align&touch_l&away_l)|(short_align&touch_s&away_s)))[0]
        for i in sig:
            if i<210 or i>=len(df)-1: continue
            d=1 if (long_align[i] and touch_l[i] and away_l[i]) else -1
            ema_v=e9[i]; sl=ema_v-0.25*a[i] if d>0 else ema_v+0.25*a[i]
            entry=o[i+1]; dist=abs(entry-sl)
            if not (0.3*a[i]<=dist<=2.0*a[i]): continue
            if i-last_sig<spacing: continue
            last_sig=i; e=i+1; last=eod.get(day.iloc[e],e)
            if last<e or day.iloc[e]!=day.iloc[i]: continue
            fav=d*((h[e:last+1] if d>0 else l[e:last+1])-entry)/dist
            adv=d*((l[e:last+1] if d>0 else h[e:last+1])-entry)/dist
            cls=d*(c[e:last+1]-entry)/dist
            stop,peak,R,jj=-1.0,-np.inf,None,last
            for k in range(len(fav)):
                if adv[k]<=stop: R,jj=stop,e+k;break
                if fav[k]>peak: peak=fav[k]
                if peak>=0.5 and peak-0.5>stop: stop=peak-0.5
                if adv[k]<=stop: R,jj=stop,e+k;break
            if R is None: R,jj=float(cls[-1]),last
            rows.append(dict(symbol=sym,direction="LONG" if d==1 else "SHORT",
                entry_time=t.iloc[e],exit_time=t.iloc[jj]+pd.Timedelta(minutes=tf_min),
                entry=float(entry),R=float(R),pnl01=R*risk01(sym,entry,dist),
                is_sl=bool(R<=-0.999),margin01=margin01(sym,entry),prio=LIQ[sym]))
        print(sym,tf_min,source,"bars",len(df),df.datetime_utc.iloc[0],"->",df.datetime_utc.iloc[-1],flush=True)
    return pd.DataFrame(rows)

def simulate(cand,start,end,capital=100.0):
    df=cand[(cand.entry_time>=start)&(cand.entry_time<end)].sort_values(
        ["entry_time","prio"],kind="stable").reset_index(drop=True)
    eq=capital; open_pos=[]; taken=[]; sl_count={}; trigger=set()
    def exits(upto):
        nonlocal eq; still=[]
        for p in sorted(open_pos,key=lambda x:x["exit"]):
            if p["exit"]<=upto:
                eq+=p["pnl"]
                if p["is_sl"]:
                    sl_count[p["day"]]=sl_count.get(p["day"],0)+1
                    if sl_count[p["day"]]>=2: trigger.add(p["day"])
            else: still.append(p)
        open_pos[:]=still
    for r in df.itertuples():
        t=r.entry_time; day=t.normalize(); exits(t)
        if eq<20: break
        if sl_count.get(day,0)>=2: continue
        if any(p["symbol"]==r.symbol for p in open_pos): continue
        if len(open_pos)>=5: continue
        units=max(1,math.floor(eq/100.0)); marg=r.margin01*units
        if sum(p["margin"] for p in open_pos)+marg>eq: continue
        pnl=r.pnl01*units
        open_pos.append(dict(exit=r.exit_time,symbol=r.symbol,margin=marg,pnl=pnl,is_sl=bool(r.is_sl),day=day))
        taken.append(dict(symbol=r.symbol,direction=r.direction,entry_time=t,exit_time=r.exit_time,
                          R=r.R,is_sl=bool(r.is_sl),lot=0.01*units,pnl_usd=pnl,equity_before=eq))
    exits(pd.Timestamp("2100-01-01"))
    return pd.DataFrame(taken),eq,len(trigger)

def summary(name,tr,eq,trig):
    if len(tr)==0: print(name,"no trades"); return dict(name=name,trades=0,final=eq)
    win=100*(tr.pnl_usd>0).mean()
    m=tr.groupby(tr.entry_time.dt.to_period("M")).pnl_usd.sum()
    print(f"{name}: trades={len(tr)} win={win:.1f}% final=${eq:.2f} trigger={trig} "
          f"months={len(m)} pos_months={(m>0).mean()*100:.0f}% worst_month=${m.min():.2f} avg_month=${m.mean():.2f}")
    return dict(name=name,trades=len(tr),win=round(win,1),final=round(eq,2),trigger=trig,
                months=len(m),pos_months_pct=round((m>0).mean()*100),worst_month=round(m.min(),2),avg_month=round(m.mean(),2))

def monthly_table(tr,start_eq=100.0):
    """Pair x month rows; capital columns are portfolio-level (shared $100),
    pair profit is that pair's contribution that month."""
    tr=tr.copy(); tr["month"]=tr.entry_time.dt.strftime("%Y-%m")
    months=sorted(tr.month.unique())
    rows=[]; eq=start_eq
    for mo in months:
        sub=tr[tr.month==mo]; start=eq; tot=sub.pnl_usd.sum(); eq+=tot
        for sym,g in sub.groupby("symbol"):
            rows.append(dict(pair=sym,month=mo,trades=len(g),win_pct=round(100*(g.pnl_usd>0).mean(),1),
                             starting_capital=round(start,2),profit_usd=round(g.pnl_usd.sum(),2),
                             ending_capital=round(eq,2)))
        rows.append(dict(pair="ALL",month=mo,trades=len(sub),win_pct=round(100*(sub.pnl_usd>0).mean(),1),
                         starting_capital=round(start,2),profit_usd=round(tot,2),ending_capital=round(eq,2)))
    return pd.DataFrame(rows)

if __name__=="__main__":
    import sys
    out={}
    # (a) M5 forex/gold full available, first full month Apr 2024
    cand=candidates(FX,5)
    cand.to_pickle("/tmp/cand_m5.pkl")
    tr,eq,trig=simulate(cand,pd.Timestamp("2024-04-01"),pd.Timestamp("2026-12-01"))
    out["m5_full"]=summary("M5 forex/gold Apr2024-Nov2026",tr,eq,trig); tr.to_pickle("/tmp/tr_m5.pkl")
    tr2,eq2,trig2=simulate(cand,pd.Timestamp("2025-01-01"),pd.Timestamp("2026-12-01"))
    out["m5_23m_verify"]=summary("M5 verify 2025-Nov2026 (expect 2691/60.9/191.56)",tr2,eq2,trig2)
    # (b) M15 2018-2026, EMA 9/50/200 on M15, spacing 90min=6 bars
    cand15=candidates(FX,15)
    cand15.to_pickle("/tmp/cand_m15.pkl")
    tr,eq,trig=simulate(cand15,pd.Timestamp("2019-01-01"),pd.Timestamp("2026-12-01"))
    out["m15"]=summary("M15 forex/gold Jan2019-Nov2026 EMA9/50/200",tr,eq,trig); tr.to_pickle("/tmp/tr_m15.pkl")
    # M15 time-scaled EMA 3/17/67
    cand15b=candidates(FX,15,ema=(3,17,67))
    tr,eq,trig=simulate(cand15b,pd.Timestamp("2019-01-01"),pd.Timestamp("2026-12-01"))
    out["m15_scaled"]=summary("M15 EMA3/17/67 (time-equiv)",tr,eq,trig)
    # (c) crypto M5
    candc=candidates(["BTCUSDT","ETHUSDT","SOLUSDT"],5)
    candc.to_pickle("/tmp/cand_crypto.pkl")
    tr,eq,trig=simulate(candc,pd.Timestamp("2018-01-01"),pd.Timestamp("2026-12-01"))
    out["crypto"]=summary("Crypto M5 Jan2018-Nov2026 (SOL 2020+)",tr,eq,trig); tr.to_pickle("/tmp/tr_crypto.pkl")
    print(json.dumps(out,indent=1))
    with open("/tmp/extend_summary.json","w") as f: json.dump(out,f,indent=1)
