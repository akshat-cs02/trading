"""Track C micro-account: meta-filter variant + Monte Carlo/ruin + growth path.
$100, fixed 0.01 lot, forex5+gold only (crypto excluded from trading;
meta model trained on phase4 9-symbol pool in primary variant, fg-only
retrain as sensitivity). Demo/paper, charges=0 (user rule), RR>=1, long+short.
Donchian/meta logic = phase4 trackB_ml/run_track_b.py (our code), functions
copied read-only below; logreg reimplemented with scipy LBFGS (sklearn not
installed in this env): StandardScaler + L2, C=0.1, same objective as
sklearn LogisticRegression (min C*sum(logloss)+0.5*||w||^2, intercept free).
Validated against phase4 trades_meta_combined_logreg_oos.csv kept set.
Pip values at 0.01 lot: EUR/GBP/AUD $0.10/pip (1000 units);
USDJPY 10/price $/pip, USDCAD 0.1/price $/pip (both => $ P&L =
1000*dir*(exit-entry)/exit_price); gold $1 per $1 move (1 oz).
"""
import os, json, warnings
import numpy as np, pandas as pd
from scipy.optimize import minimize
warnings.filterwarnings("ignore")
FG="/home/hatch/workspace/forex-gold"; TP="/home/hatch/workspace/trading-platform"
OUT=os.path.dirname(os.path.abspath(__file__))
SYMS=["EURUSD","USDJPY","GBPUSD","AUDUSD","USDCAD","XAUUSD","BTC","ETH","SOL"]
FILE={"BTC":"BTCUSDT","ETH":"ETHUSDT","SOL":"SOLUSDT"}
FOREX=["EURUSD","USDJPY","GBPUSD","AUDUSD","USDCAD"]; CRYPTO=["BTC","ETH","SOL"]
FG_SYMS=FOREX+["XAUUSD"]
START={"W1":"2000-01-01","D1":"2000-01-01","H4":"2011-01-01","H1":"2011-01-01"}
COOLDOWN={"W1":2,"D1":5}; MAXHOLD={"W1":52,"D1":90}
HTF={"D1":"W1","H4":"D1","H1":"D1","W1":None}
_cache={}
IS_FOLDS=[("2016-01-01","2019-01-01"),("2019-01-01","2021-01-01")]
OOS_BLOCKS=[("2021-01-01","2023-01-01"),("2023-01-01","2025-01-01"),("2025-01-01","2027-01-01")]
THR={"W1":0.50,"D1":0.40}  # phase4 pre-registered logreg thresholds
SEED=42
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

def get_series(sym,tf):
    if (sym,tf) not in _cache:
        df=load(sym,tf)
        htf=load(sym,HTF[tf]) if HTF[tf] else None
        X=features(sym,tf,df,htf)
        _cache[(sym,tf)]=(df,X)
    return _cache[(sym,tf)]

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
# ---------------- logreg (sklearn-equivalent objective) ----------------
def logreg_p(Xtr,y,Xte,C=0.1):
    mu,sd=Xtr.mean(0),Xtr.std(0); sd[sd==0]=1.0
    A=(Xtr-mu)/sd; B=(Xte-mu)/sd; n,d=A.shape
    def fg(w):
        z=w[0]+A@w[1:]; zz=np.clip(z,-35,35)
        ll=np.sum(np.logaddexp(0,zz)-y*zz)
        p=1/(1+np.exp(-zz)); g=np.empty(d+1)
        g[0]=C*np.sum(p-y); g[1:]=C*(A.T@(p-y))+w[1:]
        return C*ll+0.5*np.sum(w[1:]**2), g
    r=minimize(fg,np.zeros(d+1),jac=True,method="L-BFGS-B",options=dict(maxiter=500))
    z=np.clip(r.x[0]+B@r.x[1:],-35,35)
    return 1/(1+np.exp(-z))

def add_meta_feats(tr):
    tr=tr.copy()
    tr["dir_x_htf_ema"]=tr.direction*tr.htf_ema_dist_atr
    tr["dir_x_ema50_200"]=tr.direction*tr.ema50_200_atr
    tr["dir_x_ret20"]=tr.direction*tr.ret20
    tr["dir_x_donch_pos20"]=tr.direction*tr.donch_pos20
    return tr

