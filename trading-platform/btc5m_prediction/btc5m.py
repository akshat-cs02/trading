import numpy as np, pandas as pd, os, json, warnings
warnings.filterwarnings('ignore')
D='/home/hatch/workspace/trading-platform/data/'
OUT=os.path.dirname(os.path.abspath(__file__))+'/'

def load(sym):
    df=pd.read_csv(D+f'{sym}_M5.csv',parse_dates=['datetime_utc'])
    df=df.drop_duplicates('datetime_utc').sort_values('datetime_utc').reset_index(drop=True)
    return df
btc=load('BTCUSDT'); eth=load('ETHUSDT'); sol=load('SOLUSDT')
print('BTC',len(btc),btc.datetime_utc.min(),btc.datetime_utc.max())
print('ETH',len(eth),'SOL',len(sol),sol.datetime_utc.min())

df=btc.copy()
c=df.close.values; o=df.open.values; h=df.high.values; l=df.low.values; v=df.volume.values
ret=np.log(c/np.roll(c,1)); ret[0]=0
df['ret1']=ret
for k in [2,3,6,12,24,48,96,288]:
    df[f'ret{k}']=np.log(c/np.roll(c,k)); df.loc[:k,f'ret{k}']=np.nan
# rolling vol of 5m returns
r=pd.Series(ret)
for k in [12,48,288]:
    df[f'vol{k}']=r.rolling(k).std().values
