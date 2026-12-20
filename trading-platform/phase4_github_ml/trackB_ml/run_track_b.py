"""Track B: proper ML (triple-barrier classifiers + Donchian meta-labeling).
Own code only; no third-party repo code executed/imported.
Data: canonical primary CSVs + 2026-12-13 refresh (keep-last), XAUUSD spot hole patch.
Charges = 0 per user rule (gross R). RR>=1, long+short, demo/paper only.
Validation: purged walk-forward. IS folds (test 2016-18, 2019-20) choose threshold;
final OOS 2021+ in 2y blocks, retrain on past only, purge by label exit time + embargo.
"""
import os, json, warnings, time
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, accuracy_score, log_loss
from xgboost import XGBClassifier

FG = "/home/hatch/workspace/forex-gold"; TP = "/home/hatch/workspace/trading-platform"
OUT = os.path.dirname(os.path.abspath(__file__))
SYMS = ["EURUSD","USDJPY","GBPUSD","AUDUSD","USDCAD","XAUUSD","BTC","ETH","SOL"]
FILE = {"BTC":"BTCUSDT","ETH":"ETHUSDT","SOL":"SOLUSDT"}
FOREX = ["EURUSD","USDJPY","GBPUSD","AUDUSD","USDCAD"]
CRYPTO = ["BTC","ETH","SOL"]
TF_DAYS = {"W1":7,"D1":1,"H4":1/6,"H1":1/24}
START = {"W1":"2000-01-01","D1":"2000-01-01","H4":"2011-01-01","H1":"2011-01-01"}
HORIZON = {"D1":20,"H4":30,"H1":48}   # time barrier bars
RNG = np.random.default_rng(42)

def primary_path(sym, tf):
    if sym == "XAUUSD":
        name = {"W1":"XAUUSD_W1_from_D1","D1":"XAUUSD_D1_long","H4":"XAUUSD_H4_merged",
                "H1":"XAUUSD_H1_merged"}[tf]
        return f"{FG}/spot-max/{name}.csv"
    return f"{FG}/multi-asset/data/{FILE.get(sym,sym)}_{tf}.csv"

def load(sym, tf):
    df = pd.read_csv(primary_path(sym,tf), parse_dates=["datetime_utc"])
    for tag in ("2026-12-10","2026-12-13"):
        r = f"{TP}/data/{FILE.get(sym,sym)}_{tf}_refresh_{tag}.csv"
        if os.path.exists(r):
            df = pd.concat([df, pd.read_csv(r, parse_dates=["datetime_utc"])], ignore_index=True)
    if sym=="XAUUSD" and tf in ("D1","W1"):
        alt = pd.read_csv(f"{FG}/spot-max/forexsb_XAUUSD_D1_from_H1.csv", parse_dates=["datetime_utc"])
        if tf=="D1":
            have=set(df.datetime_utc)
            add=alt[(alt.datetime_utc>="2025-09-01")&(alt.datetime_utc<="2025-10-31")&(~alt.datetime_utc.isin(have))]
            df=pd.concat([df,add],ignore_index=True)
        else:
            d1=load("XAUUSD","D1")
            agg=(d1.set_index("datetime_utc").resample("W-FRI",label="right",closed="right")
                 .agg(open=("open","first"),high=("high","max"),low=("low","min"),
                      close=("close","last"),volume=("volume","sum")).dropna().reset_index())
            add=agg[(agg.datetime_utc>="2025-09-12")&(agg.datetime_utc<="2025-10-31")]
            df=pd.concat([df,add],ignore_index=True)
    df=df.sort_values("datetime_utc",kind="stable").drop_duplicates("datetime_utc",keep="last").reset_index(drop=True)
    return df[["datetime_utc","open","high","low","close","volume"]]

# ---------------- features (all known at close of bar i) ----------------
def rsi(c, n=14):
    d=np.diff(c,prepend=c[0]); up=np.where(d>0,d,0.); dn=np.where(d<0,-d,0.)
    au=pd.Series(up).ewm(alpha=1/n,adjust=False).mean().values
    ad=pd.Series(dn).ewm(alpha=1/n,adjust=False).mean().values
    return 100-100/(1+au/np.maximum(ad,1e-12))

def base_arrays(df):
    o,h,l,c,v=[df[x].values.astype(float) for x in ("open","high","low","close","volume")]
    pc=np.roll(c,1); pc[0]=c[0]
    tr=np.maximum(h-l,np.maximum(np.abs(h-pc),np.abs(l-pc)))
    atr=pd.Series(tr).ewm(alpha=1/14,adjust=False).mean().values
    return o,h,l,c,v,atr

