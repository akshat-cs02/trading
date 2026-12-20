"""ML meta-labeling deep: take/skip classifier per intraday entry family.
Families: london_orb (M15), ma_retest (M15 all 9 sym + M5 forex/gold),
sr_bounce (M15), ict_sweep_fvg (M15).
RAW only: no fees/spread/swap. Demo/paper. Entry next-bar open, SL-first
same bar, same-UTC-day exit (21:00 forex/gold, 23:45 crypto).
Meta: logreg + HistGB per family x RR{0.5,1,2,3}; label = R>0 at that RR.
Purged expanding walk-forward: test year Y, train < Y-5d embargo.
Threshold tuned IS only (inner 80/20 time split of train).
Placebo: permutation of take-set among OOS signals (2000 draws).
Portfolio: $100 start, risk 1% equity/trade (lot scales with equity),
max 3 concurrent, max 6 entries/day. Also fixed 0.01-lot $ (forex/gold).
"""
import numpy as np, pandas as pd, json, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
from sklearn.inspection import permutation_importance

OUT = Path.home()/"workspace/trading-platform/freestyle/ml_meta"
HOME = Path.home()
RRS = [0.5, 1.0, 2.0, 3.0]
FX = ["EURUSD","USDJPY","GBPUSD","AUDUSD","USDCAD","XAUUSD"]
CR = ["BTCUSDT","ETHUSDT","SOLUSDT"]
rng = np.random.default_rng(7)

def load(sym, tf):
    if tf == "M15":
        if sym == "XAUUSD": p = HOME/"workspace/forex-gold/spot-max/XAUUSD_M15_merged.csv"
        else: p = HOME/f"workspace/forex-gold/multi-asset/data/{sym}_M15.csv"
        df = pd.read_csv(p, parse_dates=["datetime_utc"])
    else:  # M5 forex/gold: forexsb + refresh splice
        a = pd.read_csv(HOME/f"workspace/forex-gold/forexsb/{sym}_M5.csv", parse_dates=["datetime_utc"])
        b = pd.read_csv(HOME/f"workspace/trading-platform/data/{sym}_M5_refresh_2026-12-13.csv", parse_dates=["datetime_utc"])
        df = pd.concat([a, b])
    df = df.sort_values("datetime_utc").drop_duplicates("datetime_utc").reset_index(drop=True)
    return df

def add_ind(df, tf):
    c,h,l,v = df.close, df.high, df.low, df.volume.astype(float)
    pc = c.shift(1)
    tr = pd.concat([h-l,(h-pc).abs(),(l-pc).abs()],axis=1).max(axis=1)
    atr = tr.ewm(alpha=1/14,adjust=False).mean()
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1/14,adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean()
    rsi = 100-100/(1+up/dn.replace(0,np.nan))
    day = 96 if tf=="M15" else 288
    ind = pd.DataFrame(index=df.index)
    ind["atr"]=atr; ind["rsi"]=rsi
    for s in (9,20,50,200): ind[f"ema{s}"]=c.ewm(span=s,adjust=False).mean()
    ind["atr_rank"]=atr.rolling(500).rank(pct=True)
    ind["hh20"]=h.shift(1).rolling(20).max(); ind["ll20"]=l.shift(1).rolling(20).min()
    ind["range20_atr"]=(ind.hh20-ind.ll20)/atr
    ind["vol_z"]=((np.log1p(v)-np.log1p(v).rolling(100).mean())/np.log1p(v).rolling(100).std()).clip(-4,4)
    ind["bar_range_atr"]=(h-l)/atr
    ind["body_ratio"]=((c-df.open).abs()/(h-l).replace(0,np.nan)).clip(0,1)
    ind["ret_day"]=(c/c.shift(day)-1)
    ind["ema200_slope"]=(ind.ema200-ind.ema200.shift(16))/atr
    return ind

