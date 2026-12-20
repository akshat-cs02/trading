#!/usr/bin/env python3
"""Track2 clean reimplementations. Own code only; no third-party code executed.
Raw P&L: no fees/spread/swap/commission deducted (user rule).
$100 capital frame, fixed 0.01 lot. Intraday: force exit 21:00 UTC same day.
Entry next M15 bar open after signal close. Intrabar: SL checked before TP.
OOS window: entries 2021-01-01 .. 2026-11-27 (ForexSB M15 last bar).
"""
import os, math
import numpy as np, pandas as pd

BASE = os.path.expanduser("~/workspace/forex-gold/forexsb")
OUT = os.path.dirname(os.path.abspath(__file__))
SYMS = ["EURUSD","GBPUSD","AUDUSD","USDCAD","USDJPY","XAUUSD"]

def load(sym):
    df = pd.read_csv(f"{BASE}/{sym}_M15.csv", parse_dates=["datetime_utc"])
    df = df.sort_values("datetime_utc").drop_duplicates("datetime_utc").reset_index(drop=True)
    return df

def ema(s,n): return s.ewm(span=n, adjust=False).mean()
def rsi(c,n=14):
    d=c.diff(); up=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean()
    dn=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean()
    return 100-100/(1+up/dn.replace(0,np.nan))
def atr(df,n=14):
    pc=df.close.shift(1)
    tr=pd.concat([df.high-df.low,(df.high-pc).abs(),(df.low-pc).abs()],axis=1).max(axis=1)
    return tr.ewm(alpha=1/n,adjust=False).mean()
def adx(df,n=14):
    up=df.high.diff(); dn=-df.low.diff()
    plus=np.where((up>dn)&(up>0),up,0.0); minus=np.where((dn>up)&(dn>0),dn,0.0)
    pc=df.close.shift(1)
    tr=pd.concat([df.high-df.low,(df.high-pc).abs(),(df.low-pc).abs()],axis=1).max(axis=1)
    atr_=tr.ewm(alpha=1/n,adjust=False).mean()
    pdi=100*pd.Series(plus,index=df.index).ewm(alpha=1/n,adjust=False).mean()/atr_
    mdi=100*pd.Series(minus,index=df.index).ewm(alpha=1/n,adjust=False).mean()/atr_
    dx=100*(pdi-mdi).abs()/(pdi+mdi).replace(0,np.nan)
    return dx.ewm(alpha=1/n,adjust=False).mean(), pdi, mdi
def macd_hist(c):
    m=ema(c,12)-ema(c,26); return m-ema(m,9)

def pnl_usd(sym, direction, entry, exit_):
    diff = direction*(exit_-entry)
    if sym=="XAUUSD": return diff*1.0          # 0.01 lot = 1 oz
    if sym in ("USDCAD","USDJPY"): return diff*1000.0/exit_
    return diff*1000.0                          # XXXUSD 0.01 lot = 1000 units

