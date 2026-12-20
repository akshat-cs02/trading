"""Track5 common: load canonical series from frozen inputs/ copies only.
Mirrors structure/data_loader.load_canonical + research/engine load, but paths
point at inputs/data. XAUUSD spot only. Charges: none anywhere in track5."""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "inputs", "data")
sys.path.insert(0, os.path.join(HERE, "inputs", "code"))
SYMS = ["EURUSD","USDJPY","GBPUSD","AUDUSD","USDCAD","XAUUSD","BTC","ETH","SOL"]
FILE = {"BTC":"BTCUSDT","ETH":"ETHUSDT","SOL":"SOLUSDT"}
FOREX = ["EURUSD","USDJPY","GBPUSD","AUDUSD","USDCAD"]
CRYPTO = ["BTC","ETH","SOL"]
OOS_START = pd.Timestamp("2021-01-01")
FOLDS = [(2000,2004),(2005,2009),(2010,2014),(2015,2018),(2019,2022),(2023,2026)]

def _primary(sym, tf):
    if sym == "XAUUSD":
        name = {"W1":"XAUUSD_W1_from_D1","D1":"XAUUSD_D1_long","H1":"XAUUSD_H1_merged"}[tf]
        return os.path.join(DATA, f"primary_{name}.csv")
    return os.path.join(DATA, f"primary_{FILE.get(sym,sym)}_{tf}.csv")

def load_canonical(sym, tf):
    df = pd.read_csv(_primary(sym,tf), parse_dates=["datetime_utc"])
    refresh = os.path.join(DATA, f"refresh_{FILE.get(sym,sym)}_{tf}_2026-12-10.csv")
    if os.path.exists(refresh):
        r = pd.read_csv(refresh, parse_dates=["datetime_utc"])
        df = pd.concat([df, r], ignore_index=True)
    if sym == "XAUUSD" and tf in ("D1","W1"):
        alt = pd.read_csv(os.path.join(DATA,"holepatch_forexsb_XAUUSD_D1_from_H1.csv"),
                          parse_dates=["datetime_utc"])
        if tf == "D1":
            have = set(df.datetime_utc)
            add = alt[(alt.datetime_utc>="2025-09-01")&(alt.datetime_utc<="2025-10-31")&
                      (~alt.datetime_utc.isin(have))]
            df = pd.concat([df, add], ignore_index=True)
        else:
            d1 = load_canonical("XAUUSD","D1")
            agg = (d1.set_index("datetime_utc")
                   .resample("W-FRI", label="right", closed="right")
                   .agg(open=("open","first"),high=("high","max"),low=("low","min"),
                        close=("close","last"),volume=("volume","sum"))
                   .dropna().reset_index())
            add = agg[(agg.datetime_utc>="2025-09-12")&(agg.datetime_utc<="2025-10-31")]
            df = pd.concat([df, add], ignore_index=True)
    df = df.sort_values("datetime_utc", kind="stable")
    df = df.drop_duplicates("datetime_utc", keep="last").reset_index(drop=True)
    return df[["datetime_utc","open","high","low","close","volume"]]

def split_of(ts): return "OOS" if ts >= OOS_START else "IS"
def fold_of(ts):
    for a,b in FOLDS:
        if a <= ts.year <= b: return f"{a}-{str(b)[2:]}"
    return "pre-2000"

def trade_stats(g):
    """g: DataFrame with net_r (=gross, zero charges)."""
    if len(g)==0:
        return dict(n=0, exp_r=np.nan, win=np.nan, total_r=0.0, median_r=np.nan, t=np.nan)
    sd = g.net_r.std(ddof=1) if len(g)>1 else np.nan
    return dict(n=int(len(g)), exp_r=float(g.net_r.mean()),
                win=float((g.net_r>0).mean()), total_r=float(g.net_r.sum()),
                median_r=float(g.net_r.median()),
                t=float(g.net_r.mean()/(sd/np.sqrt(len(g)))) if sd and sd>0 else np.nan)