def features(df, ind, idx, direction, sym, tf, fam_extra):
    """fam_extra: array aligned idx (e.g. range width/ATR or SL dist/ATR)."""
    c=df.close.values; atr=ind.atr.values; hour=df.datetime_utc.dt.hour.values
    dow=df.datetime_utc.dt.dayofweek.values
    day = 96 if tf=="M15" else 288
    def ret(k):
        j=np.maximum(idx-k,0); return direction*(c[idx]/c[j]-1)*100
    F={}
    F["atr_rank"]=ind.atr_rank.values[idx]
    F["atr_pct"]=atr[idx]/c[idx]*100
    F["rsi_aligned"]=direction*(ind.rsi.values[idx]-50)/50
    for s in (20,50,200):
        F[f"dist_ema{s}"]=direction*(c[idx]-ind[f"ema{s}"].values[idx])/atr[idx]
    F["ema9_50"]=direction*(ind.ema9.values[idx]-ind.ema50.values[idx])/atr[idx]
    F["ema50_200"]=direction*(ind.ema50.values[idx]-ind.ema200.values[idx])/atr[idx]
    F["htf_slope"]=direction*ind.ema200_slope.values[idx]
    F["ret_day_aligned"]=direction*ind.ret_day.values[idx]*100
    F["range20_atr"]=ind.range20_atr.values[idx]
    F["vol_z"]=0.0 if sym=="XAUUSD" else ind.vol_z.values[idx]
    F["bar_range_atr"]=ind.bar_range_atr.values[idx]
    F["body_ratio"]=ind.body_ratio.values[idx]
    F["ret_4"]=ret(4); F["ret_16"]=ret(16); F["ret_day2"]=ret(day)
    F["dist_hh20"]=direction*(ind.hh20.values[idx]-c[idx])/atr[idx]
    F["dist_ll20"]=direction*(c[idx]-ind.ll20.values[idx])/atr[idx]
    F["hour_sin"]=np.sin(2*np.pi*hour[idx]/24); F["hour_cos"]=np.cos(2*np.pi*hour[idx]/24)
    F["dow"]=dow[idx]/4.0
    F["is_london"]=((hour[idx]>=7)&(hour[idx]<13)).astype(float)
    F["is_ny"]=((hour[idx]>=13)&(hour[idx]<21)).astype(float)
    F["dir_feat"]=direction.astype(float)
    F["fam_extra"]=fam_extra
    F["sl_dist_atr"]=fam_extra  # placeholder overwritten by caller
    for s in FX+CR: F[f"sym_{s}"]=1.0 if s==sym else 0.0
    return pd.DataFrame(F)

def simulate(df, idx, direction, sl_dist, sym):
    """One scan per signal; outcomes for all RR. Returns list of dicts."""
    o,h,l,c=df.open.values,df.high.values,df.low.values,df.close.values
    t=df.datetime_utc.values
    dates=df.datetime_utc.dt.date.values
    hour=df.datetime_utc.dt.hour.values
    end_hour = 23 if sym in CR else 21
    out=[]
    n=len(df)
    for k,i in enumerate(idx):
        e=i+1
        if e>=n: continue
        entry=o[e]; d=direction[k]; dist=sl_dist[k]
        if not np.isfinite(dist) or dist<=0: continue
        res={rr:None for rr in RRS}; exit_t={rr:None for rr in RRS}
        last_close=c[e]; last_j=e
        for j in range(e,n):
            if dates[j]!=dates[e] or hour[j]>=end_hour and dates[j]==dates[e] and j>e and hour[j]>=end_hour:
                break
            if dates[j]!=dates[e]: break
            last_close=c[j]; last_j=j
            fav = ((h[j]-entry) if d>0 else (entry-l[j]))/dist
            adv = ((entry-l[j]) if d>0 else (h[j]-entry))/dist
            for rr in RRS:
                if res[rr] is not None: continue
                if adv>=1.0: res[rr]=-1.0; exit_t[rr]=t[j]
                elif fav>=rr: res[rr]=rr; exit_t[rr]=t[j]
            if all(v is not None for v in res.values()): break
            if hour[j]>=end_hour: break
        timeout_r = float(np.clip(d*(last_close-entry)/dist,-1.0,3.0))
        row=dict(entry_time=t[e], exit_time_max=exit_t[3.0] if exit_t[3.0] is not None else t[last_j],
                 entry=entry, sl_dist=dist)
        for rr in RRS:
            row[f"R_{rr}"]=res[rr] if res[rr] is not None else timeout_r
            row[f"exit_{rr}"]=exit_t[rr] if exit_t[rr] is not None else t[last_j]
        out.append(row)
    return out

