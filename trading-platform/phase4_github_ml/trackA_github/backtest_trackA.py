#!/usr/bin/env python3
"""Track A clean reimplementations. Own code only; no third-party code executed/imported.
Rules: signal on bar close, entry next bar open, stop=2*ATR14(signal bar), charges NOT calculated
(user small-account instruction), RR>=1 (TP 2R where fixed; trend exits open-ended, no small TP),
long+short, one position/symbol, portfolio max 5 concurrent, 10000 capital, risk 0.5%/1%.
Intrabar: if stop and TP both touched in a bar, stop first (conservative). Gap through stop -> open.
"""
import os, numpy as np, pandas as pd
BASE=os.path.expanduser("~/workspace/trading-platform/phase4_github_ml/trackA_github")
MA=os.path.expanduser("~/workspace/forex-gold/multi-asset/data")
SM=os.path.expanduser("~/workspace/forex-gold/spot-max")
REF=os.path.expanduser("~/workspace/trading-platform/data")
SYMS=["EURUSD","USDJPY","GBPUSD","AUDUSD","USDCAD","XAUUSD","BTC","ETH","SOL"]
FILE={"BTC":"BTCUSDT","ETH":"ETHUSDT","SOL":"SOLUSDT"}
def load(sym,tf):
    fs=FILE.get(sym,sym)
    if sym=="XAUUSD":
        p=f"{SM}/XAUUSD_{tf}_long.csv" if tf=="D1" else f"{SM}/XAUUSD_{tf}_merged.csv"
    else:
        p=f"{MA}/{fs}_{tf}.csv"
    df=pd.read_csv(p,parse_dates=["datetime_utc"])
    if sym=="XAUUSD" and tf=="D1":  # patch 2025-09/10 hole from ForexSB D1 (manifest instruction)
        h=pd.read_csv(f"{SM}/forexsb_XAUUSD_D1_from_H1.csv",parse_dates=["datetime_utc"])
        h=h[(h.datetime_utc>="2025-09-01")&(h.datetime_utc<="2025-10-31")]
        df=pd.concat([df,h])
    for d in ["2026-12-10","2026-12-13"]:
        rp=f"{REF}/{fs}_{tf}_refresh_{d}.csv"
        if os.path.exists(rp):
            df=pd.concat([df,pd.read_csv(rp,parse_dates=["datetime_utc"])])
    df=df.drop_duplicates("datetime_utc",keep="last").sort_values("datetime_utc").reset_index(drop=True)
    return df
def atr(df,n=14):
    pc=df.close.shift(1)
    tr=pd.concat([df.high-df.low,(df.high-pc).abs(),(df.low-pc).abs()],axis=1).max(axis=1)
    return tr.ewm(alpha=1/n,adjust=False,min_periods=n).mean()
def rsi(c,n):
    d=c.diff(); up=d.clip(lower=0).ewm(alpha=1/n,adjust=False,min_periods=n).mean()
    dn=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False,min_periods=n).mean()
    return 100-100/(1+up/dn.replace(0,np.nan))
def supertrend_dir(df,period,mult):
    a=atr(df,period); hl2=(df.high+df.low)/2
    bu=hl2+mult*a; bl=hl2-mult*a
    fu=np.full(len(df),np.nan); fl=np.full(len(df),np.nan); direction=np.zeros(len(df))
    c=df.close.values; buv=bu.values; blv=bl.values
    for i in range(len(df)):
        if np.isnan(buv[i]): continue
        if i==0 or np.isnan(fu[i-1]): fu[i],fl[i]=buv[i],blv[i]
        else:
            fu[i]=buv[i] if (buv[i]<fu[i-1] or c[i-1]>fu[i-1]) else fu[i-1]
            fl[i]=blv[i] if (blv[i]>fl[i-1] or c[i-1]<fl[i-1]) else fl[i-1]
        if i==0 or np.isnan(fu[i-1]): direction[i]=1 if c[i]>fl[i] else -1
        elif direction[i-1]==1: direction[i]=-1 if c[i]<fl[i] else 1
        else: direction[i]=1 if c[i]>fu[i] else -1
    return direction
