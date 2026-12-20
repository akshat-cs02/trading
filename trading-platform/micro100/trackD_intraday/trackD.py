"""Track D intraday micro-account deep test. $100, 0.01 lot, intraday only.
Demo/paper. No charges/swap. RR>=1. Long+short. No martingale/grid/averaging.
Execution: signal on completed bar, entry next bar open (stop-entry variants
labelled), SL/TP intrabar both-hit = SL first, gap fill at open, flat by
21:00 UTC (exit close of last bar starting <21:00). IS<=2020, OOS 2021+.
"""
import sys, os, itertools, json
sys.path.insert(0, "/home/hatch/workspace/trading-platform/research")
import numpy as np, pandas as pd
from engine import load_canonical

OUT = os.path.dirname(os.path.abspath(__file__))
SYMS = ["EURUSD","USDJPY","GBPUSD","AUDUSD","USDCAD","XAUUSD"]
END = pd.Timestamp("2026-12-09")
IS_END = pd.Timestamp("2020-12-31")

def mult(sym, px):
    if sym == "XAUUSD": return 1.0
    if sym in ("USDJPY","USDCAD"): return 1000.0/px
    return 1000.0
def pip(sym):
    return {"USDJPY":0.01,"XAUUSD":1.0}.get(sym,0.0001)  # gold unit = $1

class Data:
    def __init__(self, sym, tf):
        self.sym, self.tf = sym, tf
        df = load_canonical(sym, tf)
        df = df[df.datetime_utc <= END + pd.Timedelta(days=1)].reset_index(drop=True)
        self.df = df
        self.t = df.datetime_utc
        self.o,self.h,self.l,self.c = [df[x].values.astype(float) for x in ("open","high","low","close")]
        self.vol = df.volume.values.astype(float)
        self.date = self.t.dt.normalize().values  # datetime64[ns]
        self.hour = self.t.dt.hour.values; self.minute = self.t.dt.minute.values
        self.dow = self.t.dt.dayofweek.values
        pc = np.roll(self.c,1); pc[0]=self.c[0]
        tr = np.maximum(self.h-self.l, np.maximum(np.abs(self.h-pc),np.abs(self.l-pc)))
        self.atr = pd.Series(tr).ewm(alpha=1/14,adjust=False).mean().values
        cs = pd.Series(self.c)
        self.ema20 = cs.ewm(span=20,adjust=False).mean().values
        self.ema50 = cs.ewm(span=50,adjust=False).mean().values
        # day slices
        self.days = {}   # date64 -> (start,end_exclusive)
        uniq, starts = np.unique(self.date, return_index=True)
        starts = list(starts)+[len(df)]
        for k,d in enumerate(uniq):
            self.days[pd.Timestamp(d)] = (starts[k], starts[k+1])
        start = pd.Timestamp("2019-01-01") if tf=="M15" else pd.Timestamp("2011-01-01")
        self.start = start
        self.trading_dates = []
        for ts,(a,b) in self.days.items():
            if ts < start or ts > END or ts.dayofweek>=5: continue
            if b-a >= (40 if tf=="M15" else 12):
                self.trading_dates.append(ts)
        self.trading_dates = sorted(self.trading_dates)
        # session VWAP from 07:00 (M15 only used); volume capped (tick vol, outliers)
        self.vwap = np.full(len(df), np.nan)
        if tf=="M15":
            tp = (self.h+self.l+self.c)/3
            cap = 50000.0
            v = np.minimum(self.vol, cap)
            for d,(a,b) in self.days.items():
                idx = [i for i in range(a,b) if self.hour[i]>=7]
                if not idx: continue
                idx=np.array(idx)
                cv = np.cumsum(v[idx]); cpv=np.cumsum(tp[idx]*v[idx])
                self.vwap[idx] = cpv/np.maximum(cv,1e-9)
    def day_idx(self, ts):
        return self.days.get(pd.Timestamp(ts).normalize(), (None,None))
    def flat_idx(self, a, b):
        """last bar in [a,b) starting <21:00"""
        j=b-1
        while j>=a and self.hour[j]>=21: j-=1
        return j

DATA = {(s,tf):Data(s,tf) for s in SYMS for tf in ("M15","H1")}

