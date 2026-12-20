"""Track B micro-account ($100, fixed 0.01 lot) intraday backtests.
Headline: intraday only, ~1 trade/day, same-day exit by 21:00 UTC.
D1/W1 Donchian = reference rows only. Gross P&L: charges/swap NOT
calculated (user instruction). RR>=1, long+short, no martingale/grid.
Signal on bar close, entry next bar open, SL/TP intrabar same TF,
both-hit = SL first, gap through SL/TP fills at open.
$ P&L 0.01 lot: EUR/GBP/AUD 1000*(exit-entry)*dir; USDJPY/USDCAD
1000*(exit-entry)*dir/exit_price; XAUUSD spot 1*(exit-entry)*dir (1 oz).
"""
import os, sys, itertools, pickle
import numpy as np, pandas as pd
sys.path.insert(0, "/home/hatch/workspace/trading-platform/research")
from engine import load_canonical

OUT = os.path.dirname(os.path.abspath(__file__))
SYMS = ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD", "XAUUSD"]
PIP = {"EURUSD":1e-4,"GBPUSD":1e-4,"AUDUSD":1e-4,"USDCAD":1e-4,"USDJPY":1e-2,"XAUUSD":1.0}
GOLD_FIX = {20:2.0, 30:3.0, 50:5.0}   # tier -> gold $ SL distance
END = pd.Timestamp("2026-12-11")
OOS_START = pd.Timestamp("2021-01-01")
def is_start(tf): return pd.Timestamp("2019-01-01") if tf=="M15" else pd.Timestamp("2011-01-01")

def pnl_dollars(sym, entry, exit_px, d, mult=1.0):
    if sym in ("USDJPY","USDCAD"):
        return mult*1000.0*(exit_px-entry)*d/exit_px
    if sym == "XAUUSD":
        return mult*1.0*(exit_px-entry)*d
    return mult*1000.0*(exit_px-entry)*d

class Series:
    def __init__(self, sym, tf):
        self.sym, self.tf = sym, tf
        df = load_canonical(sym, tf).reset_index(drop=True)
        self.df = df
        self.t = df.datetime_utc.values.astype("datetime64[s]").astype(np.int64)
        self.o,self.h,self.l,self.c,self.v = (df[x].values.astype(float)
            for x in ("open","high","low","close","volume"))
        self.n = len(df)
        dt = pd.to_datetime(df.datetime_utc)
        self.hour = dt.dt.hour.values; self.wd = dt.dt.weekday.values
        self.day = dt.dt.normalize().values.astype("datetime64[D]").astype(np.int64)
        pc = np.roll(self.c,1); pc[0]=self.c[0]
        tr = np.maximum(self.h-self.l, np.maximum(np.abs(self.h-pc),np.abs(self.l-pc)))
        self.atr = pd.Series(tr).ewm(alpha=1/14,adjust=False).mean().values
        cs = pd.Series(self.c)
        self.ema21 = cs.ewm(span=21,adjust=False).mean().values
        self.ema50 = cs.ewm(span=50,adjust=False).mean().values
        self.ema200 = cs.ewm(span=200,adjust=False).mean().values
        # last bar index per day with start hour<21 (exit-by-21:00 bar)
        self.eod = {}
        ok = np.where(self.hour<21)[0]
        for i in ok: self.eod[int(self.day[i])] = int(i)
        # session VWAP from 00:00 UTC, typical price x volume (tick vol forex;
        # gold volume is near-constant => effectively TWAP, flagged in report)
        tp = (self.h+self.l+self.c)/3.0
        g = pd.DataFrame({"day":self.day,"pv":tp*self.v,"v":self.v})
        cum = g.groupby("day").cumsum()
        self.vwap = (cum.pv/cum.v.replace(0,np.nan)).values
        # fractal swings k=2
        h,l = self.h,self.l
        sh = np.zeros(self.n,bool); sl = np.zeros(self.n,bool)
        sh[2:-2] = (h[2:-2]>h[1:-3])&(h[2:-2]>h[:-4])&(h[2:-2]>=h[3:-1])&(h[2:-2]>=h[4:])
        sl[2:-2] = (l[2:-2]<l[1:-3])&(l[2:-2]<l[:-4])&(l[2:-2]<=l[3:-1])&(l[2:-2]<=l[4:])
        self.swing_highs = [(int(i),float(h[i])) for i in np.where(sh)[0]]
        self.swing_lows  = [(int(i),float(l[i])) for i in np.where(sl)[0]]

