"""Task3 Peak-R Giveback Guard overlay. Design: HYPOTHESES.md.
Base logic = research/engine.py frozen copy, charges zero (cost_mult=0).
Guard: peak_R (bar extremes, close-updated, next-bar effective) >= A ->
stop ratchets to entry+dir*(peak_R-G)*risk, tighten-only."""
import os, sys, numpy as np, pandas as pd
from common import SYMS, load_canonical, split_of, fold_of, trade_stats, portfolio, d1_close_map
import research_engine as eng

HERE=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(HERE,"results"); os.makedirs(RES,exist_ok=True)
# point engine loader at frozen inputs via common loader
eng.load_canonical = load_canonical

def simulate_guard(s, signals, exit_kind, lower=None, guard=None):
    """Copy of engine.simulate with zero charges + optional guard (A,G)."""
    trades=[]; busy_until=-1
    start_ts=pd.Timestamp(eng.START[s.tf]).timestamp()
    for (i,d,sl_abs,atr_mult) in signals:
        e=i+1
        if e>=s.n or e<=busy_until or s.t[i]<start_ts: continue
        entry=s.o[e]; a=s.atr[i]
        sl=sl_abs if sl_abs is not None else entry-d*atr_mult*a
        risk=d*(entry-sl)
        if risk<0.3*a or risk>4.0*a or risk<=0: continue
        rr={"fixed_1r":1.0,"fixed_1.5r":1.5,"fixed_2r":2.0,"fixed_3r":3.0,"be1r_tp3r":3.0}.get(exit_kind)
        tp=entry+d*rr*risk if rr else None
        stop,extreme,be_done=sl,entry,False
        peak_r=0.0; guard_fired=False
        exit_px=exit_i=None; reason="timeout"; amb=resolved=0
        last=min(s.n-1,e+eng.MAX_HOLD[s.tf])
        for j in range(e,last+1):
            o,h,l,c=s.o[j],s.h[j],s.l[j],s.c[j]
            if d==1 and o<=stop: exit_px,exit_i,reason=o,j,"gap_sl";break
            if d==-1 and o>=stop: exit_px,exit_i,reason=o,j,"gap_sl";break
            if tp is not None and d==1 and o>=tp: exit_px,exit_i,reason=o,j,"gap_tp";break
            if tp is not None and d==-1 and o<=tp: exit_px,exit_i,reason=o,j,"gap_tp";break
            hit_sl=l<=stop if d==1 else h>=stop
            hit_tp=tp is not None and (h>=tp if d==1 else l<=tp)
            if hit_sl and hit_tp:
                amb+=1
                r=eng._resolve_ambiguous(lower,s.t[j],s.t[j]+eng.TF_MIN[s.tf]*60,d,stop,tp)
                if r=="tp": resolved+=1; exit_px,exit_i,reason=tp,j,"tp"
                else:
                    if r=="sl": resolved+=1
                    exit_px,exit_i,reason=stop,j,"sl"
                break
            if hit_sl:
                exit_px,exit_i,reason=stop,j,("guard_sl" if guard_fired and abs(stop-sl)>1e-12 else "sl");break
            if hit_tp: exit_px,exit_i,reason=tp,j,"tp";break
            extreme=max(extreme,h) if d==1 else min(extreme,l)
            peak_r=max(peak_r,d*(extreme-entry)/risk)
            if exit_kind=="atr_trail":
                cand=extreme-d*2.5*a
                stop=max(stop,cand) if d==1 else min(stop,cand)
            elif exit_kind=="swing_trail":
                sw=s.last_sl[j] if d==1 else s.last_sh[j]
                if np.isfinite(sw):
                    cand=sw-d*0.1*a
                    stop=max(stop,cand) if d==1 else min(stop,cand)
            elif exit_kind=="be1r_tp3r" and not be_done:
                if d*(extreme-entry)>=risk: stop,be_done=entry,True
            if guard is not None:
                A,G=guard
                if peak_r>=A:
                    cand=entry+d*(peak_r-G)*risk
                    new_stop=max(stop,cand) if d==1 else min(stop,cand)
                    if new_stop!=stop: guard_fired=True
                    stop=new_stop
            if j==last: exit_px,exit_i,reason=c,j,"timeout"
        if exit_px is None: continue
        busy_until=exit_i
        r_gross=d*(exit_px-entry)/risk
        trades.append(dict(symbol=s.sym,tf=s.tf,direction=d,
            signal_time=pd.Timestamp(s.t[i],unit="s"),entry_time=pd.Timestamp(s.t[e],unit="s"),
            exit_time=pd.Timestamp(s.t[exit_i],unit="s"),entry=float(entry),exit=float(exit_px),
            sl=float(sl),risk_dist=float(risk),atr=float(a),r_net=float(r_gross),
            reason=reason,peak_r=float(peak_r),guard_fired=bool(guard_fired),
            bars_held=int(exit_i-e)))
    return trades

