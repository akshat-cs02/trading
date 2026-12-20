import pandas as pd, numpy as np
from pathlib import Path
ROOT = Path.home()/"workspace/trading-platform/finsight_v2"
T = pd.read_pickle(ROOT/"meta_trades.pkl")
OOS = T[T.entry_time >= "2021-01-01"].copy()
days = (T.entry_time.max() - pd.Timestamp("2021-01-01")).days

def summ(t, label):
    if len(t)==0: print(label, "empty"); return
    cum = t.sort_values("entry_time").pnl.cumsum(); dd=(cum-cum.cummax()).min()
    s=t.set_index("entry_time").pnl.sort_index()
    mondays=pd.date_range(s.index.min().normalize()-pd.Timedelta(days=int(s.index.min().dayofweek)),
                          s.index.max().normalize(),freq="W-MON")
    full=pd.Series(0.0,index=mondays)
    m=s.index.normalize()-pd.to_timedelta(s.index.dayofweek,unit="D")
    full=full.add(s.groupby(m).sum(),fill_value=0)
    print(f"{label:34s} n={len(t):6d} win={100*(t.R>0).mean():5.1f}% expR={t.R.mean():+.3f} "
          f"$/wk={t.pnl.sum()/days*7:+.2f} $/day={t.pnl.sum()/days:+.3f} wk>=5:{100*(full>=5).mean():.1f}% "
          f"worstWk={full.min():+.1f} DD=${dd:.0f} tr/day={len(t)/days:.2f}")

print("== median $ risk (1R) by sym/tf, OOS ==")
print(OOS.groupby(["sym","tf"]).pnl_risk_usd.median().round(2).unstack().to_string())
print("\n== 1/day variants ==")
summ(OOS.sort_values("entry_time").groupby(OOS.entry_time.dt.date).head(1), "base first-of-day")
for kind in ["logreg","histgb","xgb"]:
    o = pd.read_pickle(ROOT/f"meta_oos_{kind}.pkl")
    th = {"logreg":0.384,"histgb":0.404,"xgb":0.399}[kind]
    f = o[o.p>=th]
    summ(f.sort_values("entry_time").groupby(f.entry_time.dt.date).head(1), f"{kind} filt first-of-day")
    best = o.sort_values("p",ascending=False).groupby(o.entry_time.dt.date).head(1)
    summ(best, f"{kind} max-p per day (all)")
    fx = o[o.sym!="XAUUSD"]
    summ(fx.sort_values("p",ascending=False).groupby(fx.entry_time.dt.date).head(1), f"{kind} max-p/day forex-only")
    fxbest = best[best.sym=="XAUUSD"]; print(f"   {kind} max-p gold share {len(fxbest)/len(best):.1%}")
    print(f"   {kind} filtered RR sweep:", end=" ")
    for rr in [0.5,1.0,1.5,2.0,3.0]:
        R=f[f"R_{rr}"]; print(f"RR{rr}: win {100*(R>0).mean():.1f}% exp {R.mean():+.3f}R |",end=" ")
    print()
    for q in [0.9,0.95]:
        top=o[o.p>=o.p.quantile(q)]
        print(f"   {kind} top{int((1-q)*100)}% p: n={len(top)} win={100*(top.R>0).mean():.1f}% expR={top.R.mean():+.3f}")
print("\n== forex-only pooled (all trades, scaling caveat) ==")
summ(OOS[OOS.sym!="XAUUSD"], "base forex-only ALL")
for kind in ["logreg","histgb","xgb"]:
    o=pd.read_pickle(ROOT/f"meta_oos_{kind}.pkl"); th={"logreg":0.384,"histgb":0.404,"xgb":0.399}[kind]
    summ(o[(o.p>=th)&(o.sym!="XAUUSD")], f"{kind} filt forex-only")
    summ(o[(o.p>=th)&(o.sym=="XAUUSD")], f"{kind} filt gold-only")
print("\n== yearly OOS: base / xgb-filt / logreg-filt expR (win%) n ==")
for yr in range(2021,2027):
    line=f"{yr}: "
    for label,df in [("base",OOS)]+[(k,pd.read_pickle(ROOT/f"meta_oos_{k}.pkl")) for k in ["xgb","logreg"]]:
        g=df[df.entry_time.dt.year==yr]
        if label!="base": g=g[g.p>={"xgb":0.399,"logreg":0.384}[label]]
        line+=f"{label} {g.R.mean():+.3f}R ({100*(g.R>0).mean():.0f}%,n={len(g)})  " if len(g) else f"{label} -  "
    print(line)
print("\n== yearly max-p/day xgb $ ==")
o=pd.read_pickle(ROOT/"meta_oos_xgb.pkl")
best=o.sort_values("p",ascending=False).groupby(o.entry_time.dt.date).head(1)
print(best.groupby(best.entry_time.dt.year).agg(n=("pnl","size"),pnl=("pnl","sum"),win=("R",lambda x:100*(x>0).mean()),expR=("R","mean")).round(2).to_string())