_cache = {}
def get(sym, tf):
    if (sym,tf) not in _cache: _cache[(sym,tf)] = Series(sym,tf)
    return _cache[(sym,tf)]

def dedupe_day(s, sigs):
    """first signal per day per direction"""
    seen=set(); out=[]
    for i,d,st in sigs:
        k=(int(s.day[i]),d)
        if k in seen: continue
        seen.add(k); out.append((i,d,st))
    return out

def cooldown(sigs, cd):
    out=[]; last={}
    for i,d,st in sorted(sigs):
        if i-last.get(d,-10**9)>=cd:
            out.append((i,d,st)); last[d]=i
    return out

# ------------------------------------------------------------- signals
# each returns list (bar_idx, dir, strength) ; strength=|close-level|/ATR-ish
def sig_range(s, rs, re_, break_end):
    df = pd.DataFrame({"day":s.day,"h":s.h,"l":s.l,"hour":s.hour})
    sub = df[(df.hour>=rs)&(df.hour<re_)]
    agg = sub.groupby("day").agg(hi=("h","max"),lo=("l","min"))
    hi = pd.Series(s.day).map(agg.hi).values; lo = pd.Series(s.day).map(agg.lo).values
    sigs=[]
    m = (s.hour>=re_)&(s.hour<break_end)&(s.wd<5)&np.isfinite(hi)
    idx = np.where(m)[0]; idx = idx[(idx>0)&(idx<s.n-1)]
    for i in idx:
        a=s.atr[i]
        if s.c[i]>hi[i]+0.05*a and s.c[i-1]<=hi[i]+0.05*s.atr[i-1]:
            sigs.append((int(i),1,abs(s.c[i]-hi[i])/a))
        elif s.c[i]<lo[i]-0.05*a and s.c[i-1]>=lo[i]-0.05*s.atr[i-1]:
            sigs.append((int(i),-1,abs(s.c[i]-lo[i])/a))
    return dedupe_day(s,sigs)

def sig_pdhl(s):
    df = pd.DataFrame({"day":s.day,"h":s.h,"l":s.l,"wd":s.wd})
    daily = df[df.wd<5].groupby("day").agg(hi=("h","max"),lo=("l","min"))
    prev = daily.shift(1)
    hi = pd.Series(s.day).map(prev.hi).values; lo = pd.Series(s.day).map(prev.lo).values
    sigs=[]
    idx = np.where((s.hour>=7)&(s.hour<20)&(s.wd<5)&np.isfinite(hi))[0]
    idx = idx[(idx>0)&(idx<s.n-1)]
    for i in idx:
        a=s.atr[i]
        if s.c[i]>hi[i] and s.c[i-1]<=hi[i]: sigs.append((int(i),1,abs(s.c[i]-hi[i])/a))
        elif s.c[i]<lo[i] and s.c[i-1]>=lo[i]: sigs.append((int(i),-1,abs(s.c[i]-lo[i])/a))
    return dedupe_day(s,sigs)

def sig_donchian(s, n, h0=7, h1=20):
    hs = pd.Series(s.h).rolling(n).max().shift(1).values
    ls = pd.Series(s.l).rolling(n).min().shift(1).values
    sigs=[]
    idx = np.where((s.hour>=h0)&(s.hour<h1)&(s.wd<5)&np.isfinite(hs))[0]
    idx = idx[(idx>0)&(idx<s.n-1)]
    for i in idx:
        if s.c[i]>hs[i] and s.c[i-1]<=hs[i-1]: sigs.append((int(i),1,abs(s.c[i]-hs[i])/s.atr[i]))
        elif s.c[i]<ls[i] and s.c[i-1]>=ls[i-1]: sigs.append((int(i),-1,abs(s.c[i]-ls[i])/s.atr[i]))
    return cooldown(sigs, 8 if s.tf=="H1" else 16)