def features(sym, tf, df, htf_df=None):
    o,h,l,c,v,atr = base_arrays(df)
    cs=pd.Series(c); n=len(c); F={}
    lc=np.log(c)
    for k in (1,3,5,10,20,60):
        r=np.full(n,np.nan); r[k:]=lc[k:]-lc[:-k]; F[f"ret{k}"]=r
    F["ret10_atrnorm"]=F["ret10"]/np.maximum(atr/c*np.sqrt(10),1e-9)
    F["atr_pct"]=atr/c
    F["atr_ratio"]=atr/pd.Series(atr).rolling(100).mean().values
    F["rsi14"]=(rsi(c)-50)/50
    ema12=cs.ewm(span=12,adjust=False).mean().values; ema26=cs.ewm(span=26,adjust=False).mean().values
    macd=ema12-ema26; sig=pd.Series(macd).ewm(span=9,adjust=False).mean().values
    F["macd_atr"]=macd/np.maximum(atr,1e-12); F["macdhist_atr"]=(macd-sig)/np.maximum(atr,1e-12)
    ma20=cs.rolling(20).mean().values; sd20=cs.rolling(20).std().values
    F["bb_pctb"]=(c-(ma20-2*sd20))/np.maximum(4*sd20,1e-12)-0.5
    F["bb_width_atr"]=4*sd20/np.maximum(atr,1e-12)
    for k in (20,55):
        hi=pd.Series(h).rolling(k).max().shift(1).values
        lo=pd.Series(l).rolling(k).min().shift(1).values
        F[f"donch_pos{k}"]=(c-lo)/np.maximum(hi-lo,1e-12)-0.5
        F[f"dist_hi{k}_atr"]=(hi-c)/np.maximum(atr,1e-12)
        F[f"dist_lo{k}_atr"]=(c-lo)/np.maximum(atr,1e-12)
    for k in (20,50,200):
        e=cs.ewm(span=k,adjust=False).mean().values
        F[f"ema{k}_dist_atr"]=(c-e)/np.maximum(atr,1e-12)
    e20=cs.ewm(span=20,adjust=False).mean().values; e50=cs.ewm(span=50,adjust=False).mean().values
    e200=cs.ewm(span=200,adjust=False).mean().values
    F["ema20_50_atr"]=(e20-e50)/np.maximum(atr,1e-12)
    F["ema50_200_atr"]=(e50-e200)/np.maximum(atr,1e-12)
    rng=np.maximum(h-l,1e-12)
    F["bar_range_atr"]=rng/np.maximum(atr,1e-12)
    F["body_frac"]=(c-o)/rng; F["close_loc"]=(c-l)/rng-0.5
    F["upper_wick_atr"]=(h-np.maximum(o,c))/np.maximum(atr,1e-12)
    F["lower_wick_atr"]=(np.minimum(o,c)-l)/np.maximum(atr,1e-12)
    r1=np.diff(lc,prepend=lc[0])
    rv20=pd.Series(r1).rolling(20).std().values; rv100=pd.Series(r1).rolling(100).std().values
    F["vol_regime"]=rv20/np.maximum(rv100,1e-12)
    # confirmed fractal swings (k=2, usable from centre+2): distance to S/R
    sh=np.zeros(n,bool); sl=np.zeros(n,bool)
    sh[2:-2]=(h[2:-2]>h[1:-3])&(h[2:-2]>h[:-4])&(h[2:-2]>=h[3:-1])&(h[2:-2]>=h[4:])
    sl[2:-2]=(l[2:-2]<l[1:-3])&(l[2:-2]<l[:-4])&(l[2:-2]<=l[3:-1])&(l[2:-2]<=l[4:])
    for name,mask,arr in (("sh",sh,h),("sl",sl,l)):
        idx=np.where(mask)[0]; avail=idx+2
        pos=np.searchsorted(avail,np.arange(n),side="right")-1
        dist=np.full(n,np.nan); age=np.full(n,np.nan); ok=pos>=0
        dist[ok]=(arr[idx[pos[ok]]]-c[ok])/np.maximum(atr[ok],1e-12)
        age[ok]=np.log1p(np.arange(n)[ok]-idx[pos[ok]])
        F[f"dist_{name}_atr"]=dist; F[f"age_{name}"]=age
    lv=np.log1p(np.maximum(v,0)); lvs=pd.Series(lv)
    F["vol_z"]=(lv-lvs.rolling(50).mean().values)/np.maximum(lvs.rolling(50).std().values,1e-9)
    t=df.datetime_utc
    F["dow_sin"]=np.sin(2*np.pi*t.dt.dayofweek.values/7); F["dow_cos"]=np.cos(2*np.pi*t.dt.dayofweek.values/7)
    F["hour_sin"]=np.sin(2*np.pi*t.dt.hour.values/24); F["hour_cos"]=np.cos(2*np.pi*t.dt.hour.values/24)
    F["month_sin"]=np.sin(2*np.pi*t.dt.month.values/12); F["month_cos"]=np.cos(2*np.pi*t.dt.month.values/12)
    F["is_crypto"]=np.full(n,1.0 if sym in CRYPTO else 0.0)
    F["is_gold"]=np.full(n,1.0 if sym=="XAUUSD" else 0.0)
    # HTF trend features, only from HTF bars already closed
    for k in ("htf_ret","htf_ema_dist_atr","htf_rsi","htf_donch_pos"):
        F[k]=np.full(n,np.nan)
    if htf_df is not None:
        ho,hh,hl,hc,hv,hatr=base_arrays(htf_df)
        hcs=pd.Series(hc); hema=hcs.ewm(span=20,adjust=False).mean().values
        hret=np.full(len(hc),np.nan); hret[4:]=np.log(hc[4:]/hc[:-4])
        hhi=pd.Series(hh).rolling(20).max().shift(1).values
        hlo=pd.Series(hl).rolling(20).min().shift(1).values
        hpos=(hc-hlo)/np.maximum(hhi-hlo,1e-12)-0.5
        htf_days = 7 if len(htf_df) and (htf_df.datetime_utc.diff().median()>pd.Timedelta(days=2)) else 1
        avail=(htf_df.datetime_utc+pd.Timedelta(days=htf_days)).values.astype("datetime64[s]").astype(np.int64)
        tt=t.values.astype("datetime64[s]").astype(np.int64)
        pos=np.searchsorted(avail,tt,side="right")-1; ok=pos>=0
        F["htf_ret"][ok]=hret[pos[ok]]
        F["htf_ema_dist_atr"][ok]=((hc-hema)/np.maximum(hatr,1e-12))[pos[ok]]
        F["htf_rsi"][ok]=((rsi(hc)-50)/50)[pos[ok]]
        F["htf_donch_pos"][ok]=hpos[pos[ok]]
    X=pd.DataFrame(F)
    X=X.replace([np.inf,-np.inf],np.nan)
    # clip extremes (fixed bounds, no fitting -> no leak)
    X=X.clip(lower=-10,upper=10)
    return X