BASES={"donchian20_d1_atr_trail":("D1","atr_trail"),"donchian20_w1_fixed_3r":("W1","fixed_3r")}
VARIANTS={"base":None,"prg_A2_G1":(2.0,1.0),"prg_A2_G075":(2.0,0.75),
          "prg_A2_G15":(2.0,1.5),"prg_A15_G1":(1.5,1.0),"prg_A25_G1":(2.5,1.0)}

def main():
    series={}
    for sym in SYMS:
        for tf in ("W1","D1","H1"):
            series[(sym,tf)]=eng.Series(sym,tf,df=load_canonical(sym,tf))
        print("series",sym,flush=True)
    all_trades=[]
    for base,(tf,exit_kind) in BASES.items():
        lower_tf=eng.LOWER[tf]
        for var,guard in VARIANTS.items():
            for sym in SYMS:
                s=series[(sym,tf)]; lower=series[(sym,lower_tf)]
                sigs=eng.sig_donchian(s,20)
                tr=simulate_guard(s,sigs,exit_kind,lower=lower,guard=guard)
                for t in tr: t.update(base=base,variant=var)
                all_trades+=tr
            print(base,var,flush=True)
    tr=pd.DataFrame(all_trades)
    tr["net_r"]=tr["r_net"]
    tr["split"]=tr.entry_time.apply(split_of); tr["fold"]=tr.entry_time.apply(fold_of)
    tr.to_csv(f"{RES}/task3_trades.csv",index=False)
    # trade summary
    rows=[]
    for (base,var,sp),g in tr.groupby(["base","variant","split"]):
        rows.append(dict(base=base,variant=var,split=sp,guard_fired=int(g.guard_fired.sum()),
                         guard_exits=int((g.reason=="guard_sl").sum()),
                         avg_peak_r=float(g.peak_r.mean()),**trade_stats(g)))
    summ=pd.DataFrame(rows); summ.to_csv(f"{RES}/task3_trade_summary.csv",index=False)
    print(summ.to_string())
    # folds
    fr=[]
    for (base,var,fold),g in tr.groupby(["base","variant","fold"]):
        fr.append(dict(base=base,variant=var,fold=fold,**trade_stats(g)))
    folds=pd.DataFrame(fr); folds.to_csv(f"{RES}/task3_folds.csv",index=False)
    print(folds[folds.variant.isin(["base","prg_A2_G1"])].to_string())
    # per-symbol OOS primary
    ps=[]
    for (base,var,sym),g in tr[tr.split=="OOS"].groupby(["base","variant","symbol"]):
        if var in ("base","prg_A2_G1"): ps.append(dict(base=base,variant=var,symbol=sym,**trade_stats(g)))
    pd.DataFrame(ps).to_csv(f"{RES}/task3_per_symbol_oos.csv",index=False)
    # portfolio
    d1c=d1_close_map(); prows=[]
    for (base,var),g in tr.groupby(["base","variant"]):
        for period,(st,en) in {"OOS":("2021-01-01","2026-12-01"),"IS15_20":("2015-01-01","2021-01-01")}.items():
            for risk in (0.005,0.01):
                s,monthly,_=portfolio(g,st,en,d1c,risk_pct=risk)
                prows.append(dict(base=base,variant=var,period=period,risk=risk,**s))
                if var in ("base","prg_A2_G1"):
                    monthly.to_csv(f"{RES}/task3_monthly_{base}_{var}_{period}_{risk}.csv",index=False)
    port=pd.DataFrame(prows); port.to_csv(f"{RES}/task3_portfolio.csv",index=False)
    print(port.to_string())

if __name__=="__main__": main()
