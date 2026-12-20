"""Task2 level freshness. Design: HYPOTHESES.md. D1, step60, distance-standardised
DiD (old-recent real) - (old-recent random), cluster bootstrap CI."""
import os, numpy as np, pandas as pd
from common import SYMS, load_canonical, split_of
from indicators import atr as atr_fn
from structure_detect import find_swings, sr_levels

HERE=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(HERE,"results"); os.makedirs(RES,exist_ok=True)
RNG=np.random.default_rng(42)
DIST_BINS=[0.5,1,2,3,4.5,6.0001]; DIST_LAB=["0.5-1","1-2","2-3","3-4.5","4.5-6"]

def eval_level(h,l,c,t,level,atr_t,horizon=60,resolve=30):
    dist=(level-c[t])/atr_t
    if abs(dist)<=0.5 or abs(dist)>6: return None
    side="resistance" if dist>0 else "support"; tol=0.25*atr_t
    end=min(t+horizon,len(c)-1); touch=None
    for j in range(t+1,end+1):
        if (side=="support" and l[j]<=level+tol) or (side=="resistance" and h[j]>=level-tol):
            touch=j; break
    if touch is None:
        return dict(side=side,dist_atr=abs(dist),touched=0,result="untouched",break_idx=-1,fwd20_atr=np.nan)
    rend=min(touch+resolve,len(c)-1)
    for j in range(touch+1,rend+1):
        if side=="support":
            if c[j]<level-0.5*atr_t:
                fwd=(c[j]-c[min(j+20,len(c)-1)])/atr_t  # through = down
                return dict(side=side,dist_atr=abs(dist),touched=1,result="break",break_idx=j,fwd20_atr=float(fwd))
            if h[j]>=level+1.0*atr_t:
                return dict(side=side,dist_atr=abs(dist),touched=1,result="bounce",break_idx=-1,fwd20_atr=np.nan)
        else:
            if c[j]>level+0.5*atr_t:
                fwd=(c[min(j+20,len(c)-1)]-c[j])/atr_t
                return dict(side=side,dist_atr=abs(dist),touched=1,result="break",break_idx=j,fwd20_atr=float(fwd))
            if l[j]<=level-1.0*atr_t:
                return dict(side=side,dist_atr=abs(dist),touched=1,result="bounce",break_idx=-1,fwd20_atr=np.nan)
    return dict(side=side,dist_atr=abs(dist),touched=1,result="unresolved",break_idx=-1,fwd20_atr=np.nan)

def collect(k=2):
    rows=[]
    for sym in SYMS:
        df=load_canonical(sym,"D1")
        h,l,c=df.high.values,df.low.values,df.close.values
        a=atr_fn(h,l,c,14); swings=find_swings(df,k=k)
        for t in range(600,len(df)-61,60):
            if np.isnan(a[t]) or a[t]<=0: continue
            for z in sr_levels(df,t,k=k,swings=swings,atr_arr=a):
                ev=eval_level(h,l,c,t,z["level"],a[t])
                if ev is None: continue
                shift=RNG.uniform(1.0,4.0)*RNG.choice([-1,1])*a[t]
                ev_r=eval_level(h,l,c,t,z["level"]+shift,a[t])
                base=dict(symbol=sym,eval_idx=t,eval_time=df.datetime_utc.iloc[t],
                          split=split_of(df.datetime_utc.iloc[t]),touches=z["touches"],
                          strength=z["strength"],age_bars=z["age_bars"],k=k)
                rows.append({**base,"kind":"real",**ev})
                if ev_r is not None: rows.append({**base,"kind":"random",**ev_r})
        print(sym,k,len(rows),flush=True)
    d=pd.DataFrame(rows)
    d["dist_bin"]=pd.cut(d.dist_atr,DIST_BINS,labels=DIST_LAB,include_lowest=True).astype(str)
    d["stratum"]=d.dist_bin+"|"+d.side
    d["bounce"]=(d.result=="bounce").astype(float)
    d["resolved"]=d.result.isin(["bounce","break"])
    y=pd.to_datetime(d.eval_time).dt.year
    d["fold"]=np.select([(y>=2000)&(y<=2009),(y>=2010)&(y<=2014),(y>=2015)&(y<=2020),(y>=2021)&(y<=2023),y>=2024],
                        ["2000-09","2010-14","2015-20","2021-23","2024-26"],default="pre-2000")
    return d

def std_rate(g, weights):
    """Direct-standardised bounce rate over strata; strata missing in g are
    dropped and weights renormalised (reported via coverage)."""
    r=g[g.resolved].groupby("stratum").bounce.mean()
    w=weights.reindex(r.index).dropna()
    if len(w)==0 or w.sum()==0: return np.nan,0.0
    return float((r.loc[w.index]*w).sum()/w.sum()), float(w.sum())

