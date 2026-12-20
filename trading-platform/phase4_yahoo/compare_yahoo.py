import sys, json, os
import pandas as pd, numpy as np
sys.path.insert(0, os.path.expanduser("~/workspace/trading-platform"))
from validate_data import load_canonical
OUT=os.path.dirname(os.path.abspath(__file__))
MAP={"EURUSD":"EURUSD_X","GBPUSD":"GBPUSD_X","USDJPY":"USDJPY_X","AUDUSD":"AUDUSD_X","USDCAD":"USDCAD_X",
     "BTC":"BTC_USD","ETH":"ETH_USD","SOL":"SOL_USD","XAUUSD":"GC_F"}
TZ={"EURUSD":"Europe/London","GBPUSD":"Europe/London","USDJPY":"Europe/London","AUDUSD":"Europe/London","USDCAD":"Europe/London",
    "BTC":"UTC","ETH":"UTC","SOL":"UTC","XAUUSD":"America/New_York"}

def load_yahoo(sym):
    df=pd.read_csv(f"{OUT}/{MAP[sym]}_yahoo_D1.csv", parse_dates=["datetime_utc"])
    df=df.dropna(subset=["close"]).copy()
    # exchange-local calendar date of bar timestamp
    df["date"]=df["datetime_utc"].dt.tz_convert(TZ[sym]).dt.strftime("%Y-%m-%d")
    # drop partial current/weekend bars: forex/gold after Fri 2026-12-11, crypto today 2026-12-13 partial
    cutoff="2026-12-12" if sym in ("BTC","ETH","SOL") else "2026-12-11"
    df=df[df.date<=cutoff]
    df=df.drop_duplicates("date",keep="last").sort_values("date")
    return df

def stats(m):
    if len(m)<3: return {}
    d=(m.c_close-m.y_close)/m.y_close*100
    ad=d.abs()
    i=ad.idxmax()
    mm=m.sort_values("date"); cr=pd.DataFrame({"c_ret":mm.c_close.pct_change()*100,"y_ret":mm.y_close.pct_change()*100}).dropna()
    return dict(n=int(len(m)), first=m.date.min(), last=m.date.max(),
        median_pct=float(d.median()), mean_pct=float(d.mean()),
        median_abs_pct=float(ad.median()), p95_abs_pct=float(ad.quantile(.95)),
        p99_abs_pct=float(ad.quantile(.99)), max_abs_pct=float(ad.max()),
        max_date=str(m.loc[i,"date"]), max_c=float(m.loc[i,"c_close"]), max_y=float(m.loc[i,"y_close"]),
        corr_close=float(m.c_close.corr(m.y_close)),
        corr_ret=float(cr.c_ret.corr(cr.y_ret)) if len(cr)>3 else None, n_ret=int(len(cr)),
        within_0p1=int((ad<=0.1).sum()), within_0p5=int((ad<=0.5).sum()), gt_1pct=int((ad>1).sum()))

