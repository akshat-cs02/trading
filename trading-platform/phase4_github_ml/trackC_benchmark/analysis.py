import pandas as pd, numpy as np, os, json
np.random.seed(42)
BASE=os.path.expanduser("~/workspace/trading-platform")
OUT=os.path.join(BASE,"phase4_github_ml/trackC_benchmark")
def stats(rets, name):
    r=np.asarray(rets,float); r=r[~np.isnan(r)]
    eq=np.cumprod(1+r); yrs=len(r)/12
    cagr=eq[-1]**(1/yrs)-1 if eq[-1]>0 else np.nan
    vol=r.std(ddof=1)*np.sqrt(12); sharpe=r.mean()/r.std(ddof=1)*np.sqrt(12) if r.std()>0 else np.nan
    downside=r[r<0].std(ddof=1)*np.sqrt(12) if (r<0).sum()>1 else np.nan
    peak=np.maximum.accumulate(np.r_[1,eq]); dd=(np.r_[1,eq]/peak-1).min()
    return dict(name=name,months=len(r),final_10000=10000*eq[-1],total_ret_pct=(eq[-1]-1)*100,
      cagr_pct=cagr*100,ann_vol_pct=vol*100,sharpe_rf0=sharpe,
      sortino_rf0=(r.mean()*12/downside if downside else np.nan),
      max_dd_monthly_pct=dd*100,calmar=(cagr/abs(dd) if dd<0 else np.nan),
      pos_months_pct=(r>0).mean()*100,worst_month_pct=r.min()*100,best_month_pct=r.max()*100,
      mean_month_pct=r.mean()*100,median_month_pct=np.median(r)*100)
rows=[]
# candidates OOS gross+cost
files={
 "Combined W1+D1 gross 0.5%":"phase3/track1_gross/results/monthly_combined_main__gross_oos_0.5pct.csv",
 "Combined W1+D1 cost-incl 0.5%":"phase3/track1_gross/results/monthly_combined_main__cost_oos_0.5pct.csv",
 "W1 Donchian fixed3R gross 0.5%":"phase3/track1_gross/results/monthly_donchian20_w1__fixed_3r__gross_oos_0.5pct.csv",
 "D1 Donchian ATR-trail gross 0.5%":"phase3/track1_gross/results/monthly_donchian20_d1__atr_trail__gross_oos_0.5pct.csv",
 "D1 Donchian fixed3R gross 0.5%":"phase3/track1_gross/results/monthly_donchian20_d1__fixed_3r__gross_oos_0.5pct.csv",
 "Buy-hold EW 9 symbols (research file)":"research/results/monthly_buyhold_oos.csv"}
monthly={}
for n,f in files.items():
    d=pd.read_csv(os.path.join(BASE,f)); monthly[n]=d.set_index('month')['ret']
    rows.append(stats(d['ret'],n))
# monthly closes per symbol
syms=["EURUSD","USDJPY","GBPUSD","AUDUSD","USDCAD","XAUUSD","BTC","ETH","SOL"]
closes={}
for s in syms:
    d=pd.read_csv(os.path.join(BASE,f"phase3/track1_gross/inputs/data_snapshot/{s}_D1.csv"),parse_dates=['datetime_utc'])
    d=d.sort_values('datetime_utc').set_index('datetime_utc')['close']
    closes[s]=d.resample('M').last()
px=pd.DataFrame(closes); px.index=px.index.to_period('M')
rets=px.pct_change()
# OOS window 2021-01..2026-11 to match candidates (71m)
oos=rets.loc['2021-01':'2026-11']
assert len(oos)==71, len(oos)
for s in syms: rows.append(stats(oos[s],f"Buy-hold {s}"))
rows.append(stats(oos[["EURUSD","USDJPY","GBPUSD","AUDUSD","USDCAD"]].mean(axis=1),"Forex 5 EW monthly-rebal"))
rows.append(stats(oos.mean(axis=1),"EW 9 monthly-rebal"))
rows.append(stats(oos[["BTC","ETH","SOL"]].mean(axis=1),"Crypto 3 EW monthly-rebal"))
comp=pd.DataFrame(rows); comp.to_csv(os.path.join(OUT,"candidate_vs_buyhold_oos.csv"),index=False)
print(comp.round(3).to_string())

