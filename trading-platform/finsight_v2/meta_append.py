import pandas as pd, numpy as np
from pathlib import Path
ROOT=Path.home()/"workspace/trading-platform/finsight_v2"
R=pd.read_csv(ROOT/"meta_results.csv")
T=pd.read_pickle(ROOT/"meta_trades.pkl"); days=(T.entry_time.max()-pd.Timestamp("2021-01-01")).days
def metrics(t,label):
    cum=t.sort_values("entry_time").pnl.cumsum(); dd=float((cum-cum.cummax()).min())
    s=t.set_index("entry_time").pnl.sort_index()
    mondays=pd.date_range(s.index.min().normalize()-pd.Timedelta(days=int(s.index.min().dayofweek)),s.index.max().normalize(),freq="W-MON")
    full=pd.Series(0.0,index=mondays); m=s.index.normalize()-pd.to_timedelta(s.index.dayofweek,unit="D")
    full=full.add(s.groupby(m).sum(),fill_value=0)
    return dict(variant=label,n=len(t),win_rate=100*(t.R>0).mean(),exp_R=t.R.mean(),total_pnl=t.pnl.sum(),
        pnl_per_day=t.pnl.sum()/days,pnl_per_week=t.pnl.sum()/days*7,trades_per_day=len(t)/days,dd_usd=dd,
        pct_weeks_ge5=100*(full>=5).mean(),worst_week=full.min(),n_weeks=len(full),median_week=full.median(),group="meta_extra")
rows=[]
for kind in ["logreg","histgb","xgb"]:
    th=float(R[R.variant==f"meta_{kind}"].threshold.iloc[0]); print(kind,"exact th",th)
    o=pd.read_pickle(ROOT/f"meta_oos_{kind}.pkl"); f=o[o.p>=th]
    rows.append(metrics(o.sort_values("p",ascending=False).groupby(o.entry_time.dt.date).head(1),f"meta_{kind}_maxp_1perday"))
    fx=o[o.sym!="XAUUSD"]
    rows.append(metrics(fx.sort_values("p",ascending=False).groupby(fx.entry_time.dt.date).head(1),f"meta_{kind}_maxp_1perday_forexonly"))
    rows.append(metrics(f[f.sym!="XAUUSD"],f"meta_{kind}_forexonly"))
    rows.append(metrics(f[f.sym=="XAUUSD"],f"meta_{kind}_goldonly"))
    # verify 1perday reproduction
    g=f.sort_values("entry_time").groupby(f.entry_time.dt.date).head(1)
    print(kind,"filt first-of-day check n",len(g),"win",round(100*(g.R>0).mean(),2),"expR",round(g.R.mean(),4),"$wk",round(g.pnl.sum()/days*7,3))
R=pd.concat([R,pd.DataFrame(rows)],ignore_index=True)
R.to_csv(ROOT/"meta_results.csv",index=False)
print(pd.DataFrame(rows).round(3).to_string())
