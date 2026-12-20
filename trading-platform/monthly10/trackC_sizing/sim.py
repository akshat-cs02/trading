import numpy as np, pandas as pd, os, json
rng=np.random.default_rng(42)
OUT=os.path.dirname(os.path.abspath(__file__))
TP="/home/hatch/workspace/trading-platform"
closes_df=pd.read_csv(f"{TP}/phase3/track2_montecarlo/inputs/month_end_d1_closes.csv",parse_dates=["month_end"])
CLOSES={(r.month_end,r.symbol):r.close for r in closes_df.itertuples()}

def portfolio(trades,start,end,risk,cap_mult=10.0,max_conc=5):
    """trades cols: symbol,direction,entry_time,exit_time,entry,risk_dist,R,prio(optional)"""
    start,end=pd.Timestamp(start),pd.Timestamp(end)
    df=trades[(trades.entry_time>=start)&(trades.entry_time<end)].copy()
    if "prio" not in df: df["prio"]=0
    df=df.sort_values(["entry_time","prio","symbol"],kind="stable")
    equity=10000.0; open_pos=[]; taken=[]; ruined=False
    for tr in df.itertuples():
        still=[]
        for p in open_pos:
            if p["exit_time"]<=tr.entry_time: equity+=p["risk_amt"]*p["R"]
            else: still.append(p)
        open_pos=still
        if equity<=0: ruined=True; break
        if len(open_pos)>=max_conc: continue
        if any(p["symbol"]==tr.symbol for p in open_pos): continue
        risk_amt=risk*equity
        if sum(p["risk_amt"] for p in open_pos)+risk_amt>cap_mult*risk*equity+1e-9: continue
        p=dict(symbol=tr.symbol,direction=tr.direction,entry_time=tr.entry_time,exit_time=tr.exit_time,
               entry=tr.entry,risk_dist=tr.risk_dist,R=tr.R,risk_amt=risk_amt)
        open_pos.append(p); taken.append(p)
    mes=pd.date_range(start,end-pd.Timedelta(days=1),freq="M")
    eqs=[]
    for me in mes:
        eq=10000.0+sum(p["risk_amt"]*p["R"] for p in taken if p["exit_time"]<=me)
        for p in taken:
            if p["entry_time"]<=me<p["exit_time"]:
                px=CLOSES.get((me,p["symbol"]))
                if px is not None:
                    eq+=p["risk_amt"]*p["direction"]*(px-p["entry"])/p["risk_dist"]
        eqs.append(eq)
    eqs=np.array(eqs,float)
    prev=np.concatenate([[10000.0],eqs[:-1]])
    rets=np.where(prev>0,(eqs-prev)/np.where(prev==0,1,prev),np.nan)
    peak=np.maximum.accumulate(np.concatenate([[10000.0],eqs]))
    dd=float(np.min(np.concatenate([[10000.0],eqs])/peak-1))
    monthly=pd.DataFrame(dict(month=[str(m.date())[:7] for m in mes],equity=eqs,ret=rets))
    return monthly,pd.DataFrame(taken),ruined,dd

def stats(monthly,taken,dd):
    r=monthly.ret.dropna().values
    return dict(months=len(r),n_taken=len(taken),
        avg_month=float(np.mean(r)),median_month=float(np.median(r)),
        geo_month=float((monthly.equity.iloc[-1]/10000)**(1/len(r))-1) if monthly.equity.iloc[-1]>0 else np.nan,
        pct_ge10=float(np.mean(r>=0.10)),pct_neg=float(np.mean(r<0)),pct_pos=float(np.mean(r>0)),
        worst_month=float(np.min(r)),best_month=float(np.max(r)),max_dd_mtm=dd,
        final=float(monthly.equity.iloc[-1]),min_equity=float(monthly.equity.min()))

def mc_monthly(rets,npaths=50000,months=12):
    r=np.asarray(rets,float); r=r[np.isfinite(r)]
    idx=rng.integers(0,len(r),size=(npaths,months))
    eq=np.cumprod(1+r[idx],axis=1)
    mn=eq.min(axis=1)
    return dict(mc_p_halve_12m=float(np.mean(mn<=0.5)),mc_p_ruin10_12m=float(np.mean(mn<=0.10)),
                mc_p_below_start_12m=float(np.mean(eq[:,-1]<1)),
                mc_median_12m=float(np.median(eq[:,-1])),mc_p5_12m=float(np.quantile(eq[:,-1],0.05)),
                mc_avg_month=float(np.mean(r[idx])))