def dedup(idx, direction, extra, gap=4):
    keep=[]; last=-10**9
    order=np.argsort(idx)
    for k in order:
        if idx[k]-last>gap:
            keep.append(k); last=idx[k]
    keep=np.array(keep)
    return idx[keep], direction[keep], extra[keep]

def gen_family(sym, tf, fam):
    df=load(sym,tf); ind=add_ind(df,tf)
    c,h,l,o=df.close.values,df.high.values,df.low.values,df.open.values
    atr=ind.atr.values; hour=df.datetime_utc.dt.hour.values
    dates=df.datetime_utc.dt.date.values
    idx=np.array([],dtype=int); direction=np.array([],dtype=int); extra=np.array([])
    if fam=="london_orb":
        s=pd.DataFrame(dict(date=dates,hour=hour,h=h,l=l))
        r=s[s.hour==7].groupby("date").agg(rh=("h","max"),rl=("l","min"),n=("h","size"))
        rh=s.date.map(r.rh).values; rl=s.date.map(r.rl).values; rn=s.date.map(r.n).values
        ok=(hour>=8)&(hour<=15)&(rn>=3)
        sig=np.where(ok&(c>rh),1,np.where(ok&(c<rl),-1,0))
        seen=set(); keep=[]
        for i in np.flatnonzero(sig):
            if dates[i] not in seen: seen.add(dates[i]); keep.append(i)
        idx=np.array(keep); direction=sig[idx]
        width=(rh[idx]-rl[idx])/atr[idx]
        extra=width
        sl=np.clip(rh[idx]-rl[idx],0.5*atr[idx],2.0*atr[idx])
    elif fam=="ma_retest":
        e9,e50,e200=ind.ema9.values,ind.ema50.values,ind.ema200.values
        sep=np.zeros(len(df),bool)
        # prior 6 bars price >=0.5ATR from ema9 (either side handled by dir below approx)
        dist=np.abs(c-e9)/atr
        sep=pd.Series(dist).shift(1).rolling(6).max().values>=0.5
        long_=(e9>e50)&(e50>e200)&(l<=e9+0.1*atr)&(l>=e9-0.5*atr)&(c>e9)&(c>o)&sep
        short_=(e9<e50)&(e50<e200)&(h>=e9-0.1*atr)&(h<=e9+0.5*atr)&(c<e9)&(c<o)&sep
        sig=np.where(long_,1,np.where(short_,-1,0))
        sig=np.where((hour>=7)&(hour<=20),sig,0)
        idx=np.flatnonzero(sig); direction=sig[idx]
        sl=np.abs(c[idx]-(e9[idx]-direction*0.25*atr[idx]))
        ok=(sl>=0.3*atr[idx])&(sl<=2.0*atr[idx])
        idx,direction,sl=idx[ok],direction[ok],sl[ok]
        extra=sl/atr[idx]
        idx,direction,extra=dedup(idx,direction,extra,gap=3)
        sl=extra*atr[idx]
    elif fam=="sr_bounce":
        sup=pd.Series(l).shift(4).rolling(92).min().values
        res=pd.Series(h).shift(4).rolling(92).max().values
        rng_bar=(h-l); pos=(c-l)/np.where(rng_bar>0,rng_bar,np.nan)
        rsi=ind.rsi.values
        long_=(l<=sup+0.15*atr)&(l>=sup-0.35*atr)&(c>sup+0.1*atr)&(c>o)&(pos>0.6)&(rsi<55)
        short_=(h>=res-0.15*atr)&(h<=res+0.35*atr)&(c<res-0.1*atr)&(c<o)&(pos<0.4)&(rsi>45)
        sig=np.where(long_,1,np.where(short_,-1,0))
        sig=np.where((hour>=6)&(hour<=20),sig,0)
        idx=np.flatnonzero(sig); direction=sig[idx]
        level=np.where(direction>0,sup[idx],res[idx])
        sl=np.abs(c[idx]-(level-direction*0.25*atr[idx]))
        sl=np.clip(sl,0.4*atr[idx],2.0*atr[idx])
        extra=np.abs(c[idx]-level)/atr[idx]
        idx,direction,extra=dedup(idx,direction,extra,gap=8)
        sl=np.clip(np.abs(c[idx]-(np.where(direction>0,sup[idx],res[idx])-direction*0.25*atr[idx])),0.4*atr[idx],2.0*atr[idx])
    elif fam=="ict_sweep_fvg":
        ll=pd.Series(l).shift(1).rolling(20).min().values
        hh=pd.Series(h).shift(1).rolling(20).max().values
        # sweep bar = i-1, FVG/displacement bar = i
        sweep_lo=np.r_[False,False,(l[1:-1]<ll[1:-1])&(c[1:-1]>ll[1:-1])]
        sweep_hi=np.r_[False,False,(h[1:-1]>hh[1:-1])&(c[1:-1]<hh[1:-1])]
        fvg_up=np.r_[False,False,l[2:]>h[:-2]]
        fvg_dn=np.r_[False,False,h[2:]<l[:-2]]
        body=np.abs(c-o)
        long_=sweep_lo&fvg_up&(c>o)&(body>0.4*atr)
        short_=sweep_hi&fvg_dn&(c<o)&(body>0.4*atr)
        sig=np.where(long_,1,np.where(short_,-1,0))
        sig=np.where((hour>=6)&(hour<=20),sig,0)
        idx=np.flatnonzero(sig); direction=sig[idx]
        sweep_ext=np.where(direction>0,l[idx-1],h[idx-1])
        sl=np.clip(np.abs(c[idx]-(sweep_ext-direction*0.1*atr[idx])),0.4*atr[idx],2.5*atr[idx])
        extra=(np.where(direction>0,l[idx]-h[idx-2],l[idx-2]-h[idx]))/atr[idx]  # FVG size/ATR
        idx,direction,extra=dedup(idx,direction,extra,gap=4)
        sweep_ext=np.where(direction>0,l[idx-1],h[idx-1])
        sl=np.clip(np.abs(c[idx]-(sweep_ext-direction*0.1*atr[idx])),0.4*atr[idx],2.5*atr[idx])
    if len(idx)==0: return pd.DataFrame()
    # warmup: need ema200/atr_rank
    ok=idx>=550
    idx,direction,extra,sl=idx[ok],direction[ok],extra[ok],sl[ok]
    end_hour = 23 if sym in CR else 21
    ok2=(idx+1<len(df))&(hour[np.minimum(idx+1,len(df)-1)]<end_hour)&(dates[np.minimum(idx+1,len(df)-1)]==dates[idx])
    idx,direction,extra,sl=idx[ok2],direction[ok2],extra[ok2],sl[ok2]
    F=features(df,ind,idx,direction,sym,tf,extra)
    F["sl_dist_atr"]=sl/atr[idx]
    sim=simulate(df,idx,direction,sl,sym)
    if len(sim)!=len(idx):  # simulate may skip last-bar signals
        F=F.iloc[:len(sim)].reset_index(drop=True)
    T=pd.DataFrame(sim)
    T["symbol"]=sym; T["tf"]=tf; T["family"]=fam; T["direction"]=direction[:len(T)]
    T["signal_time"]=df.datetime_utc.values[idx[:len(T)]]
    # fixed 0.01-lot $ per 1R (forex/gold only)
    def usd_per_R(row):
        if sym=="XAUUSD": return row.sl_dist*1.0
        if sym in ("USDJPY","USDCAD"): return row.sl_dist*1000/row.entry
        if sym in FX: return row.sl_dist*1000
        return np.nan
    T["usd_per_R_001"]=T.apply(usd_per_R,axis=1)
    return pd.concat([T.reset_index(drop=True),F.reset_index(drop=True)],axis=1)