# ---------------- signal container ----------------
class SigSet:
    """Signals with padded favourable/adverse excursion paths in $ (0.01 lot)."""
    def __init__(self, name, sym, tf, raw):
        # raw: list of dicts entry_idx, dir, entry_px, strength, width_norm,
        #      opp_dist_usd, struct_dist_usd
        self.name,self.sym,self.tf = name,sym,tf
        d = DATA[(sym,tf)]
        raw = [r for r in raw if d.start <= pd.Timestamp(d.date[r["entry_idx"]]) <= END
               and d.dow[r["entry_idx"]]<5 and d.hour[r["entry_idx"]]<21]
        raw.sort(key=lambda r:r["entry_idx"])
        self.raw = raw; n=len(raw)
        L = 60 if tf=="M15" else 16
        self.fav=np.full((n,L),-1e9); self.adv=np.full((n,L),-1e9)
        self.ofav=np.zeros((n,L)); self.flat_pnl=np.zeros(n)
        self.entry_idx=np.zeros(n,int); self.exit_flat=np.zeros(n,int)
        self.dir=np.zeros(n,int); self.entry_px=np.zeros(n)
        self.dates=[]; self.entry_time=[]
        self.strength=np.zeros(n); self.width_norm=np.full(n,np.nan)
        self.opp=np.full(n,np.nan); self.struct=np.full(n,np.nan)
        self.atr_usd=np.zeros(n); self.pipval=np.zeros(n)
        for k,r in enumerate(raw):
            e=r["entry_idx"]; a,b=d.day_idx(pd.Timestamp(d.date[e]))
            fl=d.flat_idx(a,b); self.exit_flat[k]=fl
            m=mult(sym,r["entry_px"]); direc=r["dir"]
            seg=slice(e,fl+1); ln=fl+1-e
            fav_ext = d.h[seg] if direc==1 else d.l[seg]
            adv_ext = d.l[seg] if direc==1 else d.h[seg]
            self.fav[k,:ln]=np.maximum.accumulate(direc*(fav_ext-r["entry_px"])*m)
            self.adv[k,:ln]=np.maximum.accumulate(direc*(r["entry_px"]-adv_ext)*m)
            self.ofav[k,:ln]=direc*(d.o[seg]-r["entry_px"])*m
            self.ofav[k,0]=0.0  # entry-bar open is pre-entry for stop-entry; not a gap fill
            self.flat_pnl[k]=direc*(d.c[fl]-r["entry_px"])*m
            self.entry_idx[k]=e; self.dir[k]=direc; self.entry_px[k]=r["entry_px"]
            self.dates.append(pd.Timestamp(d.date[e])); self.entry_time.append(d.t.iloc[e])
            self.strength[k]=r.get("strength",0.0)
            self.width_norm[k]=r.get("width_norm",np.nan)
            self.opp[k]=r.get("opp_dist_usd",np.nan)
            self.struct[k]=r.get("struct_dist_usd",np.nan)
            sig_i=r.get("signal_idx",e-1)
            self.atr_usd[k]=d.atr[max(sig_i,0)]*m
            self.pipval[k]=pip(sym)*m
        self.dates=np.array(self.dates,dtype="datetime64[ns]")
    def outcomes(self, sl_usd, rr):
        """Vectorised pnl$, exit_idx for sl array + RR. Both-hit bar = SL."""
        n=len(self.raw)
        if n==0: return np.zeros(0),np.zeros(0,int)
        tp=rr*sl_usd
        hit_tp=self.fav>=tp[:,None]; hit_sl=self.adv>=sl_usd[:,None]
        L=self.fav.shape[1]
        itp=np.where(hit_tp.any(1),hit_tp.argmax(1),L+1)
        isl=np.where(hit_sl.any(1),hit_sl.argmax(1),L+1)
        pnl=self.flat_pnl.copy(); ex=self.exit_flat.copy()
        tp_first=itp<isl; sl_first=isl<=itp
        # gap fill at open of hit bar
        idx=np.where(tp_first)[0]
        if len(idx):
            of=self.ofav[idx,itp[idx]]
            pnl[idx]=np.where(of>=tp[idx],of,tp[idx]); ex[idx]=self.entry_idx[idx]+itp[idx]
        idx=np.where(sl_first & (isl<=L))[0]
        if len(idx):
            oa=-self.ofav[idx,isl[idx]]
            pnl[idx]=np.where(oa>=sl_usd[idx],-oa,-sl_usd[idx]); ex[idx]=self.entry_idx[idx]+isl[idx]
        return pnl,ex

def select_trades(ss, pnl, ex, max_per_day=1, stop_day=None):
    """Sequential selection: non-overlapping, max/day, optional stop-day (+2/-3)."""
    out=[]; cur_date=None; cnt=0; day_pnl=0.0; busy=-1
    for k in range(len(ss.raw)):
        dt=ss.dates[k]
        if dt!=cur_date: cur_date=dt; cnt=0; day_pnl=0.0; busy=-1
        if cnt>=max_per_day or ss.entry_idx[k]<=busy: continue
        if stop_day and cnt>0 and (day_pnl>=stop_day[0] or day_pnl<=stop_day[1]): continue
        out.append(k); cnt+=1; day_pnl+=pnl[k]; busy=ex[k]
    return np.array(out,dtype=int)

# ---------------- signal generators (M15 unless noted) ----------------
def range_break(sym, r0,r1,b0,b1, stop_entry=False):
    d=DATA[(sym,"M15")]; raw=[]
    for ts in d.trading_dates:
        a,b=d.day_idx(ts)
        ridx=[i for i in range(a,b) if r0<=d.hour[i]<r1]
        if len(ridx)<(r1-r0)*3: continue
        hi=max(d.h[i] for i in ridx); lo=min(d.l[i] for i in ridx)
        width=hi-lo
        if width<=0: continue
        for i in range(a,b):
            if not (b0<=d.hour[i]<b1): continue
            if stop_entry:
                hit_hi=d.h[i]>=hi; hit_lo=d.l[i]<=lo
                if hit_hi and hit_lo: break  # ambiguous, skip day
                if hit_hi or hit_lo:
                    direc=1 if hit_hi else -1; level=hi if hit_hi else lo
                    fill=max(level,d.o[i]) if direc==1 else min(level,d.o[i])
                    m=mult(sym,fill)
                    raw.append(dict(entry_idx=i,signal_idx=i,dir=direc,entry_px=float(fill),
                        strength=width/max(d.atr[i],1e-9),width_norm=width/pip(sym),
                        opp_dist_usd=width*m))
                    break
            else:
                if d.c[i]>hi or d.c[i]<lo:
                    direc=1 if d.c[i]>hi else -1; level=hi if direc==1 else lo
                    if i+1>=b: break
                    m=mult(sym,d.o[i+1])
                    raw.append(dict(entry_idx=i+1,signal_idx=i,dir=direc,entry_px=float(d.o[i+1]),
                        strength=abs(d.c[i]-level)/max(d.atr[i],1e-9),width_norm=width/pip(sym),
                        opp_dist_usd=abs(d.o[i+1]-(lo if direc==1 else hi))*m))
                    break
    return raw