def signals(strategy,df):
    """return long_entry, short_entry, long_exit, short_exit bool arrays (signal bar), timeout bars, tp_R or None"""
    c=df.close
    if strategy=="turtle_d1":  # Jesse TurtleRules S1: 20d breakout, 10d exit, 2ATR stop; NO pyramiding
        hi20=df.high.shift(1).rolling(20).max(); lo20=df.low.shift(1).rolling(20).min()
        hi10=df.high.shift(1).rolling(10).max(); lo10=df.low.shift(1).rolling(10).min()
        return (c>hi20).values,(c<lo20).values,(c<lo10).values,(c>hi10).values,500,None
    if strategy=="supertrend_h1":  # freqtrade-strategies Supertrend hyperopt triple; mirrored short
        buy=[supertrend_dir(df,p,m) for m,p in [(4,8),(7,9),(1,8)]]
        sell=[supertrend_dir(df,p,m) for m,p in [(1,16),(3,18),(6,18)]]
        le=np.all([d==1 for d in buy],axis=0); se=np.all([d==-1 for d in buy],axis=0)
        lx=np.all([d==-1 for d in sell],axis=0); sx=np.all([d==1 for d in sell],axis=0)
        # entry only on transition into state
        le2=le.copy(); le2[1:]=le[1:]&~le[:-1]; se2=se.copy(); se2[1:]=se[1:]&~se[:-1]
        return le2,se2,lx,sx,720,None
    if strategy=="bbandrsi_h1":  # BbandRsi: RSI14<30 & close<BB20 lower; exit RSI>70; mirrored short
        r=rsi(c,14); tp=(df.high+df.low+c)/3; mid=tp.rolling(20).mean(); sd=tp.rolling(20).std()
        lo,hi=mid-2*sd,mid+2*sd
        return ((r<30)&(c<lo)).values,((r>70)&(c>hi)).values,(r>70).values,(r<30).values,240,2.0
    if strategy=="rsi2_d1":  # Jesse Connors RSI2: SMA200 filter, RSI2<=10/>=90, exit SMA5 cross
        r=rsi(c,2); s200=c.rolling(200).mean(); s5=c.rolling(5).mean()
        return ((c>s200)&(r<=10)).values,((c<s200)&(r>=90)).values,(c>s5).values,(c<s5).values,20,2.0
    if strategy=="clucdip_h1":  # ClucMay72018/NFI-family dip: close<EMA50 & close<0.985*BB lower, exit BB mid; mirrored, NO averaging
        ema=c.ewm(span=50,adjust=False).mean(); tp=(df.high+df.low+c)/3
        mid=tp.rolling(20).mean(); sd=tp.rolling(20).std(); lo,hi=mid-2*sd,mid+2*sd
        return ((c<ema)&(c<0.985*lo)).values,((c>ema)&(c>1.015*hi)).values,(c>mid).values,(c<mid).values,240,2.0
    raise ValueError(strategy)
STRATS={"turtle_d1":"D1","supertrend_h1":"H1","bbandrsi_h1":"H1","rsi2_d1":"D1","clucdip_h1":"H1"}
def gen_trades(strategy,sym):
    df=load(sym,STRATS[strategy]); a=atr(df).values
    le,se,lx,sx,timeout,tpR=signals(strategy,df)
    o,h,l,cl=df.open.values,df.high.values,df.low.values,df.close.values; t=df.datetime_utc.values
    trades=[]; i=0; n=len(df)
    while i<n-1:
        side=1 if le[i] else (-1 if se[i] else 0)
        if side==0 or np.isnan(a[i]) or a[i]<=0: i+=1; continue
        entry=o[i+1]; risk=2*a[i]
        if risk<=0 or entry<=0: i+=1; continue
        stop=entry-side*risk; tp=entry+side*tpR*risk if tpR else None
        exit_price=None; exit_idx=None; reason=None
        for j in range(i+1,min(n,i+1+timeout)):
            # gap through stop at open
            if (side==1 and o[j]<=stop) or (side==-1 and o[j]>=stop):
                exit_price,exit_idx,reason=o[j],j,"stop_gap"; break
            hit_stop=(l[j]<=stop) if side==1 else (h[j]>=stop)
            hit_tp=(tp is not None) and ((h[j]>=tp) if side==1 else (l[j]<=tp))
            if hit_stop: exit_price,exit_idx,reason=stop,j,"stop"; break
            if hit_tp: exit_price,exit_idx,reason=tp,j,"tp"; break
            # signal exit at close of bar j -> exit next open (not on entry bar's signal check before entry? j>=i+1 ok)
            ex=lx[j] if side==1 else sx[j]
            if ex and j+1<n:
                exit_price,exit_idx,reason=o[j+1],j+1,"signal"; break
            if j==min(n,i+1+timeout)-1:
                exit_price,exit_idx,reason=cl[j],j,"timeout"; break
        if exit_price is None: break
        R=side*(exit_price-entry)/risk
        trades.append(dict(strategy=strategy,symbol=sym,side="long" if side==1 else "short",
            entry_time=pd.Timestamp(t[i+1]),exit_time=pd.Timestamp(t[exit_idx]),
            entry=entry,exit=exit_price,R=R,reason=reason))
        i=exit_idx+1
    return trades