# Leverage scaling on combined gross monthly
r=monthly["Combined W1+D1 gross 0.5%"].values
r_is=pd.read_csv(os.path.join(BASE,"phase3/track1_gross/results/monthly_combined_main__gross_is_0.5pct.csv"))['ret'].values
def scaled(k,rr=r):
    eq=np.cumprod(1+k*rr); yrs=len(rr)/12
    peak=np.maximum.accumulate(np.r_[1,eq]); dd=(np.r_[1,eq]/peak-1).min()
    return eq[-1]**(1/yrs)-1, dd, (k*rr).min(), eq[-1]*10000
lev=[]
for target in [0.10,0.15,0.20,0.30,0.40]:
    lo,hi=0.1,30
    for _ in range(80):
        mid=(lo+hi)/2
        if scaled(mid)[0]<target: lo=mid
        else: hi=mid
    k=(lo+hi)/2; cagr,dd,worst,fin=scaled(k)
    lev.append(dict(target_cagr_pct=target*100,scale_x=k,risk_pct_per_trade=0.5*k,
        achieved_cagr_pct=cagr*100,max_dd_monthly_pct=dd*100,worst_month_pct=worst*100,final_10000=fin,
        approx_daily_dd_pct=-10.0*k))  # linear approx from -10% daily DD at 0.5%
lev=pd.DataFrame(lev); print("\nLEVERAGE\n",lev.round(3).to_string())
# bootstrap ruin at scales for 15/20/30% targets, OOS and pooled
boot=[]
for label,pool in [("OOS",r),("pooled_IS_OOS",np.r_[r_is,r])]:
    for _,row in lev.iterrows():
        k=row.scale_x
        for horizon in [12,36,60]:
            N=60000; samp=np.random.choice(pool,size=(N,horizon),replace=True)*k
            eq=np.cumprod(1+samp,axis=1); peak=np.maximum.accumulate(np.c_[np.ones(N),eq],axis=1)
            dd=(np.c_[np.ones(N),eq]/peak-1).min(axis=1)
            boot.append(dict(pool=label,target_cagr_pct=row.target_cagr_pct,scale_x=k,risk_pct=0.5*k,
              horizon_m=horizon,p_below_start=(eq[:,-1]<1).mean()*100,
              p_dd_over_30=(dd<-0.30).mean()*100,p_dd_over_50=(dd<-0.50).mean()*100,
              p_dd_over_70=(dd<-0.70).mean()*100,median_final=10000*np.median(eq[:,-1]),
              p5_final=10000*np.percentile(eq[:,-1],5),median_max_dd_pct=np.median(dd)*100))
boot=pd.DataFrame(boot)
lev.to_csv(os.path.join(OUT,"leverage_scaling.csv"),index=False)
boot.to_csv(os.path.join(OUT,"leverage_bootstrap.csv"),index=False)
print(boot.round(2).to_string())
# Kelly approx monthly: f* = mu/sigma^2 in units of current scale
print("Kelly scale x (monthly approx):", r.mean()/r.var(ddof=1), " pooled:", np.r_[r_is,r].mean()/np.r_[r_is,r].var(ddof=1))