HTF = {"D1":"W1","H4":"D1","H1":"D1","W1":None}
_cache={}
def get_series(sym,tf):
    if (sym,tf) not in _cache:
        df=load(sym,tf)
        htf=load(sym,HTF[tf]) if HTF[tf] else None
        X=features(sym,tf,df,htf)
        _cache[(sym,tf)]=(df,X)
    return _cache[(sym,tf)]

# ---------------- triple-barrier labels ----------------
def triple_barrier(df, atr, direction, rr, horizon):
    """Entry next open; SL 1.5ATR, TP rr*1.5ATR; both-hit -> SL; gap fills at open.
    Returns label(1=TP first), R, exit_idx, reason code 0=sl,1=tp,2=timeout."""
    o,h,l,c=[df[x].values.astype(float) for x in ("open","high","low","close")]
    n=len(c); d=direction
    entry=np.full(n,np.nan); entry[:-1]=o[1:]
    risk=1.5*atr
    sl=entry-d*risk; tp=entry+d*rr*risk
    lab=np.zeros(n); R=np.full(n,np.nan); exi=np.full(n,-1); reason=np.full(n,2)
    unresolved=np.ones(n,bool); unresolved[-1]=False
    for k in range(1,horizon+1):
        idx=np.arange(n-k)  # signal i, bar j=i+k
        act=unresolved[:n-k]
        if not act.any(): break
        ii=idx[act]; j=ii+k
        oj,hj,lj=o[j],h[j],l[j]
        if d==1:
            gap_sl=oj<=sl[ii]; gap_tp=(~gap_sl)&(oj>=tp[ii])
            hit_sl=(~gap_sl)&(~gap_tp)&(lj<=sl[ii])
            hit_tp=(~gap_sl)&(~gap_tp)&(~hit_sl)&(hj>=tp[ii])
        else:
            gap_sl=oj>=sl[ii]; gap_tp=(~gap_sl)&(oj<=tp[ii])
            hit_sl=(~gap_sl)&(~gap_tp)&(hj>=sl[ii])
            hit_tp=(~gap_sl)&(~gap_tp)&(~hit_sl)&(lj<=tp[ii])
        for mask,px,lb,rc in ((gap_sl,oj,0,0),(gap_tp,oj,1,1),(hit_sl,sl[ii],0,0),(hit_tp,tp[ii],1,1)):
            sel=ii[mask]
            if len(sel):
                R[sel]=d*(px[mask]-entry[sel])/risk[sel]; lab[sel]=lb; exi[sel]=sel+k; reason[sel]=rc
                unresolved[sel]=False
    # timeout at close of entry+horizon-1
    ii=np.where(unresolved)[0]; j=np.minimum(ii+horizon,n-1)
    ok=ii<n-1
    ii,j=ii[ok],j[ok]
    R[ii]=d*(c[j]-entry[ii])/risk[ii]; exi[ii]=j; reason[ii]=2; lab[ii]=0
    return lab,R,exi,reason,entry,risk

def build_dataset(tf, rr):
    """Pooled long/short samples. One row per symbol/bar/side."""
    rows=[]
    for sym in SYMS:
        df,X=get_series(sym,tf)
        _,_,_,_,_,atr=base_arrays(df)
        for d in (1,-1):
            lab,R,exi,reason,entry,risk=triple_barrier(df,atr,d,rr,HORIZON[tf])
            m=pd.DataFrame(dict(symbol=sym,tf=tf,direction=d,signal_time=df.datetime_utc.values,
                                entry_time=np.roll(df.datetime_utc.values,-1),
                                exit_time=df.datetime_utc.values[np.maximum(exi,0)],
                                entry=entry,risk_dist=risk,label=lab,R=R,reason=reason))
            m=pd.concat([m,X.reset_index(drop=True)],axis=1)
            rows.append(m)
    ds=pd.concat(rows,ignore_index=True)
    ds=ds[ds.signal_time>=START[tf]].dropna(subset=["R"]).reset_index(drop=True)
    # require feature warmup: drop rows with many NaNs, fill rest 0 (fixed, no fit)
    feat=[c for c in ds.columns if c not in
          ("symbol","tf","direction","signal_time","entry_time","exit_time","entry","risk_dist","label","R","reason")]
    ds=ds[ds[feat].isna().mean(axis=1)<0.2].reset_index(drop=True)
    ds[feat]=ds[feat].fillna(0.0)
    return ds,feat