def meta_wf(trades,feat):
    out=[]; embargo=pd.Timedelta(days=30)
    for period,folds in (("IS",IS_FOLDS),("OOS",OOS_BLOCKS)):
        for a,b in folds:
            a,b=pd.Timestamp(a),pd.Timestamp(b)
            tr=trades[(trades.signal_time<a-embargo)&(trades.exit_time<a)]
            te=trades[(trades.signal_time>=a)&(trades.signal_time<b)].copy()
            if len(tr)<100 or len(te)==0: continue
            y=(tr.R>0).astype(float).values
            if len(np.unique(y))<2: continue
            te["p"]=logreg_p(tr[feat].values.astype(float),y,te[feat].values.astype(float))
            te["period"]=period; out.append(te)
    return pd.concat(out,ignore_index=True)

# ---------------- $ conversion at 0.01 lot ----------------
def pnl_usd(sym,d,entry,exit_px):
    if sym=="XAUUSD": return d*(exit_px-entry)*1.0
    if sym in ("USDJPY","USDCAD"): return 1000.0*d*(exit_px-entry)/exit_px
    return 1000.0*d*(exit_px-entry)
def sl_usd(sym,entry,risk_dist):
    if sym=="XAUUSD": return float(risk_dist)
    if sym in ("USDJPY","USDCAD"): return 1000.0*risk_dist/entry
    return 1000.0*risk_dist
def add_usd(tr):
    tr=tr.copy()
    tr["exit_px"]=tr.entry+tr.direction*tr.R*tr.risk_dist
    tr["sl_usd"]=[sl_usd(s,e,r) for s,e,r in zip(tr.symbol,tr.entry,tr.risk_dist)]
    tr["pnl_usd"]=[pnl_usd(s,d,e,x) for s,d,e,x in zip(tr.symbol,tr.direction,tr.entry,tr.exit_px)]
    return tr

# ---------------- micro portfolio: $100, max3, 1/symbol ----------------
_d1={}
def d1_close(sym):
    if sym not in _d1:
        df,_=get_series(sym,"D1")
        _d1[sym]=(df.datetime_utc.values.astype("datetime64[s]").astype(np.int64),
                  df.close.values.astype(float))
    return _d1[sym]
def px_at(sym,ts):
    t,c=d1_close(sym); pos=np.searchsorted(t,int(pd.Timestamp(ts).timestamp()),side="right")-1
    return c[max(pos,0)]

def portfolio(trades,start,end,capital=100.0,max_conc=3):
    start,end=pd.Timestamp(start),pd.Timestamp(end)
    df=trades[(trades.entry_time>=start)&(trades.entry_time<end)].copy()
    df["tf_ord"]=np.where(df.tf=="W1",0,1)
    df=df.sort_values(["entry_time","tf_ord","symbol"]).reset_index(drop=True)
    open_pos=[]; taken=[]; skipped=0
    for tr in df.itertuples():
        open_pos=[p for p in open_pos if p["exit_time"]>tr.entry_time]
        if len(open_pos)>=max_conc or any(p["symbol"]==tr.symbol for p in open_pos):
            skipped+=1; continue
        p=dict(symbol=tr.symbol,tf=tr.tf,direction=int(tr.direction),
               signal_time=tr.signal_time,entry_time=tr.entry_time,exit_time=tr.exit_time,
               entry=float(tr.entry),exit_px=float(tr.exit_px),risk_dist=float(tr.risk_dist),
               R=float(tr.R),reason=tr.reason,sl_usd=float(tr.sl_usd),pnl_usd=float(tr.pnl_usd),
               p=float(getattr(tr,"p",np.nan)))
        open_pos.append(p); taken.append(p)
    tk=pd.DataFrame(taken)
    dates=pd.bdate_range(start,end-pd.Timedelta(days=1))
    eq=[]
    for dt in dates:
        e=capital
        for p in taken:
            if p["exit_time"]<=dt: e+=p["pnl_usd"]
            elif p["entry_time"]<=dt:
                e+=pnl_usd(p["symbol"],p["direction"],p["entry"],px_at(p["symbol"],dt))
        eq.append(e)
    equity=pd.Series(eq,index=dates,name="equity")
    return tk,equity,skipped