_PDL_CACHE={}
def prev_day_levels(d, ts):
    """High/low of last prior date with >=60 M15 bars (full day)."""
    key=(id(d),ts)
    if key in _PDL_CACHE: return _PDL_CACHE[key]
    cand=[x for x in d.days if x<ts]
    for x in sorted(cand,reverse=True):
        a,b=d.days[x]
        if b-a>=60 and x.dayofweek<5:
            r=(max(d.h[a:b]), min(d.l[a:b])); _PDL_CACHE[key]=r; return r
    _PDL_CACHE[key]=(None,None); return None,None

def prevday_break(sym, stop_entry=False):
    d=DATA[(sym,"M15")]; raw=[]
    for ts in d.trading_dates:
        phi,plo=prev_day_levels(d,ts)
        if phi is None: continue
        a,b=d.day_idx(ts)
        for i in range(a,b):
            if not (7<=d.hour[i]<17): continue
            if stop_entry:
                hh,ll=d.h[i]>=phi,d.l[i]<=plo
                if hh and ll: break
                if hh or ll:
                    direc=1 if hh else -1; level=phi if hh else plo
                    fill=max(level,d.o[i]) if direc==1 else min(level,d.o[i])
                    raw.append(dict(entry_idx=i,signal_idx=i,dir=direc,entry_px=float(fill),
                        strength=(phi-plo)/max(d.atr[i],1e-9),width_norm=(phi-plo)/pip(sym),
                        opp_dist_usd=(phi-plo)*mult(sym,fill)))
                    break
            else:
                if d.c[i]>phi or d.c[i]<plo:
                    direc=1 if d.c[i]>phi else -1; level=phi if direc==1 else plo
                    if i+1>=b: break
                    raw.append(dict(entry_idx=i+1,signal_idx=i,dir=direc,entry_px=float(d.o[i+1]),
                        strength=abs(d.c[i]-level)/max(d.atr[i],1e-9),width_norm=(phi-plo)/pip(sym),
                        opp_dist_usd=abs(d.o[i+1]-(plo if direc==1 else phi))*mult(sym,d.o[i+1])))
                    break
    return raw

def vwap_signals(sym, kind):
    d=DATA[(sym,"M15")]; raw=[]; last={1:-99,-1:-99}
    for i in range(60,len(d.c)-1):
        if d.dow[i]>=5 or not (8<=d.hour[i]<16): continue
        if not np.isfinite(d.vwap[i]) or not np.isfinite(d.vwap[i-1]): continue
        a=d.atr[i]
        for direc in (1,-1):
            if i-last[direc]<4: continue
            trend = d.ema20[i]>d.ema50[i] if direc==1 else d.ema20[i]<d.ema50[i]
            if not trend: continue
            if kind=="reclaim":
                ok = (d.c[i-1]<=d.vwap[i-1] and d.c[i]>d.vwap[i] and d.c[i]>d.o[i]) if direc==1 else \
                     (d.c[i-1]>=d.vwap[i-1] and d.c[i]<d.vwap[i] and d.c[i]<d.o[i])
            else: # pullback to VWAP band, rejection close
                ok = (d.l[i]<=d.vwap[i]+0.2*a and d.c[i]>d.vwap[i]+0.1*a and d.c[i]>d.o[i] and d.c[i-1]>d.vwap[i-1]) if direc==1 else \
                     (d.h[i]>=d.vwap[i]-0.2*a and d.c[i]<d.vwap[i]-0.1*a and d.c[i]<d.o[i] and d.c[i-1]<d.vwap[i-1])
            if ok:
                ext = min(d.l[i-3:i+1]) if direc==1 else max(d.h[i-3:i+1])
                m=mult(sym,d.o[i+1])
                raw.append(dict(entry_idx=i+1,signal_idx=i,dir=direc,entry_px=float(d.o[i+1]),
                    strength=abs(d.c[i]-d.vwap[i])/max(a,1e-9),
                    struct_dist_usd=abs(d.o[i+1]-ext)*m))
                last[direc]=i
    return raw

def ema_pullback(sym,tf):
    d=DATA[(sym,tf)]; raw=[]; last={1:-99,-1:-99}; cd=4 if tf=="M15" else 2
    for i in range(60,len(d.c)-1):
        if d.dow[i]>=5 or not (7<=d.hour[i]<17): continue
        a=d.atr[i]
        for direc in (1,-1):
            if i-last[direc]<cd: continue
            if direc==1:
                ok=d.ema20[i]>d.ema50[i] and d.l[i]<=d.ema20[i]+0.3*a and d.c[i]>d.ema20[i] and d.c[i]>d.h[i-1] and d.c[i]>d.o[i]
                ext=d.l[i]
            else:
                ok=d.ema20[i]<d.ema50[i] and d.h[i]>=d.ema20[i]-0.3*a and d.c[i]<d.ema20[i] and d.c[i]<d.l[i-1] and d.c[i]<d.o[i]
                ext=d.h[i]
            if ok:
                m=mult(sym,d.o[i+1])
                raw.append(dict(entry_idx=i+1,signal_idx=i,dir=direc,entry_px=float(d.o[i+1]),
                    strength=abs(d.ema20[i]-d.ema50[i])/max(a,1e-9),
                    struct_dist_usd=abs(d.o[i+1]-ext)*m))
                last[direc]=i
    return raw