def run(sym, df, signals, sl_mult=1.5, rr=1.5, max_per_day=3, exit_hour=21):
    """signals: array of +1/-1/0 at bar close. SL=sl_mult*ATR14(signal bar), TP=rr*SL."""
    a = atr(df).values
    o,h,l,c = df.open.values, df.high.values, df.low.values, df.close.values
    t = df.datetime_utc
    dates = t.dt.date.values; hours = t.dt.hour.values
    trades=[]; i=0; n=len(df); per_day={}
    while i < n-1:
        s = signals[i]
        if s==0 or not np.isfinite(a[i]) or a[i]<=0:
            i+=1; continue
        entry_i=i+1; entry=o[entry_i]; day=dates[entry_i]
        if not (pd.Timestamp("2021-01-01") <= t.iloc[entry_i] <= pd.Timestamp("2026-11-27 23:59")):
            i+=1; continue
        if per_day.get(day,0)>=max_per_day or hours[entry_i]>=exit_hour:
            i+=1; continue
        sl_dist=sl_mult*a[i]; tp_dist=rr*sl_dist
        sl=entry-s*sl_dist; tp=entry+s*tp_dist
        exit_price=None; exit_i=None; reason=None
        j=entry_i
        while j<n:
            if dates[j]!=day or hours[j]>=exit_hour:
                exit_price=o[j]; exit_i=j; reason="time"; break
            if s>0:
                if l[j]<=sl: exit_price=min(sl,o[j]); exit_i=j; reason="SL"; break
                if h[j]>=tp: exit_price=tp; exit_i=j; reason="TP"; break
            else:
                if h[j]>=sl: exit_price=max(sl,o[j]); exit_i=j; reason="SL"; break
                if l[j]<=tp: exit_price=tp; exit_i=j; reason="TP"; break
            j+=1
        if exit_price is None: break
        pnl=pnl_usd(sym,s,entry,exit_price)
        risk_usd=abs(pnl_usd(sym,s,entry,sl))
        trades.append(dict(symbol=sym,entry_time=t.iloc[entry_i],exit_time=t.iloc[exit_i],
                           direction="long" if s>0 else "short",entry=entry,exit=exit_price,
                           reason=reason,pnl_usd=round(pnl,4),risk_usd=round(risk_usd,4),
                           r_multiple=round(pnl/risk_usd,4) if risk_usd else np.nan))
        per_day[day]=per_day.get(day,0)+1
        i=exit_i+1
    return pd.DataFrame(trades)

# ---------- signal builders (all use only past/closed bars) ----------
def sig_asian(df):
    """GoldScalperM15: 00-08 UTC range, first M15 close beyond range, 1/day."""
    s=np.zeros(len(df),dtype=int)
    d=df.copy(); d["date"]=d.datetime_utc.dt.date; d["hour"]=d.datetime_utc.dt.hour
    for day,g in d.groupby("date"):
        rng=g[(g.hour>=0)&(g.hour<8)]
        if len(rng)<16: continue
        hi,lo=rng.high.max(),rng.low.min()
        after=g[(g.hour>=8)&(g.hour<18)]
        for idx,row in after.iterrows():
            if row.close>hi: s[idx]=1; break
            if row.close<lo: s[idx]=-1; break
    return s

def sig_wham(df):
    """WHAM-FX: EMA9/21 cross + RSI14 >55 long / <45 short."""
    e9,e21,r=ema(df.close,9),ema(df.close,21),rsi(df.close,14)
    s=np.zeros(len(df),dtype=int)
    cross_up=(e9>e21)&(e9.shift(1)<=e21.shift(1))&(r>55)
    cross_dn=(e9<e21)&(e9.shift(1)>=e21.shift(1))&(r<45)
    s[cross_up.fillna(False).values]=1; s[cross_dn.fillna(False).values]=-1
    return s

def sig_kafle(df):
    """GoldenKafle proxy: EMA50 trend + ADX>25 + 20-bar swing breakout + RSI side."""
    e50=ema(df.close,50); r=rsi(df.close,14); ax,_,_=adx(df,14)
    hi=df.high.shift(1).rolling(20).max(); lo=df.low.shift(1).rolling(20).min()
    s=np.zeros(len(df),dtype=int)
    up=(df.close>hi)&(df.close>e50)&(ax>25)&(r>50)
    dn=(df.close<lo)&(df.close<e50)&(ax>25)&(r<50)
    s[up.fillna(False).values]=1; s[dn.fillna(False).values]=-1
    return s

def sig_pullback(df):
    """SlingShot proxy: EMA200(M15) trend, pullback touch EMA20 then close back
    through EMA20 in trend direction (buy-the-dip / sell-the-rip)."""
    e200,e20=ema(df.close,200),ema(df.close,20)
    s=np.zeros(len(df),dtype=int)
    reclaim_up=(df.close>e20)&(df.close.shift(1)<=e20.shift(1))&(df.close>e200)
    reclaim_dn=(df.close<e20)&(df.close.shift(1)>=e20.shift(1))&(df.close<e200)
    s[reclaim_up.fillna(False).values]=1; s[reclaim_dn.fillna(False).values]=-1
    return s

