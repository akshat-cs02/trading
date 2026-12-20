"""Label-shuffle retrain placebo: shuffle train labels, same WF folds,
threshold = median of shuffled-model OOS probs keep-rate matched approx via quantile of real keep."""
import pandas as pd, numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
A=pd.read_pickle('/home/hatch/workspace/trading-platform/freestyle/ml_meta/all_signals.pkl')
A=A.loc[:,~A.columns.duplicated()].copy()
if 'dir_feat' not in A: A['dir_feat']=A['direction'].astype(float)
FEATS=[c for c in A.columns if c not in ["entry_time","exit_time_max","entry","sl_dist","symbol","tf","family","direction","signal_time","usd_per_R_001"] and not c.startswith("R_") and not c.startswith("exit_")]
rng=np.random.default_rng(11)
for fam,tf,rr,keep in [('ict_sweep_fvg','M15',2.0,0.538),('ict_sweep_fvg','M15',3.0,0.481),('ma_retest','M15',1.0,0.079),('london_orb','M15',2.0,0.120),('sr_bounce','M15',1.0,0.079)]:
    D=A[(A.family==fam)&(A.tf==tf)].reset_index(drop=True)
    y=(D[f'R_{rr}']>0).astype(int).values; R=D[f'R_{rr}'].values
    exps=[]
    for s in range(5):
        probs=np.full(len(D),np.nan)
        for Y in range(2021,2027):
            tr=(D.entry_time<pd.Timestamp(f'{Y}-01-01')-pd.Timedelta(days=5)).values
            te=(D.entry_time.dt.year==Y).values
            if tr.sum()<500 or te.sum()<50: continue
            m=HistGradientBoostingClassifier(max_iter=150,learning_rate=0.05,max_leaf_nodes=15,min_samples_leaf=40,l2_regularization=1.0,random_state=s)
            m.fit(D.loc[tr,FEATS].values,rng.permutation(y[tr]))
            probs[te]=m.predict_proba(D.loc[te,FEATS].values)[:,1]
        ok=~np.isnan(probs)
        th=np.quantile(probs[ok],1-keep)
        exps.append(R[ok&(probs>=th)].mean())
    print(fam,tf,rr,'shuffle exp_R mean',round(float(np.mean(exps)),4),'max',round(float(np.max(exps)),4),[round(float(e),3) for e in exps],flush=True)
