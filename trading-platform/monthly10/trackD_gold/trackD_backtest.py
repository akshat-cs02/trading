#!/usr/bin/env python3
"""Track D — Gold micro intraday: $100, 0.01 lot = 1 oz, $1 move = $1.
XAUUSD SPOT only (ForexSB/Dukascopy). M15 signals, entry next bar open,
max 1 trade/day (first signal in session window), flat 21:00 UTC.
Intrabar SL/TP: if both in same M15 bar, use M5 sub-bar path where available
(2024-02+); if still ambiguous in same M5 bar, or pre-2024, SL-first (conservative).
Gross PnL first; spread deducted per trade afterwards ($0.20/0.35/0.50).
"""
import glob, itertools, os
import numpy as np, pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))
BASE = "/home/hatch/workspace/forex-gold/forexsb"
DATA = "/home/hatch/workspace/trading-platform/data"

def load(tf, base=True):
    frames = []
    if base:
        frames.append(pd.read_csv(f"{BASE}/XAUUSD_{tf}.csv", parse_dates=["datetime_utc"]))
    for p in sorted(glob.glob(f"{DATA}/XAUUSD_{tf}_refresh_*.csv")):
        frames.append(pd.read_csv(p, parse_dates=["datetime_utc"]))
    d = pd.concat(frames).drop_duplicates("datetime_utc", keep="last").sort_values("datetime_utc")
    return d.reset_index(drop=True)

m15 = load("M15"); m5 = load("M5"); h1 = load("H1")
for d in (m15, m5, h1):
    d["date"] = d.datetime_utc.dt.date
    d["mins"] = d.datetime_utc.dt.hour * 60 + d.datetime_utc.dt.minute
print("M15", len(m15), m15.datetime_utc.min(), m15.datetime_utc.max())
print("M5 ", len(m5), m5.datetime_utc.min(), m5.datetime_utc.max())
print("H1 ", len(h1), h1.datetime_utc.min(), h1.datetime_utc.max())

# ---------- indicators on M15 ----------
c = m15.close
m15["ema20"] = c.ewm(span=20, adjust=False).mean()
m15["ema50"] = c.ewm(span=50, adjust=False).mean()
tr = pd.concat([m15.high - m15.low, (m15.high - c.shift()).abs(), (m15.low - c.shift()).abs()], axis=1).max(axis=1)
m15["atr14"] = tr.ewm(alpha=1/14, adjust=False).mean()
tp_ = (m15.high + m15.low + m15.close) / 3
m15["vwap"] = (tp_ * m15.volume).groupby(m15.date).cumsum() / m15.volume.groupby(m15.date).cumsum()
m15["don_hi"] = m15.high.shift(1).rolling(20).max()
m15["don_lo"] = m15.low.shift(1).rolling(20).min()

# prev-day H/L (UTC day, prior date present in data)
day = m15.groupby("date").agg(dh=("high", "max"), dl=("low", "min"), do=("open", "first"),
                               dc=("close", "last"), n=("close", "size"))
day["pdh"] = day.dh.shift(1); day["pdl"] = day.dl.shift(1)
m15 = m15.join(day[["pdh", "pdl"]], on="date")

# session ranges: Asian 00:00-08:00, London-morning 08:00-13:30
def rng(lo, hi, name):
    s = m15[(m15.mins >= lo) & (m15.mins < hi)].groupby("date").agg(**{name+"_h": ("high", "max"), name+"_l": ("low", "min")})
    return s
m15 = m15.join(rng(0, 480, "asia"), on="date").join(rng(480, 810, "lonam"), on="date")

# H1 Donchian20 signal mapped to M15 timestamps (signal known at H1 bar close = start+60m)
h1["don_hi"] = h1.high.shift(1).rolling(20).max(); h1["don_lo"] = h1.low.shift(1).rolling(20).min()
h1["sig_t"] = h1.datetime_utc + pd.Timedelta(minutes=60)
h1_sig = {}
for _, r in h1.iterrows():
    if r.close > r.don_hi: h1_sig[r.sig_t] = 1
    elif r.close < r.don_lo: h1_sig[r.sig_t] = -1

# ---------- raw signals: dict strategy -> list of (signal_bar_idx, direction) ----------
# signal at bar i close; entry = bar i+1 open. Only Mon-Fri.
m15["dow"] = m15.datetime_utc.dt.dayofweek
sig = {k: [] for k in ["session_range_breakout", "ema_pullback", "vwap_reclaim",
                       "prev_day_hl_breakout", "donchian_m15", "donchian_h1",
                       "momentum_candle", "control_0800_long", "control_0800_short"]}