def sig_ema(s):
    sigs=[]
    idx = np.where((s.hour>=7)&(s.hour<20)&(s.wd<5))[0]
    idx = idx[(idx>210)&(idx<s.n-1)]
    for i in idx:
        a=s.atr[i]
        if s.ema50[i]>s.ema200[i] and s.l[i]<=s.ema21[i]+0.3*a and s.c[i]>s.ema21[i] \
           and s.c[i]>s.h[i-1] and s.c[i]>s.o[i]:
            sigs.append((int(i),1,abs(s.c[i]-s.ema21[i])/a))
        elif s.ema50[i]<s.ema200[i] and s.h[i]>=s.ema21[i]-0.3*a and s.c[i]<s.ema21[i] \
           and s.c[i]<s.l[i-1] and s.c[i]<s.o[i]:
            sigs.append((int(i),-1,abs(s.c[i]-s.ema21[i])/a))
    return cooldown(sigs, 8 if s.tf=="H1" else 16)

def sig_vwap(s):
    sigs=[]
    idx = np.where((s.hour>=7)&(s.hour<20)&(s.wd<5)&np.isfinite(s.vwap))[0]
    idx = idx[(idx>210)&(idx<s.n-1)]
    for i in idx:
        a=s.atr[i]; vw=s.vwap[i]
        if s.ema50[i]>s.ema200[i] and s.c[i]>vw and s.l[i]<=vw+0.1*a \
           and s.c[i]>s.h[i-1] and s.c[i]>s.o[i]:
            sigs.append((int(i),1,abs(s.c[i]-vw)/a))
        elif s.ema50[i]<s.ema200[i] and s.c[i]<vw and s.h[i]>=vw-0.1*a \
           and s.c[i]<s.l[i-1] and s.c[i]<s.o[i]:
            sigs.append((int(i),-1,abs(s.c[i]-vw)/a))
    return cooldown(sigs, 8 if s.tf=="H1" else 16)

def sig_sr_retest(s):
    """Swing level close-break, retest within 15 bars holds (engine logic)."""
    sigs=[]; pending=[]
    sh=dict(s.swing_highs); sll=dict(s.swing_lows)
    lh=[]; ll=[]
    start_i = int(np.searchsorted(s.t, is_start(s.tf).timestamp()-400*86400))
    for i in range(max(10,start_i), s.n-1):
        if i-2 in sh: lh.append((i-2,sh[i-2]))
        if i-2 in sll: ll.append((i-2,sll[i-2]))
        if s.wd[i]>=5: continue
        a=s.atr[i]
        if 7<=s.hour[i]<20:
            for c0,lev in lh[-12:]:
                if s.c[i]>lev+0.1*a and s.c[i-1]<=lev+0.1*s.atr[i-1] and i-c0<=120:
                    pending.append((lev,1,i+15,i))
            for c0,lev in ll[-12:]:
                if s.c[i]<lev-0.1*a and s.c[i-1]>=lev-0.1*s.atr[i-1] and i-c0<=120:
                    pending.append((lev,-1,i+15,i))
        keep=[]
        for lev,d,exp,born in pending:
            if i>exp: continue
            if i>born and 7<=s.hour[i]<20 and d==1 and s.l[i]<=lev+0.25*a and s.c[i]>lev and s.c[i]>s.o[i]:
                sigs.append((i,1,abs(s.c[i]-lev)/a)); continue
            if i>born and 7<=s.hour[i]<20 and d==-1 and s.h[i]>=lev-0.25*a and s.c[i]<lev and s.c[i]<s.o[i]:
                sigs.append((i,-1,abs(s.c[i]-lev)/a)); continue
            keep.append((lev,d,exp,born))
        pending=keep[-40:]
    return cooldown(sigs, 8 if s.tf=="H1" else 16)

FAMILIES = {  # name -> (tfs, fn, gold_only)
 "asian":      (["H1","M15"], lambda s: sig_range(s,0,7,16), False),
 "london_ny":  (["H1","M15"], lambda s: sig_range(s,7,13,20), False),
 "or_london":  (["M15"],      lambda s: sig_range(s,7,8,16), False),
 "or_ny":      (["M15"],      lambda s: sig_range(s,13,14,20), False),
 "vwap":       (["H1","M15"], sig_vwap, False),
 "ema_pull":   (["H1","M15"], sig_ema, False),
 "donch10":    (["H1","M15"], lambda s: sig_donchian(s,10), False),
 "donch20":    (["H1","M15"], lambda s: sig_donchian(s,20), False),
 "sr_retest":  (["H1","M15"], sig_sr_retest, False),
 "pdhl":       (["H1","M15"], sig_pdhl, False),
 "gold_ny_mom":(["H1","M15"], lambda s: sig_donchian(s,10,13,20), True),
}
# 12 exit configs per family-TF: (sl_kind, sl_val, rr)
EXIT_GRID = ([("fix",30,rr) for rr in (1,1.5,2,3)] +
             [("fix",20,rr) for rr in (1.5,2)] + [("fix",50,rr) for rr in (1.5,2)] +
             [("atr",1.0,rr) for rr in (1.5,2)] + [("atr",1.5,rr) for rr in (1.5,2)])

