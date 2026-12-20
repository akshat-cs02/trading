import os, glob, numpy as np, pandas as pd
DIR=os.path.expanduser("~/workspace/trading-platform/monthly10/trackA_indian_swing")
files=sorted(glob.glob(DIR+"/data/*.NS.csv"))
data={}
for f in files:
    sym=os.path.basename(f).replace(".NS.csv","")
    df=pd.read_csv(f,parse_dates=["date"]).set_index("date").sort_index()
    fac=df["adjclose"]/df["close"]
    for c in ["open","high","low","close"]:
        df[c]=df[c]*fac
    df=df[["open","high","low","close","volume"]]
    # indicators
    c=df["close"]
    df["ema20"]=c.ewm(span=20,adjust=False).mean()
    df["ema50"]=c.ewm(span=50,adjust=False).mean()
    d=c.diff(); up=d.clip(lower=0).ewm(alpha=1/14,adjust=False).mean(); dn=(-d.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean()
    df["rsi"]=100-100/(1+up/dn.replace(0,np.nan))
    tr=pd.concat([df["high"]-df["low"],(df["high"]-c.shift()).abs(),(df["low"]-c.shift()).abs()],axis=1).max(axis=1)
    df["atr"]=tr.ewm(alpha=1/14,adjust=False).mean()
    df["mom60"]=c/c.shift(60)-1
    df["hi20"]=df["high"].shift(1).rolling(20).max()
    df["hi55"]=df["high"].shift(1).rolling(55).max()
    df["sig_break20"]=(c>df["hi20"])&(c>df["ema50"])
    df["sig_break55"]=(c>df["hi55"])&(c>df["ema50"])
    # EMA pullback: uptrend, touched EMA20 zone intraday, closed back above EMA20, green
    df["sig_ema_pull"]=(df["ema20"]>df["ema50"])&(c>df["ema50"])&(df["low"]<=df["ema20"]*1.01)&(df["low"]>=df["ema20"]*0.97)&(c>df["ema20"])&(c>df["open"])
    # RSI pullback: uptrend, RSI was <45 prev day (or 2d ago min) and crosses up through 45? use rsi prev<45, now>=45, price>ema50
    df["sig_rsi_pull"]=(c>df["ema50"])&(df["ema20"]>df["ema50"])&(df["rsi"].shift(1)<45)&(df["rsi"]>=45)
    data[sym]=df
syms=list(data.keys())
dates=pd.DatetimeIndex(sorted(set().union(*[set(df.index) for df in data.values()])))
print(len(syms),"stocks",dates[0],dates[-1],len(dates))
# align arrays
A={}
for s,df in data.items():
    r=df.reindex(dates)
    A[s]={col:r[col].values for col in r.columns}
date_arr=np.array(dates)
start_idx=np.searchsorted(date_arr,np.datetime64("2015-04-01"))
STRATS=["break20","break55","ema_pull","rsi_pull"]
EXITS=["fixed5_10","atr2_4","atr_trail"]
SIZING=[("rotN5",5,None),("rotN10",10,None),("risk1",10,0.01),("risk2",10,0.02),("risk5",10,0.05)]

def simulate(strat,exit_type,sizing):
    sname,maxpos,risk=sizing
    cash=100000.0; pos={}; cooldown={}; trades=[]
    eq=np.full(len(dates),np.nan); eq[start_idx-1]=cash
    sigcol="sig_"+strat
    for t in range(start_idx,len(dates)):
        # entries at open from signal t-1, ranked mom60 desc
        cands=[]
        for s in syms:
            if s in pos: continue
            if cooldown.get(s,-99)>t-5: continue
            if A[s][sigcol][t-1]==True and np.isfinite(A[s]["open"][t]) and np.isfinite(A[s]["mom60"][t-1]):
                cands.append((A[s]["mom60"][t-1],s))
        cands.sort(reverse=True)
        # equity at open
        eq_open=cash+sum(p["units"]*A[s]["open"][t] for s,p in pos.items() if np.isfinite(A[s]["open"][t]))
        for mom,s in cands:
            if len(pos)>=maxpos: break
            entry=A[s]["open"][t]; atr=A[s]["atr"][t-1]
            if not np.isfinite(atr) or atr<=0: continue
            if exit_type=="fixed5_10": sl,tp=entry*0.95,entry*1.10; slpct=0.05; maxhold=60
            elif exit_type=="atr2_4": sl,tp=entry-2*atr,entry+4*atr; slpct=2*atr/entry; maxhold=60
            else: sl,tp=entry-2*atr,np.inf; slpct=2*atr/entry; maxhold=120
            if risk is None: alloc=eq_open/maxpos
            else: alloc=min(eq_open*risk/slpct, eq_open*0.33)
            alloc=min(alloc,cash*0.99)
            if alloc<0.02*eq_open or alloc<=0: continue
            cash-=alloc
            pos[s]=dict(units=alloc/entry,entry=entry,sl=sl,tp=tp,atr=atr,t0=t,alloc=alloc,highest=A[s]["close"][t-1] if np.isfinite(A[s]["close"][t-1]) else entry,maxhold=maxhold)
        # exits intraday
        for s in list(pos.keys()):
            p=pos[s]; o,h,l,c=A[s]["open"][t],A[s]["high"][t],A[s]["low"][t],A[s]["close"][t]
            if not np.isfinite(c): continue
            sl=p["sl"]
            if exit_type=="atr_trail":
                sl=max(p["entry"]-2*p["atr"], p["highest"]-3*p["atr"])
            exit_px=None; reason=None
            if o<=sl: exit_px,reason=o,"SL_gap"
            elif o>=p["tp"]: exit_px,reason=o,"TP_gap"
            elif l<=sl: exit_px,reason=sl,"SL"  # SL first if both touched (conservative)
            elif h>=p["tp"]: exit_px,reason=p["tp"],"TP"
            elif t-p["t0"]>=p["maxhold"]: exit_px,reason=c,"time"
            if exit_px is not None:
                proceeds=p["units"]*exit_px; cash+=proceeds
                trades.append(dict(symbol=s,entry_date=str(dates[p["t0"]].date()),exit_date=str(dates[t].date()),
                    entry=p["entry"],exit=exit_px,ret_pct=(exit_px/p["entry"]-1)*100,alloc=p["alloc"],
                    pnl=proceeds-p["alloc"],hold=t-p["t0"],reason=reason))
                del pos[s]; cooldown[s]=t
            else:
                p["highest"]=max(p["highest"],c)
        eq[t]=cash+sum(p["units"]*A[s]["close"][t] for s,p in pos.items() if np.isfinite(A[s]["close"][t]))
    eqs=pd.Series(eq,index=dates).dropna()
    return eqs,pd.DataFrame(trades)

def monthly_stats(eqs):
    me=eqs.resample("M").last()
    mret=me.pct_change().dropna()*100
    mret=mret[mret.index<="2026-11-30"]  # exclude partial Dec 2026
    def stats(m,eqseg):
        if len(m)==0: return {}
        dd=(eqseg/eqseg.cummax()-1).min()*100
        return dict(months=len(m),avg_m=m.mean(),med_m=m.median(),pct_ge10=(m>=10).mean()*100,
                    pct_pos=(m>0).mean()*100,worst_m=m.min(),best_m=m.max(),maxDD=dd)
    full=stats(mret,eqs)
    is_m=mret[mret.index<"2021-01-01"]; oos_m=mret[mret.index>="2021-01-01"]
    is_s=stats(is_m,eqs[eqs.index<"2021-01-01"]); oos_s=stats(oos_m,eqs[eqs.index>="2020-12-31"])
    return mret,full,is_s,oos_s

rows=[]; results={}
for strat in STRATS:
    for ex in EXITS:
        for sizing in SIZING:
            eqs,tr=simulate(strat,ex,sizing)
            mret,full,iss,ooss=monthly_stats(eqs)
            key=f"{strat}|{ex}|{sizing[0]}"
            results[key]=(eqs,tr,mret)
            yrs=(eqs.index[-1]-eqs.index[0]).days/365.25
            rows.append(dict(config=key,strategy=strat,exit=ex,sizing=sizing[0],
                final=eqs.iloc[-1],cagr=((eqs.iloc[-1]/100000)**(1/yrs)-1)*100,
                trades=len(tr),win_pct=(tr.ret_pct>0).mean()*100 if len(tr) else np.nan,
                avg_trade_pct=tr.ret_pct.mean() if len(tr) else np.nan,
                avg_hold=tr.hold.mean() if len(tr) else np.nan,
                **{f"full_{k}":v for k,v in full.items()},
                **{f"is_{k}":v for k,v in iss.items()},
                **{f"oos_{k}":v for k,v in ooss.items()}))
            print(key,"final",round(eqs.iloc[-1]),"oos_avg_m",round(ooss['avg_m'],2),"%ge10",round(ooss['pct_ge10'],1),"worst",round(ooss['worst_m'],1),"DD",round(full['maxDD'],1),"trades",len(tr))
summ=pd.DataFrame(rows).sort_values("oos_avg_m",ascending=False)
summ.to_csv(DIR+"/summary_all_configs.csv",index=False)
# benchmark
nse=pd.read_csv(DIR+"/data/NSEI.csv",parse_dates=["date"]).set_index("date").sort_index()
beq=nse["close"].loc["2015-03-31":]/nse["close"].loc[:"2015-03-31"].iloc[-1]*100000
bm,bfull,bis,boos=monthly_stats(beq)
print("NIFTY final",beq.iloc[-1],"full",bfull,"IS",bis,"OOS",boos)
pd.DataFrame([dict(config="NIFTY50_buyhold",final=beq.iloc[-1],
    **{f"full_{k}":v for k,v in bfull.items()},**{f"is_{k}":v for k,v in bis.items()},
    **{f"oos_{k}":v for k,v in boos.items()})]).to_csv(DIR+"/benchmark_nifty.csv",index=False)
bm.rename("nifty_monthly_pct").to_csv(DIR+"/benchmark_monthly.csv")
# best config detail + best user-frame (fixed) + best sane (risk<=2 or rot)
best=summ.iloc[0]["config"]
fixed=summ[summ.exit=="fixed5_10"].iloc[0]["config"]
sane=summ[summ.sizing.isin(["rotN10","risk1","risk2"])].iloc[0]["config"]
for label,key in [("best_oos",best),("best_fixed5_10",fixed),("best_sane",sane)]:
    eqs,tr,mret=results[key]
    eqs.rename("equity").to_csv(DIR+f"/equity_{label}.csv")
    tr.to_csv(DIR+f"/trades_{label}.csv",index=False)
    mret.rename("monthly_pct").to_csv(DIR+f"/monthly_{label}.csv")
    me=eqs.resample("Y").last(); yr=me.pct_change()*100
    # 2015 partial from start
    yr.iloc[0]=(me.iloc[0]/100000-1)*100
    yr.rename("yearly_pct").to_csv(DIR+f"/yearly_{label}.csv")
    print(label,key); print(yr.round(1).to_string())
print(summ[["config","final","cagr","trades","win_pct","full_avg_m","is_avg_m","oos_avg_m","oos_med_m","oos_pct_ge10","oos_pct_pos","oos_worst_m","full_maxDD"]].round(2).to_string(index=False))