# ---------------- generate ----------------
jobs=[(s,"M15","london_orb") for s in FX+CR]+[(s,"M15","ma_retest") for s in FX+CR] \
    +[(s,"M5","ma_retest") for s in FX]+[(s,"M15","sr_bounce") for s in FX+CR] \
    +[(s,"M15","ict_sweep_fvg") for s in FX+CR]
import os
if os.path.exists(OUT/"all_signals.pkl") and os.environ.get("REGEN")!="1":
    ALL=pd.read_pickle(OUT/"all_signals.pkl")
    ALL=ALL.loc[:,~ALL.columns.duplicated()].copy()
    if "dir_feat" not in ALL: ALL["dir_feat"]=ALL["direction"].astype(float)
    frames=None
else:
    frames=[]
for sym,tf,fam in (jobs if frames is not None else []):
    t=gen_family(sym,tf,fam)
    print(sym,tf,fam,len(t), flush=True)
    if len(t): frames.append(t)
if frames is not None:
    ALL=pd.concat(frames,ignore_index=True)
ALL["entry_time"]=pd.to_datetime(ALL.entry_time)
for rr in RRS: ALL[f"exit_{rr}"]=pd.to_datetime(ALL[f"exit_{rr}"])
ALL.to_pickle(OUT/"all_signals.pkl")
print("TOTAL",len(ALL)); print(ALL.groupby(["family","tf"]).size())

