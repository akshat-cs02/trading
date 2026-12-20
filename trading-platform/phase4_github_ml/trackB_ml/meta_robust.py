import numpy as np, pandas as pd, time
import run_track_b as m
from sklearn.metrics import roc_auc_score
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
        thr=best[0] if best else 0.50
        print(f'  IS best={best} thr_used={thr}',flush=True)
        kept=oos[oos.p>thr]; parts.append(kept); kept_store[(tf,mn)]=kept
        # splits + yearly
        for grp,mask in [("long",kept.direction==1),("short",kept.direction==-1),
                         ("forex",kept.symbol.isin(m.FOREX)),("gold",kept.symbol=="XAUUSD"),
                         ("crypto",kept.symbol.isin(m.CRYPTO))]+[(s,kept.symbol==s) for s in m.SYMS]:
            sub=kept[mask]
            meta_rows.append(dict(kind="split",model=mn,tf=tf,group=grp,n=len(sub),
                                  expR=float(sub.R.mean()) if len(sub) else np.nan,
                                  win=float((sub.R>0).mean()) if len(sub) else np.nan))
        y=kept.copy(); y["year"]=pd.to_datetime(y.entry_time).dt.year
        print(f"META {tf} {mn} thr={thr} yearly:",flush=True)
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
