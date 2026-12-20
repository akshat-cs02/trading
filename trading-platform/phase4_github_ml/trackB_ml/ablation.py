"""Robustness: forex-only training, no-asset-id features, dumb trend baseline,
yearly/symbol splits, meta risk-scaling + importance, H1 single config."""
import numpy as np, pandas as pd, time
import run_track_b as m
from sklearn.metrics import roc_auc_score
t0=time.time(); rows=[]

def eval_pred(pred,thr,label):
    is_p=pred[pred.period=="IS"]; oos=pred[pred.period=="OOS"]
    tr=m.taken_trades(oos,thr); st=m.trade_stats(tr)
    auc=roc_auc_score(oos.label,oos.p) if oos.label.nunique()>1 else np.nan
    # within-symbol AUC (mean, weighted)
    aucs=[]
    for s,g in oos.groupby("symbol"):
        if g.label.nunique()>1: aucs.append((s,roc_auc_score(g.label,g.p),len(g)))
    wauc=np.average([a for _,a,_ in aucs],weights=[n for _,_,n in aucs]) if aucs else np.nan
    port,_,_=m.portfolio(tr,"2021-01-01","2026-12-13")
    fx=tr[tr.symbol.isin(m.FOREX)]
    r=dict(variant=label,thr=thr,auc=auc,within_symbol_auc=wauc,oos_n=st["n"],oos_expR=st["expR"],
           oos_win=st["win"],forex_n=len(fx),forex_expR=float(fx.R.mean()) if len(fx) else np.nan,
           long_n=int((tr.direction==1).sum()),long_expR=float(tr[tr.direction==1].R.mean()) if (tr.direction==1).any() else np.nan,
           short_n=int((tr.direction==-1).sum()),short_expR=float(tr[tr.direction==-1].R.mean()) if (tr.direction==-1).any() else np.nan,
           **{f"port_{k}":v for k,v in port.items()})
    rows.append(r)
    print(f"{label}: thr={thr} AUC={auc:.3f} within={wauc:.3f} n={st['n']} exp={st['expR']:+.3f} win={st['win']:.3f} "
          f"forex {r['forex_expR']:+.3f}({len(fx)}) L {r['long_expR']:+.3f}({r['long_n']}) S {r['short_expR']:+.3f}({r['short_n']}) "
          f"final={port['final']:.0f} posm={port['pos_months']:.2f} worst={port['worst_month']:.3f} dd={port['dd_mtm']:.3f}",flush=True)
    # yearly
    tr2=tr.copy(); tr2["year"]=pd.to_datetime(tr2.entry_time).dt.year
    y=tr2.groupby("year").agg(n=("R","size"),expR=("R","mean"),win=("R",lambda x:(x>0).mean())).reset_index()
    y["variant"]=label; y.to_csv(f"{m.OUT}/yearly_{label}.csv",index=False)
    print(y.round(3).to_string(index=False),flush=True)
    return tr

def choose_thr(pred,grid,min_n):
    is_p=pred[pred.period=="IS"]; best=None
    for thr in grid:
        st=m.trade_stats(m.taken_trades(is_p,thr))
        if st["n"]>=min_n and (best is None or st["expR"]>best[1]): best=(thr,st["expR"],st["n"])
    return best

# --- D1 ablations ---
for rr,grid in ((3.0,[0.20,0.25,0.30,0.35,0.40]),(1.0,[0.42,0.46,0.50,0.54,0.58])):
    ds,feat=m.build_dataset("D1",rr)
    # dumb trend baseline: side = sign(ema50_200), every bar, OOS
    oos=ds[ds.signal_time>="2021-01-01"]
    tr=oos[((oos.ema50_200_atr>0)&(oos.direction==1))|((oos.ema50_200_atr<0)&(oos.direction==-1))]
    st=m.trade_stats(tr); fx=tr[tr.symbol.isin(m.FOREX)]
    port,_,_=m.portfolio(tr,"2021-01-01","2026-12-13")
    print(f"TREND-RULE D1 RR{rr:g} ema50>200 side: n={st['n']} exp={st['expR']:+.3f} win={st['win']:.3f} "
          f"forex {fx.R.mean():+.3f}({len(fx)}) final={port['final']:.0f} posm={port['pos_months']:.2f}",flush=True)
    rows.append(dict(variant=f"trend_rule_D1_rr{rr:g}",oos_n=st["n"],oos_expR=st["expR"],oos_win=st["win"],
                     forex_n=len(fx),forex_expR=float(fx.R.mean()),
                     **{f"port_{k}":v for k,v in port.items()}))
    # long-only every bar baseline
    tr=oos[oos.direction==1]; st=m.trade_stats(tr)
    print(f"LONG-ONLY D1 RR{rr:g} every bar: n={st['n']} exp={st['expR']:+.3f} win={st['win']:.3f}",flush=True)
    rows.append(dict(variant=f"long_only_D1_rr{rr:g}",oos_n=st["n"],oos_expR=st["expR"],oos_win=st["win"]))
    for mn in ("xgb","logreg"):
        # forex-only training+eval
        dsf=ds[ds.symbol.isin(m.FOREX)]
        pred=m.wf_predict(dsf,feat,mn,"D1")
        b=choose_thr(pred,grid,200); print(f" forex-only {mn} RR{rr:g} IS best {b}",flush=True)
        eval_pred(pred,b[0] if b else grid[2],f"forexonly_D1_rr{rr:g}_{mn}")
        # no asset-id features
        feat2=[f for f in feat if f not in ("atr_pct","is_crypto","is_gold","vol_z")]
        pred=m.wf_predict(ds,feat2,mn,"D1")
        b=choose_thr(pred,grid,200); print(f" no-asset-id {mn} RR{rr:g} IS best {b}",flush=True)
        eval_pred(pred,b[0] if b else grid[2],f"noassetid_D1_rr{rr:g}_{mn}")
    print(f"[{time.time()-t0:.0f}s]",flush=True)