def sig_deriv(df):
    """Deriv combined proxy: EMA9/21 alignment + MACD hist sign + RSI not extreme,
    entry on MACD hist sign flip in EMA direction. Long+short (claim was sell-only)."""
    e9,e21=ema(df.close,9),ema(df.close,21); mh=macd_hist(df.close); r=rsi(df.close,14)
    s=np.zeros(len(df),dtype=int)
    up=(e9>e21)&(mh>0)&(mh.shift(1)<=0)&(r<70)
    dn=(e9<e21)&(mh<0)&(mh.shift(1)>=0)&(r>30)
    s[up.fillna(False).values]=1; s[dn.fillna(False).values]=-1
    return s

def sig_waka_nogrid(df):
    """Waka first-entry only (NO grid): BB35 2sd stretch + RSI20 extreme, fade it."""
    ma=df.close.rolling(35).mean(); sd=df.close.rolling(35).std(); r=rsi(df.close,20)
    s=np.zeros(len(df),dtype=int)
    fade_dn=(df.close>ma+2*sd)&(r>70)   # stretched up -> short
    fade_up=(df.close<ma-2*sd)&(r<30)
    s[fade_up.fillna(False).values]=1; s[fade_dn.fillna(False).values]=-1
    return s

STRATS=[
 ("asian_breakout_goldscalperm15", sig_asian,   dict(sl_mult=4.0, rr=1.0, max_per_day=1)),
 ("wham_ema_rsi",                  sig_wham,    dict(sl_mult=1.5, rr=1.5, max_per_day=3)),
 ("kafle_swing_breakout",          sig_kafle,   dict(sl_mult=1.5, rr=1.5, max_per_day=2)),
 ("slingshot_pullback_proxy",      sig_pullback,dict(sl_mult=1.5, rr=1.5, max_per_day=3)),
 ("deriv_ema_macd_rsi",            sig_deriv,   dict(sl_mult=1.5, rr=1.5, max_per_day=3)),
 ("waka_first_entry_nogrid",       sig_waka_nogrid,dict(sl_mult=1.5,rr=1.0,max_per_day=2)),
 # diagnostic ONLY: same pullback entries, tiny TP 0.25R (RR<1, violates user rule)
 ("DIAG_pullback_tinyTP_0.25R",    sig_pullback,dict(sl_mult=1.5, rr=0.25,max_per_day=3)),
]

def summarize(name,tr):
    if tr.empty: return dict(strategy=name,trades=0)
    tr=tr.sort_values("exit_time")
    weeks=((tr.exit_time.max()-tr.exit_time.min()).days/7) or 1
    # full OOS calendar weeks 2021-01-01..2026-11-27 for $/week denominator
    cal_weeks=(pd.Timestamp("2026-11-27")-pd.Timestamp("2021-01-01")).days/7
    eq=100+tr.pnl_usd.cumsum(); dd=(eq-eq.cummax()).min()
    monthly=tr.groupby(tr.exit_time.dt.to_period("M")).pnl_usd.sum()
    # include idle months in 2021-01..2026-11
    full=pd.period_range("2021-01","2026-11",freq="M")
    monthly=monthly.reindex(full,fill_value=0)
    wins=tr[tr.pnl_usd>0]; losses=tr[tr.pnl_usd<=0]
    return dict(strategy=name,trades=len(tr),win_pct=round(100*len(wins)/len(tr),1),
        avg_win_usd=round(wins.pnl_usd.mean(),2) if len(wins) else 0,
        avg_loss_usd=round(losses.pnl_usd.mean(),2) if len(losses) else 0,
        total_pnl_usd=round(tr.pnl_usd.sum(),2),
        usd_per_week=round(tr.pnl_usd.sum()/cal_weeks,3),
        monthly_pct_on_100=round(100*monthly.mean()/100,2),
        pos_months_pct=round(100*(monthly>0).mean(),1),
        worst_month_usd=round(monthly.min(),2),best_month_usd=round(monthly.max(),2),
        max_dd_usd=round(dd,2),final_equity_from_100=round(100+tr.pnl_usd.sum(),2),
        expectancy_R=round(tr.r_multiple.mean(),3),
        median_risk_usd=round(tr.risk_usd.median(),2))

