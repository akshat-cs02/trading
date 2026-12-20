import numpy as np, pandas as pd
from math import erf, sqrt
Phi=lambda x:0.5*(1+erf(x/sqrt(2)))
m1=pd.read_csv('/home/hatch/workspace/trading-platform/data/BTCUSDT_M1.csv',parse_dates=['datetime_utc'])
m1=m1.drop_duplicates('datetime_utc').sort_values('datetime_utc')
# 1-min log return vol (bps)
r=np.log(m1.close/m1.close.shift(1))*1e4
print('1m vol bps overall',r.std(),'median rolling 1d vol',r.rolling(1440).std().median())
m1['win']=m1.datetime_utc.dt.floor('5min'); m1['min_in_win']=m1.datetime_utc.dt.minute%5
g=m1.groupby('win'); open_px=g.open.first(); close_px=g.close.last(); cnt=g.size()
valid=cnt[cnt==5].index
# trailing vol estimate at window start: std of prior 60 1m returns
m1['r']=r
vol60=m1.groupby('win').r.first()  # placeholder
# compute vol as of window start from m1 index position
pos={t:i for i,t in enumerate(m1.datetime_utc)}
rv=r.values
for k in [1,2,3,4]:
    px=m1[m1.min_in_win==k-1].set_index('win').close.reindex(valid)
    mv=(px/open_px.reindex(valid)-1)*1e4
    final_up=(close_px.reindex(valid)>=open_px.reindex(valid))
    # sigma remaining using trailing 240min vol per window (approx via daily vol)
    sig_day=r.rolling(1440).std()
    sig_at=m1.set_index('datetime_utc').index
    s=pd.Series(sig_day.values,index=m1.datetime_utc).reindex(valid).values
    sig_rem=s*np.sqrt(5-k)
    fair=np.array([Phi(abs(m)/sr) if sr>0 else .5 for m,sr in zip(mv.values,sig_rem)])
    pred_up=mv.values>0
    correct=(pred_up==final_up.values)
    print(f'\nenter after {k} min: buckets by |move| bps')
    for lo,hi in [(0,2),(2,5),(5,10),(10,20),(20,1000)]:
        m=(mv.abs().values>=lo)&(mv.abs().values<hi)&~np.isnan(fair)
        if m.sum()<50: continue
        print(f'  {lo}-{hi}bps n={m.sum()} empirical_acc={correct[m].mean():.4f} fair_price_avg={fair[m].mean():.4f} diff={correct[m].mean()-fair[m].mean():+.4f}')
