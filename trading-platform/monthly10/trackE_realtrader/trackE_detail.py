#!/usr/bin/env python3
import os, pickle
import numpy as np, pandas as pd
from trackE_engine import OUT, metrics
from trackE_analysis import select, simulate_batch, SPAN, sig

res = pd.read_csv(os.path.join(OUT,'configs.csv'))
with open(os.path.join(OUT,'trades_store.pkl'),'rb') as f: store = pickle.load(f)
pd.set_option('display.width',250)
cols=['tf','setup','cap','exit','n','win','expR','total','usd_day','usd_week','m_avg','m_med','m_ge10','m_pos','m_worst','maxdd','ruin1y','half1y','avg_risk','avg_win','avg_loss','realized_RR','is_expR','oos_expR','oos_n']

abl = res[(res.exit=='struct_next')&(res.cap=='cap10')][cols]
abl.to_csv(os.path.join(OUT,'ablation_struct_next_cap10.csv'),index=False)
print('ABLATION struct_next cap10\n',abl.round(3).to_string())

exc = res[(res.cap=='cap10')&res.setup.isin(['full_vol_conf','a_sweep','c_ob_retest','d_base'])][cols]
exc.to_csv(os.path.join(OUT,'exit_compare_cap10.csv'),index=False)
print('\nEXIT COMPARE cap10 (full/sweep/ob/base)\n',exc.round(3).to_string())

print('\nMedian expR by exit (all configs):\n',res.groupby('exit').expR.median().sort_values(ascending=False).round(4))
print('\nMedian expR by setup:\n',res.groupby('setup').expR.median().sort_values(ascending=False).round(4))
print('\nShare configs expR>0:',(res.expR>0).mean(),' OOS expR>0:',(res.oos_expR>0).mean())
print('Median m_ge10 by cap:\n',res.groupby('cap').m_ge10.median())

# risk distribution + skip rates
print('\nRisk $ quantiles by tf (base signals):')
print(sig[sig.type=='base'].groupby('tf').risk_usd.quantile([.1,.25,.5,.75,.9,.99]).unstack().round(2))
print('Share base signals risk>5 / >10 by tf:')
print(sig[sig.type=='base'].groupby('tf').apply(lambda g: pd.Series({'gt5':(g.risk_usd>5).mean(),'gt10':(g.risk_usd>10).mean(),'lt0.5':(g.risk_usd<0.5).mean()})).round(3))
b=sig[sig.type=='base']
print('Next level / SL dist ratio quantiles:',(b.next_dist/b.sl_dist).quantile([.1,.25,.5,.75,.9]).round(2).to_dict(),
      'share next<1R or none:',float((~np.isfinite(b.next_dist)|(b.next_dist<b.sl_dist)).mean()))

BEST = [('M15','full_vol_conf','cap10','struct_next'),
        ('H1','a_sweep','cap5','trail_only'),
        ('H1','full_vol_conf','cap5','struct_RR5'),
        ('M15','c_ob_retest','cap10','fixed_RR2'),
        ('M15','c_ob_retest','nocap','struct_RR5')]
for key in BEST:
    T=store[key]
    print(f'\n=== {key} n={len(T)} total=${T.pnl.sum():.2f} win={(T.pnl>0).mean()*100:.1f}% expR={T.R.mean():.3f}')
    print('exit reasons:',T.reason.value_counts(normalize=True).round(3).to_dict())
    print('per symbol:\n',T.groupby('symbol').agg(n=('pnl','size'),win=('pnl',lambda x:(x>0).mean()*100),total=('pnl','sum'),expR=('R','mean'),avg_risk=('risk_eff','mean')).round(2).to_string())
    print('yearly $:\n',T.groupby('year').pnl.agg(['size','sum']).round(1).T.to_string())
    m=T.copy(); m['ym']=pd.to_datetime(m.entry_time).dt.to_period('M')
    allm=pd.period_range(m.ym.min(),m.ym.max(),freq='M')
    mo=m.groupby('ym').pnl.sum().reindex(allm,fill_value=0)
    print(f'months={len(mo)} >=+10: {(mo>=10).sum()} ({(mo>=10).mean()*100:.1f}%) positive {(mo>0).sum()} worst {mo.min():.2f} best {mo.max():.2f} median {mo.median():.2f}')
    for cost in [0.10,0.20,0.40]:
        print(f' spread cost ${cost}/trade -> total ${T.pnl.sum()-cost*len(T):.2f}, exp ${T.pnl.mean()-cost:.3f}/trade')
    T.to_csv(os.path.join(OUT,'trades_'+'_'.join(key)+'.csv'),index=False)
    mo.rename('pnl_usd').to_csv(os.path.join(OUT,'monthly_'+'_'.join(key)+'.csv'))

# gold-only / forex-only portfolios (own 1/day cap)
print('\nGOLD-ONLY vs FOREX-ONLY (own 1/day):')
for tf,setup,cap,mode in [('M15','full_vol_conf',10.0,'struct_next'),('H1','a_sweep',5.0,'trail_only'),
                          ('M15','c_ob_retest',10.0,'fixed_RR2'),('M15','full_goldvolwaived',10.0,'struct_next'),
                          ('H1','full_goldvolwaived',5.0,'struct_next')]:
    for label,syms in [('gold',['XAUUSD']),('forex',['EURUSD','GBPUSD','AUDUSD','USDCAD','USDJPY'])]:
        S=select(tf,setup,cap,symbols=syms).reset_index(drop=True)
        if len(S)<20: print(tf,setup,mode,label,'n<20'); continue
        pnl,R,reason,risk_eff=simulate_batch(S,mode)
        T=S.rename(columns={'risk_usd':'risk_swing'}).assign(pnl=pnl,R=R,reason=reason,risk_eff=risk_eff).dropna(subset=['pnl'])
        m=metrics(T.rename(columns={'risk_eff':'risk_usd'}),SPAN[tf])
        print(tf,setup,mode,label,{k:round(v,3) if isinstance(v,float) else v for k,v in m.items() if k in
              ['n','win','expR','total','usd_week','m_ge10','m_pos','m_worst','maxdd','half1y','avg_risk']})