arr = m15.to_dict("records")
for i in range(60, len(arr) - 1):
    r, p = arr[i], arr[i-1]
    if r["dow"] >= 5: continue
    # session range breakout: London window uses Asia range, NY window uses London-am range
    if 480 <= r["mins"] < 810 and pd.notna(r["asia_h"]):
        if r["close"] > r["asia_h"] and p["close"] <= r["asia_h"]: sig["session_range_breakout"].append((i, 1))
        elif r["close"] < r["asia_l"] and p["close"] >= r["asia_l"]: sig["session_range_breakout"].append((i, -1))
    if 810 <= r["mins"] < 1245 and pd.notna(r["lonam_h"]):
        if r["close"] > r["lonam_h"] and p["close"] <= r["lonam_h"]: sig["session_range_breakout"].append((i, 1))
        elif r["close"] < r["lonam_l"] and p["close"] >= r["lonam_l"]: sig["session_range_breakout"].append((i, -1))
    # EMA trend pullback
    if r["ema20"] > r["ema50"] and r["low"] <= r["ema20"] and r["close"] > r["ema20"] and r["close"] > r["open"]:
        sig["ema_pullback"].append((i, 1))
    elif r["ema20"] < r["ema50"] and r["high"] >= r["ema20"] and r["close"] < r["ema20"] and r["close"] < r["open"]:
        sig["ema_pullback"].append((i, -1))
    # VWAP reclaim (volume = tick-count proxy)
    if p["close"] < p["vwap"] and r["close"] > r["vwap"] and r["close"] > p["high"]:
        sig["vwap_reclaim"].append((i, 1))
    elif p["close"] > p["vwap"] and r["close"] < r["vwap"] and r["close"] < p["low"]:
        sig["vwap_reclaim"].append((i, -1))
    # prev day H/L breakout (first cross handled by 1/day rule)
    if pd.notna(r["pdh"]):
        if r["close"] > r["pdh"] and p["close"] <= r["pdh"]: sig["prev_day_hl_breakout"].append((i, 1))
        elif r["close"] < r["pdl"] and p["close"] >= r["pdl"]: sig["prev_day_hl_breakout"].append((i, -1))
    # Donchian M15
    if pd.notna(r["don_hi"]):
        if r["close"] > r["don_hi"]: sig["donchian_m15"].append((i, 1))
        elif r["close"] < r["don_lo"]: sig["donchian_m15"].append((i, -1))
    # Donchian H1 (signal time = this bar's open)
    d = h1_sig.get(r["datetime_utc"])
    if d: sig["donchian_h1"].append((i - 1, d))  # entry this bar open via i-1 signal slot
    # momentum candle follow
    body = r["close"] - r["open"]; rngb = r["high"] - r["low"]
    if rngb > 0 and abs(body) >= 1.0 * r["atr14"]:
        if body > 0 and (r["close"] - r["low"]) / rngb >= 0.8: sig["momentum_candle"].append((i, 1))
        elif body < 0 and (r["high"] - r["close"]) / rngb >= 0.8: sig["momentum_candle"].append((i, -1))
    # controls
    if r["mins"] == 465:  # 07:45 bar close -> 08:00 entry
        sig["control_0800_long"].append((i, 1)); sig["control_0800_short"].append((i, -1))

SESSIONS = {"london": (480, 960), "ny": (810, 1245), "both": (480, 1245)}  # entry-bar start mins
# first signal per day within session (entry bar = signal+1, same date, entry mins in window)
def entries_for(strategy, session):
    lo, hi = SESSIONS[session]; seen = {}; out = []
    for i, d in sig[strategy]:
        e = i + 1
        if e >= len(arr): continue
        er = arr[e]
        if er["date"] != arr[i]["date"] and strategy != "donchian_h1": continue
        if not (lo <= er["mins"] < hi): continue
        if er["date"] in seen: continue
        seen[er["date"]] = 1; out.append((e, d))
    return out

# M5 sub-bars keyed by M15 bucket start
m5["bucket"] = m5.datetime_utc.dt.floor("15min")
m5map = {k: list(zip(g.high, g.low)) for k, g in m5.groupby("bucket")}

O, H, L, C = m15.open.values, m15.high.values, m15.low.values, m15.close.values
MINS, DATES, TIMES = m15.mins.values, m15.date.values, m15.datetime_utc.values