def streak(taken,risk):
    if len(taken)==0: return dict(longest_losing_streak=0,streak_equity_mult=np.nan,streak_loss_pct=np.nan)
    t=taken.sort_values("exit_time"); R=t.R.values
    best=cur=0; best_end=0
    for i,x in enumerate(R):
        cur=cur+1 if x<0 else 0
        if cur>best: best,cur_end=cur,i
    seg=R[cur_end-best+1:cur_end+1] if best else np.array([])
    mult=float(np.prod(1+risk*seg)) if best else 1.0
    return dict(longest_losing_streak=int(best),streak_equity_mult=mult,streak_loss_pct=mult-1)

# ---- load configs ----
# A London ORB RR3 trackB
b=pd.read_csv(f"{TP}/micro100/trackB_backtest/top5_trades.csv",parse_dates=["entry_dt","exit_dt"])
o=b[(b.config=="or_london_m15_fix30_rr3")&(b.scope=="COMBINED")].copy()
orb=pd.DataFrame(dict(symbol=o.symbol,direction=o.direction,entry_time=o.entry_dt,exit_time=o.exit_dt,
    entry=o.entry,risk_dist=(o.entry-o.sl).abs(),R=o.pnl/o.risk_usd))
# B meta combined logreg OOS kept signals
m=pd.read_csv(f"{TP}/phase4_github_ml/trackB_ml/trades_meta_combined_logreg_oos.csv",parse_dates=["entry_time","exit_time"])
meta=m[["symbol","direction","entry_time","exit_time","entry","risk_dist","R"]].copy()
meta["prio"]=np.where(m.tf=="W1",0,1)
# C tracker combined all signals gross
w=pd.read_csv(f"{TP}/phase3/track2_montecarlo/inputs/trades_donchian20_w1__fixed_3r.csv",parse_dates=["entry_time","exit_time"]); w["prio"]=0
d=pd.read_csv(f"{TP}/phase3/track2_montecarlo/inputs/trades_donchian20_d1__atr_trail.csv",parse_dates=["entry_time","exit_time"]); d["prio"]=1
comb=pd.concat([w,d],ignore_index=True)
comb=pd.DataFrame(dict(symbol=comb.symbol,direction=comb.direction,entry_time=comb.entry_time,exit_time=comb.exit_time,
    entry=comb.entry,risk_dist=comb.risk_dist,R=comb.r_gross,prio=comb.prio))

CONFIGS={
 "london_orb_rr3":dict(trades=orb,is_period=("2019-01-01","2021-01-01"),oos_period=("2021-01-01","2026-12-01"),max_conc=5),
 "meta_donchian_logreg":dict(trades=meta,is_period=None,oos_period=("2021-01-01","2026-12-01"),max_conc=5),
 "tracker_combined":dict(trades=comb,is_period=("2015-01-01","2021-01-01"),oos_period=("2021-01-01","2026-12-01"),max_conc=5),
}

# validation at 0.5%
print("VALIDATION 0.5% OOS")
for name,c in CONFIGS.items():
    mo,tk,ru,dd=portfolio(c["trades"],*c["oos_period"],0.005,max_conc=c["max_conc"])
    s=stats(mo,tk,dd); print(name,{k:round(v,4) if isinstance(v,float) else v for k,v in s.items()},
          "expR_taken",round(tk.R.mean(),4) if len(tk) else None)
ref=pd.read_csv(f"{TP}/phase4_github_ml/trackB_ml/monthly_meta_combined_logreg_oos.csv")
print("meta ref final",ref.equity.iloc[-1],"avg",ref.ret.mean(),"worst",ref.ret.min())
ref2=pd.read_csv(f"{TP}/paper_tracker/combined_oos_monthly_reconstructed.csv")
print("tracker ref(net) final",ref2.equity.iloc[-1],"avg",ref2.ret.mean(),"worst",ref2.ret.min())

