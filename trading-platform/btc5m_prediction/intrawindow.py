import numpy as np, pandas as pd, os
OUT=os.path.dirname(os.path.abspath(__file__))+'/'
# M1 Jun-Dec 2026: enter inside 5m window after k minutes, based on move so far from window open.
m1=pd.read_csv('/home/hatch/workspace/trading-platform/data/BTCUSDT_M1.csv',parse_dates=['datetime_utc'])
m1=m1.drop_duplicates('datetime_utc').sort_values('datetime_utc')
m1['win']=m1.datetime_utc.dt.floor('5min')
m1['min_in_win']=m1.datetime_utc.dt.minute%5
g=m1.groupby('win')
open_px=g.open.first(); close_px=g.close.last(); cnt=g.size()
valid=cnt[cnt==5].index
print('windows',len(valid),valid.min(),valid.max())
# price after k minutes = close of minute k-1 bar
rows=[]
for k in [1,2,3,4]:
    px=m1[m1.min_in_win==k-1].set_index('win').close.reindex(valid)
    mv=(px/open_px.reindex(valid)-1)*1e4  # bps
    final_up=(close_px.reindex(valid)>=open_px.reindex(valid))
    for th in [0,2,5,10,15,20,30,50]:
        for side in ['follow','fade']:
            if side=='follow':
                m=mv.abs()>=th; pred_up=mv>0
            else:
                m=mv.abs()>=th; pred_up=mv<0
            if m.sum()<20: continue
            acc=(pred_up[m]==final_up[m]).mean()
            rows.append(dict(enter_after_min=k,th_bps=th,side=side,n=int(m.sum()),
                             per_day=float(m.sum()/192),acc=float(acc)))
R=pd.DataFrame(rows); R.to_csv(OUT+'intrawindow_m1.csv',index=False)
print(R[R.side=='follow'].to_string(index=False))

# Same idea on M5 full history using next-bar continuation proxy is impossible intra-bar;
# instead: conditional on current 5m candle move size, next candle direction (already in main).
# Economics table
print('\n=== ECONOMICS: breakeven accuracy by entry price (taker fee 0.05*p*(1-p)) ===')
for p in [0.50,0.55,0.60,0.70,0.80,0.85,0.90,0.95]:
    fee=0.05*p*(1-p)
    be=p+fee  # cost per share incl fee, payout 1
    print(f'price {p*100:.0f}c fee {fee*100:.2f}c breakeven_acc {be*100:.2f}%  EV@80%acc per $10 stake: {10/p*(0.8-be):+.2f}')