df['vol_ratio']=df.vol12/df.vol288
df['range_pct']=(h-l)/c
df['body']=(c-o)/c
df['wick_up']=(h-np.maximum(o,c))/c
df['wick_dn']=(np.minimum(o,c)-l)/c
df['close_pos']=(c-l)/np.maximum(h-l,1e-9)
# RSI14
delta=pd.Series(c).diff(); gain=delta.clip(lower=0).ewm(alpha=1/14,adjust=False).mean()
loss=(-delta.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean()
df['rsi']=100-100/(1+gain/np.maximum(loss,1e-9))
for k in [9,21,50,200]:
    ema=pd.Series(c).ewm(span=k,adjust=False).mean()
    df[f'ema{k}_dist']=(c-ema.values)/c
    df[f'ema{k}_slope']=ema.pct_change(3).values
df['ema9_21']=(pd.Series(c).ewm(span=9,adjust=False).mean()-pd.Series(c).ewm(span=21,adjust=False).mean()).values/c
# volume
vs=pd.Series(v)
df['vol_z']=(v-vs.rolling(288).mean().values)/vs.rolling(288).std().values
df['vol_ratio12']=vs.rolling(12).mean().values/vs.rolling(288).mean().values
# streak of up closes
up=(ret>0).astype(int); dn=(ret<0).astype(int)
def streak(a):
    out=np.zeros(len(a),int); s=0
    for i,x in enumerate(a):
        s=s+1 if x else 0; out[i]=s
    return out
df['streak_up']=streak(up); df['streak_dn']=streak(dn)
# range position 288 (1 day)
hh=pd.Series(h).rolling(288).max().values; ll=pd.Series(l).rolling(288).min().values
df['range_pos288']=(c-ll)/np.maximum(hh-ll,1e-9)
# time
df['hour']=df.datetime_utc.dt.hour+df.datetime_utc.dt.minute/60
df['hour_sin']=np.sin(2*np.pi*df.hour/24); df['hour_cos']=np.cos(2*np.pi*df.hour/24)
df['dow']=df.datetime_utc.dt.dayofweek
# ETH/SOL lead
for name,other in [('eth',eth),('sol',sol)]:
    m=other.set_index('datetime_utc').close.reindex(df.datetime_utc).values
    for k in [1,3,12]:
        df[f'{name}_ret{k}']=np.log(m/np.roll(m,k))
    df.loc[:12,[f'{name}_ret1',f'{name}_ret3',f'{name}_ret12']]=np.nan
df['btc_eth_diff3']=df.ret3-df.eth_ret3
# vol-scaled momentum
df['ret12_z']=df.ret12/(df.vol288*np.sqrt(12))
df['ret3_z']=df.ret3/(df.vol288*np.sqrt(3))
df['ret1_z']=df.ret1/df.vol288

# label: next 5m close >= current close (Polymarket tie=Up), require contiguous next bar
next_close=np.roll(c,-1); next_t=df.datetime_utc.shift(-1)
contig=(next_t-df.datetime_utc)==pd.Timedelta(minutes=5)
df['y']=np.where(contig,(next_close>=c).astype(float),np.nan)
df['tie']=np.where(contig,(next_close==c),False)
print('tie rate',df.tie.mean(),'up rate',df.y.mean(),'contig',contig.mean())
df['year']=df.datetime_utc.dt.year
df.to_pickle(OUT+'features.pkl')

feats=[x for x in df.columns if x not in ['datetime_utc','open','high','low','close','volume','y','tie','year','hour','dow']]
print('features',feats)

# ---------- rule-based ----------
rules={}
for k in [1,2,3,6,12,24,48,96,288]:
    rules[f'momentum_ret{k}']=np.sign(df[f'ret{k}'])
    rules[f'reversion_ret{k}']=-np.sign(df[f'ret{k}'])
rules['ema9_21_trend']=np.sign(df.ema9_21)
rules['ema50_trend']=np.sign(df.ema50_dist)
rules['ema200_trend']=np.sign(df.ema200_dist)
rules['rsi_momentum']=np.sign(df.rsi-50)
rules['rsi_reversion']=-np.sign(df.rsi-50)
rules['streak_cont']=np.sign(df.streak_up-df.streak_dn)
rules['streak_rev']=-np.sign(df.streak_up-df.streak_dn)
rules['eth_lead1']=np.sign(df.eth_ret1)
rules['eth_lead3']=np.sign(df.eth_ret3)
rules['always_up']=np.ones(len(df))
y=df.y.values
rows=[]
for name,sig in rules.items():
    sig=np.asarray(sig,dtype=float)
    for yr in range(2018,2027):
        m=(df.year.values==yr)&~np.isnan(y)&(sig!=0)&~np.isnan(sig)
        if m.sum()<100: continue
        pred=(sig[m]>0).astype(float)
        rows.append(dict(rule=name,year=yr,n=int(m.sum()),acc=float((pred==y[m]).mean())))
    m=(df.year.values>=2021)&~np.isnan(y)&(sig!=0)&~np.isnan(sig)
    pred=(sig[m]>0).astype(float)
    rows.append(dict(rule=name,year='2021-26',n=int(m.sum()),acc=float((pred==y[m]).mean())))
R=pd.DataFrame(rows); R.to_csv(OUT+'rules_yearly.csv',index=False)
piv=R[R.year=='2021-26'].sort_values('acc',ascending=False)
print('\n=== RULES 2021-26 (all trades, 288/day) ==='); print(piv.to_string(index=False))
print('\nbest rule yearly:'); print(R[R.rule==piv.iloc[0].rule].to_string(index=False))

# selective rules: only when |signal strength| large
sel=[]
conds={
 'mom_ret12_z>1':(df.ret12_z.abs()>1,np.sign(df.ret12)),
 'mom_ret12_z>2':(df.ret12_z.abs()>2,np.sign(df.ret12)),
 'rev_ret12_z>2':(df.ret12_z.abs()>2,-np.sign(df.ret12)),
 'mom_ret3_z>2':(df.ret3_z.abs()>2,np.sign(df.ret3)),
 'rev_ret3_z>2':(df.ret3_z.abs()>2,-np.sign(df.ret3)),
 'rev_ret1_z>3':(df.ret1_z.abs()>3,-np.sign(df.ret1)),
 'mom_ret1_z>3':(df.ret1_z.abs()>3,np.sign(df.ret1)),
 'rsi>80_rev':(df.rsi>80,-np.ones(len(df))),
 'rsi<20_rev':(df.rsi<20,np.ones(len(df))),
 'rsi>80_mom':(df.rsi>80,np.ones(len(df))),
 'rsi<20_mom':(df.rsi<20,-np.ones(len(df))),
 'streak>=6_rev':((df.streak_up>=6)|(df.streak_dn>=6),-np.sign(df.streak_up-df.streak_dn)),
 'streak>=6_cont':((df.streak_up>=6)|(df.streak_dn>=6),np.sign(df.streak_up-df.streak_dn)),
 'volsurge_mom':((df.vol_z>3),np.sign(df.ret1)),
 'volsurge_rev':((df.vol_z>3),-np.sign(df.ret1)),
 'ema200+ret288_align':((np.sign(df.ema200_dist)==np.sign(df.ret288))&(df.ret288.abs()>0.05),np.sign(df.ret288)),
}
for name,(cond,sig) in conds.items():
    cond=np.asarray(cond); sig=np.asarray(sig,dtype=float)
    for yr in list(range(2019,2027))+['2021-26']:
        ym=(df.year.values>=2021) if yr=='2021-26' else (df.year.values==yr)
        m=ym&cond&~np.isnan(y)&(sig!=0)
        if m.sum()<50: continue
        days=len(np.unique(df.datetime_utc.dt.date.values[ym]))
        sel.append(dict(cond=name,year=yr,n=int(m.sum()),per_day=float(m.sum()/days),
                        acc=float((((sig[m]>0).astype(float))==y[m]).mean())))
S=pd.DataFrame(sel); S.to_csv(OUT+'selective_rules.csv',index=False)
print('\n=== SELECTIVE RULES 2021-26 ===')
print(S[S.year=='2021-26'].sort_values('acc',ascending=False).to_string(index=False))

# ---------- ML walk-forward yearly ----------
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
import xgboost as xgb
X=df[feats].values
preds={}
for yr in range(2021,2027):
    tr=(df.year.values<yr)&~np.isnan(y)&~np.isnan(X).any(axis=1)
    # embargo last 288 bars of train
    idx=np.where(tr)[0][:-288]
    te=(df.year.values==yr)&~np.isnan(y)&~np.isnan(X).any(axis=1)
    print(f'\nML {yr}: train {len(idx)} test {te.sum()}')
    models={
      'logreg':make_pipeline(StandardScaler(),LogisticRegression(C=0.01,max_iter=1000)),
      'histgb':HistGradientBoostingClassifier(max_iter=300,learning_rate=0.05,max_depth=3,min_samples_leaf=200,l2_regularization=1.0,random_state=0),
      'xgb':xgb.XGBClassifier(n_estimators=400,learning_rate=0.03,max_depth=3,subsample=0.8,colsample_bytree=0.8,reg_lambda=5,eval_metric='logloss',n_jobs=4,random_state=0),
    }
    for name,mdl in models.items():
        mdl.fit(X[idx],y[idx])
        p=mdl.predict_proba(X[te])[:,1]
        preds.setdefault(name,{})[yr]=(np.where(te)[0],p)
        acc=((p>0.5).astype(float)==y[te]).mean()
        print(f'  {name} acc {acc:.4f} meanp {p.mean():.3f} p>0.6 {(p>0.6).mean():.4f} p<0.4 {(p<0.4).mean():.4f}')
np.save(OUT+'ml_preds.npy',preds,allow_pickle=True)

# frontier pooled OOS 2021-26 + yearly for best
print('\n=== ML SELECTIVE FRONTIER pooled 2021-26 ===')
front=[]
for name in preds:
    idx_all=np.concatenate([preds[name][yr][0] for yr in preds[name]])
    p_all=np.concatenate([preds[name][yr][1] for yr in preds[name]])
    conf=np.maximum(p_all,1-p_all); pred=(p_all>0.5).astype(float)
    days=len(np.unique(df.datetime_utc.dt.date.values[idx_all]))
    for th in [0.50,0.52,0.55,0.58,0.60,0.65,0.70,0.75,0.80]:
        m=conf>=th
        if m.sum()==0: continue
        front.append(dict(model=name,th=th,n=int(m.sum()),per_day=float(m.sum()/days),
                          coverage=float(m.mean()),acc=float((pred[m]==y[idx_all[m]]).mean())))
F=pd.DataFrame(front); F.to_csv(OUT+'ml_frontier.csv',index=False)
print(F.to_string(index=False))

# calibration bins pooled
print('\n=== CALIBRATION (histgb) ===')
idx_all=np.concatenate([preds['histgb'][yr][0] for yr in preds['histgb']])
p_all=np.concatenate([preds['histgb'][yr][1] for yr in preds['histgb']])
bins=[0,.35,.4,.45,.48,.5,.52,.55,.6,.65,1]
for i in range(len(bins)-1):
    m=(p_all>=bins[i])&(p_all<bins[i+1])
    if m.sum(): print(f'p {bins[i]:.2f}-{bins[i+1]:.2f} n={m.sum()} actual_up={y[idx_all[m]].mean():.4f}')