# ---------------- models / walk-forward ----------------
def make_model(name):
    if name=="xgb":
        return XGBClassifier(n_estimators=300,max_depth=3,learning_rate=0.05,subsample=0.8,
                             colsample_bytree=0.8,reg_lambda=2.0,min_child_weight=5,
                             eval_metric="logloss",n_jobs=2,random_state=42)
    if name=="hgb":
        return HistGradientBoostingClassifier(max_iter=250,learning_rate=0.05,max_leaf_nodes=15,
                                              l2_regularization=1.0,random_state=42)
    return make_pipeline(StandardScaler(),LogisticRegression(C=0.1,max_iter=1000))

IS_FOLDS=[("2016-01-01","2019-01-01"),("2019-01-01","2021-01-01")]
OOS_BLOCKS=[("2021-01-01","2023-01-01"),("2023-01-01","2025-01-01"),("2025-01-01","2027-01-01")]

def wf_predict(ds,feat,model_name,tf,stride=1):
    """Returns ds rows in IS-test + OOS with p (per side-model), period tag.
    Train: signal_time < fold start, label exit_time < fold start (purge),
    plus embargo: signal_time < fold_start - horizon*tf_days."""
    out=[]
    embargo=pd.Timedelta(days=HORIZON.get(tf,20)*TF_DAYS[tf])
    for period,folds in (("IS",IS_FOLDS),("OOS",OOS_BLOCKS)):
        for a,b in folds:
            a,b=pd.Timestamp(a),pd.Timestamp(b)
            for d in (1,-1):
                sub=ds[ds.direction==d]
                tr=sub[(sub.signal_time<a-embargo)&(sub.exit_time<a)]
                te=sub[(sub.signal_time>=a)&(sub.signal_time<b)]
                if stride>1: tr=tr.iloc[::stride]
                if len(tr)<500 or len(te)==0 or tr.label.nunique()<2: continue
                mdl=make_model(model_name); mdl.fit(tr[feat].values,tr.label.values)
                te=te.copy(); te["p"]=mdl.predict_proba(te[feat].values)[:,1]
                te["period"]=period; te["fold"]=str(a.date())
                te["model"]=model_name
                out.append(te)
    return pd.concat(out,ignore_index=True) if out else pd.DataFrame()

def taken_trades(pred,thr):
    """Pick higher-p side per symbol/signal_time if p>thr."""
    piv=pred.pivot_table(index=["symbol","signal_time"],columns="direction",values="p",aggfunc="first")
    # merge back: choose side
    pred=pred.copy()
    key=pred.set_index(["symbol","signal_time"])
    # faster: sort by p desc, drop dup symbol/time
    s=pred.sort_values("p",ascending=False).drop_duplicates(["symbol","signal_time"])
    return s[s.p>thr].sort_values("entry_time").reset_index(drop=True)

def trade_stats(tr):
    if len(tr)==0: return dict(n=0,expR=np.nan,win=np.nan,totalR=0.0)
    return dict(n=int(len(tr)),expR=float(tr.R.mean()),win=float((tr.R>0).mean()),
                totalR=float(tr.R.sum()),tp_rate=float((tr.reason==1).mean()) if "reason" in tr else np.nan,
                medR=float(tr.R.median()))

# ---------------- portfolio (0.5% risk, 10k, max5, 1/symbol, MTM month-end) ----------------
_d1close={}
def portfolio(trades,start,end,risk_pct=0.005,max_conc=5,capital=10000.0):
    start,end=pd.Timestamp(start),pd.Timestamp(end)
    df=trades[(trades.entry_time>=start)&(trades.entry_time<end)].sort_values("entry_time")
    equity=capital; open_pos=[]; taken=[]
    for tr in df.itertuples():
        still=[]
        for p in open_pos:
            if p["exit_time"]<=tr.entry_time: equity+=p["risk_amt"]*p["R"]
            else: still.append(p)
        open_pos=still
        if len(open_pos)>=max_conc: continue
        if any(p["symbol"]==tr.symbol for p in open_pos): continue
        p=dict(symbol=tr.symbol,direction=tr.direction,entry_time=tr.entry_time,exit_time=tr.exit_time,
               entry=tr.entry,risk_dist=tr.risk_dist,R=tr.R,risk_amt=risk_pct*equity)
        open_pos.append(p); taken.append(p)
    mes=pd.date_range(start,end-pd.Timedelta(days=1),freq="ME")
    eqs=[]
    for me in mes:
        eq=capital+sum(p["risk_amt"]*p["R"] for p in taken if p["exit_time"]<=me)
        for p in taken:
            if p["entry_time"]<=me<p["exit_time"]:
                if p["symbol"] not in _d1close:
                    d1,_=get_series(p["symbol"],"D1")
                    _d1close[p["symbol"]]=(d1.datetime_utc.values.astype("datetime64[s]").astype(np.int64),
                                            d1.close.values.astype(float))
                t,c=_d1close[p["symbol"]]
                pos=np.searchsorted(t,int(me.timestamp()),side="right")-1
                px=c[max(pos,0)]
                eq+=p["risk_amt"]*p["direction"]*(px-p["entry"])/p["risk_dist"]
        eqs.append(eq)
    eqs=np.array(eqs); rets=np.diff(np.concatenate([[capital],eqs]))/np.concatenate([[capital],eqs[:-1]])
    peak=np.maximum.accumulate(np.concatenate([[capital],eqs]))
    dd=float(np.min(np.concatenate([[capital],eqs])/peak-1)) if len(eqs) else 0.
    monthly=pd.DataFrame(dict(month=[str(m.date())[:7] for m in mes],equity=eqs,ret=rets))
    summ=dict(final=float(eqs[-1]) if len(eqs) else capital,n_taken=len(taken),months=len(monthly),
              pos_months=float((monthly.ret>0).mean()) if len(monthly) else np.nan,
              pos_months_active=float((monthly[monthly.ret!=0].ret>0).mean()) if (monthly.ret!=0).any() else np.nan,
              worst_month=float(np.min(rets)) if len(rets) else np.nan,
              median_month=float(np.median(rets)) if len(rets) else np.nan,dd_mtm=dd)
    return summ,monthly,taken