FEATS=[c for c in ALL.columns if c not in
       ["entry_time","exit_time_max","entry","sl_dist","symbol","tf","family","direction","signal_time","usd_per_R_001"]
       and not c.startswith("R_") and not c.startswith("exit_")]
print("FEATS",FEATS)

def make_model(kind):
    if kind=="logreg":
        return make_pipeline(StandardScaler(),LogisticRegression(C=0.1,max_iter=1000))
    return HistGradientBoostingClassifier(max_iter=150,learning_rate=0.05,max_leaf_nodes=15,
                                          min_samples_leaf=40,l2_regularization=1.0,random_state=7)

def pick_threshold(prob,R):
    best=(None,-9)
    for th in np.quantile(prob,np.linspace(0.05,0.9,35)):
        m=prob>=th
        if m.sum()<150 or m.mean()<0.08 or m.mean()>0.75: continue
        e=R[m].mean()
        if e>best[1]: best=(float(th),float(e))
    return best[0] if best[0] is not None else float(np.median(prob))

def portfolio(tr, rr):
    """tr: filtered trades sorted; $100, risk1%, max3 concurrent, max6/day."""
    tr=tr.sort_values("entry_time").reset_index(drop=True)
    eq=100.0; open_until=[]; day_count={}; taken_idx=[]; curve=[]
    et=tr.entry_time.values; xt=tr[f"exit_{rr}"].values; Rv=tr[f"R_{rr}"].values
    days_arr=tr.entry_time.dt.date.values
    for i in range(len(tr)):
        open_until=[x for x in open_until if x>et[i]]
        d=days_arr[i]
        if len(open_until)>=3 or day_count.get(d,0)>=6: continue
        pnl=Rv[i]*0.01*eq; eq+=pnl
        open_until.append(xt[i]); day_count[d]=day_count.get(d,0)+1
        taken_idx.append(i); curve.append((xt[i],eq))
    taken=[tr.iloc[i] for i in taken_idx]
    if not taken: return dict(n_port=0,final_eq=100.0)
    T=pd.DataFrame(taken); C=pd.DataFrame(curve,columns=["t","equity"]).sort_values("t")
    peak=C.equity.cummax(); dd=((C.equity-peak)/peak).min()*100
    # monthly returns, full months only (exclude last partial month in data)
    months=pd.period_range(T.entry_time.min().to_period("M"),"2026-11",freq="M")
    eqm=[]; prev=100.0; mrets=[]
    for m in months:
        end=m.end_time
        e=C[C.t<=end].equity.iloc[-1] if (C.t<=end).any() else prev
        mrets.append((e/prev-1)*100 if prev>0 else np.nan); prev=e; eqm.append(e)
    mrets=np.array(mrets,float)
    days=(T.entry_time.max()-T.entry_time.min()).days+1
    return dict(n_port=len(T),final_eq=float(eq),max_dd_pct=float(dd),
        avg_month_pct=float(np.nanmean(mrets)),median_month_pct=float(np.nanmedian(mrets)),
        pct_months_ge10=float(np.nanmean(mrets>=10)*100),pct_months_pos=float(np.nanmean(mrets>0)*100),
        worst_month_pct=float(np.nanmin(mrets)),best_month_pct=float(np.nanmax(mrets)),
        trades_per_day=float(len(T)/days),n_months=len(mrets))