def config_id(fam,tf,slk,slv,rr):
    sl = f"fix{slv}" if slk=="fix" else f"atr{slv}"
    return f"{fam}_{tf.lower()}_{sl}_rr{rr}"

# ------------------------------------------------------------- simulate
def simulate(s, sigs, slk, slv, rr, intraday=True, timeout_bars=None):
    """Raw trades, one position/symbol, no daily cap / ruin (filters later)."""
    trades=[]; busy=-1
    t0 = is_start(s.tf).timestamp() if intraday else pd.Timestamp("2011-01-01").timestamp()
    for (i,d,st) in sigs:
        e=i+1
        if e>=s.n or e<=busy or s.t[e]<t0 or s.t[e]>=END.timestamp():
            continue
        entry=s.o[e]; a=s.atr[i]
        if slk=="fix":
            dist = GOLD_FIX[slv] if s.sym=="XAUUSD" else slv*PIP[s.sym]
        else:
            dist = slv*a
        if dist<=0: continue
        sl = entry-d*dist; tp = entry+d*rr*dist
        if intraday:
            last = s.eod.get(int(s.day[e]), e)
            if last<e: continue
        else:
            last = min(s.n-1, e+timeout_bars-1)
        o=s.o[e:last+1]; h=s.h[e:last+1]; l=s.l[e:last+1]
        if d==1:
            gap_sl=o<=sl; gap_tp=o>=tp; hit_sl=l<=sl; hit_tp=h>=tp
        else:
            gap_sl=o>=sl; gap_tp=o<=tp; hit_sl=h>=sl; hit_tp=l<=tp
        ev = gap_sl|gap_tp|hit_sl|hit_tp
        if ev.any():
            j=int(np.argmax(ev)); jj=e+j
            if gap_sl[j]:   px,reason=o[j],"gap_sl"
            elif gap_tp[j]: px,reason=o[j],"gap_tp"
            elif hit_sl[j]: px,reason=sl,"sl"      # both-hit => SL first
            else:           px,reason=tp,"tp"
        else:
            jj=last; px=s.c[last]; reason="eod21" if intraday else "timeout"
        busy=jj
        trades.append(dict(symbol=s.sym, signal_time=int(s.t[i]),
            entry_time=int(s.t[e]), exit_time=int(s.t[jj]), entry_day=int(s.day[e]), exit_day=int(s.day[jj]), direction=d,
            entry=float(entry), exit=float(px), sl=float(sl), tp=float(tp),
            pnl=float(pnl_dollars(s.sym,entry,px,d)),
            risk_usd=float(abs(pnl_dollars(s.sym,entry,sl,d))),
            reason=reason, strength=float(st), bars_held=int(jj-e),
            both_hit=int(bool(hit_sl[j] and hit_tp[j] and not gap_sl[j] and not gap_tp[j])) if ev.any() else 0))
    return trades