# Cross-sectional momentum
def run_mom(lookback,k,mode,vol_scaled=False):
    # signal at month t-1 close, earn month t
    trail=px.pct_change(lookback)
    vol=rets.rolling(6).std()
    out=[]; turns=[]; prev=None
    for t in rets.index:
        idx=rets.index.get_loc(t)
        if idx==0: continue
        sig=trail.iloc[idx-1].dropna()
        if len(sig)<max(5,2*k if mode=='ls' else k): continue
        ranked=sig.sort_values(ascending=False)
        w=pd.Series(0.0,index=syms)
        if mode=='long':
            top=ranked.index[:k]
            if vol_scaled:
                iv=1/vol.iloc[idx-1][top]; w[top]=iv/iv.sum()
            else: w[top]=1/k
        else: # dollar neutral, gross=1
            w[ranked.index[:k]]=0.5/k; w[ranked.index[-k:]]=-0.5/k
        ret_t=rets.loc[t]
        if ret_t[w!=0].isna().any(): continue
        out.append((str(t),(w*ret_t).sum()))
        if prev is not None: turns.append((str(t),0.5*np.abs(w-prev).sum()))
        prev=w
    s=pd.Series(dict(out)); tu=pd.Series(dict(turns))
    return s,tu
mrows=[]; mseries={}
for lb in [3,6,12]:
  for k in [1,2,3]:
    for mode in ['long','ls']:
      s,tu=run_mom(lb,k,mode); name=f"mom{lb}m_{'long' if mode=='long' else 'LS'}_top{k}"
      mseries[name]=s
      for period,sl in [('IS<=2020',s[s.index<='2020-12']),('OOS2021+',s[(s.index>='2021-01')&(s.index<='2026-11')]),('full',s[s.index<='2026-11'])]:
          st=stats(sl,name); st.update(lookback_m=lb,k=k,mode=mode,period=period,
            avg_monthly_turnover_pct=tu[(tu.index>='2021-01')&(tu.index<='2026-11')].mean()*100 if period=='OOS2021+' else np.nan,
            breakeven_cost_bps_per_turnover=(sl.mean()/tu[(tu.index>='2021-01')&(tu.index<='2026-11')].mean()*10000 if period=='OOS2021+' and tu[(tu.index>='2021-01')&(tu.index<='2026-11')].mean()>0 else np.nan))
          mrows.append(st)
  # vol-scaled long top3
  s,tu=run_mom(lb,3,'long',True); name=f"mom{lb}m_long_top3_volscaled"; mseries[name]=s
  for period,sl in [('IS<=2020',s[s.index<='2020-12']),('OOS2021+',s[(s.index>='2021-01')&(s.index<='2026-11')])]:
      st=stats(sl,name); st.update(lookback_m=lb,k=3,mode='long_volscaled',period=period,
        avg_monthly_turnover_pct=tu[(tu.index>='2021-01')&(tu.index<='2026-11')].mean()*100 if period=='OOS2021+' else np.nan,
        breakeven_cost_bps_per_turnover=np.nan); mrows.append(st)
mom=pd.DataFrame(mrows); mom.to_csv(os.path.join(OUT,"momentum_rotation.csv"),index=False)
pd.DataFrame(mseries).to_csv(os.path.join(OUT,"momentum_monthly_returns.csv"))
print("\nMOMENTUM OOS\n",mom[mom.period=='OOS2021+'].round(3).to_string())
print("\nMOMENTUM IS\n",mom[mom.period=='IS<=2020'][['name','months','cagr_pct','sharpe_rf0','max_dd_monthly_pct','pos_months_pct']].round(3).to_string())
# yearly for best OOS config by Sharpe and 6m long top3
best=mom[mom.period=='OOS2021+'].sort_values('sharpe_rf0',ascending=False).iloc[0]['name']
print("best OOS by Sharpe:",best)
for nm in [best,'mom6m_long_top3','mom12m_long_top3','mom6m_LS_top3']:
    s=mseries[nm]; y=s.groupby(s.index.str[:4]).apply(lambda x:(1+x).prod()-1)*100
    print(nm); print(y.round(1).to_string())
px.to_csv(os.path.join(OUT,"monthly_closes_9symbols.csv"))
print("px range",px.index.min(),px.index.max()); print(px.loc[['2020-12','2026-11']])