def did(d, recent_max, old_min, group_col="age_bars", recent_vals=None, old_vals=None):
    """DiD old-recent real minus random, standardised to pooled resolved-real strata."""
    real_res=d[(d.kind=="real")&(d.resolved)]
    weights=real_res.groupby("stratum").size()/len(real_res) if len(real_res) else pd.Series(dtype=float)
    out={}
    for kind in ("real","random"):
        x=d[d.kind==kind]
        if recent_vals is not None:
            rec=x[x[group_col].isin(recent_vals)]; old=x[x[group_col].isin(old_vals)]
        else:
            rec=x[x[group_col]<=recent_max]; old=x[x[group_col]>old_min]
        r_rec,cov_rec=std_rate(rec,weights); r_old,cov_old=std_rate(old,weights)
        out[kind]=dict(recent_rate=r_rec,old_rate=r_old,diff=r_old-r_rec,
                       n_recent_resolved=int(rec.resolved.sum()),n_old_resolved=int(old.resolved.sum()),
                       n_recent=int(len(rec)),n_old=int(len(old)),
                       raw_recent=float(rec[rec.resolved].bounce.mean()) if rec.resolved.sum() else np.nan,
                       raw_old=float(old[old.resolved].bounce.mean()) if old.resolved.sum() else np.nan,
                       cov_recent=cov_rec,cov_old=cov_old)
    return out["real"]["diff"]-out["random"]["diff"], out

def main():
    frames={}
    for k in (2,3):
        d=collect(k=k); frames[k]=d
        d.to_csv(f"{RES}/task2_levels_k{k}.csv",index=False)
    d=frames[2]
    rows=[]
    def add(label,dd,recent,old,**kw):
        for split in ("IS","OOS"):
            sub=dd[dd.split==split]
            val,det=did(sub,recent,old,**kw)
            rows.append(dict(test=label,split=split,did_pp=100*val,
                real_diff_pp=100*det["real"]["diff"],random_diff_pp=100*det["random"]["diff"],
                real_recent=det["real"]["recent_rate"],real_old=det["real"]["old_rate"],
                random_recent=det["random"]["recent_rate"],random_old=det["random"]["old_rate"],
                real_raw_recent=det["real"]["raw_recent"],real_raw_old=det["real"]["raw_old"],
                n_real_recent_res=det["real"]["n_recent_resolved"],n_real_old_res=det["real"]["n_old_resolved"],
                n_rand_recent_res=det["random"]["n_recent_resolved"],n_rand_old_res=det["random"]["n_old_resolved"]))
    add("primary_age_le50_vs_gt150_k2",d,50,150)
    add("sens_age_le30_vs_gt100_k2",d,30,100)
    add("sens_age_le100_vs_gt250_k2",d,100,250)
    add("sens_age_le50_vs_gt150_k3",frames[3],50,150)
    # secondary touches 2 vs 4+
    add("secondary_touches_2_vs_4plus_k2",d,None,None,group_col="touches",
        recent_vals=[2],old_vals=[4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20])
    summ=pd.DataFrame(rows); summ.to_csv(f"{RES}/task2_summary.csv",index=False)
    print(summ.to_string())
    # folds primary
    fr=[]
    for fold in ["pre-2000","2000-09","2010-14","2015-20","2021-23","2024-26"]:
        sub=d[d.fold==fold]
        if len(sub)==0: continue
        val,det=did(sub,50,150)
        fr.append(dict(fold=fold,did_pp=100*val,real_diff_pp=100*det["real"]["diff"],
                       random_diff_pp=100*det["random"]["diff"],
                       n_real_recent_res=det["real"]["n_recent_resolved"],
                       n_real_old_res=det["real"]["n_old_resolved"]))
    folds=pd.DataFrame(fr); folds.to_csv(f"{RES}/task2_folds.csv",index=False); print(folds.to_string())
    # cluster bootstrap OOS primary DiD
    oos=d[d.split=="OOS"].copy(); oos["cluster"]=oos.symbol+"|"+oos.eval_idx.astype(str)
    clusters=oos.cluster.unique(); by={cl:g for cl,g in oos.groupby("cluster")}
    rng=np.random.default_rng(42); boots=[]
    for b in range(2000):
        pick=rng.choice(clusters,size=len(clusters),replace=True)
        samp=pd.concat([by[cl] for cl in pick],ignore_index=True)
        try:
            val,_=did(samp,50,150); boots.append(100*val)
        except Exception: pass
    boots=np.array(boots)
    ci=dict(n_boot=len(boots),did_pp=float(summ[(summ.test.str.startswith("primary"))&(summ.split=="OOS")].did_pp.iloc[0]),
            ci_lo=float(np.percentile(boots,2.5)),ci_hi=float(np.percentile(boots,97.5)),
            boot_median=float(np.median(boots)),frac_le0=float((boots<=0).mean()))
    pd.DataFrame([ci]).to_csv(f"{RES}/task2_bootstrap_oos.csv",index=False); print(ci)
    # breakout follow-through secondary
    br=d[(d.kind=="real")&(d.result=="break")].copy()
    br["age_grp"]=np.where(br.age_bars<=50,"recent_le50",np.where(br.age_bars>150,"old_gt150","mid"))
    ft=br.groupby(["split","age_grp"]).fwd20_atr.agg(["count","mean","median"]).reset_index()
    ft.to_csv(f"{RES}/task2_break_followthrough.csv",index=False); print(ft.to_string())
    # touch/bounce raw overall sanity vs Phase B
    for (sp,kind),g in d.groupby(["split","kind"]):
        print(sp,kind,"levels",len(g),"touch",round(float(g.touched.mean()),4),
              "resolved",int(g.resolved.sum()),"bounce",round(float(g[g.resolved].bounce.mean()),4))

if __name__=="__main__": main()