def donchian(sym,tf,n):
    d=DATA[(sym,tf)]; raw=[]; last={1:-99,-1:-99}; cd=max(2,n//2)
    hs=pd.Series(d.h).rolling(n).max().shift(1).values
    ls=pd.Series(d.l).rolling(n).min().shift(1).values
    for i in range(n+1,len(d.c)-1):
        if d.dow[i]>=5 or not (7<=d.hour[i]<17): continue
        for direc,ok in ((1,d.c[i]>hs[i] and d.c[i-1]<=hs[i-1]),(-1,d.c[i]<ls[i] and d.c[i-1]>=ls[i-1])):
            if ok and i-last[direc]>=cd:
                level=hs[i] if direc==1 else ls[i]
                raw.append(dict(entry_idx=i+1,signal_idx=i,dir=direc,entry_px=float(d.o[i+1]),
                    strength=abs(d.c[i]-level)/max(d.atr[i],1e-9)))
                last[direc]=i
    return raw

def sr_retest(sym):
    d=DATA[(sym,"M15")]; raw=[]
    for ts in d.trading_dates:
        a,b=d.day_idx(ts)
        phi,plo=prev_day_levels(d,ts)
        ridx=[i for i in range(a,b) if d.hour[i]<7]
        levels=[]
        if phi is not None: levels+=[(phi,1),(plo,-1)]
        if len(ridx)>=12:
            levels+=[(max(d.h[i] for i in ridx),1),(min(d.l[i] for i in ridx),-1)]
        pending=[]; done=False
        for i in range(a,b):
            if done: break
            if not (7<=d.hour[i]<17): continue
            atr=d.atr[i]
            for lev,direc in levels:
                broke = d.c[i]>lev+0.05*atr if direc==1 else d.c[i]<lev-0.05*atr
                prev_in = d.c[i-1]<=lev+0.05*atr if direc==1 else d.c[i-1]>=lev-0.05*atr
                if broke and prev_in and not any(p[0]==lev and p[1]==direc for p in pending):
                    pending.append((lev,direc,i+8,i))
            keep=[]
            for lev,direc,exp,born in pending:
                if i>exp: continue
                if i>born:
                    if direc==1 and d.l[i]<=lev+0.25*atr and d.c[i]>lev and d.c[i]>d.o[i] and i+1<b:
                        m=mult(sym,d.o[i+1])
                        raw.append(dict(entry_idx=i+1,signal_idx=i,dir=1,entry_px=float(d.o[i+1]),
                            strength=abs(d.c[i]-lev)/max(atr,1e-9),
                            struct_dist_usd=abs(d.o[i+1]-(lev-0.5*atr))*m)); done=True; break
                    if direc==-1 and d.h[i]>=lev-0.25*atr and d.c[i]<lev and d.c[i]<d.o[i] and i+1<b:
                        m=mult(sym,d.o[i+1])
                        raw.append(dict(entry_idx=i+1,signal_idx=i,dir=-1,entry_px=float(d.o[i+1]),
                            strength=abs(d.c[i]-lev)/max(atr,1e-9),
                            struct_dist_usd=abs(d.o[i+1]-(lev+0.5*atr))*m)); done=True; break
                keep.append((lev,direc,exp,born))
            pending=keep
    return raw

def gold_ny(sym, kind, thresh):
    assert sym=="XAUUSD"
    d=DATA[(sym,"M15")]; raw=[]
    for ts in d.trading_dates:
        a,b=d.day_idx(ts)
        if kind=="momentum":
            i7=[i for i in range(a,b) if d.hour[i]==7 and d.minute[i]==0]
            i12=[i for i in range(a,b) if d.hour[i]==12 and d.minute[i]==0]
            if not i7 or not i12: continue
            move=d.o[i12[0]]-d.o[i7[0]]
            if abs(move)>=thresh:
                raw.append(dict(entry_idx=i12[0],signal_idx=i12[0]-1,dir=1 if move>0 else -1,
                    entry_px=float(d.o[i12[0]]),strength=abs(move)/max(d.atr[i12[0]-1],1e-9),
                    width_norm=abs(move)))
        else: # 12-13 range break 13-16, thresh = min range width $
            ridx=[i for i in range(a,b) if 12<=d.hour[i]<13]
            if len(ridx)<3: continue
            hi=max(d.h[i] for i in ridx); lo=min(d.l[i] for i in ridx)
            if hi-lo<thresh: continue
            for i in range(a,b):
                if 13<=d.hour[i]<16 and (d.c[i]>hi or d.c[i]<lo):
                    direc=1 if d.c[i]>hi else -1
                    if i+1>=b: break
                    raw.append(dict(entry_idx=i+1,signal_idx=i,dir=direc,entry_px=float(d.o[i+1]),
                        strength=abs(d.c[i]-(hi if direc==1 else lo))/max(d.atr[i],1e-9),
                        width_norm=hi-lo,opp_dist_usd=abs(d.o[i+1]-(lo if direc==1 else hi))))
                    break
    return raw

# ---------------- build signal sets ----------------
SETS={}  # key -> {sym: SigSet}
def add_set(key, tf, gen, syms=SYMS):
    SETS[key]={s:SigSet(key,s,tf,gen(s)) for s in syms}
    print(key, {s:len(SETS[key][s].raw) for s in syms})

add_set("asian","M15",lambda s:range_break(s,0,7,7,10))
add_set("asian_stop","M15",lambda s:range_break(s,0,7,7,10,stop_entry=True))
add_set("london_range","M15",lambda s:range_break(s,7,12,12,16))
add_set("or07","M15",lambda s:range_break(s,7,8,8,12))
add_set("or12","M15",lambda s:range_break(s,12,13,13,17))
add_set("vwap_reclaim","M15",lambda s:vwap_signals(s,"reclaim"))
add_set("vwap_pullback","M15",lambda s:vwap_signals(s,"pullback"))
add_set("ema_m15","M15",lambda s:ema_pullback(s,"M15"))
add_set("ema_h1","H1",lambda s:ema_pullback(s,"H1"))
add_set("don_m15_10","M15",lambda s:donchian(s,"M15",10))
add_set("don_m15_20","M15",lambda s:donchian(s,"M15",20))
add_set("don_h1_10","H1",lambda s:donchian(s,"H1",10))
add_set("don_h1_20","H1",lambda s:donchian(s,"H1",20))
add_set("prevday","M15",lambda s:prevday_break(s))
add_set("prevday_stop","M15",lambda s:prevday_break(s,stop_entry=True))
add_set("sr_retest","M15",lambda s:sr_retest(s))
add_set("gold_mom3","M15",lambda s:gold_ny(s,"momentum",3),["XAUUSD"])
add_set("gold_mom6","M15",lambda s:gold_ny(s,"momentum",6),["XAUUSD"])
add_set("gold_rb2","M15",lambda s:gold_ny(s,"rangebreak",2),["XAUUSD"])
add_set("gold_rb4","M15",lambda s:gold_ny(s,"rangebreak",4),["XAUUSD"])

# ---------------- config grid ----------------
# config: (family, set_key, filter, sl_mode, rr)  sl_mode: opp_cap5, fixed20/30/50
# (gold $2/3/5), atr1.5, atr2, struct_cap5
CONFIGS=[]
def cfg(fam,setk,filt,sl,rr): CONFIGS.append(dict(family=fam,set=setk,filter=filt,sl=sl,rr=rr))
# 1 Asian
for filt,sl,rr in itertools.product(["none","narrow","wide"],["opp_cap5","fixed30","atr1.5"],[1,2]):
    cfg("1_asian_range","asian",filt,sl,rr)
for rr in (1.5,3): cfg("1_asian_range","asian","none","opp_cap5",rr)
for sl,rr in itertools.product(["opp_cap5","fixed30"],[1,2]):
    cfg("1_asian_range_stopentry","asian_stop","none",sl,rr)
# 2 London range
for filt,sl,rr in itertools.product(["none","narrow","wide"],["opp_cap5","fixed30"],[1,2]):
    cfg("2_london_range","london_range",filt,sl,rr)
for rr in (1.5,3): cfg("2_london_range","london_range","none","opp_cap5",rr)
# 3 Opening range
for setk in ("or07","or12"):
    for sl,rr in itertools.product(["opp_cap5","fixed30"],[1,2]):
        cfg("3_opening_range_"+setk,setk,"none",sl,rr)
# 4 VWAP
for setk in ("vwap_reclaim","vwap_pullback"):
    for sl,rr in itertools.product(["struct_cap5","fixed30","atr1.5"],[1,2]):
        cfg("4_"+setk,setk,"none",sl,rr)
# 5 EMA
for setk in ("ema_m15","ema_h1"):
    for sl,rr in itertools.product(["struct_cap5","fixed30"],[1,2]):
        cfg("5_"+setk,setk,"none",sl,rr)
# 6 Donchian
for setk in ("don_m15_10","don_m15_20","don_h1_10","don_h1_20"):
    for rr in (1,2): cfg("6_"+setk,setk,"none","fixed30",rr)
for setk in ("don_m15_10","don_m15_20"):
    for rr in (1,2): cfg("6_"+setk,setk,"none","atr2",rr)
# 7 Prev-day
for sl,rr in itertools.product(["fixed20","fixed30","fixed50"],[1,2]):
    cfg("7_prevday","prevday","none",sl,rr)
for rr in (1,2): cfg("7_prevday_stopentry","prevday_stop","none","fixed30",rr)
# 8 Gold NY
for setk in ("gold_mom3","gold_mom6","gold_rb2","gold_rb4"):
    for rr in (1,2): cfg("8_"+setk,setk,"none","fixed30",rr)  # gold fixed30=$3
cfg("8_gold_mom3","gold_mom3","none","fixed50",2)  # gold $5
# 9 S/R retest
for sl,rr in itertools.product(["struct_cap5","fixed30"],[1,2]):
    cfg("9_sr_retest","sr_retest","none",sl,rr)
for rr in (1.5,3): cfg("9_sr_retest","sr_retest","none","struct_cap5",rr)
for i,c in enumerate(CONFIGS):
    c["id"]=i
    c["name"]=f"{c['family']}|{c['filter']}|{c['sl']}|RR{c['rr']}"
print("param configs",len(CONFIGS))

def sl_array(ss, mode):
    if mode.startswith("fixed"):
        pips=float(mode[5:])  # forex pips; gold fixed20/30/50 = $2/$3/$5
        if ss.sym=="XAUUSD": return np.full(len(ss.raw),pips/10.0)
        return pips*ss.pipval
    if mode=="opp_cap5":
        return np.clip(ss.opp,0.8,5.0)
    if mode=="struct_cap5":
        return np.clip(ss.struct,0.8,5.0)
    if mode.startswith("atr"):
        return np.clip(float(mode[3:])*ss.atr_usd,0.5,6.0)
    raise ValueError(mode)

def filter_mask(ss, filt, sym):
    if filt=="none": return np.ones(len(ss.raw),bool)
    narrow_thr = 6.0 if sym=="XAUUSD" else 30.0
    wide_thr = 10.0 if sym=="XAUUSD" else 50.0
    if filt=="narrow": return ss.width_norm<=narrow_thr
    if filt=="wide": return ss.width_norm>=wide_thr
    raise ValueError(filt)

# ---------------- metrics ----------------
def trading_dates(tf, lo, hi, sym=None):
    if sym: return [d for d in DATA[(sym,tf)].trading_dates if lo<=d<=hi]
    return sorted({d for s2 in SYMS for d in DATA[(s2,tf)].trading_dates if lo<=d<=hi})

def metrics(trades, tdates):
    """trades: DataFrame date,pnl. tdates: denominator trading days."""
    if len(tdates)==0: return {}
    daily=pd.Series(0.0,index=pd.DatetimeIndex(tdates))
    if len(trades):
        g=trades.groupby("date")["pnl"].sum()
        daily.loc[g.index.intersection(daily.index)]=g.loc[g.index.intersection(daily.index)]
    eq=100+daily.cumsum()
    peak=np.maximum.accumulate(np.concatenate([[100],eq.values]))
    dd=float(np.min(np.concatenate([[100],eq.values])-peak))
    wk=daily.groupby([daily.index.isocalendar().year.values,daily.index.isocalendar().week.values]).sum()
    wkcnt=daily.groupby([daily.index.isocalendar().year.values,daily.index.isocalendar().week.values]).count()
    wk=wk[wkcnt>=3]
    wins=trades[trades.pnl>0].pnl if len(trades) else pd.Series(dtype=float)
    losses=trades[trades.pnl<0].pnl if len(trades) else pd.Series(dtype=float)
    return dict(
        n_trades=len(trades), trades_per_day=len(trades)/len(tdates),
        avg_day=daily.mean(), total=daily.sum(), final_eq=eq.iloc[-1],
        min_eq=min(100,eq.min()), max_dd=dd,
        pct_days_ge1=(daily>=1).mean()*100, pct_days_pos=(daily>0).mean()*100,
        worst_day=daily.min(), best_day=daily.max(),
        avg_week=wk.mean() if len(wk) else np.nan,
        median_week=wk.median() if len(wk) else np.nan,
        pct_weeks_ge5=(wk>=5).mean()*100 if len(wk) else np.nan,
        pct_weeks_pos=(wk>0).mean()*100 if len(wk) else np.nan,
        worst_week=wk.min() if len(wk) else np.nan,
        win_pct=(trades.pnl>0).mean()*100 if len(trades) else np.nan,
        avg_win=wins.mean() if len(wins) else np.nan,
        avg_loss=losses.mean() if len(losses) else np.nan,
        expectancy=trades.pnl.mean() if len(trades) else np.nan,
    )

def eval_config(c, sym, max_per_day=1, stop_day=None):
    ss=SETS[c["set"]].get(sym)
    if ss is None or len(ss.raw)==0: return None,None
    sl=sl_array(ss,c["sl"])
    pnl,ex=ss.outcomes(sl,c["rr"])
    mask=filter_mask(ss,c["filter"],sym)
    # apply filter by zeroing selection: temporarily restrict indices
    idx_all=np.where(mask)[0]
    # sequential select on filtered subset (dates/entry/exit arrays subset)
    class Sub: pass
    sub=Sub(); sub.raw=[ss.raw[k] for k in idx_all]; sub.dates=ss.dates[idx_all]
    sub.entry_idx=ss.entry_idx[idx_all]
    sel_local=select_trades(sub,pnl[idx_all],ex[idx_all],max_per_day,stop_day)
    sel=idx_all[sel_local]
    trades=pd.DataFrame(dict(
        date=pd.DatetimeIndex(ss.dates[sel]), entry_time=[ss.entry_time[k] for k in sel],
        symbol=sym, dir=ss.dir[sel], entry_px=ss.entry_px[sel],
        pnl=pnl[sel], sl_usd=sl[sel], tp_usd=c["rr"]*sl[sel],
        strength=ss.strength[sel], config=c["name"], config_id=c["id"]))
    return trades, ss.tf

rows=[]; all_trades_by_cfg={}
for c in CONFIGS:
    syms=list(SETS[c["set"]].keys())
    per_sym={}
    for sym in syms:
        trades,tf=eval_config(c,sym)
        per_sym[sym]=trades
        is_td=trading_dates(tf,DATA[(sym,tf)].start,IS_END,sym)
        oos_td=trading_dates(tf,pd.Timestamp("2021-01-01"),END,sym)
        is_tr=trades[trades.date<=IS_END]; oos_tr=trades[trades.date>IS_END]
        mi=metrics(is_tr,is_td); mo=metrics(oos_tr,oos_td)
        row=dict(scope="symbol",symbol=sym,config_id=c["id"],config=c["name"],
                 family=c["family"],filter=c["filter"],sl=c["sl"],rr=c["rr"],tf=tf)
        for pre,m in (("is",mi),("oos",mo)):
            for k,v in m.items(): row[f"{pre}_{k}"]=v
        td1920=trading_dates(tf,pd.Timestamp("2019-01-01"),IS_END,sym)
        tr1920=trades[(trades.date>=pd.Timestamp("2019-01-01"))&(trades.date<=IS_END)]
        row["is1920_avg_day"]=tr1920.pnl.sum()/len(td1920) if td1920 else np.nan
        for yr in range(2021,2027):
            td=[d for d in oos_td if d.year==yr]
            tr=oos_tr[oos_tr.date.dt.year==yr]
            row[f"y{yr}_avg_day"]=tr.pnl.sum()/len(td) if td else np.nan
            row[f"y{yr}_total"]=tr.pnl.sum()
        rows.append(row)
    all_trades_by_cfg[c["id"]]=per_sym
    # combined variants (only multi-symbol configs)
    if len(syms)>1:
        pool=pd.concat([t for t in per_sym.values() if t is not None],ignore_index=True)
        pool=pool.sort_values("entry_time")
        tf=SETS[c["set"]][syms[0]].tf
        variants={}
        # first chronological 1/day
        variants["combined_first1"]=pool.groupby("date").head(1)
        # strongest/ATR of day (oracle timing upper bound, labelled)
        variants["combined_strongest_oracle"]=pool.loc[pool.groupby("date")["strength"].idxmax()]
        # first 2/day
        variants["combined_first2"]=pool.groupby("date").head(2)
        # all symbols (<=6/day) reference
        variants["combined_all"]=pool
        for vname,tr in variants.items():
            is_td=trading_dates(tf,pd.Timestamp("2019-01-01") if tf=="M15" else pd.Timestamp("2011-01-01"),IS_END)
            oos_td=trading_dates(tf,pd.Timestamp("2021-01-01"),END)
            mi=metrics(tr[tr.date<=IS_END],is_td); mo=metrics(tr[tr.date>IS_END],oos_td)
            row=dict(scope=vname,symbol="ALL6",config_id=c["id"],config=c["name"],
                     family=c["family"],filter=c["filter"],sl=c["sl"],rr=c["rr"],tf=tf)
            for pre,m in (("is",mi),("oos",mo)):
                for k,v in m.items(): row[f"{pre}_{k}"]=v
            for yr in range(2021,2027):
                td=[d for d in oos_td if d.year==yr]
                t2=tr[(tr.date>IS_END)&(tr.date.dt.year==yr)]
                row[f"y{yr}_avg_day"]=t2.pnl.sum()/len(td) if td else np.nan
                row[f"y{yr}_total"]=t2.pnl.sum()
            rows.append(row)

df=pd.DataFrame(rows)
df.to_csv(os.path.join(OUT,"all_configs.csv"),index=False)
print(df.scope.value_counts())
sym_df=df[df.scope=="symbol"].copy()
comb_df=df[df.scope.str.startswith("combined")].copy()
print("\nTOP symbol OOS avg/day")
print(sym_df.sort_values("oos_avg_day",ascending=False)[
    ["symbol","config","is_avg_day","oos_avg_day","oos_trades_per_day","oos_win_pct","oos_expectancy","oos_final_eq","oos_max_dd","oos_pct_weeks_ge5"]].head(20).to_string())
print("\nTOP combined_first1 OOS")
cf=comb_df[comb_df.scope=="combined_first1"]
print(cf.sort_values("oos_avg_day",ascending=False)[
    ["config","is_avg_day","oos_avg_day","oos_trades_per_day","oos_win_pct","oos_expectancy","oos_final_eq","oos_max_dd","oos_avg_week","oos_pct_weeks_ge5"]].head(20).to_string())
print("\nBOTTOM combined_first1")
print(cf.sort_values("oos_avg_day").head(5)[["config","oos_avg_day"]].to_string())
print("\nIS+OOS both positive symbol rows:",((sym_df.is_avg_day>0)&(sym_df.oos_avg_day>0)).sum(),"/",len(sym_df))
print("OOS positive symbol rows:",(sym_df.oos_avg_day>0).sum())
print("combined_first1 OOS pos:",(cf.oos_avg_day>0).sum(),"/",len(cf),
      " IS+OOS pos:",((cf.is_avg_day>0)&(cf.oos_avg_day>0)).sum())
print("ruin symbol OOS final<50:",(sym_df.oos_final_eq<50).mean()*100,
      " min<50:",(sym_df.oos_min_eq<50).mean()*100)
print("ruin combined_first1 final<50:",(cf.oos_final_eq<50).mean()*100," min<50:",(cf.oos_min_eq<50).mean()*100)
print("median OOS avg/day symbol",sym_df.oos_avg_day.median(),"combined_first1",cf.oos_avg_day.median())
# family summary combined_first1
print(cf.groupby("family").oos_avg_day.agg(["count","median","max"]).sort_values("median",ascending=False).to_string())
print(sym_df.groupby("symbol").oos_avg_day.agg(["count","median","max"]).to_string())
df.to_pickle(os.path.join(OUT,"_df.pkl"))
import pickle
with open(os.path.join(OUT,"_trades.pkl"),"wb") as f: pickle.dump(all_trades_by_cfg,f)


# ---------------- rule variants on top + representative configs ----------------
cf=df[df.scope=="combined_first1"].sort_values("oos_avg_day",ascending=False)
top_ids=list(cf.head(10).config_id)
rep_names=["1_asian_range|none|opp_cap5|RR2","2_london_range|none|opp_cap5|RR2",
 "3_opening_range_or07|none|fixed30|RR2","4_vwap_reclaim|none|fixed30|RR2",
 "5_ema_m15|none|fixed30|RR2","6_don_m15_20|none|fixed30|RR2",
 "7_prevday|none|fixed50|RR2","9_sr_retest|none|fixed30|RR1"]
rep_ids=[c["id"] for c in CONFIGS if c["name"] in rep_names]
rule_rows=[]
for cid in sorted(set(top_ids+rep_ids)):
    c=CONFIGS[cid]
    if len(SETS[c["set"]])<2: continue
    tf=SETS[c["set"]]["EURUSD"].tf
    oos_td=trading_dates(tf,pd.Timestamp("2021-01-01"),END)
    is_td=trading_dates(tf,pd.Timestamp("2019-01-01") if tf=="M15" else pd.Timestamp("2011-01-01"),IS_END)
    for vname,mpd,sd in [("max1_per_symbol_pooled",1,None),("max2_per_symbol_pooled",2,None),
                         ("max2_stopday_+2/-3_pooled",2,(2.0,-3.0))]:
        parts=[]
        for sym in SYMS:
            tr,_=eval_config(c,sym,max_per_day=mpd,stop_day=sd)
            if tr is not None: parts.append(tr)
        pool=pd.concat(parts,ignore_index=True)
        mi=metrics(pool[pool.date<=IS_END],is_td); mo=metrics(pool[pool.date>IS_END],oos_td)
        r=dict(config=c["name"],config_id=cid,variant=vname,
               in_top10=cid in top_ids)
        for pre,m in (("is",mi),("oos",mo)):
            for k in ("avg_day","trades_per_day","win_pct","expectancy","final_eq","min_eq","max_dd","avg_week","pct_weeks_ge5","worst_day","worst_week"):
                r[f"{pre}_{k}"]=m[k]
        rule_rows.append(r)
    # combined variants from main df for same config
    for sc in ("combined_first1","combined_first2","combined_strongest_oracle","combined_all"):
        row=df[(df.scope==sc)&(df.config_id==cid)]
        if len(row):
            row=row.iloc[0]
            r=dict(config=c["name"],config_id=cid,variant=sc,in_top10=cid in top_ids)
            for pre in ("is","oos"):
                for k in ("avg_day","trades_per_day","win_pct","expectancy","final_eq","min_eq","max_dd","avg_week","pct_weeks_ge5","worst_day","worst_week"):
                    r[f"{pre}_{k}"]=row[f"{pre}_{k}"]
            rule_rows.append(r)
rules=pd.DataFrame(rule_rows)
rules.to_csv(os.path.join(OUT,"rule_variants.csv"),index=False)
print("\nRULE VARIANTS (top10 combined_first1 configs)")
print(rules[rules.in_top10].pivot_table(index="config",columns="variant",values="oos_avg_day").round(3).to_string())
print(rules[rules.in_top10].pivot_table(index="config",columns="variant",values="oos_trades_per_day").round(2).to_string())

# top trades CSV: top5 symbol rows + top3 combined_first1
sym_top=sym_df.sort_values("oos_avg_day",ascending=False).head(5)
frames=[]
for _,row in sym_top.iterrows():
    tr=all_trades_by_cfg[int(row.config_id)][row.symbol].copy()
    tr["scope"]=f"symbol:{row.symbol}"; frames.append(tr)
for _,row in cf.head(3).iterrows():
    pool=pd.concat([t for t in all_trades_by_cfg[int(row.config_id)].values()],ignore_index=True)
    tr=pool.sort_values("entry_time").groupby("date").head(1).copy()
    tr["scope"]="combined_first1"; frames.append(tr)
top_trades=pd.concat(frames,ignore_index=True).sort_values(["scope","config","entry_time"])
top_trades.to_csv(os.path.join(OUT,"top_trades.csv"),index=False)
print("top_trades rows",len(top_trades))
# sanity: pnl bounds vs SL/TP (gap fills may exceed slightly)
excess=(top_trades.pnl-top_trades.tp_usd).max(); below=(-top_trades.sl_usd-top_trades.pnl).max()
print("sanity max pnl-tp",excess,"max -sl-pnl",below)
allp=pd.concat([t for per in all_trades_by_cfg.values() for t in per.values()],ignore_index=True)
print("sanity ALL max pnl-tp",(allp.pnl-allp.tp_usd).max(),"max -sl-pnl",(-allp.sl_usd-allp.pnl).max(),
      "trades",len(allp))