# ---------------- Donchian signals + exits (meta-labeling / baseline) ----------------
COOLDOWN={"W1":2,"D1":5}; MAXHOLD={"W1":52,"D1":90}
def donchian_trades(sym,tf,exit_kind):
    df,X=get_series(sym,tf); o,h,l,c,v,atr=base_arrays(df); n=len(c)
    hi=pd.Series(h).rolling(20).max().shift(1).values
    lo=pd.Series(l).rolling(20).min().shift(1).values
    sigs=[]; last={1:-10**9,-1:-10**9}
    for i in range(21,n-1):
        d=0
        if c[i]>hi[i] and c[i-1]<=hi[i-1]: d=1
        elif c[i]<lo[i] and c[i-1]>=lo[i-1]: d=-1
        if d and i-last[d]>=COOLDOWN[tf] and df.datetime_utc.iloc[i]>=pd.Timestamp(START[tf]):
            sigs.append((i,d)); last[d]=i
    trades=[]; busy=-1
    for i,d in sigs:
        e=i+1
        if e<=busy or e>=n: continue
        entry=o[e]; a=atr[i]; risk=1.5*a; sl=entry-d*risk
        tp=entry+d*3*risk if exit_kind=="fixed_3r" else None
        stop=sl; extreme=entry; exit_px=exit_i=None; reason="timeout"
        last_i=min(n-1,e+MAXHOLD[tf])
        for j in range(e,last_i+1):
            oj,hj,lj,cj=o[j],h[j],l[j],c[j]
            if (d==1 and oj<=stop) or (d==-1 and oj>=stop): exit_px,exit_i,reason=oj,j,"gap_sl"; break
            if tp is not None and ((d==1 and oj>=tp) or (d==-1 and oj<=tp)): exit_px,exit_i,reason=oj,j,"gap_tp"; break
            hit_sl=lj<=stop if d==1 else hj>=stop
            hit_tp=tp is not None and (hj>=tp if d==1 else lj<=tp)
            if hit_sl: exit_px,exit_i,reason=stop,j,"sl"; break
            if hit_tp: exit_px,exit_i,reason=tp,j,"tp"; break
            extreme=max(extreme,hj) if d==1 else min(extreme,lj)
            if exit_kind=="atr_trail":
                cand=extreme-d*2.5*a
                stop=max(stop,cand) if d==1 else min(stop,cand)
            if j==last_i: exit_px,exit_i,reason=cj,j,"timeout"
        if exit_px is None: continue
        busy=exit_i
        breakout=((c[i]-hi[i]) if d==1 else (lo[i]-c[i]))/max(a,1e-12)
        row=dict(symbol=sym,tf=tf,exit_kind=exit_kind,direction=d,signal_idx=i,
                 signal_time=df.datetime_utc.iloc[i],entry_time=df.datetime_utc.iloc[e],
                 exit_time=df.datetime_utc.iloc[exit_i],entry=float(entry),risk_dist=float(risk),
                 R=float(d*(exit_px-entry)/risk),reason=reason,breakout_atr=float(breakout))
        for col in X.columns: row[col]=float(X[col].iloc[i]) if np.isfinite(X[col].iloc[i]) else 0.0
        trades.append(row)
    return pd.DataFrame(trades)

def meta_wf(trades,feat,model_name):
    """P(R>0) filter, same IS/OOS folds, purge by exit_time."""
    out=[]; embargo=pd.Timedelta(days=30)
    for period,folds in (("IS",IS_FOLDS),("OOS",OOS_BLOCKS)):
        for a,b in folds:
            a,b=pd.Timestamp(a),pd.Timestamp(b)
            tr=trades[(trades.signal_time<a-embargo)&(trades.exit_time<a)]
            te=trades[(trades.signal_time>=a)&(trades.signal_time<b)].copy()
            if len(tr)<100 or len(te)==0: continue
            y=(tr.R>0).astype(int)
            if y.nunique()<2: continue
            mdl=make_model(model_name); mdl.fit(tr[feat].values,y.values)
            te["p"]=mdl.predict_proba(te[feat].values)[:,1]; te["period"]=period; te["model"]=model_name
            out.append(te)
    return pd.concat(out,ignore_index=True) if out else pd.DataFrame()

