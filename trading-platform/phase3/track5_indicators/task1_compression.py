"""Task1 vol-compression Donchian D1. Design: HYPOTHESES.md (pre-declared).
Zero charges. Phase B idea1 protocol otherwise."""
import os, numpy as np, pandas as pd
from common import SYMS, FOREX, CRYPTO, load_canonical, split_of, fold_of, trade_stats, portfolio, d1_close_map
from indicators import atr as atr_fn, donchian

HERE=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(HERE,"results"); os.makedirs(RES,exist_ok=True)

def simulate(df, signals, sym, tp_r=2.0, timeout=60):
    o,h,l,c=df.open.values,df.high.values,df.low.values,df.close.values
    trades=[]; busy=-1
    for s in sorted(signals,key=lambda x:x["idx"]):
        i=s["idx"]+1
        if i>=len(df) or i<=busy: continue
        entry=o[i]; risk=abs(entry-s["sl"])
        if risk<=0 or (s["dir"]>0 and s["sl"]>=entry) or (s["dir"]<0 and s["sl"]<=entry): continue
        tp=entry+s["dir"]*tp_r*risk; exit_px=exit_i=None; outcome="timeout"
        last=min(i+timeout-1,len(df)-1)
        for j in range(i,last+1):
            if s["dir"]>0:
                if o[j]<=s["sl"]: exit_px,exit_i,outcome=o[j],j,"sl_gap";break
                if o[j]>=tp: exit_px,exit_i,outcome=o[j],j,"tp_gap";break
                hit_sl,hit_tp=l[j]<=s["sl"],h[j]>=tp
            else:
                if o[j]>=s["sl"]: exit_px,exit_i,outcome=o[j],j,"sl_gap";break
                if o[j]<=tp: exit_px,exit_i,outcome=o[j],j,"tp_gap";break
                hit_sl,hit_tp=h[j]>=s["sl"],l[j]<=tp
            if hit_sl: exit_px,exit_i,outcome=s["sl"],j,"sl";break
            if hit_tp: exit_px,exit_i,outcome=tp,j,"tp";break
        if exit_px is None: exit_px,exit_i=c[last],last
        et=df.datetime_utc.iloc[i]
        trades.append(dict(symbol=sym,group=s["group"],threshold=s["threshold"],lookback=s["lookback"],
            pctile=s["pctile"],direction=s["dir"],signal_time=df.datetime_utc.iloc[s["idx"]],
            entry_time=et,exit_time=df.datetime_utc.iloc[exit_i],entry=float(entry),
            exit=float(exit_px),risk_dist=float(risk),outcome=outcome,
            net_r=float(s["dir"]*(exit_px-entry)/risk),split=split_of(et),fold=fold_of(et)))
        busy=exit_i
    return trades

def signals_for(df, threshold, lookback):
    h,l,c=df.high.values,df.low.values,df.close.values
    a=atr_fn(h,l,c,14); up,lo=donchian(h,l,20); atr_pct=a/c
    groups={"compressed":[],"mid":[],"expanded":[],"all":[]}
    for t in range(lookback,len(df)-1):
        if np.isnan(up[t]) or np.isnan(a[t]) or a[t]<=0: continue
        d=0
        if c[t]>up[t] and c[t-1]<=up[t-1]: d=1
        elif c[t]<lo[t] and c[t-1]>=lo[t-1]: d=-1
        if d==0: continue
        w=atr_pct[t-lookback+1:t+1]; w=w[~np.isnan(w)]
        if len(w)<lookback*0.9: continue
        pct=float((w<=atr_pct[t]).mean()*100)
        grp="compressed" if pct<=threshold else "expanded" if pct>=100-threshold else "mid"
        sig=dict(idx=t,dir=d,sl=c[t]-d*1.5*a[t],threshold=threshold,lookback=lookback,pctile=pct)
        groups[grp].append({**sig,"group":grp}); groups["all"].append({**sig,"group":"all"})
    return groups