# --- H4 trend baseline + no-asset-id xgb RR1 ---
ds,feat=m.build_dataset("H4",1.0)
oos=ds[ds.signal_time>="2021-01-01"]
tr=oos[((oos.ema50_200_atr>0)&(oos.direction==1))|((oos.ema50_200_atr<0)&(oos.direction==-1))]
st=m.trade_stats(tr); fx=tr[tr.symbol.isin(m.FOREX)]
port,_,_=m.portfolio(tr,"2021-01-01","2026-12-13")
print(f"TREND-RULE H4 RR1: n={st['n']} exp={st['expR']:+.3f} win={st['win']:.3f} forex {fx.R.mean():+.3f}({len(fx)}) "
      f"final={port['final']:.0f} posm={port['pos_months']:.2f} worst={port['worst_month']:.3f}",flush=True)
rows.append(dict(variant="trend_rule_H4_rr1",oos_n=st["n"],oos_expR=st["expR"],oos_win=st["win"],
                 forex_n=len(fx),forex_expR=float(fx.R.mean()),**{f"port_{k}":v for k,v in port.items()}))
feat2=[f for f in feat if f not in ("atr_pct","is_crypto","is_gold","vol_z")]
pred=m.wf_predict(ds,feat2,"xgb","H4",stride=2)
b=choose_thr(pred,[0.42,0.46,0.50,0.54,0.58],800); print(" no-asset-id H4 xgb RR1 IS",b,flush=True)
eval_pred(pred,b[0] if b else 0.5,"noassetid_H4_rr1_xgb")
dsf=ds[ds.symbol.isin(m.FOREX)]
pred=m.wf_predict(dsf,feat,"xgb","H4",stride=2)
b=choose_thr(pred,[0.42,0.46,0.50,0.54,0.58],800); print(" forex-only H4 xgb RR1 IS",b,flush=True)
eval_pred(pred,b[0] if b else 0.5,"forexonly_H4_rr1_xgb")
pd.DataFrame(rows).to_csv(f"{m.OUT}/ablation_results.csv",index=False)
print(f"[{time.time()-t0:.0f}s] ablations done",flush=True)

# --- meta: combined logreg, risk-scaling, splits/yearly, importance ---
meta_rows=[]
donch={}
for tf,ek in (("W1","fixed_3r"),("D1","atr_trail")):
    donch[(tf,ek)]=pd.concat([m.donchian_trades(s,tf,ek) for s in m.SYMS],ignore_index=True)
feat_cols=[c for c in donch[("D1","atr_trail")].columns if c not in
           ("symbol","tf","exit_kind","direction","signal_idx","signal_time","entry_time","exit_time",
            "entry","risk_dist","R","reason")]
def addf(tr):
    tr=tr.copy(); tr["dir_x_htf_ema"]=tr.direction*tr.htf_ema_dist_atr
    tr["dir_x_ema50_200"]=tr.direction*tr.ema50_200_atr; tr["dir_x_ret20"]=tr.direction*tr.ret20
    tr["dir_x_donch_pos20"]=tr.direction*tr.donch_pos20; return tr
