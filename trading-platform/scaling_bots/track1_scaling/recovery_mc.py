import pandas as pd, numpy as np, os
exec(open(os.path.expanduser("~/workspace/trading-platform/scaling_bots/track1_scaling/track1.py")).read().split("streams=load()")[0])
streams=load(); rows=[]
for name,df in streams.items():
    oos=df[df.t>="2025-01-01"] if name.startswith("A_") else df[df.t>="2021-01-01"]
    oos=oos.reset_index(drop=True); pnl=oos.pnl.values
    eqs,_,_=run(pnl,"step"); full=np.r_[100,eqs]; peak=np.maximum.accumulate(full); tr=int(np.argmin(full-peak)); pk=int(np.argmax(full[:tr+1]))
    peak_eq,trough_eq=full[pk],full[tr]; tpy=len(oos)/((oos.t.max()-oos.t.min()).days/365.25)
    for mode in ["step","frozen"]:
        paths,steps=10000,int(tpy*3); rec=np.full(paths,np.inf)
        for c in range(0,paths,2000):
            k=2000; draws=rng.choice(pnl,size=(k,steps),replace=True); eq=np.full(k,trough_eq); alive=np.ones(k,bool); rr=np.full(k,np.inf)
            uf=max(1.0,np.floor(peak_eq/100))
            for i in range(steps):
                u=np.maximum(1.0,np.floor(eq/100)) if mode=="step" else np.full(k,uf)
                eq=np.where(alive,eq+u*draws[:,i],eq); alive=alive&(eq>0)
                rr=np.where((eq>=peak_eq)&np.isinf(rr),i+1,rr)
            rec[c:c+k]=rr
        hit=rec[np.isfinite(rec)]
        rows.append(dict(config=name,peak_eq=round(peak_eq,2),trough_eq=round(trough_eq,2),dd_pct=round(100*(1-trough_eq/peak_eq),1),
            mode=mode,P_recover_1yr=round(100*np.mean(rec<=tpy),1),P_recover_3yr=round(100*np.mean(np.isfinite(rec)),1),
            med_trades_if_recover=int(np.median(hit)) if len(hit) else None,
            med_months_if_recover=round(float(np.median(hit))/tpy*12,1) if len(hit) else None))
pd.DataFrame(rows).to_csv(f"{OUT}/recovery_mc.csv",index=False); print(pd.DataFrame(rows).to_string())
# independent verify
print("VERIFY C fixed OOS final (report 379):",100+streams["C_LondonORB_M15"].query("t>='2021-01-01'").pnl.sum())
print("VERIFY A gross total (report ~193):",streams["A_scalp_M5_best_gross"].pnl.sum())
print("VERIFY D $/wk (report 0.58):",streams["D_meta_histgb_forex"].pnl.sum()/((streams["D_meta_histgb_forex"].t.max()-pd.Timestamp('2021-01-01')).days/7))
print("VERIFY B2 OOS total (configs 506.216):",streams["B2_OB_M15_bestsaved_RR5"].query("t>='2021-01-01'").pnl.sum())