def portfolio(trades, start, end, d1_close, risk_pct=0.005, max_conc=5,
              exposure_cap=0.05, capital=10000.0):
    """research/engine.portfolio logic (no kill switch), + daily MTM DD.
    trades cols: symbol,direction,entry_time,exit_time,entry,risk_dist,r_net.
    Month-end MTM at D1 close; flat month = not positive."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    df = trades[(trades.entry_time>=start)&(trades.entry_time<end)].sort_values("entry_time")
    equity, open_pos, taken = capital, [], []
    for tr in df.itertuples():
        still=[]
        for p in open_pos:
            if p["exit_time"] <= tr.entry_time:
                equity += p["risk_amt"]*p["r_net"]
            else: still.append(p)
        open_pos = still
        if len(open_pos) >= max_conc: continue
        if any(p["symbol"]==tr.symbol for p in open_pos): continue
        risk_amt = risk_pct*equity
        if sum(p["risk_amt"] for p in open_pos)+risk_amt > exposure_cap*equity+1e-9: continue
        p = dict(symbol=tr.symbol, direction=tr.direction, entry_time=tr.entry_time,
                 exit_time=tr.exit_time, entry=tr.entry, risk_dist=tr.risk_dist,
                 r_net=tr.r_net, risk_amt=risk_amt)
        open_pos.append(p); taken.append(p)
    def equity_at(ts):
        eq = capital + sum(p["risk_amt"]*p["r_net"] for p in taken if p["exit_time"]<=ts)
        ts_s = ts.timestamp()
        for p in taken:
            if p["entry_time"] <= ts < p["exit_time"]:
                t,c = d1_close[p["symbol"]]
                pos = np.searchsorted(t, ts_s, side="right")-1
                px = c[max(pos,0)]
                eq += p["risk_amt"]*(p["direction"]*(px-p["entry"])/p["risk_dist"])
        return eq
    mes = pd.date_range(start, end-pd.Timedelta(days=1), freq="M")
    eq_curve = np.array([equity_at(me) for me in mes])
    rets = np.diff(np.concatenate([[capital],eq_curve]))/np.concatenate([[capital],eq_curve[:-1]])
    curve = np.concatenate([[capital],eq_curve])
    dd_m = float(np.min(curve/np.maximum.accumulate(curve)-1)) if len(eq_curve) else 0.0
    # daily MTM DD (phase2 method: daily-close marks)
    days = pd.date_range(start, end-pd.Timedelta(days=1), freq="D")
    deq = np.array([equity_at(d+pd.Timedelta(hours=23,minutes=59)) for d in days])
    dcurve = np.concatenate([[capital],deq])
    dd_d = float(np.min(dcurve/np.maximum.accumulate(dcurve)-1)) if len(deq) else 0.0
    monthly = pd.DataFrame(dict(month=[str(m.date())[:7] for m in mes],
                                equity=eq_curve, ret=rets))
    summ = dict(final=float(eq_curve[-1]) if len(eq_curve) else capital,
                months=int(len(monthly)),
                pos_months=float((monthly.ret>0).mean()) if len(monthly) else np.nan,
                median_month=float(np.median(rets)) if len(rets) else np.nan,
                worst_month=float(np.min(rets)) if len(rets) else np.nan,
                worst_month_label=monthly.loc[monthly.ret.idxmin(),"month"] if len(monthly) else "",
                best_month=float(np.max(rets)) if len(rets) else np.nan,
                max_dd_monthly=dd_m, max_dd_daily=dd_d,
                taken=int(len(taken)), skipped=int(len(df)-len(taken)))
    return summ, monthly, taken

def d1_close_map():
    out={}
    for sym in SYMS:
        df = load_canonical(sym,"D1")
        out[sym]=(df.datetime_utc.values.astype("datetime64[s]").astype(np.int64),
                  df.close.values.astype(float))
    return out