rows=[]; decomp=[]; imp_rows=[]; placebo_rows=[]
FAMILIES=[("london_orb","M15"),("ma_retest","M15"),("ma_retest","M5"),("sr_bounce","M15"),("ict_sweep_fvg","M15")]
for fam,tf in FAMILIES:
    D=ALL[(ALL.family==fam)&(ALL.tf==tf)].copy()
    test_years=[2025,2026] if tf=="M5" else [2021,2022,2023,2024,2025,2026]
    for rr in RRS:
        Rcol=f"R_{rr}"; D["y"]=(D[Rcol]>0).astype(int)
        # baseline OOS
        oos=D[D.entry_time.dt.year.isin(test_years)]
        base=dict(family=fam,tf=tf,rr=rr,model="baseline",n_oos=len(oos),
                  win_rate=float((oos[Rcol]>0).mean()*100),exp_R=float(oos[Rcol].mean()),
                  auc=np.nan,keep_rate=100.0,threshold=np.nan)
        base.update(portfolio(oos,rr)); rows.append(base)
        for kind in ["logreg","histgb"]:
            probs=np.full(len(D),np.nan); ths=[]; th_by_year={}
            for Y in test_years:
                tr_mask=(D.entry_time< pd.Timestamp(f"{Y}-01-01")-pd.Timedelta(days=5)).values
                te_mask=(D.entry_time.dt.year==Y).values
                if tr_mask.sum()<500 or te_mask.sum()<50: continue
                Xtr=D.loc[tr_mask,FEATS].values; ytr=D.loc[tr_mask,"y"].values; Rtr=D.loc[tr_mask,Rcol].values
                cut=int(len(Xtr)*0.8)
                m0=make_model(kind); m0.fit(Xtr[:cut],ytr[:cut])
                pv=m0.predict_proba(Xtr[cut:])[:,1]
                th=pick_threshold(pv,Rtr[cut:]); ths.append(th); th_by_year[Y]=th
                m=make_model(kind); m.fit(Xtr,ytr)
                probs[te_mask]=m.predict_proba(D.loc[te_mask,FEATS].values)[:,1]
                if Y==test_years[-1] and rr==1.0 and kind=="histgb":
                    pi=permutation_importance(m,D.loc[te_mask,FEATS].values,D.loc[te_mask,"y"].values,
                                              n_repeats=2,random_state=7,scoring="roc_auc")
                    for f,im in zip(FEATS,pi.importances_mean):
                        imp_rows.append(dict(family=fam,tf=tf,feature=f,perm_imp_auc=float(im)))
            D["prob"]=probs
            # per-year threshold application: use median IS threshold (each fold's own would need storing per row)
            # redo properly: store th per row above is cleaner -> approximate with fold ths list aligned to years
            # (ths order == test_years order for years that ran)
            th_row=np.full(len(D),np.nan)
            for Y,th in th_by_year.items():
                th_row[(D.entry_time.dt.year==Y).values]=th
            D["th"]=th_row
            oos=D[D.entry_time.dt.year.isin(test_years)&D.prob.notna()].copy()
            oos["take_flag"]=oos.prob>=oos.th
            sel=oos[oos.take_flag]
            auc=roc_auc_score(oos.y,oos.prob) if oos.y.nunique()>1 else np.nan
            row=dict(family=fam,tf=tf,rr=rr,model=kind,n_oos=len(sel),
                     win_rate=float((sel[Rcol]>0).mean()*100) if len(sel) else np.nan,
                     exp_R=float(sel[Rcol].mean()) if len(sel) else np.nan,
                     auc=float(auc),keep_rate=float(oos.take_flag.mean()*100),
                     threshold=float(np.nanmedian(ths)) if ths else np.nan,
                     n_signals_oos=len(oos))
            row.update(portfolio(sel,rr)); rows.append(row)
            # placebo: shuffle take-set
            Rall=oos[Rcol].values; k=int(oos.take_flag.sum())
            if k>30:
                draws=[]
                for _ in range(10):
                    keys=rng.random((100,len(Rall)))
                    part=np.argpartition(keys,k,axis=1)[:,:k]
                    draws.append(Rall[part].mean(axis=1))
                draws=np.concatenate(draws)
                placebo_rows.append(dict(family=fam,tf=tf,rr=rr,model=kind,k=k,
                    exp_R=float(sel[Rcol].mean()),placebo_mean=float(draws.mean()),
                    p_exp=float((draws>=sel[Rcol].mean()).mean())))
            # decomposition for RR in (0.5,1,2) histgb/logreg
            if rr in (0.5,1.0,2.0,3.0):
                for sym,g in sel.groupby("symbol"):
                    decomp.append(dict(family=fam,tf=tf,rr=rr,model=kind,dim="symbol",key=sym,
                                       n=len(g),exp_R=float(g[Rcol].mean()),sum_R=float(g[Rcol].sum()),
                                       win_rate=float((g[Rcol]>0).mean()*100)))
                for yr,g in sel.groupby(sel.entry_time.dt.year):
                    decomp.append(dict(family=fam,tf=tf,rr=rr,model=kind,dim="year",key=str(yr),
                                       n=len(g),exp_R=float(g[Rcol].mean()),sum_R=float(g[Rcol].sum()),
                                       win_rate=float((g[Rcol]>0).mean()*100)))
                # ex-best symbol
                if sel.symbol.nunique()>2:
                    sums=sel.groupby("symbol")[Rcol].sum(); best=sums.idxmax()
                    ex=sel[sel.symbol!=best]
                    decomp.append(dict(family=fam,tf=tf,rr=rr,model=kind,dim="ex_best_symbol",key=best,
                                       n=len(ex),exp_R=float(ex[Rcol].mean()),sum_R=float(ex[Rcol].sum()),
                                       win_rate=float((ex[Rcol]>0).mean()*100)))
            print(fam,tf,rr,kind,"n",len(sel),"win",round(row["win_rate"],1),"expR",round(row["exp_R"],4),
                  "auc",round(float(auc),3),"keep",round(row["keep_rate"],1),flush=True)

RES=pd.DataFrame(rows); RES.to_csv(OUT/"results.csv",index=False)
pd.DataFrame(decomp).to_csv(OUT/"decomposition.csv",index=False)
pd.DataFrame(imp_rows).to_csv(OUT/"feature_importance.csv",index=False)
pd.DataFrame(placebo_rows).to_csv(OUT/"placebo.csv",index=False)
print(RES.to_string())