results={}
for sym in MAP:
    canon,_,_=load_canonical(sym,"D1")
    canon=canon.copy(); canon["date"]=canon.datetime_utc.dt.strftime("%Y-%m-%d")
    canon=canon.drop_duplicates("date",keep="last").sort_values("date")
    y=load_yahoo(sym)
    c=canon.rename(columns={k:"c_"+k for k in ["open","high","low","close"]})[["date","c_open","c_high","c_low","c_close","source"]]
    yy=y.rename(columns={k:"y_"+k for k in ["open","high","low","close"]})[["date","y_open","y_high","y_low","y_close"]]
    c["c_ret"]=c.c_close.pct_change()*100; yy["y_ret"]=yy.y_close.pct_change()*100
    m=c.merge(yy,on="date",how="inner").sort_values("date").reset_index(drop=True)
    r={"canon_rows":int(len(canon)),"canon_first":str(canon.date.min()),"canon_last":str(canon.date.max()),
       "yahoo_rows":int(len(y)),"yahoo_first":str(y.date.min()),"yahoo_last":str(y.date.max()),
       "all":stats(m), "from2021":stats(m[m.date>="2021-01-01"]),
       "pre2023":stats(m[m.date<"2023-01-01"]), "from2023":stats(m[m.date>="2023-01-01"])}
    # shift test 2021+: canon date D vs yahoo date D+shift
    shifts={}
    for sh in (-1,0,1):
        yy2=yy.copy(); yy2["date"]=(pd.to_datetime(yy2.date)+pd.Timedelta(days=sh)).dt.strftime("%Y-%m-%d")
        mm=c.merge(yy2,on="date",how="inner"); mm=mm[mm.date>="2021-01-01"]
        s=stats(mm); shifts[str(sh)]=dict(n=s.get("n"),median_abs_pct=s.get("median_abs_pct"),corr_ret=s.get("corr_ret"))
    r["shift_2021plus"]=shifts
    # top deviations 2021+
    mm=m[m.date>="2021-01-01"].copy(); mm["diff_pct"]=(mm.c_close-mm.y_close)/mm.y_close*100
    top=mm.reindex(mm.diff_pct.abs().sort_values(ascending=False).index).head(8)
    r["top_dev_2021plus"]=[dict(date=row.date,c=float(row.c_close),y=float(row.y_close),diff_pct=float(row.diff_pct),source=row.source) for row in top.itertuples()]
    # coverage gaps in overlap window
    r["canon_only_in_yahoo_window"]=int(((c.date>=y.date.min())&(c.date<=y.date.max())&(~c.date.isin(set(y.date)))).sum())
    r["yahoo_only_in_canon_window"]=int(((yy.date>=c.date.min())&(yy.date<=c.date.max())&(~yy.date.isin(set(c.date)))).sum())
    # spot checks: recent/mid/old targets, nearest common <= target
    spots=[]
    for label,target in [("recent","2026-12-09"),("mid","2023-06-15"),("old","2015-06-15" if sym not in ("BTC","ETH","SOL") else "2021-06-15")]:
        cand=m[m.date<=target]
        if len(cand)==0: cand=m.head(1)
        row=cand.iloc[-1]
        spots.append(dict(label=label,date=row.date,source=row.source,
            c=[float(row.c_open),float(row.c_high),float(row.c_low),float(row.c_close)],
            y=[float(row.y_open),float(row.y_high),float(row.y_low),float(row.y_close)]))
    r["spot"]=spots
    results[sym]=r
    a=r["all"]; f=r["from2021"]
    print(f"{sym}: canon {r['canon_first']}..{r['canon_last']} ({r['canon_rows']}) yahoo {r['yahoo_first']}..{r['yahoo_last']} ({r['yahoo_rows']})")
    print(f"  ALL n={a['n']} med={a['median_pct']:+.4f}% medabs={a['median_abs_pct']:.4f}% p95={a['p95_abs_pct']:.4f}% max={a['max_abs_pct']:.3f}%@{a['max_date']} corrC={a['corr_close']:.6f} corrR={a['corr_ret']:.4f}")
    print(f"  2021+ n={f['n']} med={f['median_pct']:+.4f}% medabs={f['median_abs_pct']:.4f}% p95={f['p95_abs_pct']:.4f}% max={f['max_abs_pct']:.3f}%@{f['max_date']} corrC={f['corr_close']:.6f} corrR={f['corr_ret']:.4f} gt1%={f['gt_1pct']}")
    print(f"  pre2023 medabs={r['pre2023'].get('median_abs_pct')} corrR={r['pre2023'].get('corr_ret')} | from2023 medabs={r['from2023'].get('median_abs_pct')} corrR={r['from2023'].get('corr_ret')}")
    print(f"  shifts2021+ {shifts} canon_only={r['canon_only_in_yahoo_window']} yahoo_only={r['yahoo_only_in_canon_window']}")
    print(f"  topdev {[(t['date'],round(t['diff_pct'],3)) for t in r['top_dev_2021plus'][:5]]}")
json.dump(results,open(f"{OUT}/comparison.json","w"),indent=1)