def main():
    all_trades=[]
    data={s:load_canonical(s,"D1") for s in SYMS}
    for thr in (20,33,50):
        for lb in (126,252,504):
            for sym in SYMS:
                groups=signals_for(data[sym],thr,lb)
                # primary cell: all groups; sensitivity cells: compressed+expanded only
                names=["compressed","mid","expanded","all"] if (thr,lb)==(33,252) else ["compressed","expanded"]
                for g in names:
                    all_trades+=simulate(data[sym],groups[g],sym)
            print("cell",thr,lb,flush=True)
    tr=pd.DataFrame(all_trades); tr.to_csv(f"{RES}/task1_trades.csv",index=False)
    # summary: every cell x group x split (+ex-gold/forex/crypto/long/short for primary)
    rows=[]
    for (thr,lb,g,sp),x in tr.groupby(["threshold","lookback","group","split"]):
        rows.append(dict(threshold=thr,lookback=lb,group=g,split=sp,cut="pooled",**trade_stats(x)))
    prim=tr[(tr.threshold==33)&(tr.lookback==252)]
    cuts={"ex_gold":prim[prim.symbol!="XAUUSD"],"forex":prim[prim.symbol.isin(FOREX)],
          "crypto":prim[prim.symbol.isin(CRYPTO)],"gold":prim[prim.symbol=="XAUUSD"],
          "long":prim[prim.direction>0],"short":prim[prim.direction<0],
          "ex_gold_crypto":prim[~prim.symbol.isin(["XAUUSD"]+CRYPTO)]}
    for cut,x0 in cuts.items():
        for (g,sp),x in x0.groupby(["group","split"]):
            rows.append(dict(threshold=33,lookback=252,group=g,split=sp,cut=cut,**trade_stats(x)))
    summ=pd.DataFrame(rows); summ.to_csv(f"{RES}/task1_summary.csv",index=False)
    print(summ[(summ.threshold==33)&(summ.lookback==252)].to_string())
    print("\nSensitivity compressed OOS/IS:")
    print(summ[(summ.group=="compressed")&(summ.cut=="pooled")].pivot_table(index=["threshold","lookback"],columns="split",values=["n","exp_r"]).to_string())
    # per-symbol primary
    ps=[]
    for (g,sp,sym),x in prim.groupby(["group","split","symbol"]):
        ps.append(dict(group=g,split=sp,symbol=sym,**trade_stats(x)))
    pd.DataFrame(ps).to_csv(f"{RES}/task1_per_symbol.csv",index=False)
    print(pd.DataFrame(ps)[(pd.DataFrame(ps).group=="compressed")].to_string())
    # folds primary
    fr=[]
    for (g,fold),x in prim.groupby(["group","fold"]):
        fr.append(dict(group=g,fold=fold,**trade_stats(x)))
    # ex-gold folds compressed
    for fold,x in prim[(prim.group=="compressed")&(prim.symbol!="XAUUSD")].groupby("fold"):
        fr.append(dict(group="compressed_ex_gold",fold=fold,**trade_stats(x)))
    folds=pd.DataFrame(fr); folds.to_csv(f"{RES}/task1_folds.csv",index=False)
    print(folds.to_string())
    # portfolio primary groups
    d1c=d1_close_map(); prows=[]
    for g in ("compressed","all","expanded","mid"):
        x=prim[prim.group==g].rename(columns={"net_r":"r_net"})
        for period,(st,en) in {"OOS":("2021-01-01","2026-12-01"),"IS15_20":("2015-01-01","2021-01-01")}.items():
            for risk in (0.005,0.01):
                s,monthly,_=portfolio(x,st,en,d1c,risk_pct=risk)
                prows.append(dict(group=g,period=period,risk=risk,**s))
                monthly.to_csv(f"{RES}/task1_monthly_{g}_{period}_{risk}.csv",index=False)
    port=pd.DataFrame(prows); port.to_csv(f"{RES}/task1_portfolio.csv",index=False)
    print(port.to_string())
    # gold share OOS compressed
    oos=prim[(prim.group=="compressed")&(prim.split=="OOS")]
    print("gold share OOS total R", oos[oos.symbol=="XAUUSD"].net_r.sum(), oos.net_r.sum(),
          oos[oos.symbol=="XAUUSD"].net_r.sum()/oos.net_r.sum() if oos.net_r.sum()!=0 else None)

if __name__=="__main__": main()
