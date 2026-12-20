import numpy as np, pandas as pd, os
OUT=os.path.dirname(os.path.abspath(__file__))+'/'
df=pd.read_pickle(OUT+'features.pkl'); y=df.y.values
preds=np.load(OUT+'ml_preds.npy',allow_pickle=True).item()
for model,th in [('histgb',0.55),('histgb',0.58),('xgb',0.60),('logreg',0.55)]:
    idx=np.concatenate([preds[model][yr][0] for yr in preds[model]])
    p=np.concatenate([preds[model][yr][1] for yr in preds[model]])
    conf=np.maximum(p,1-p); m=conf>=th
    idx,p=idx[m],p[m]
    correct=((p>0.5).astype(float)==y[idx])
    d=pd.DataFrame(dict(t=df.datetime_utc.values[idx],correct=correct))
    d['year']=pd.to_datetime(d.t).dt.year; d['month']=pd.to_datetime(d.t).dt.to_period('M').astype(str)
    print(f'\n{model} th{th} n={len(d)} acc={correct.mean():.4f}')
    print(d.groupby('year').correct.agg(['count','mean']).round(4).to_string())
    # monthly capital: $100 start, entry 50c + taker fee 1.25c/share => cost 51.25c, payout $1
    # fixed $10 stake/trade (stake = cost), sequential; and 2% equity/trade
    for mode in ['fixed10','pct2']:
        eq=100.0; rows=[]
        for mo,grp in d.groupby('month'):
            start=eq
            for c_ in grp.correct.values:
                stake=10.0 if mode=='fixed10' else 0.02*eq
                stake=min(stake,eq)
                shares=stake/0.5125
                eq+= shares*1.0-stake if c_ else -stake
                if eq<=0: eq=0; break
            rows.append(dict(month=mo,trades=len(grp),acc=round(grp.correct.mean(),4),
                             start=round(start,2),profit=round(eq-start,2),end=round(eq,2)))
            if eq<=0: break
        T=pd.DataFrame(rows)
        if model=='histgb' and th==0.58:
            T.to_csv(OUT+f'monthly_best_{mode}.csv',index=False)
            print(mode); print(T.to_string(index=False))
        else:
            print(mode,'final',round(eq,2),'months',len(T))