mfeat=feat_cols+["direction","dir_x_htf_ema","dir_x_ema50_200","dir_x_ret20","dir_x_donch_pos20"]
kept_store={}
for mn in ("xgb","logreg"):
    parts=[]
    for tf,ek in (("W1","fixed_3r"),("D1","atr_trail")):
        pred=m.meta_wf(addf(donch[(tf,ek)]),mfeat,mn)
        is_p=pred[pred.period=="IS"]; oos=pred[pred.period=="OOS"]
        best=None
        for thr in (0.40,0.45,0.50,0.55,0.60):
            kept=is_p[is_p.p>thr]
            if len(kept)>=max(40,0.25*len(is_p)) and (best is None or kept.R.mean()>best[1]):
                best=(thr,float(kept.R.mean()),len(kept))
        thr=best[0]; kept=oos[oos.p>thr]; parts.append(kept); kept_store[(tf,mn)]=kept
        # splits + yearly
        for grp,mask in [("long",kept.direction==1),("short",kept.direction==-1),
                         ("forex",kept.symbol.isin(m.FOREX)),("gold",kept.symbol=="XAUUSD"),
                         ("crypto",kept.symbol.isin(m.CRYPTO))]+[(s,kept.symbol==s) for s in m.SYMS]:
            sub=kept[mask]
            meta_rows.append(dict(kind="split",model=mn,tf=tf,group=grp,n=len(sub),
                                  expR=float(sub.R.mean()) if len(sub) else np.nan,
                                  win=float((sub.R>0).mean()) if len(sub) else np.nan))
        y=kept.copy(); y["year"]=pd.to_datetime(y.entry_time).dt.year
        print(f"META {tf} {mn} thr={thr} ISkept exp={best[1]:+.3f}({best[2]}) yearly:",flush=True)
        print(y.groupby("year").agg(n=("R","size"),expR=("R","mean")).round(3).to_string(),flush=True)
        # risk-scaled: risk = 0.5%/keep_frac (equal aggregate risk budget)
        keep_frac=len(kept)/len(oos)
        for risk in (0.005,0.005/keep_frac):
            port,_,_=m.portfolio(kept,"2021-01-01","2026-12-13",risk_pct=risk)
            meta_rows.append(dict(kind="risk_scaled",model=mn,tf=tf,group=f"risk{risk:.4f}",
                                  n=len(kept),expR=float(kept.R.mean()),**{f"port_{k}":v for k,v in port.items()}))
            print(f"  risk {risk*100:.2f}%: final={port['final']:.0f} posm={port['pos_months']:.2f} "
                  f"posm_active={port['pos_months_active']:.2f} worst={port['worst_month']:.3f} dd={port['dd_mtm']:.3f}",flush=True)
    comb=pd.concat(parts,ignore_index=True)
    port,monthly,_=m.portfolio(comb,"2021-01-01","2026-12-13")
    monthly.to_csv(f"{m.OUT}/monthly_meta_combined_{mn}_oos.csv",index=False)
    st=m.trade_stats(comb)
    print(f"META COMBINED {mn}: n={st['n']} exp={st['expR']:+.3f} final={port['final']:.0f} posm={port['pos_months']:.2f} "
          f"posm_active={port['pos_months_active']:.2f} worst={port['worst_month']:.3f} dd={port['dd_mtm']:.3f}",flush=True)
    meta_rows.append(dict(kind="combined",model=mn,tf="W1+D1",group="all",n=st["n"],expR=st["expR"],
                          **{f"port_{k}":v for k,v in port.items()}))
    comb[["symbol","tf","direction","signal_time","entry_time","exit_time","entry","risk_dist","R","reason","p"]]\
        .to_csv(f"{m.OUT}/trades_meta_combined_{mn}_oos.csv",index=False)

# meta permutation importance D1 (xgb+logreg), OOS blocks
imp=[]
tr_all=addf(donch[("D1","atr_trail")])
for mn in ("xgb","logreg"):
    for a,b in m.OOS_BLOCKS:
        a,b=pd.Timestamp(a),pd.Timestamp(b)
        tr=tr_all[(tr_all.signal_time<a-pd.Timedelta(days=30))&(tr_all.exit_time<a)]
        te=tr_all[(tr_all.signal_time>=a)&(tr_all.signal_time<b)]
        mdl=m.make_model(mn); mdl.fit(tr[mfeat].values,(tr.R>0).astype(int).values)
        Xte=te[mfeat].values.copy(); y=(te.R>0).astype(int).values
        base=roc_auc_score(y,mdl.predict_proba(Xte)[:,1])
        for j,f in enumerate(mfeat):
            Xp=Xte.copy(); Xp[:,j]=m.RNG.permutation(Xp[:,j])
            imp.append(dict(model=mn,fold=str(a.date()),feature=f,perm_auc_drop=base-roc_auc_score(y,mdl.predict_proba(Xp)[:,1]),base_auc=base))
imp=pd.DataFrame(imp); imp.to_csv(f"{m.OUT}/meta_feature_importance.csv",index=False)
print(imp.groupby(["model","feature"]).perm_auc_drop.mean().reset_index()
      .sort_values(["model","perm_auc_drop"],ascending=[True,False]).groupby("model").head(12).round(4).to_string(index=False),flush=True)
pd.DataFrame(meta_rows).to_csv(f"{m.OUT}/meta_robustness.csv",index=False)
print(f"DONE ablation {time.time()-t0:.0f}s",flush=True)
