import pandas as pd, numpy as np, os, json
R=os.path.expanduser("~/workspace/trading-platform"); OUT=f"{R}/scaling_bots/track1_scaling"
rng=np.random.default_rng(42)

def load():
    s={}
    d=pd.read_csv(f"{R}/monthly10/trackF_scalp/best_trades.csv",parse_dates=["entry_time"])
    s["A_scalp_M5_best_gross"]=pd.DataFrame({"t":d.entry_time,"pnl":d.gross})  # RAW gross, spread column ignored per user rule
    d=pd.read_csv(f"{R}/monthly10/trackE_realtrader/trades_M15_full_vol_conf_cap10_struct_next.csv",parse_dates=["entry_time"])
    s["B_SR_M15_headline"]=pd.DataFrame({"t":d.entry_time,"pnl":d.pnl})
    d=pd.read_csv(f"{R}/monthly10/trackE_realtrader/trades_M15_c_ob_retest_nocap_struct_RR5.csv",parse_dates=["entry_time"])
    s["B2_OB_M15_bestsaved_RR5"]=pd.DataFrame({"t":d.entry_time,"pnl":d.pnl})
    d=pd.read_csv(f"{R}/micro100/trackD_intraday/top_trades.csv",parse_dates=["entry_time"])
    d=d[(d.config=="3_opening_range_or07|none|fixed30|RR2")&(d.scope=="combined_first1")]
    s["C_LondonORB_M15"]=pd.DataFrame({"t":d.entry_time,"pnl":d.pnl})
    d=pd.read_csv(f"{R}/monthly10/trackB_funded/meta_intraday_histgb_maxp_forex_trades.csv",parse_dates=["entry_time"])
    s["D_meta_histgb_forex"]=pd.DataFrame({"t":d.entry_time,"pnl":d.pnl})
    for k in s: s[k]=s[k].sort_values("t").reset_index(drop=True)
    return s

def run(pnl,mode,start=100.0):
    eq=start; eqs=np.empty(len(pnl)); units=np.empty(len(pnl)); withdrawn=0.0; ruined=False
    for i,p in enumerate(pnl):
        if ruined: u=0
        elif mode=="fixed": u=1.0
        elif mode=="step": u=max(1.0,np.floor(eq/100.0))
        elif mode=="cont": u=max(1.0,eq/100.0)
        elif mode=="withdraw": u=min(2.0,max(1.0,np.floor(eq/100.0)))
        units[i]=u; eq=eq+u*p
        if mode=="withdraw" and eq>200: withdrawn+=eq-200; eq=200.0
        if eq<=0: eq=0.0; ruined=True
        eqs[i]=eq
    return eqs,units,withdrawn

def stats(df,mode):
    eqs,units,wd=run(df.pnl.values,mode)
    t=df.t.values
    peak=np.maximum.accumulate(np.r_[100,eqs]); dd=np.r_[100,eqs]-peak
    imin=np.argmin(dd); dd_usd=-dd[imin]; dd_pct=dd_usd/peak[imin]*100 if peak[imin]>0 else np.nan
    reach={}
    for lvl in [200,500,1000]:
        idx=np.where(eqs>=lvl)[0]; reach[lvl]=str(pd.Timestamp(t[idx[0]]).date()) if len(idx) else "kabhi nahi"
    # monthly
    m=pd.DataFrame({"t":df.t,"eq":eqs}); m["ym"]=m.t.dt.to_period("M")
    months=pd.period_range(m.ym.min(),m.ym.max(),freq="M")
    end=m.groupby("ym").eq.last().reindex(months).ffill()
    start_eq=end.shift(1); start_eq.iloc[0]=100.0
    mpnl=end-start_eq; mpct=np.where(start_eq>0,mpnl/start_eq*100,np.nan)
    # first vs last 12 months $/week (calendar)
    def wk(mask):
        span=(df.t[mask].max()-df.t[mask].min()).days if mask.sum()>1 else 0
        return (eqs[mask][-1]-(eqs[np.where(mask)[0][0]-1] if np.where(mask)[0][0]>0 else 100))/max(span/7,1) if mask.sum() else np.nan
    t0,t1=df.t.min(),df.t.max()
    first=(df.t<t0+pd.Timedelta(days=365)).values; last=(df.t>t1-pd.Timedelta(days=365)).values
    return dict(mode=mode,n=len(df),start=str(t0.date()),end=str(t1.date()),final=round(eqs[-1],2),
        withdrawn=round(wd,2),total_with_wd=round(eqs[-1]+wd,2),reach200=reach[200],reach500=reach[500],reach1000=reach[1000],
        m_avg_pct=round(np.nanmean(mpct),2),m_med_pct=round(np.nanmedian(mpct),2),
        m_ge10_pct=round(100*np.nanmean(mpct>=10),1),m_pos_pct=round(100*np.nanmean(mpct>0),1),
        m_worst_usd=round(mpnl.min(),2),m_worst_pct=round(np.nanmin(mpct),2),n_months=len(months),
        maxdd_usd=round(dd_usd,2),maxdd_pct=round(dd_pct,1),min_eq=round(eqs.min(),2),
        wk_first_yr=round(wk(first),2),wk_last_yr=round(wk(last),2),
        max_lot_units=float(units.max())), eqs, months, end, mpnl, mpct