def run_trade(e, direction, tp, sl):
    """returns (pnl_gross, exit_type, ambiguous_flag)"""
    entry = O[e]; date = DATES[e]
    tp_px = entry + direction * tp; sl_px = entry - direction * sl
    j = e; amb = 0
    while j < len(arr) and DATES[j] == date and MINS[j] < 1260:  # bars starting before 21:00
        hit_tp = H[j] >= tp_px if direction > 0 else L[j] <= tp_px
        hit_sl = L[j] <= sl_px if direction > 0 else H[j] >= sl_px
        if hit_tp and hit_sl:
            amb = 1
            subs = m5map.get(pd.Timestamp(TIMES[j]))
            if subs:
                for sh, sl_ in subs:
                    s_tp = sh >= tp_px if direction > 0 else sl_ <= tp_px
                    s_sl = sl_ <= sl_px if direction > 0 else sh >= sl_px
                    if s_tp and s_sl: return -sl, "sl_amb_m5", amb
                    if s_tp: return tp, "tp", amb
                    if s_sl: return -sl, "sl", amb
                return -sl, "sl_amb", amb  # shouldn't happen
            return -sl, "sl_amb_nopath", amb
        if hit_tp: return tp, "tp", amb
        if hit_sl: return -sl, "sl", amb
        j += 1
    # flat 21:00: exit at close of last bar before 21:00 (20:45 bar close = 21:00)
    last = j - 1
    if last < e: return 0.0, "no_bar", amb
    return direction * (C[last] - entry), "time", amb

# trading-day universe (Mon-Fri dates with M15 data, 2018-07+ after warmup)
all_days = sorted({d for d, dw in zip(m15.date, m15.dow) if dw < 5 and str(d) >= "2018-07-01"})
day_index = pd.Index(all_days)
def period_days(mask_fn): return [d for d in all_days if mask_fn(d)]

def metrics(trades, spread=0.0):
    """trades: DataFrame date,pnl. Returns dict over full sample."""
    if len(trades) == 0: return {}
    daily = pd.Series(0.0, index=day_index)
    t = trades.copy(); t["net"] = t.pnl - spread
    daily.update(t.groupby("date").net.sum())
    weekly = daily.groupby(pd.PeriodIndex(pd.to_datetime(daily.index), freq="W")).sum()
    monthly = daily.groupby(pd.PeriodIndex(pd.to_datetime(daily.index), freq="M")).sum()
    cum = daily.cumsum(); dd = (cum - cum.cummax()).min()
    oos = t[pd.to_datetime(t.date).dt.year >= 2021]; is_ = t[pd.to_datetime(t.date).dt.year <= 2020]
    return dict(
        trades=len(t), win_pct=100 * (t.net > 0).mean(), avg_trade=t.net.mean(),
        total=t.net.sum(), final_bal=100 + t.net.sum(),
        avg_day=daily.mean(), avg_week=weekly.mean(), avg_month=monthly.mean(),
        pct_days_ge1=100 * (daily >= 1).mean(), pct_weeks_ge5=100 * (weekly >= 5).mean(),
        pct_months_ge10=100 * (monthly >= 10).mean(), median_month=monthly.median(),
        worst_day=daily.min(), worst_month=monthly.min(), max_dd=dd,
        is_trades=len(is_), is_avg=is_.net.mean() if len(is_) else np.nan,
        is_win=100 * (is_.net > 0).mean() if len(is_) else np.nan,
        oos_trades=len(oos), oos_avg=oos.net.mean() if len(oos) else np.nan,
        oos_win=100 * (oos.net > 0).mean() if len(oos) else np.nan,
        oos_total=oos.net.sum(),
        tp_pct=100 * (t.exit == "tp").mean(), sl_pct=100 * (t.exit.str.startswith("sl")).mean(),
        time_pct=100 * (t.exit == "time").mean(), amb_pct=100 * t.amb.mean(),
    ), daily, weekly, monthly

COMBOS = [(tp, sl) for tp in (1, 2, 3, 5) for sl in (1, 2, 3) if tp >= sl]
rows, store, entries_store = [], {}, {}
for strategy in sig:
    sessions = ["both"] if strategy.startswith("control") else list(SESSIONS)
    for session in sessions:
        ents = entries_for(strategy, session)
        ents = [(e, d) for e, d in ents if str(DATES[e]) >= "2018-07-01"]
        entries_store[f"{strategy}|{session}"] = ents
        for tp, sl in COMBOS:
            trs = []
            for e, d in ents:
                pnl, ex, amb = run_trade(e, d, tp, sl)
                trs.append((DATES[e], d, pnl, ex, amb))
            t = pd.DataFrame(trs, columns=["date", "dir", "pnl", "exit", "amb"])
            key = f"{strategy}|{session}|TP{tp}|SL{sl}"
            store[key] = t
            g, *_ = metrics(t, 0.0)
            n35, *_ = metrics(t, 0.35)
            n20, *_ = metrics(t, 0.20); n50, *_ = metrics(t, 0.50)
            rows.append(dict(strategy=strategy, session=session, tp=tp, sl=sl, rr=tp/sl,
                             be_win_gross=100*sl/(tp+sl), be_win_spread35=100*(sl+0.35)/(tp+sl),
                             **{f"g_{k}": v for k, v in g.items()},
                             net35_avg_day=n35["avg_day"], net35_avg_trade=n35["avg_trade"],
                             net35_win=n35["win_pct"], net35_total=n35["total"],
                             net35_final=n35["final_bal"], net35_pct_months_ge10=n35["pct_months_ge10"],
                             net35_median_month=n35["median_month"], net35_worst_month=n35["worst_month"],
                             net35_max_dd=n35["max_dd"], net35_oos_avg=n35["oos_avg"],
                             net35_oos_total=n35["oos_total"], net35_is_avg=n35["is_avg"],
                             net20_avg_day=n20["avg_day"], net50_avg_day=n50["avg_day"],
                             net20_total=n20["total"], net50_total=n50["total"]))