# ------------------------------------------------------------- filters
LIQ={s:k for k,s in enumerate(['EURUSD','GBPUSD','USDJPY','AUDUSD','USDCAD','XAUUSD'])}
def apply_rules(trades, window, max_per_day=None, max_conc=3, stop_day=False,
                per_symbol_day=False, lot_stepup=False, tie='liq'):
    """Sequential filter over chronological raw trades in window.
    Ruin: realized equity<$20 before entry => stop taking trades.
    max_per_day: cap entries per calendar day (per symbol if flag).
    stop_day: no new entry after day realized P&L >=+$2 or <=-$3.
    lot_stepup: mult=floor(realized_equity/100) min1 (0.01->$200:0.02...),
    sizing on realized equity only; step-down stays 0.01 (min lot)."""
    w0,w1 = window
    ts = sorted([t for t in trades if w0<=t["entry_time"]<w1],
                key=lambda t:(t["entry_time"], -t.get("strength",0) if tie=="strong" else LIQ[t["symbol"]]))
    equity=100.0; open_pos=[]; taken=[]; day_count={}; day_pnl={}
    ruin=False
    for t in ts:
        still=[]
        for p in open_pos:
            if p["exit_time"]<=t["entry_time"]:
                equity+=p["pnl"]
                dk=p["exit_day"]
                day_pnl[dk]=day_pnl.get(dk,0.0)+p["pnl"]
            else: still.append(p)
        open_pos=still
        if equity<20.0:
            ruin=True; break
        dk=t["entry_day"]
        ck=(dk,t["symbol"]) if per_symbol_day else dk
        if max_per_day is not None and day_count.get(ck,0)>=max_per_day: continue
        if stop_day:
            dp=day_pnl.get(dk,0.0)
            if dp>=2.0 or dp<=-3.0: continue
        if len(open_pos)>=max_conc: continue
        if any(p["symbol"]==t["symbol"] for p in open_pos): continue
        mult = max(1,int(equity//100)) if lot_stepup else 1
        p=dict(t); p["lot_mult"]=mult; p["pnl"]=t["pnl"]*mult
        p["risk_usd"]=t["risk_usd"]*mult; p["equity_before"]=equity
        open_pos.append(p); taken.append(p)
        day_count[ck]=day_count.get(ck,0)+1
    # settle remaining for ruin check on final equity
    final_eq = equity + sum(p["pnl"] for p in open_pos)
    if final_eq<20.0: ruin=True
    return taken, ruin

# ------------------------------------------------------------- stats
_EPOCH=pd.Timestamp("1970-01-01")
_meta_cache={}
def window_meta(tf, which):
    key=(tf,which)
    if key in _meta_cache: return _meta_cache[key]
    if which=="is": start=is_start(tf); end=OOS_START
    else: start=OOS_START; end=END
    days=pd.date_range(start, end-pd.Timedelta(days=1), freq="D")
    weekdays=days[days.weekday<5]
    first_mon=start-pd.Timedelta(days=start.weekday())
    last_day=end-pd.Timedelta(days=1)
    mondays=pd.date_range(first_mon, last_day-pd.Timedelta(days=last_day.weekday()), freq="7D")
    meta=dict(start=start,end=end,
        start_ord=int((start-_EPOCH).days), end_ord=int((end-_EPOCH).days),
        wd_ords=np.array([int((d-_EPOCH).days) for d in weekdays]),
        wd_index={int((d-_EPOCH).days):k for k,d in enumerate(weekdays)},
        first_mon_ord=int((first_mon-_EPOCH).days),
        n_wd=len(weekdays), n_wk=len(mondays))
    _meta_cache[key]=meta; return meta

def stats(taken, tf, which, ruin):
    m=window_meta(tf,which); n_wd,n_wk=m["n_wd"],m["n_wk"]
    daily=np.zeros(n_wd); weekly=np.zeros(n_wk)
    cal=np.zeros(m["end_ord"]-m["start_ord"]+8)  # spill for weekend exits
    pnls=np.array([t["pnl"] for t in taken]) if taken else np.array([])
    for t in taken:
        xd=t["exit_day"]
        k=m["wd_index"].get(xd)
        if k is None:  # weekend exit (reference): next weekday bucket
            wd=(xd+3)%7  # 1970-01-01 Thu; Mon=0
            nxt=xd+(7-wd if wd>=5 else 0)
            k=m["wd_index"].get(nxt)
        if k is not None: daily[k]+=t["pnl"]
        wk=int((xd-((xd+3)%7)-m["first_mon_ord"])//7)
        weekly[min(max(wk,0),n_wk-1)]+=t["pnl"]
        ci=xd-m["start_ord"]
        if 0<=ci<len(cal): cal[ci]+=t["pnl"]
    total=float(pnls.sum()) if len(pnls) else 0.0
    eq=100.0+np.cumsum(cal); peak=np.maximum.accumulate(np.concatenate([[100.0],eq]))
    dd=peak-np.concatenate([[100.0],eq]); k=int(np.argmax(dd))
    maxdd=float(dd[k]); maxdd_pct=float(dd[k]/peak[k]*100) if peak[k]>0 else np.nan
    wins=pnls[pnls>0]; losses=pnls[pnls<0]
    return dict(
        n_trades=int(len(taken)), total_pnl=round(total,2),
        final_equity=round(100+total,2), ruin=bool(ruin),
        avg_per_day=round(total/n_wd,4), avg_per_week=round(total/n_wk,4),
        median_week=round(float(np.median(weekly)),2),
        pct_days_ge1=round(float((daily>=1).mean()*100),2),
        pct_days_pos=round(float((daily>0).mean()*100),2),
        pct_weeks_ge5=round(float((weekly>=5).mean()*100),2),
        pct_weeks_pos=round(float((weekly>0).mean()*100),2),
        worst_day=round(float(daily.min()),2), worst_week=round(float(weekly.min()),2),
        best_week=round(float(weekly.max()),2),
        max_dd_usd=round(maxdd,2), max_dd_pct=round(maxdd_pct,2),
        trades_per_day=round(len(taken)/n_wd,3), trades_per_week=round(len(taken)/n_wk,3),
        win_pct=round(float((pnls>0).mean()*100),2) if len(pnls) else np.nan,
        avg_win=round(float(wins.mean()),2) if len(wins) else np.nan,
        avg_loss=round(float(losses.mean()),2) if len(losses) else np.nan,
        expectancy=round(float(pnls.mean()),3) if len(pnls) else np.nan,
        median_risk_usd=round(float(np.median([t["risk_usd"] for t in taken])),2) if taken else np.nan,
        n_weekdays=n_wd, n_weeks=n_wk)

WINDOWS = lambda tf: {"is":(int(is_start(tf).timestamp()),int(OOS_START.timestamp())),
                      "oos":(int(OOS_START.timestamp()),int(END.timestamp()))}

def rows_for_config(fam,tf,slk,slv,rr,raw_by_sym):
    cid=config_id(fam,tf,slk,slv,rr)
    base=dict(config=cid,family=fam,tf=tf,sl_kind=slk,sl_val=slv,rr=rr,
              exit_rule="eod21",reference=False)
    rows=[]
    wins=WINDOWS(tf)
    # per-symbol variants
    for sym,raw in raw_by_sym.items():
        for rule,kw in [("max1_day_sym",dict(max_per_day=1,per_symbol_day=True,max_conc=1)),
                        ("max2_day_sym",dict(max_per_day=2,per_symbol_day=True,max_conc=1)),
                        ("max2_stopday_sym",dict(max_per_day=2,per_symbol_day=True,max_conc=1,stop_day=True))]:
            r=dict(base,scope=sym,rule=rule)
            for wname,win in wins.items():
                taken,ruin=apply_rules(raw,win,**kw)
                for k,v in stats(taken,tf,wname,ruin).items(): r[f"{wname}_{k}"]=v
            rows.append(r)
    # combined variants (all symbols in raw_by_sym; gold-only fam => gold only)
    allraw=[t for raw in raw_by_sym.values() for t in raw]
    for rule,kw in [("combined_all_max3",dict(max_per_day=1,per_symbol_day=True,max_conc=3)),
                    ("combined_first1_liq",dict(max_per_day=1,per_symbol_day=False,max_conc=3,tie="liq")),
                    ("combined_first1_strong",dict(max_per_day=1,per_symbol_day=False,max_conc=3,tie="strong")),
                    ("combined_first2_day",dict(max_per_day=2,per_symbol_day=False,max_conc=3)),
                    ("combined_first2_stopday",dict(max_per_day=2,per_symbol_day=False,max_conc=3,stop_day=True))]:
        r=dict(base,scope="COMBINED",rule=rule)
        for wname,win in wins.items():
            taken,ruin=apply_rules(allraw,win,**kw)
            for k,v in stats(taken,tf,wname,ruin).items(): r[f"{wname}_{k}"]=v
        rows.append(r)
    return rows

def process_combo(args):
    fam,tf=args
    tfs,fn,gold_only=FAMILIES[fam]
    syms=["XAUUSD"] if gold_only else SYMS
    sigs={sym:fn(get(sym,tf)) for sym in syms}
    rows=[]
    for slk,slv,rr in EXIT_GRID:
        raw={sym:simulate(get(sym,tf),sigs[sym],slk,slv,rr) for sym in syms}
        rows+=rows_for_config(fam,tf,slk,slv,rr,raw)
    return rows

def reference_rows():
    rows=[]
    for tf,timeout in [("D1",60),("W1",52)]:
        raw={}
        for sym in SYMS:
            s=get(sym,tf)
            # Donchian20 all hours (daily/weekly bars), SL1.5ATR RR2
            hs=pd.Series(s.h).rolling(20).max().shift(1).values
            ls=pd.Series(s.l).rolling(20).min().shift(1).values
            sigs=[]
            for i in range(21,s.n-1):
                if s.c[i]>hs[i] and s.c[i-1]<=hs[i-1]: sigs.append((i,1,abs(s.c[i]-hs[i])/s.atr[i]))
                elif s.c[i]<ls[i] and s.c[i-1]>=ls[i-1]: sigs.append((i,-1,abs(s.c[i]-ls[i])/s.atr[i]))
            sigs=cooldown(sigs,5 if tf=="D1" else 2)
            raw[sym]=simulate(s,sigs,"atr",1.5,2,intraday=False,timeout_bars=timeout)
        cid=f"REF_donch20_{tf.lower()}_atr1.5_rr2"
        base=dict(config=cid,family="REF_donch20",tf=tf,sl_kind="atr",sl_val=1.5,rr=2,
                  exit_rule=f"timeout{timeout}bars_overnight",reference=True)
        wins={"is":(int(pd.Timestamp('2011-01-01').timestamp()),int(OOS_START.timestamp())),
              "oos":(int(OOS_START.timestamp()),int(END.timestamp()))}
        for sym in SYMS:
            r=dict(base,scope=sym,rule="reference")
            for wname,win in wins.items():
                taken,ruin=apply_rules(raw[sym],win,max_conc=1)
                for k,v in stats(taken,"H1",wname,ruin).items(): r[f"{wname}_{k}"]=v
            rows.append(r)
        allraw=[t for v in raw.values() for t in v]
        r=dict(base,scope="COMBINED",rule="reference_max3")
        for wname,win in wins.items():
            taken,ruin=apply_rules(allraw,win,max_conc=3)
            for k,v in stats(taken,"H1",wname,ruin).items(): r[f"{wname}_{k}"]=v
        rows.append(r)
    return rows

def rerun_config(cid):
    """Return raw_by_sym for a config id (intraday or reference)."""
    if cid.startswith("REF_"):
        tf="D1" if "_d1_" in cid else "W1"; timeout=60 if tf=="D1" else 52
        raw={}
        for sym in SYMS:
            s=get(sym,tf)
            hs=pd.Series(s.h).rolling(20).max().shift(1).values
            ls=pd.Series(s.l).rolling(20).min().shift(1).values
            sigs=[]
            for i in range(21,s.n-1):
                if s.c[i]>hs[i] and s.c[i-1]<=hs[i-1]: sigs.append((i,1,abs(s.c[i]-hs[i])/s.atr[i]))
                elif s.c[i]<ls[i] and s.c[i-1]>=ls[i-1]: sigs.append((i,-1,abs(s.c[i]-ls[i])/s.atr[i]))
            raw[sym]=simulate(s,cooldown(sigs,5 if tf=="D1" else 2),"atr",1.5,2,intraday=False,timeout_bars=timeout)
        return raw,tf
    # parse fam_tf_sl_rr ; fam may contain underscores
    parts=cid.rsplit("_",3)  # fam, tf, sl, rr
    fam,tf,sl,rrs=parts; tf=tf.upper(); rr=float(rrs[2:])
    if sl.startswith("fix"): slk,slv="fix",int(sl[3:])
    else: slk,slv="atr",float(sl[3:])
    tfs,fn,gold_only=FAMILIES[fam]
    syms=["XAUUSD"] if gold_only else SYMS
    raw={sym:simulate(get(sym,tf),fn(get(sym,tf)),slk,slv,rr) for sym in syms}
    return raw,tf

if __name__=="__main__":
    from multiprocessing import Pool
    combos=[(fam,tf) for fam,(tfs,fn,go) in FAMILIES.items() for tf in tfs]
    print("combos",len(combos),"configs",len(combos)*len(EXIT_GRID),flush=True)
    with Pool(4) as p:
        allrows=[]
        for rows in p.imap_unordered(process_combo,combos):
            allrows+=rows; print("done rows",len(allrows),flush=True)
    allrows+=reference_rows()
    df=pd.DataFrame(allrows)
    df.to_csv(os.path.join(OUT,"results_all_configs.csv"),index=False)
    print(df.shape)
    print(df.groupby(["scope","rule"]).size())