rows=[]; rows_gold=[]; rows_fx=[]
for name,fn,kw in STRATS:
    alltr=[]
    for sym in SYMS:
        df=load(sym); sig=fn(df)
        tr=run(sym,df,sig,**kw)
        if not tr.empty: alltr.append(tr)
    tr=pd.concat(alltr,ignore_index=True) if alltr else pd.DataFrame()
    tr.to_csv(f"{OUT}/trades_{name}.csv",index=False)
    rows.append(summarize(name,tr))
    rows_gold.append(summarize(name+"_XAUonly",tr[tr.symbol=="XAUUSD"] if not tr.empty else tr))
    rows_fx.append(summarize(name+"_FXonly",tr[tr.symbol!="XAUUSD"] if not tr.empty else tr))
    print(rows[-1]); print(rows_gold[-1])

pd.DataFrame(rows).to_csv(f"{OUT}/results_summary.csv",index=False)
pd.DataFrame(rows_gold+rows_fx).to_csv(f"{OUT}/results_by_universe.csv",index=False)

# per-symbol for main strats
ps=[]
for name,fn,kw in STRATS:
    tr=pd.read_csv(f"{OUT}/trades_{name}.csv",parse_dates=["entry_time","exit_time"])
    for sym,g in tr.groupby("symbol"):
        r=summarize(name,g); r["symbol"]=sym; ps.append(r)
pd.DataFrame(ps).to_csv(f"{OUT}/results_per_symbol.csv",index=False)

# ---- martingale / grid blow-up arithmetic (audit math, not a backtest) ----
# coler07 XAUUSD Martingale Grid defaults: 0.01 lot, x2, grid 500pts=$5 gold move,
# max 8 orders, no individual SL. Basket loss if price runs against all 8 levels
# and then $5 further (i.e. $40 from first entry):
lots=[0.01*2**k for k in range(8)]           # lot sizes
oz=[l*100 for l in lots]                      # ounces
loss_at=[sum(oz[k]*(5*(7-k)+5) for k in range(8))]  # adverse $40 from 1st entry
# Waka: 9 trades, 35pip spacing, multipliers 1,1,2,2,2,1.6,1.6,1.6,1.6 (relative),
# base 0.01 lot forex pip=$0.10: loss if price runs 35*9=315 pips from first entry
mult=[1,1,2,2,2,1.6,1.6,1.6,1.6]
waka_loss=sum(0.01*m*10*(315-35*k) for k,m in enumerate(mult))  # $/pip at 1.0 lot=$10
# GoldenMartingaleTrader: 4 layers x1.6, TP 0.5ATR vs basket circuit breaker 12%
gm_lots=[0.01*1.6**k for k in range(4)]
audit=pd.DataFrame([
 dict(bot="coler07 XAUUSD Martingale Grid (defaults)",detail="8 levels x2, $5 grid, no SL; gold runs $40 against 1st entry",
      total_lots=sum(lots),loss_usd=round(loss_at[0],2),vs_100usd_account=f"{loss_at[0]/100:.1f}x account"),
 dict(bot="Waka Waka grid (9 trades,35pip,mult to 2x) base 0.01",detail="price runs 315 pips against 1st entry, basket still open",
      total_lots=round(sum(0.01*m for m in mult),3),loss_usd=round(waka_loss,2),vs_100usd_account=f"{waka_loss/100:.2f}x account"),
 dict(bot="GoldenMartingaleTrader 4 layers x1.6",detail="total exposure at max layers; basket TP 0.5ATR vs 12% equity circuit-breaker close",
      total_lots=round(sum(gm_lots),4),loss_usd=np.nan,vs_100usd_account="breaker = -$12 on $100 per basket event"),
 dict(bot="Gold Scalper Trading v1.0 geometry",detail="TP ~$1.00 vs SL ~$30 at 0.01 lot gold (1:30); breakeven win% = 30/31",
      total_lots=0.01,loss_usd=30.0,vs_100usd_account="need 96.8% win just to break even (raw)"),
])
audit.to_csv(f"{OUT}/grid_martingale_arithmetic.csv",index=False)
print(audit.to_string())
