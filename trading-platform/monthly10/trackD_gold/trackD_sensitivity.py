#!/usr/bin/env python3
"""Sensitivity: (1) fair-ambiguity (ambiguous bar = 50/50 TP/SL expected value),
(2) M5-path era only (2024-02+), (3) M1-path validation 2026-05+ vs M15 SL-first vs M5 path."""
import glob, os, pickle
import numpy as np, pandas as pd
OUT = os.path.dirname(os.path.abspath(__file__))
res = pd.read_csv(f"{OUT}/trackD_all_configs.csv")
store = pickle.load(open(f"{OUT}/_store.pkl", "rb"))
entries = pickle.load(open(f"{OUT}/_entries.pkl", "rb"))

# ---- 1) fair ambiguity ----
rows = []
for _, r in res.iterrows():
    key = f"{r.strategy}|{r.session}|TP{int(r.tp)}|SL{int(r.sl)}"
    t = store[key].copy()
    amb = t.exit.str.startswith("sl_amb")
    t["pnl_fair"] = np.where(amb, 0.5 * r.tp - 0.5 * r.sl, t.pnl)
    rows.append(dict(config=key, strategy=r.strategy, session=r.session, tp=r.tp, sl=r.sl,
                     trades=len(t), amb_pct=100 * amb.mean(),
                     gross_avg_trade=t.pnl.mean(), fair_avg_trade=t.pnl_fair.mean(),
                     fair_net35_avg_trade=t.pnl_fair.mean() - 0.35,
                     fair_net20_avg_trade=t.pnl_fair.mean() - 0.20,
                     fair_win_proxy=np.nan))
fair = pd.DataFrame(rows); fair.to_csv(f"{OUT}/trackD_fair_ambiguity.csv", index=False)
print("FAIR-ambiguity: configs fair_net35>0:", (fair.fair_net35_avg_trade > 0).sum(), "/", len(fair),
      "| fair gross>0:", (fair.fair_avg_trade > 0).sum())
print(fair.sort_values("fair_net35_avg_trade", ascending=False).head(12).round(3).to_string())
print(fair.groupby(["tp", "sl"]).agg(amb=("amb_pct", "mean"), gross=("gross_avg_trade", "mean"),
      fair=("fair_avg_trade", "mean"), fair_net35=("fair_net35_avg_trade", "mean")).round(3).to_string())

# ---- 2) M5-path era only (2024-02-05+) from stored trades ----
rows = []
for _, r in res.iterrows():
    key = f"{r.strategy}|{r.session}|TP{int(r.tp)}|SL{int(r.sl)}"
    t = store[key]; t = t[pd.to_datetime(t.date) >= "2024-02-05"]
    if len(t) < 100: continue
    rows.append(dict(config=key, trades=len(t), win=100*(t.pnl>0).mean(), amb_pct=100*t.amb.mean(),
                     gross_avg=t.pnl.mean(), net35_avg=t.pnl.mean()-0.35))
era = pd.DataFrame(rows); era.to_csv(f"{OUT}/trackD_m5era_2024plus.csv", index=False)
print("\nM5-era 2024+: net35>0:", (era.net35_avg > 0).sum(), "/", len(era))
print(era.sort_values("net35_avg", ascending=False).head(10).round(3).to_string())

# ---- 3) M1 path validation ----
BASE = "/home/hatch/workspace/forex-gold/forexsb"; DATA = "/home/hatch/workspace/trading-platform/data"
def load(tf):
    fr = [pd.read_csv(f"{BASE}/XAUUSD_{tf}.csv", parse_dates=["datetime_utc"])]
    for p in sorted(glob.glob(f"{DATA}/XAUUSD_{tf}_refresh_*.csv")):
        fr.append(pd.read_csv(p, parse_dates=["datetime_utc"]))
    return pd.concat(fr).drop_duplicates("datetime_utc", keep="last").sort_values("datetime_utc").reset_index(drop=True)
m15, m5, m1 = load("M15"), load("M5"), load("M1")
for d in (m15, m5, m1):
    d["date"] = d.datetime_utc.dt.date; d["mins"] = d.datetime_utc.dt.hour*60 + d.datetime_utc.dt.minute
m5["bucket"] = m5.datetime_utc.dt.floor("15min"); m1["bucket"] = m1.datetime_utc.dt.floor("15min")
m5map = {k: list(zip(g.high, g.low)) for k, g in m5.groupby("bucket")}
m1map = {k: list(zip(g.high, g.low)) for k, g in m1.groupby("bucket")}
O,H,L,C = m15.open.values, m15.high.values, m15.low.values, m15.close.values
MINS, DATES, TIMES = m15.mins.values, m15.date.values, m15.datetime_utc.values

def run(e, direction, tp, sl, pathmap):
    entry = O[e]; date = DATES[e]
    tp_px = entry + direction*tp; sl_px = entry - direction*sl; j = e
    while j < len(m15) and DATES[j] == date and MINS[j] < 1260:
        hit_tp = H[j] >= tp_px if direction > 0 else L[j] <= tp_px
        hit_sl = L[j] <= sl_px if direction > 0 else H[j] >= sl_px
        if hit_tp and hit_sl:
            subs = pathmap.get(pd.Timestamp(TIMES[j])) if pathmap else None
            if subs:
                for sh, slo in subs:
                    s_tp = sh >= tp_px if direction > 0 else slo <= tp_px
                    s_sl = slo <= sl_px if direction > 0 else sh >= sl_px
                    if s_tp and s_sl: return -sl
                    if s_tp: return tp
                    if s_sl: return -sl
            return -sl
        if hit_tp: return tp
        if hit_sl: return -sl
        j += 1
    return direction * (C[j-1] - entry) if j > e else 0.0

SUB = [("control_0800_long","both"),("prev_day_hl_breakout","ny"),("ema_pullback","london"),
       ("session_range_breakout","both"),("donchian_m15","both"),("vwap_reclaim","both"),
       ("momentum_candle","both"),("donchian_h1","london")]
rows = []
for strat, sess in SUB:
    ents = [(e,d) for e,d in entries[f"{strat}|{sess}"] if str(DATES[e]) >= "2026-05-08"]
    for tp, sl in [(1,1),(2,1),(2,2),(3,2),(3,3),(5,2),(5,3)]:
        out = {}
        for name, pm in [("m15_slfirst", None), ("m5_path", m5map), ("m1_path", m1map)]:
            pnls = [run(e, d, tp, sl, pm) for e, d in ents]
            out[name+"_avg"] = np.mean(pnls); out[name+"_win"] = 100*np.mean(np.array(pnls) > 0)
        rows.append(dict(strategy=strat, session=sess, tp=tp, sl=sl, trades=len(ents), **out))
val = pd.DataFrame(rows); val.to_csv(f"{OUT}/trackD_m1path_validation_2026.csv", index=False)
print("\nM1-path validation 2026-05-08+ (gross avg $/trade):")
print(val.round(3).to_string())
print("\nmean across subset by tp/sl:")
print(val.groupby(["tp","sl"])[["m15_slfirst_avg","m5_path_avg","m1_path_avg","m1_path_win"]].mean().round(3).to_string())