def mc(pnl,tpy,mode="step",paths=20000,years=3):
    steps=int(round(tpy*years)); out={}
    reach={lvl:np.full(paths,np.inf) for lvl in [200,500,1000]}; half=np.full(paths,np.inf); final=np.zeros(paths)
    for c in range(0,paths,2000):
        k=min(2000,paths-c); draws=rng.choice(pnl,size=(k,steps),replace=True)
        eq=np.full(k,100.0); alive=np.ones(k,bool)
        rh={lvl:np.full(k,np.inf) for lvl in reach}; hf=np.full(k,np.inf)
        for i in range(steps):
            if mode=="fixed": u=np.ones(k)
            else: u=np.maximum(1.0,np.floor(eq/100.0))
            eq=np.where(alive,eq+u*draws[:,i],eq); eq=np.maximum(eq,0)
            alive=alive&(eq>0)
            yr=(i+1)/tpy
            for lvl in reach: rh[lvl]=np.where((eq>=lvl)&np.isinf(rh[lvl]),yr,rh[lvl])
            hf=np.where((eq<=50)&np.isinf(hf),yr,hf)
        for lvl in reach: reach[lvl][c:c+k]=rh[lvl]
        half[c:c+k]=hf; final[c:c+k]=eq
    r={}
    for lvl in [200,500,1000]:
        for y in [1,2,3]: r[f"P{lvl}_{y}yr"]=round(100*np.mean(reach[lvl]<=y),2)
    r["P_half_1yr"]=round(100*np.mean(half<=1),2); r["P_half_3yr"]=round(100*np.mean(half<=3),2)
    hit=reach[1000][np.isfinite(reach[1000])]
    r["med_yrs_to_1000_if_hit"]=round(float(np.median(hit)),2) if len(hit) else None
    r["med_final_3yr"]=round(float(np.median(final)),2); r["p10_final"]=round(float(np.percentile(final,10)),2); r["p90_final"]=round(float(np.percentile(final,90)),2)
    return r

def recovery(df):
    eqs,units,_=run(df.pnl.values,"step"); full=np.r_[100,eqs]; peak=np.maximum.accumulate(full); dd=full-peak
    tr=int(np.argmin(dd)); pk=int(np.argmax(full[:tr+1]))
    if tr==0 or dd[tr]==0: return None
    peak_eq,trough_eq=full[pk],full[tr]
    # from trough (trade index tr-1 done), continue trades tr.. with scaling vs lot frozen at peak-time units
    res={}
    for name,mode in [("scaling","step"),("frozen_peak_lot","frozen")]:
        eq=trough_eq; u_frozen=max(1.0,np.floor(peak_eq/100.0)); cnt=None
        for j in range(tr,len(df)):
            u=max(1.0,np.floor(eq/100.0)) if mode=="step" else u_frozen
            eq+=u*df.pnl.values[j]
            if eq>=peak_eq: cnt=j-tr+1; break
            if eq<=0: break
        res[name+"_trades_to_recover"]=cnt
        res[name+"_months"]=round(cnt/(len(df)/((df.t.max()-df.t.min()).days/30.44)),1) if cnt else None
    return dict(peak_date=str(df.t.iloc[pk-1].date()) if pk>0 else "start",peak_eq=round(peak_eq,2),
        trough_date=str(df.t.iloc[tr-1].date()),trough_eq=round(trough_eq,2),dd_pct=round(100*(peak_eq-trough_eq)/peak_eq,1),**res)

streams=load(); rows=[]; mcrows=[]; recrows=[]; monthly_all=[]
for name,df in streams.items():
    # OOS definition
    if name.startswith("A_"): oos=df[df.t>="2025-01-01"].reset_index(drop=True); oos_label="2025+ (M5 data hi 2024-02 se hai)"
    elif name.startswith("D_"): oos=df.copy(); oos_label="2021+ (stream hi OOS hai)"
    else: oos=df[df.t>="2021-01-01"].reset_index(drop=True); oos_label="2021-01-01 se"
    for period,sub in [("OOS",oos),("FULL",df)]:
        if period=="FULL" and name.startswith("D_"): continue
        for mode in ["fixed","step","cont","withdraw"]:
            st,eqs,months,end,mpnl,mpct=stats(sub,mode)
            rows.append(dict(config=name,period=period,oos_def=oos_label if period=="OOS" else "",**st))
            if mode in ("fixed","step"):
                for i,mo in enumerate(months):
                    monthly_all.append(dict(config=name,period=period,mode=mode,month=str(mo),eq_end=round(end.iloc[i],2),pnl=round(mpnl.iloc[i],2),pct=round(mpct[i],2) if not np.isnan(mpct[i]) else None))
    yrs=(oos.t.max()-oos.t.min()).days/365.25; tpy=len(oos)/yrs
    for mode in ["step","fixed"]:
        mcrows.append(dict(config=name,mode=mode,oos_n=len(oos),trades_per_yr=round(tpy,1),exp_usd_trade=round(oos.pnl.mean(),4),**mc(oos.pnl.values,tpy,mode)))
    r=recovery(oos); 
    if r: recrows.append(dict(config=name,period="OOS",**r))
    print(name,"OOS n",len(oos),"exp",round(oos.pnl.mean(),4),"full n",len(df))

pd.DataFrame(rows).to_csv(f"{OUT}/summary.csv",index=False)
pd.DataFrame(mcrows).to_csv(f"{OUT}/monte_carlo.csv",index=False)
pd.DataFrame(recrows).to_csv(f"{OUT}/recovery.csv",index=False)
pd.DataFrame(monthly_all).to_csv(f"{OUT}/equity_monthly.csv",index=False)
print(pd.DataFrame(rows).to_string())
print(pd.DataFrame(mcrows).to_string()); print(pd.DataFrame(recrows).to_string())