def main():
    t0=time.time(); summary={}; all_rows=[]; split_rows=[]; calib_rows=[]; thr_rows=[]
    configs=[("D1",3.0),("D1",1.0),("H4",3.0),("H4",1.0)]
    models=["xgb","hgb","logreg"]
    pred_store={}
    for tf,rr in configs:
        ds,feat=build_dataset(tf,rr)
        print(f"[{time.time()-t0:.0f}s] dataset {tf} RR{rr}: {len(ds)} rows, TP-rate {ds.label.mean():.3f}",flush=True)
        grid=[0.20,0.25,0.30,0.35,0.40] if rr==3 else [0.42,0.46,0.50,0.54,0.58]
        min_n=200 if tf=="D1" else 800
        for mn in models:
            pred=wf_predict(ds,feat,mn,tf,stride=2 if tf=="H4" else 1)
            pred_store[(tf,rr,mn)]=(pred,feat)
            is_p=pred[pred.period=="IS"]; oos_p=pred[pred.period=="OOS"]
            # threshold on IS only
            best=None
            for thr in grid:
                tr=taken_trades(is_p,thr); st=trade_stats(tr)
                thr_rows.append(dict(tf=tf,rr=rr,model=mn,thr=thr,**{f"is_{k}":v for k,v in st.items()}))
                if st["n"]>=min_n and (best is None or st["expR"]>best[1]["expR"]): best=(thr,st)
            if best is None:
                thr=grid[len(grid)//2]; is_st=trade_stats(taken_trades(is_p,thr))
            else: thr,is_st=best
            oos_tr=taken_trades(oos_p,thr); oos_st=trade_stats(oos_tr)
            # classifier accuracy/AUC on all OOS bars (per side pooled)
            auc=roc_auc_score(oos_p.label,oos_p.p)
            acc=accuracy_score(oos_p.label,(oos_p.p>0.5).astype(int))
            base_rate=oos_p.label.mean()
            port,monthly,_=portfolio(oos_tr,"2021-01-01","2026-12-13")
            forex_tr=oos_tr[oos_tr.symbol.isin(FOREX)]
            row=dict(tf=tf,rr=rr,model=mn,thr=thr,is_n=is_st["n"],is_expR=is_st["expR"],
                     oos_n=oos_st["n"],oos_expR=oos_st["expR"],oos_win=oos_st["win"],oos_tp=oos_st["tp_rate"],
                     oos_totalR=oos_st["totalR"],auc_oos=auc,acc_oos=acc,base_tp_rate=base_rate,
                     forex_n=len(forex_tr),forex_expR=float(forex_tr.R.mean()) if len(forex_tr) else np.nan,
                     **{f"port_{k}":v for k,v in port.items()})
            all_rows.append(row)
            print(f"  {mn} thr={thr} IS n={is_st['n']} exp={is_st['expR']:+.3f} | OOS n={oos_st['n']} "
                  f"exp={oos_st['expR']:+.3f} win={oos_st['win']:.3f} AUC={auc:.3f} acc={acc:.3f} "
                  f"port final={port['final']:.0f} posm={port['pos_months']:.2f} worst={port['worst_month']:.3f} "
                  f"forex_exp={row['forex_expR']:+.3f}({len(forex_tr)})",flush=True)
            monthly.to_csv(f"{OUT}/monthly_ml_{tf}_rr{rr:g}_{mn}_oos.csv",index=False)
            oos_tr[["symbol","tf","direction","signal_time","entry_time","exit_time","entry","risk_dist","R","reason","p"]]\
                .to_csv(f"{OUT}/trades_ml_{tf}_rr{rr:g}_{mn}_oos.csv",index=False)
            # splits
            for grp,mask in [("long",oos_tr.direction==1),("short",oos_tr.direction==-1),
                             ("forex",oos_tr.symbol.isin(FOREX)),("gold",oos_tr.symbol=="XAUUSD"),
                             ("crypto",oos_tr.symbol.isin(CRYPTO))]+[(s,oos_tr.symbol==s) for s in SYMS]:
                sub=oos_tr[mask]; st=trade_stats(sub)
                split_rows.append(dict(tf=tf,rr=rr,model=mn,group=grp,**st))
            # calibration deciles OOS
            q=pd.qcut(oos_p.p,10,duplicates="drop")
            cal=oos_p.groupby(q,observed=True).agg(n=("label","size"),p_mean=("p","mean"),
                                                   tp_rate=("label","mean"),expR=("R","mean")).reset_index(drop=True)
            cal["tf"]=tf; cal["rr"]=rr; cal["model"]=mn; calib_rows.append(cal)
    pd.DataFrame(all_rows).to_csv(f"{OUT}/ml_primary_results.csv",index=False)
    pd.DataFrame(split_rows).to_csv(f"{OUT}/ml_primary_splits.csv",index=False)
    pd.DataFrame(thr_rows).to_csv(f"{OUT}/ml_threshold_is.csv",index=False)
    pd.concat(calib_rows).to_csv(f"{OUT}/ml_calibration_oos.csv",index=False)
    summary["primary"]=all_rows

    # ---- permutation importance (predefined: XGB RR3 D1 & H4, OOS blocks refit) ----
    imp_rows=[]
    for tf in ("D1","H4"):
        ds,feat=build_dataset(tf,3.0)
        embargo=pd.Timedelta(days=HORIZON[tf]*TF_DAYS[tf])
        for a,b in OOS_BLOCKS:
            a,b=pd.Timestamp(a),pd.Timestamp(b)
            for d in (1,-1):
                sub=ds[ds.direction==d]
                tr=sub[(sub.signal_time<a-embargo)&(sub.exit_time<a)]
                te=sub[(sub.signal_time>=a)&(sub.signal_time<b)]
                if tf=="H4": tr=tr.iloc[::2]; te=te.iloc[::4]
                mdl=make_model("xgb"); mdl.fit(tr[feat].values,tr.label.values)
                Xte=te[feat].values.copy(); y=te.label.values
                base=roc_auc_score(y,mdl.predict_proba(Xte)[:,1])
                gain=mdl.feature_importances_
                for j,f in enumerate(feat):
                    Xp=Xte.copy(); Xp[:,j]=RNG.permutation(Xp[:,j])
                    auc_p=roc_auc_score(y,mdl.predict_proba(Xp)[:,1])
                    imp_rows.append(dict(tf=tf,fold=str(a.date()),direction=d,feature=f,
                                         perm_auc_drop=base-auc_p,gain=float(gain[j]),base_auc=base))
        print(f"[{time.time()-t0:.0f}s] importance {tf} done",flush=True)
    imp=pd.DataFrame(imp_rows); imp.to_csv(f"{OUT}/feature_importance.csv",index=False)
    summary["importance_top"]=imp.groupby(["tf","feature"]).perm_auc_drop.mean().reset_index()\
        .sort_values(["tf","perm_auc_drop"],ascending=[True,False]).groupby("tf").head(10).to_dict("records")

    # ---- meta-labeling + baseline ----
    meta_rows=[]; base_store={}
    donch={}
    for tf,ek in (("W1","fixed_3r"),("D1","atr_trail"),("D1","fixed_3r")):
        tr=pd.concat([donchian_trades(s,tf,ek) for s in SYMS],ignore_index=True)
        donch[(tf,ek)]=tr
        oos=tr[(tr.entry_time>="2021-01-01")]
        port,monthly,_=portfolio(oos,"2021-01-01","2026-12-13")
        st=trade_stats(oos); fx=oos[oos.symbol.isin(FOREX)]
        meta_rows.append(dict(kind="baseline_unfiltered",tf=tf,exit_kind=ek,model="-",thr=np.nan,
                              oos_n=st["n"],oos_expR=st["expR"],oos_win=st["win"],
                              forex_n=len(fx),forex_expR=float(fx.R.mean()),
                              long_expR=float(oos[oos.direction==1].R.mean()),long_n=int((oos.direction==1).sum()),
                              short_expR=float(oos[oos.direction==-1].R.mean()),short_n=int((oos.direction==-1).sum()),
                              **{f"port_{k}":v for k,v in port.items()}))
        print(f"BASE {tf} {ek}: OOS n={st['n']} exp={st['expR']:+.3f} win={st['win']:.3f} "
              f"final={port['final']:.0f} posm={port['pos_months']:.2f} worst={port['worst_month']:.3f} dd={port['dd_mtm']:.3f}",flush=True)
    # combined baseline W1 fixed3 + D1 atr_trail
    comb=pd.concat([donch[("W1","fixed_3r")],donch[("D1","atr_trail")]],ignore_index=True)
    comb_oos=comb[comb.entry_time>="2021-01-01"]
    port,monthly,_=portfolio(comb_oos,"2021-01-01","2026-12-13")
    monthly.to_csv(f"{OUT}/monthly_baseline_combined_oos.csv",index=False)
    st=trade_stats(comb_oos)
    meta_rows.append(dict(kind="baseline_combined",tf="W1+D1",exit_kind="fixed3+atrtrail",model="-",thr=np.nan,
                          oos_n=st["n"],oos_expR=st["expR"],oos_win=st["win"],
                          forex_n=int(comb_oos.symbol.isin(FOREX).sum()),
                          forex_expR=float(comb_oos[comb_oos.symbol.isin(FOREX)].R.mean()),
                          **{f"port_{k}":v for k,v in port.items()}))
    print(f"BASE combined: n={st['n']} exp={st['expR']:+.3f} final={port['final']:.0f} posm={port['pos_months']:.2f} "
          f"worst={port['worst_month']:.3f} dd={port['dd_mtm']:.3f}",flush=True)
    summary["baseline_combined_port"]=port

    feat_cols=[c for c in donch[("D1","atr_trail")].columns if c not in
               ("symbol","tf","exit_kind","direction","signal_idx","signal_time","entry_time","exit_time",
                "entry","risk_dist","R","reason")]
    # direction-aware meta features
    def add_meta_feats(tr):
        tr=tr.copy()
        tr["dir_x_htf_ema"]=tr.direction*tr.htf_ema_dist_atr
        tr["dir_x_ema50_200"]=tr.direction*tr.ema50_200_atr
        tr["dir_x_ret20"]=tr.direction*tr.ret20
        tr["dir_x_donch_pos20"]=tr.direction*tr.donch_pos20
        return tr
    mfeat=feat_cols+["direction","dir_x_htf_ema","dir_x_ema50_200","dir_x_ret20","dir_x_donch_pos20"]
    filtered_store={}
    for tf,ek in (("W1","fixed_3r"),("D1","atr_trail")):
        tr=add_meta_feats(donch[(tf,ek)])
        for mn in ("xgb","hgb","logreg"):
            pred=meta_wf(tr,mfeat,mn)
            is_p=pred[pred.period=="IS"]; oos_p=pred[pred.period=="OOS"]
            best=None
            for thr in (0.40,0.45,0.50,0.55,0.60):
                kept=is_p[is_p.p>thr]
                if len(kept)>=max(40,0.25*len(is_p)) and (best is None or kept.R.mean()>best[1]):
                    best=(thr,float(kept.R.mean()),len(kept))
            thr=best[0] if best else 0.50
            kept=oos_p[oos_p.p>thr]; st=trade_stats(kept); un=trade_stats(oos_p)
            auc=roc_auc_score((oos_p.R>0).astype(int),oos_p.p)
            port,monthly,_=portfolio(kept,"2021-01-01","2026-12-13")
            fx=kept[kept.symbol.isin(FOREX)]
            # random-filter placebo: same keep count, 500 draws
            frac=len(kept)/max(len(oos_p),1)
            draws=[oos_p.sample(n=len(kept),random_state=int(s)).R.mean() for s in range(500)] if len(kept) else [np.nan]
            placebo_p=float((np.array(draws)>=st["expR"]).mean()) if len(kept) else np.nan
            meta_rows.append(dict(kind="meta_filtered",tf=tf,exit_kind=ek,model=mn,thr=thr,
                                  is_kept_n=best[2] if best else np.nan,is_kept_expR=best[1] if best else np.nan,
                                  oos_n=st["n"],oos_expR=st["expR"],oos_win=st["win"],keep_frac=frac,
                                  unfiltered_expR=un["expR"],unfiltered_n=un["n"],auc_oos=auc,
                                  placebo_p_ge=placebo_p,forex_n=len(fx),
                                  forex_expR=float(fx.R.mean()) if len(fx) else np.nan,
                                  long_expR=float(kept[kept.direction==1].R.mean()) if (kept.direction==1).any() else np.nan,
                                  long_n=int((kept.direction==1).sum()),
                                  short_expR=float(kept[kept.direction==-1].R.mean()) if (kept.direction==-1).any() else np.nan,
                                  short_n=int((kept.direction==-1).sum()),
                                  **{f"port_{k}":v for k,v in port.items()}))
            filtered_store[(tf,ek,mn)]=kept
            print(f"META {tf} {ek} {mn} thr={thr} keep={frac:.2f} OOS n={st['n']} exp={st['expR']:+.3f} "
                  f"(unfilt {un['expR']:+.3f}) AUC={auc:.3f} placebo_p={placebo_p:.3f} final={port['final']:.0f} "
                  f"posm={port['pos_months']:.2f} worst={port['worst_month']:.3f}",flush=True)
            kept[["symbol","tf","direction","signal_time","entry_time","exit_time","entry","risk_dist","R","reason","p"]]\
                .to_csv(f"{OUT}/trades_meta_{tf}_{ek}_{mn}_oos.csv",index=False)
    # combined filtered (xgb both legs) vs combined baseline
    comb_f=pd.concat([filtered_store[("W1","fixed_3r","xgb")],filtered_store[("D1","atr_trail","xgb")]],ignore_index=True)
    port,monthly,_=portfolio(comb_f,"2021-01-01","2026-12-13")
    monthly.to_csv(f"{OUT}/monthly_meta_combined_xgb_oos.csv",index=False)
    st=trade_stats(comb_f)
    meta_rows.append(dict(kind="meta_combined_xgb",tf="W1+D1",exit_kind="fixed3+atrtrail",model="xgb",thr=np.nan,
                          oos_n=st["n"],oos_expR=st["expR"],oos_win=st["win"],
                          forex_n=int(comb_f.symbol.isin(FOREX).sum()),
                          forex_expR=float(comb_f[comb_f.symbol.isin(FOREX)].R.mean()),
                          **{f"port_{k}":v for k,v in port.items()}))
    print(f"META combined xgb: n={st['n']} exp={st['expR']:+.3f} final={port['final']:.0f} posm={port['pos_months']:.2f} "
          f"worst={port['worst_month']:.3f} dd={port['dd_mtm']:.3f}",flush=True)
    pd.DataFrame(meta_rows).to_csv(f"{OUT}/meta_labeling_results.csv",index=False)
    summary["meta"]=meta_rows
    with open(f"{OUT}/summary.json","w") as f: json.dump(summary,f,indent=1,default=str)
    print(f"DONE {time.time()-t0:.0f}s",flush=True)

if __name__=="__main__":
    main()