def stats(variant,period,tk,equity,skipped,start,end):
    start,end=pd.Timestamp(start),pd.Timestamp(end)
    weeks_elapsed=(end-start).days/7.0
    wk=equity.resample("W-FRI").last().diff().dropna()
    total=float(equity.iloc[-1]-100.0)
    peak=np.maximum.accumulate(equity.values)
    dd_usd=float(np.min(equity.values-peak))
    dd_pct=float(np.min(equity.values/np.maximum(peak,1e-9)-1)) if (peak>0).all() else np.nan
    def first_below(thr):
        s=equity[equity<thr]
        return str(s.index[0].date()) if len(s) else ""
    n=len(tk)
    return dict(variant=variant,period=period,start=str(start.date()),end=str(end.date()),
        trades_taken=n,trades_skipped_conc=skipped,
        trades_per_week=n/weeks_elapsed,
        win_pct=float((tk.R>0).mean()*100) if n else np.nan,
        expR=float(tk.R.mean()) if n else np.nan,
        avg_win_R=float(tk[tk.R>0].R.mean()) if n and (tk.R>0).any() else np.nan,
        avg_loss_R=float(tk[tk.R<=0].R.mean()) if n and (tk.R<=0).any() else np.nan,
        avg_sl_usd=float(tk.sl_usd.mean()) if n else np.nan,
        median_sl_usd=float(tk.sl_usd.median()) if n else np.nan,
        avg_pnl_per_trade=float(tk.pnl_usd.mean()) if n else np.nan,
        total_pnl_usd=total,final_equity=float(equity.iloc[-1]),
        min_equity=float(equity.min()),
        avg_usd_per_week=total/weeks_elapsed,
        median_week_usd=float(wk.median()),mean_week_usd=float(wk.mean()),
        pct_weeks_ge_5=float((wk>=5).mean()*100),pct_weeks_positive=float((wk>0).mean()*100),
        pct_weeks_zero=float((wk==0).mean()*100),
        worst_week_usd=float(wk.min()),best_week_usd=float(wk.max()),
        max_dd_usd=dd_usd,max_dd_pct=dd_pct*100,
        first_below_50=first_below(50),first_below_20=first_below(20),
        first_below_0=first_below(0.0001)), wk

# ---------------- Monte Carlo ----------------
def mc_bootstrap(weekly,trade_pnl,seed=SEED,npaths=20000):
    rng=np.random.default_rng(seed); rows=[]
    for kind in ("weekly_iid","weekly_block4","trade_iid"):
        for horizon in (26,52):
            if kind=="weekly_iid":
                draws=rng.choice(weekly,size=(npaths,horizon),replace=True)
            elif kind=="weekly_block4":
                nb=int(np.ceil(horizon/4)); starts=rng.integers(0,len(weekly)-3,size=(npaths,nb))
                draws=np.concatenate([weekly[s[:,None]+np.arange(4)] for s in
                    [starts[:,k] for k in range(nb)]],axis=1)[:,:horizon] \
                    if False else weekly[(starts[:,:,None]+np.arange(4)).reshape(npaths,-1)[:,:horizon]]
            else:
                ntr=int(round(len(trade_pnl)/ (len(weekly)) * horizon))  # trades/week from OOS taken
                draws=rng.choice(trade_pnl,size=(npaths,ntr),replace=True)
            eq=100+np.cumsum(draws,axis=1); mn=eq.min(axis=1); fin=eq[:,-1]
            rows.append(dict(method=kind,horizon_weeks=horizon,n_paths=npaths,seed=seed,
                p_below50=float((mn<50).mean()*100),p_below20_ruin=float((mn<20).mean()*100),
                p_below0=float((mn<=0).mean()*100),
                p_avg_ge_5wk=float(((fin-100)/horizon>=5).mean()*100),
                median_final=float(np.median(fin)),p10_final=float(np.percentile(fin,10)),
                p90_final=float(np.percentile(fin,90)),mean_final=float(fin.mean())))
    return pd.DataFrame(rows)