def portfolio(trades,risk_pct,max_open=5):
    """accept chronologically if <max_open open; equity compounds on exit order; monthly by exit month"""
    tr=sorted(trades,key=lambda x:x["entry_time"]); accepted=[]; open_exits=[]
    for x in tr:
        open_exits=[e for e in open_exits if e>x["entry_time"]]
        if len(open_exits)>=max_open: continue
        accepted.append(x); open_exits.append(x["exit_time"])
    eq=10000.0; peak=eq; maxdd=0.0; monthly={}
    for x in sorted(accepted,key=lambda x:x["exit_time"]):
        pnl=eq*risk_pct*x["R"]; eq+=pnl; peak=max(peak,eq); maxdd=min(maxdd,eq/peak-1)
        m=x["exit_time"].strftime("%Y-%m"); monthly[m]=monthly.get(m,0.0)+risk_pct*x["R"]
        x=dict(x)
    return accepted,eq,maxdd,monthly
def stats(strategy,trades,label,risk_pct,months_index):
    acc,eq,dd,monthly=portfolio(trades,risk_pct)
    # monthly series over full label window (zero months count: capital idle = not positive)
    ms=pd.Series(0.0,index=months_index)
    for k,v in monthly.items():
        if k in ms.index: ms[k]+=v
    R=np.array([x["R"] for x in acc]) if acc else np.array([])
    return dict(strategy=strategy,period=label,risk_pct=risk_pct*100,trades=len(acc),
        win_rate=round(100*np.mean(R>0),1) if len(R) else None,
        expectancy_R=round(float(np.mean(R)),4) if len(R) else None,
        total_R=round(float(np.sum(R)),2) if len(R) else 0,
        final_equity=round(eq,2),max_dd_pct=round(100*dd,2),
        pos_months_pct=round(100*np.mean(ms>0),1),worst_month_pct=round(100*ms.min(),2),
        best_month_pct=round(100*ms.max(),2),avg_month_pct=round(100*ms.mean(),3),
        months=len(ms)),acc,ms
def main():
    all_trades=[]
    for s in STRATS:
        for sym in SYMS:
            tr=gen_trades(s,sym); all_trades+=tr
            print(s,sym,len(tr),flush=True)
    td=pd.DataFrame(all_trades); td.to_csv(f"{BASE}/trades_all.csv",index=False)
    rows=[]; fold_rows=[]; monthly_frames=[]
    windows={"IS_pre2021":("2000-01-01","2020-12-31"),"OOS_2021plus":("2021-01-01","2026-12-31")}
    folds={"fold_2015_2017":("2015-01-01","2017-12-31"),"fold_2018_2020":("2018-01-01","2020-12-31"),
           "fold_2021_2022":("2021-01-01","2022-12-31"),"fold_2023_2024":("2023-01-01","2024-12-31"),
           "fold_2025_2026":("2025-01-01","2026-12-31")}
    for s in STRATS:
        sub=[x for x in all_trades if x["strategy"]==s]
        for label,(a,b) in windows.items():
            w=[x for x in sub if a<=str(x["entry_time"].date())<=b]
            # month index: OOS fixed 2021-01..2026-12; IS from first trade month..2020-12
            start="2021-01" if label.startswith("OOS") else (min(x["exit_time"] for x in w).strftime("%Y-%m") if w else "2010-01")
            mi=pd.period_range(start,"2026-12" if label.startswith("OOS") else "2020-12",freq="M").astype(str)
            for rp in [0.005,0.01]:
                r,acc,ms=stats(s,w,label,rp,mi); rows.append(r)
                if rp==0.005:
                    monthly_frames.append(pd.DataFrame({"strategy":s,"period":label,"month":ms.index,"return_pct_0p5risk":(100*ms).round(3).values}))
        for label,(a,b) in folds.items():
            w=[x for x in sub if a<=str(x["entry_time"].date())<=b]
            mi=pd.period_range(a[:7],b[:7],freq="M").astype(str)
            r,_,_=stats(s,w,label,0.005,mi); fold_rows.append(r)
        # per-symbol OOS
        for sym in SYMS:
            w=[x for x in sub if x["symbol"]==sym and x["entry_time"]>=pd.Timestamp("2021-01-01")]
            mi=pd.period_range("2021-01","2026-12",freq="M").astype(str)
            r,_,_=stats(s,w,f"OOS_{sym}",0.005,mi); r["symbol"]=sym; fold_rows.append(r)
    pd.DataFrame(rows).to_csv(f"{BASE}/results_summary.csv",index=False)
    pd.DataFrame(fold_rows).to_csv(f"{BASE}/results_folds_persymbol.csv",index=False)
    pd.concat(monthly_frames).to_csv(f"{BASE}/monthly_returns.csv",index=False)
    print(pd.DataFrame(rows).to_string())
    print(pd.DataFrame(fold_rows)[lambda d:d.period.str.startswith("fold")].to_string())
if __name__=="__main__": main()