res = pd.DataFrame(rows)
res.to_csv(f"{OUT}/trackD_all_configs.csv", index=False)
print(res.shape)
pd.set_option("display.width", 250)
cols = ["strategy","session","tp","sl","g_trades","g_win_pct","be_win_gross","g_avg_day","net35_avg_day","net35_oos_avg","net35_pct_months_ge10","net35_max_dd"]
print(res.sort_values("net35_avg_day", ascending=False)[cols].head(20).to_string())
print("\n--- best gross avg/day ---")
print(res.sort_values("g_avg_day", ascending=False)[cols].head(10).to_string())
print("\n--- controls ---")
print(res[res.strategy.str.startswith("control")][cols].to_string())
print("\nconfigs net35 avg_day>0:", (res.net35_avg_day > 0).sum(), "/", len(res),
      "| gross>0:", (res.g_avg_day > 0).sum())

# daily range context by year
day["range"] = day.dh - day.dl; day["yr"] = [d.year for d in day.index]
ctx = day[day.n > 50].groupby("yr").range.agg(["count","median","mean",lambda s:(s>=5).mean()*100,lambda s:(s>=10).mean()*100])
ctx.columns = ["days","median_range","mean_range","pct_days_range_ge5","pct_days_range_ge10"]
ctx.to_csv(f"{OUT}/trackD_daily_range_context.csv"); print(ctx)

# Monte Carlo on top-10 by OOS net35 avg/trade (non-control, oos_trades>=300)
rng_mc = np.random.default_rng(42)
top = res[(~res.strategy.str.startswith("control")) & (res.oos_trades if "oos_trades" in res else res.g_oos_trades >= 300)]
top = res[(~res.strategy.str.startswith("control")) & (res.g_oos_trades >= 300)].sort_values("net35_oos_avg", ascending=False).head(10)
mc_rows = []
for _, r in top.iterrows():
    key = f"{r.strategy}|{r.session}|TP{int(r.tp)}|SL{int(r.sl)}"
    t = store[key]; _, daily, _, _ = metrics(t, 0.35)
    oos_daily = daily[[d.year >= 2021 for d in daily.index]].values
    paths = rng_mc.choice(oos_daily, size=(5000, 252), replace=True)
    cum = np.cumsum(paths, axis=1); mn = cum.min(axis=1)
    months = paths[:, :252].reshape(5000, 12, 21).sum(axis=2)
    mc_rows.append(dict(config=key, oos_days=len(oos_daily), net35_avg_day_oos=oos_daily.mean(),
                        p_halving_1y=100*(mn <= -50).mean(), p_ruin_1y=100*(mn <= -100).mean(),
                        p_month_ge10=100*(months >= 10).mean(), median_year=np.median(cum[:, -1]),
                        p_year_positive=100*(cum[:, -1] > 0).mean()))
    t.to_csv(f"{OUT}/trades_{key.replace('|','_')}.csv", index=False)
mc = pd.DataFrame(mc_rows); mc.to_csv(f"{OUT}/trackD_montecarlo_top10.csv", index=False)
print(mc.to_string())

# yearly for top 5
yr_rows = []
for _, r in top.head(5).iterrows():
    key = f"{r.strategy}|{r.session}|TP{int(r.tp)}|SL{int(r.sl)}"
    t = store[key].copy(); t["yr"] = pd.to_datetime(t.date).dt.year
    for yr, g in t.groupby("yr"):
        yr_rows.append(dict(config=key, year=yr, trades=len(g), win_pct=100*(g.pnl>0).mean(),
                            gross=g.pnl.sum(), net35=(g.pnl-0.35).sum()))
pd.DataFrame(yr_rows).to_csv(f"{OUT}/trackD_yearly_top5.csv", index=False)
print(pd.DataFrame(yr_rows).pivot_table(index="config", columns="year", values="net35").round(1).to_string())
# save store keys for report step
import pickle
with open(f"{OUT}/_store.pkl","wb") as f: pickle.dump({k: v for k, v in store.items()}, f)
with open(f"{OUT}/_entries.pkl","wb") as f: pickle.dump(entries_store, f)
print("DONE")