def mc_generic(seed=SEED,npaths=20000,rr=2.0):
    """Binary trades: win +rr*risk, loss -risk; p set so expectancy = e $/trade."""
    rng=np.random.default_rng(seed); rows=[]
    for e in (0.25,0.5,1.0):
        for tpw in (2,5):
            for risk in (2.0,3.0,5.0):
                p=(e/risk+1)/(rr+1)
                ntr=tpw*52
                wins=rng.random((npaths,ntr))<p
                pnl=np.where(wins,rr*risk,-risk)
                eq=100+np.cumsum(pnl,axis=1)
                r=dict(exp_usd_per_trade=e,trades_per_week=tpw,risk_usd=risk,rr=rr,
                       implied_win_pct=p*100,n_paths=npaths,seed=seed)
                for horizon in (26,52):
                    k=tpw*horizon; mn=eq[:,:k].min(axis=1); fin=eq[:,k-1]
                    r[f"p_below50_{horizon}w"]=float((mn<50).mean()*100)
                    r[f"p_below20_{horizon}w"]=float((mn<20).mean()*100)
                    r[f"median_final_{horizon}w"]=float(np.median(fin))
                    if horizon==26:
                        r["p_avg_ge_5wk_26w"]=float(((fin-100)/26>=5).mean()*100)
                rows.append(r)
    return pd.DataFrame(rows)