# --- Extra: aligned forex (canon prev-day close vs Yahoo bar-date close), HL, gold basis ---
print("\n=== EXTRA ===")
extra={}
for sym in MAP:
    canon,_,_=load_canonical(sym,"D1"); canon=canon.copy()
    canon["date"]=canon.datetime_utc.dt.strftime("%Y-%m-%d")
    canon=canon.drop_duplicates("date",keep="last").sort_values("date")
    y=load_yahoo(sym)
    c=canon.rename(columns={k:"c_"+k for k in ["open","high","low","close"]})[["date","c_open","c_high","c_low","c_close"]]
    yy=y.rename(columns={k:"y_"+k for k in ["open","high","low","close"]})[["date","y_open","y_high","y_low","y_close"]]
    c["c_ret"]=c.c_close.pct_change()*100; yy["y_ret"]=yy.y_close.pct_change()*100
    e={}
    if sym in ("EURUSD","GBPUSD","USDJPY","AUDUSD","USDCAD"):
        yy2=yy.copy(); yy2["date"]=(pd.to_datetime(yy2.date)-pd.Timedelta(days=1)).dt.strftime("%Y-%m-%d")
        m=c.merge(yy2,on="date",how="inner")
        e["aligned_all"]=stats(m); e["aligned_2021"]=stats(m[m.date>="2021-01-01"])
        e["aligned_pre2023"]=stats(m[m.date<"2023-01-01"]); e["aligned_from2023"]=stats(m[m.date>="2023-01-01"])
        mm=m[m.date>="2021-01-01"].copy(); mm["diff_pct"]=(mm.c_close-mm.y_close)/mm.y_close*100
        top=mm.reindex(mm.diff_pct.abs().sort_values(ascending=False).index).head(5)
        e["aligned_top2021"]=[dict(canon_date=r.date,yahoo_date=str((pd.Timestamp(r.date)+pd.Timedelta(days=1)).date()),c=float(r.c_close),y=float(r.y_close),diff_pct=float(r.diff_pct)) for r in top.itertuples()]
        # same-date high/low
        mh=c.merge(yy,on="date",how="inner"); mh=mh[mh.date>="2021-01-01"]
        for f in ("high","low"):
            d=(mh["c_"+f]-mh["y_"+f])/mh["y_"+f]*100
            e[f"hl_{f}_2021"]=dict(n=int(len(mh)),median_pct=float(d.median()),median_abs_pct=float(d.abs().median()),p95_abs_pct=float(d.abs().quantile(.95)),max_abs_pct=float(d.abs().max()),max_date=str(mh.loc[d.abs().idxmax(),"date"]))
        print(sym,"ALIGNED all medabs%.4f%% corrR%.4f max%.3f%%@%s | 2021 medabs%.4f p95%.4f max%.3f@%s corrR%.4f | pre23 medabs%.4f corrR%.4f | from23 medabs%.4f corrR%.4f"%(
          e["aligned_all"]["median_abs_pct"],e["aligned_all"]["corr_ret"],e["aligned_all"]["max_abs_pct"],e["aligned_all"]["max_date"],
          e["aligned_2021"]["median_abs_pct"],e["aligned_2021"]["p95_abs_pct"],e["aligned_2021"]["max_abs_pct"],e["aligned_2021"]["max_date"],e["aligned_2021"]["corr_ret"],
          e["aligned_pre2023"]["median_abs_pct"],e["aligned_pre2023"]["corr_ret"],e["aligned_from2023"]["median_abs_pct"],e["aligned_from2023"]["corr_ret"]))
        print("  HL2021",{k:(round(v['median_abs_pct'],4),round(v['p95_abs_pct'],3),round(v['max_abs_pct'],3),v['max_date']) for k,v in e.items() if k.startswith('hl_')},
              "topAligned",[(t['canon_date'],round(t['diff_pct'],3)) for t in e["aligned_top2021"]])
    if sym=="XAUUSD":
        m=c.merge(yy,on="date",how="inner"); m["basis_pct"]=(m.c_close-m.y_close)/m.y_close*100; m["basis_abs"]=m.c_close-m.y_close
        m["year"]=m.date.str[:4]
        e["basis_by_year"]={yr:dict(n=int(len(g)),median_pct=float(g.basis_pct.median()),median_abs_usd=float(g.basis_abs.median()),p5=float(g.basis_pct.quantile(.05)),p95=float(g.basis_pct.quantile(.95))) for yr,g in m.groupby("year") if yr>="2015"}
        for yr,v in e["basis_by_year"].items(): print(" gold basis",yr,v)
    extra[sym]=e
json.dump(extra,open(f"{OUT}/extra.json","w"),indent=1)