LADDER=[0.005,0.01,0.015,0.02,0.025,0.03,0.04,0.05,0.06,0.08,0.10,0.12,0.15,0.20,0.25,0.30]
rows=[]; monthly_store={}
for name,c in CONFIGS.items():
    for risk in LADDER:
        mo,tk,ru,dd=portfolio(c["trades"],*c["oos_period"],risk,max_conc=c["max_conc"])
        s=stats(mo,tk,dd); mc=mc_monthly(mo.ret.values,npaths=20000)
        rows.append(dict(config=name,period="OOS",risk_pct=risk*100,ruined_insample=ru,**s,**mc,**streak(tk,risk)))
        monthly_store[(name,risk)]=mo
    if c["is_period"]:
        for risk in LADDER:
            mo,tk,ru,dd=portfolio(c["trades"],*c["is_period"],risk,max_conc=c["max_conc"])
            s=stats(mo,tk,dd)
            rows.append(dict(config=name,period="IS",risk_pct=risk*100,ruined_insample=ru,**s))
pareto=pd.DataFrame(rows); pareto.to_csv(f"{OUT}/pareto_ladder.csv",index=False)
pd.set_option("display.width",250)
print(pareto[pareto.period=="OOS"][["config","risk_pct","avg_month","geo_month","median_month","pct_ge10","pct_neg","worst_month","max_dd_mtm","mc_p_halve_12m","mc_p_ruin10_12m","final"]].to_string(index=False))
print(pareto[pareto.period=="IS"][["config","risk_pct","avg_month","median_month","worst_month","max_dd_mtm","final","n_taken"]].to_string(index=False))

# ---- solve risk for avg monthly = +10% OOS (bisection) ----
def avg_at(c,risk,period="oos_period"):
    mo,tk,ru,dd=portfolio(c["trades"],*c[period],risk,max_conc=c["max_conc"])
    return mo.ret.mean(),mo,tk,ru,dd

def trade_mc(taken,risk,months_total,npaths=50000):
    R=taken.R.values; n12=max(1,round(len(R)/months_total*12))
    idx=rng.integers(0,len(R),size=(npaths,n12))
    eq=np.cumprod(1+risk*R[idx],axis=1); mn=eq.min(axis=1)
    return dict(trade_mc_n12=n12,trade_mc_p_halve=float(np.mean(mn<=0.5)),
                trade_mc_p_ruin10=float(np.mean(mn<=0.10)),trade_mc_median_12m=float(np.median(eq[:,-1])))

sol=[]
for name,c in CONFIGS.items():
    lo,hi=0.001,0.30
    for _ in range(40):
        mid=(lo+hi)/2; a,_,_,_,_=avg_at(c,mid)
        if a<0.10: lo=mid
        else: hi=mid
    risk=(lo+hi)/2
    a,mo,tk,ru,dd=avg_at(c,risk)
    s=stats(mo,tk,dd); mc=mc_monthly(mo.ret.values,npaths=100000); tm=trade_mc(tk,risk,s["months"])
    row=dict(config=name,risk_for_10pct=risk,expR_taken=float(tk.R.mean()),win=float((tk.R>0).mean()),
             trades_per_month=len(tk)/s["months"],max_open_risk_pct=5*risk*100,**s,**mc,**tm,**streak(tk,risk))
    mo.to_csv(f"{OUT}/monthly_oos_{name}_at10pct.csv",index=False)
    if c["is_period"]:
        ai,moi,tki,rui,ddi=avg_at(c,risk,"is_period"); si=stats(moi,tki,ddi)
        row.update({f"IS_{k}":v for k,v in si.items()}); row["IS_expR_taken"]=float(tki.R.mean())
        moi.to_csv(f"{OUT}/monthly_is_{name}_at10pct.csv",index=False)
    sol.append(row)
    print("\nSOLVED",name,"risk%",round(risk*100,3))
    for k,v in row.items(): print(" ",k,round(v,4) if isinstance(v,float) else v)
pd.DataFrame(sol).to_csv(f"{OUT}/risk_for_10pct_summary.csv",index=False)

# geometric (compounded) monthly peak over ladder - variance drag check
print("\nGEO PEAK (ladder)")
for name in CONFIGS:
    sub=pareto[(pareto.config==name)&(pareto.period=="OOS")]
    i=sub.geo_month.idxmax(); print(name,"risk%",sub.loc[i,"risk_pct"],"geo%/mo",round(sub.loc[i,"geo_month"]*100,2),
          "avg%/mo",round(sub.loc[i,"avg_month"]*100,2),"DD%",round(sub.loc[i,"max_dd_mtm"]*100,1))