def growth_path(weekly_target=5.50):
    rows=[]
    for horizon in (26,52,104):
        withdrawn=weekly_target*horizon
        eq=100.0
        for _ in range(horizon):
            lots_units=max(int(eq//100),0)  # 0.01 lot per $100 equity, floor
            eq+=weekly_target*lots_units
        smooth=100*(1+weekly_target/100)**horizon
        rows.append(dict(horizon_weeks=horizon,weekly_per_001lot=weekly_target,
            withdraw_equity=100.0,withdrawn_total=withdrawn,withdraw_total_value=100+withdrawn,
            compound_stepup_final=eq,compound_stepup_lots_at_end=max(int(eq//100),0)*0.01,
            smooth_5p5pct_compound_final=smooth))
    return pd.DataFrame(rows)

def streaks(tk):
    t=tk.sort_values("exit_time").reset_index(drop=True)
    rows=[]; cur=0; cur_usd=0.0; best=(0,0.0); worst_run=(0,0.0)
    for r in t.itertuples():
        if r.R<0:
            cur+=1; cur_usd+=r.pnl_usd
            if cur>best[0]: best=(cur,cur_usd)
            if cur_usd<worst_run[1]: worst_run=(cur,cur_usd)
        else: cur=0; cur_usd=0.0
    rows.append(dict(metric="longest_losing_streak_trades",value=best[0],usd=best[1]))
    rows.append(dict(metric="worst_cumulative_losing_run",value=worst_run[0],usd=worst_run[1]))
    for k in (3,5,10):
        if len(t)>=k:
            roll=t.pnl_usd.rolling(k).sum()
            rows.append(dict(metric=f"worst_rolling_{k}_trades_usd",value=k,usd=float(roll.min())))
            rows.append(dict(metric=f"best_rolling_{k}_trades_usd",value=k,usd=float(roll.max())))
    rows.append(dict(metric="worst_single_trade_usd",value=1,usd=float(t.pnl_usd.min())))
    rows.append(dict(metric="best_single_trade_usd",value=1,usd=float(t.pnl_usd.max())))
    return pd.DataFrame(rows),t

def main():
    donch={}
    for tf,ek in (("W1","fixed_3r"),("D1","atr_trail")):
        donch[(tf,ek)]=pd.concat([donchian_trades(s,tf,ek) for s in SYMS],ignore_index=True)
        print(tf,ek,len(donch[(tf,ek)]),flush=True)
    feat_cols=[c for c in donch[("D1","atr_trail")].columns if c not in
        ("symbol","tf","exit_kind","direction","signal_idx","signal_time","entry_time","exit_time",
         "entry","risk_dist","R","reason")]
    mfeat=feat_cols+["direction","dir_x_htf_ema","dir_x_ema50_200","dir_x_ret20","dir_x_donch_pos20"]
    # primary: train 9-symbol pool (phase4), trade fg only
    pred={}
    for tf,ek in (("W1","fixed_3r"),("D1","atr_trail")):
        pred[tf]=meta_wf(add_meta_feats(donch[(tf,ek)]),mfeat)
        print("meta",tf,len(pred[tf]),flush=True)
    meta_all=pd.concat([pred["W1"][pred["W1"].p>THR["W1"]],
                        pred["D1"][pred["D1"].p>THR["D1"]]],ignore_index=True)
    # sensitivity: retrain fg-only
    pred_fg={}
    for tf,ek in (("W1","fixed_3r"),("D1","atr_trail")):
        sub=donch[(tf,ek)]; sub=sub[sub.symbol.isin(FG_SYMS)]
        pred_fg[tf]=meta_wf(add_meta_feats(sub),mfeat)
    meta_fg_retrain=pd.concat([pred_fg["W1"][pred_fg["W1"].p>THR["W1"]],
                               pred_fg["D1"][pred_fg["D1"].p>THR["D1"]]],ignore_index=True)
    unfilt=pd.concat([donch[("W1","fixed_3r")],donch[("D1","atr_trail")]],ignore_index=True)
    unfilt["p"]=np.nan; unfilt["period"]=np.where(unfilt.entry_time>="2021-01-01","OOS","IS")
    # validation vs phase4 kept OOS (all 9 sym)
    ref=pd.read_csv(f"{TP}/phase4_github_ml/trackB_ml/trades_meta_combined_logreg_oos.csv",
                    parse_dates=["entry_time"])
    mine=meta_all[meta_all.period=="OOS"]
    k_ref=set(zip(ref.symbol,ref.tf,ref.entry_time.astype(str)))
    k_mine=set(zip(mine.symbol,mine.tf,mine.entry_time.astype(str)))
    valid=dict(phase4_kept_oos=len(ref),mine_kept_oos=len(mine),
               intersection=len(k_ref&k_mine),
               mine_expR=float(mine.R.mean()),ref_expR=float(ref.R.mean()))
    print("VALIDATION",valid,flush=True)
    variants={
        "meta_fg": add_usd(meta_all[meta_all.symbol.isin(FG_SYMS)]),
        "unfilt_fg": add_usd(unfilt[unfilt.symbol.isin(FG_SYMS)]),
        "meta_fg_retrain": add_usd(meta_fg_retrain),
        "meta_forex_only": add_usd(meta_all[meta_all.symbol.isin(FOREX)]),
        "meta_gold_only": add_usd(meta_all[meta_all.symbol=="XAUUSD"]),
        "unfilt_forex_only": add_usd(unfilt[unfilt.symbol.isin(FOREX)]),
    }
    windows={"IS":("2016-01-01","2021-01-01"),"OOS":("2021-01-01","2026-12-13")}
    sum_rows=[]; yearly=[]; store={}
    for vname,tr in variants.items():
        for period,(a,b) in windows.items():
            sub=tr[tr.period==period] if vname.startswith("meta") else tr
            tk,equity,skipped=portfolio(sub,a,b)
            st,wk=stats(vname,period,tk,equity,skipped,a,b)
            sum_rows.append(st); store[(vname,period)]=(tk,equity,wk)
            if len(tk):
                y=tk.copy(); y["year"]=pd.to_datetime(y.exit_time).dt.year
                for yr,g in y.groupby("year"):
                    yearly.append(dict(variant=vname,period=period,year=int(yr),trades=len(g),
                        win_pct=float((g.R>0).mean()*100),expR=float(g.R.mean()),
                        pnl_usd=float(g.pnl_usd.sum())))
            print(vname,period,"taken",len(tk),"final",round(st["final_equity"],2),
                  "avg/wk",round(st["avg_usd_per_week"],3),"minEq",round(st["min_equity"],2),flush=True)
    summ=pd.DataFrame(sum_rows); summ.to_csv(f"{OUT}/summary_micro.csv",index=False)
    pd.DataFrame(yearly).to_csv(f"{OUT}/yearly_micro.csv",index=False)
    # per-symbol OOS meta/unfilt
    ps=[]
    for vname in ("meta_fg","unfilt_fg"):
        tk=store[(vname,"OOS")][0]
        for (sym,tf),g in tk.groupby(["symbol","tf"]):
            ps.append(dict(variant=vname,symbol=sym,tf=tf,trades=len(g),
                win_pct=float((g.R>0).mean()*100),expR=float(g.R.mean()),
                median_sl_usd=float(g.sl_usd.median()),avg_sl_usd=float(g.sl_usd.mean()),
                pnl_usd=float(g.pnl_usd.sum())))
    pd.DataFrame(ps).to_csv(f"{OUT}/per_symbol_oos.csv",index=False)
    for vname in ("meta_fg","unfilt_fg"):
        tk,equity,wk=store[(vname,"OOS")]
        tk.to_csv(f"{OUT}/trades_{vname}_oos_taken.csv",index=False)
        pd.DataFrame(dict(date=equity.index,equity=equity.values)).to_csv(
            f"{OUT}/daily_equity_{vname}_oos.csv",index=False)
        wk.rename("weekly_pnl_usd").to_csv(f"{OUT}/weekly_pnl_{vname}_oos.csv",index_label="week_fri")
    # Monte Carlo on meta_fg OOS
    tk,equity,wk=store[("meta_fg","OOS")]
    mc=mc_bootstrap(wk.values.astype(float),tk.pnl_usd.values.astype(float))
    mc.to_csv(f"{OUT}/mc_bootstrap.csv",index=False); print(mc.round(2).to_string(),flush=True)
    gen=mc_generic(); gen.to_csv(f"{OUT}/mc_generic_grid.csv",index=False)
    print(gen.round(2).to_string(),flush=True)
    gp=growth_path(); gp.to_csv(f"{OUT}/growth_path.csv",index=False)
    stk,tk_sorted=streaks(tk); stk.to_csv(f"{OUT}/streaks_meta_fg_oos.csv",index=False)
    # direct math combos to reach $5.50/week: $/wk = tpw*SL$*(p*(RR+1)-1)
    combos=[]
    for label,tpw,sl,rr in [("A 2/wk SL$5 RR2",2,5,2),("B 5/wk SL$3 RR1.5",5,3,1.5),
                            ("C 1/wk SL$10 RR3",1,10,3),("D 3/wk SL$2 RR2",3,2,2),
                            ("E 2/wk SL$10 RR2 (forex D1-size SL)",2,10,2),
                            ("F 0.35/wk SL$50 RR2 (gold D1-size SL)",0.35,50,2)]:
        need_exp=5.50/(tpw*sl); p=(need_exp+1)/(rr+1)
        combos.append(dict(combo=label,trades_per_week=tpw,sl_usd=sl,rr=rr,
            required_expR=need_exp,required_win_pct=p*100,usd_per_week=5.50,
            risk_pct_of_100_per_trade=sl))
    # actual rows
    for vname in ("meta_fg","meta_forex_only","unfilt_fg"):
        s=summ[(summ.variant==vname)&(summ.period=="OOS")].iloc[0]
        eff_rr=abs(s.avg_win_R/s.avg_loss_R) if s.avg_loss_R else np.nan
        combos.append(dict(combo=f"ACTUAL {vname} OOS",trades_per_week=s.trades_per_week,
            sl_usd=s.avg_sl_usd,rr=eff_rr,required_expR=s.expR,
            required_win_pct=s.win_pct,usd_per_week=s.avg_usd_per_week,
            risk_pct_of_100_per_trade=s.avg_sl_usd))
    pd.DataFrame(combos).to_csv(f"{OUT}/direct_math.csv",index=False)
    with open(f"{OUT}/summary.json","w") as f:
        json.dump(dict(validation=valid,seed=SEED,
            meta_fg_oos=summ[(summ.variant=="meta_fg")&(summ.period=="OOS")].iloc[0].to_dict(),
            unfilt_fg_oos=summ[(summ.variant=="unfilt_fg")&(summ.period=="OOS")].iloc[0].to_dict()),
            f,indent=1,default=str)
    print(summ.round(3).to_string(),flush=True)
    print("DONE",flush=True)

if __name__=="__main__":
    main()
