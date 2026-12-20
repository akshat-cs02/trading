"""Portfolio + sizing + selection control. RAW only, $100 start,
lot step = floor(equity/100) x 0.01 (min 0.01), demo/paper.
Streams are reused trade CSVs from prior tracks (no new signals).
Sequential pnl stacking by entry_time (Donchian by exit_time);
concurrent-margin / overlap risk is NOT modeled (stated in report).
Cutoff 2026-11-30 for clean complete months."""
import pandas as pd, numpy as np, os, itertools
R = os.path.expanduser("~/workspace/trading-platform")
OUT = f"{R}/freestyle/portfolio"; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(42)
CUT = pd.Timestamp("2026-11-30 23:59")

def stream(name, df, t, pnl):
    d = pd.DataFrame({"t": pd.to_datetime(df[t]), "pnl": df[pnl].astype(float), "src": name})
    return d[d.t <= CUT].sort_values("t").reset_index(drop=True)

def load():
    s = {}
    d = pd.read_csv(f"{R}/monthly10/trackF_scalp/best_trades.csv")
    s["scalp_M5"] = stream("scalp_M5", d, "entry_time", "gross")          # RAW gross
    d = pd.read_csv(f"{R}/micro100/trackD_intraday/top_trades.csv")
    d = d[(d.config == "3_opening_range_or07|none|fixed30|RR2") & (d.scope == "combined_first1")]
    s["london_ORB"] = stream("london_ORB", d, "entry_time", "pnl")
    d = pd.read_csv(f"{R}/monthly10/trackB_funded/meta_intraday_histgb_maxp_forex_trades.csv")
    s["meta_intraday"] = stream("meta_intraday", d, "entry_time", "pnl")
    d = pd.read_csv(f"{R}/monthly10/trackE_realtrader/trades_H1_a_sweep_cap5_trail_only.csv")
    s["sweep_H1"] = stream("sweep_H1", d, "entry_time", "pnl")
    d = pd.read_csv(f"{R}/monthly10/trackE_realtrader/trades_M15_full_vol_conf_cap10_struct_next.csv")
    s["SR_M15"] = stream("SR_M15", d, "entry_time", "pnl")
    d = pd.read_csv(f"{R}/monthly10/trackE_realtrader/trades_M15_c_ob_retest_nocap_struct_RR5.csv")
    s["OB_RR5_bestsaved"] = stream("OB_RR5_bestsaved", d, "entry_time", "pnl")
    d = pd.read_csv(f"{R}/phase4_github_ml/trackB_ml/trades_meta_combined_logreg_oos.csv")
    d["pnl2"] = d.R * 2.0   # reference: $2 risk/trade at base units (fractional lot, see report)
    s["meta_Donchian_Rx2"] = stream("meta_Donchian_Rx2", d, "exit_time", "pnl2")
    return s

S = load()
LONG = ("2021-01-01", CUT); RECENT = ("2025-01-01", CUT)

def window(df, w): return df[(df.t >= w[0]) & (df.t <= w[1])].reset_index(drop=True)

def combine(names, w, weights=None):
    parts = []
    for i, n in enumerate(names):
        d = window(S[n], w).copy()
        d["pnl"] = d.pnl * (weights[i] if weights else 1.0)
        parts.append(d)
    return pd.concat(parts).sort_values("t").reset_index(drop=True)

def simulate(df, mult=1.0, daily_target=None, daily_loss=None, weekly_target=None,
             weekly_loss=None, max_per_day=None, dd_half=None, anti_mart=None):
    """units = floor(eq/100) min1, x mult. Stops in $ per base unit at day/week start.
    dd_half: halve size when equity DD from peak > dd_half (fraction).
    anti_mart: 'streak3' x1.5 after 3 consecutive wins (until a loss);
               'peak' x1.5 when equity within 1% of peak. No martingale."""
    eq = 100.0; peak = 100.0; eqs = np.empty(len(df)); taken = np.zeros(len(df), bool)
    day = None; day_pnl = 0.0; day_units = 1.0; day_n = 0
    wk = None; wk_pnl = 0.0; wk_units = 1.0
    streak = 0; boost = 1.0; ruined = False
    for i, (t, p) in enumerate(zip(df.t, df.pnl)):
        d = t.date(); w = (t.isocalendar()[0], t.isocalendar()[1])
        if d != day: day, day_pnl, day_n, day_units = d, 0.0, 0, max(1.0, np.floor(eq / 100))
        if w != wk: wk, wk_pnl, wk_units = w, 0.0, max(1.0, np.floor(eq / 100))
        skip = ruined
        if daily_target is not None and day_pnl >= daily_target * day_units: skip = True
        if daily_loss is not None and day_pnl <= -daily_loss * day_units: skip = True
        if weekly_target is not None and wk_pnl >= weekly_target * wk_units: skip = True
        if weekly_loss is not None and wk_pnl <= -weekly_loss * wk_units: skip = True
        if max_per_day is not None and day_n >= max_per_day: skip = True
        if skip:
            eqs[i] = eq; continue
        u = max(1.0, np.floor(eq / 100)) * mult
        if dd_half is not None and eq < peak * (1 - dd_half): u *= 0.5
        if anti_mart == "streak3": u *= boost
        if anti_mart == "peak" and eq >= 0.99 * peak: u *= 1.5
        pnl = u * p; eq += pnl; day_pnl += pnl; wk_pnl += pnl; day_n += 1
        taken[i] = True
        if anti_mart == "streak3":
            streak = streak + 1 if p > 0 else 0
            boost = 1.5 if streak >= 3 else 1.0
        peak = max(peak, eq)
        if eq <= 0: eq = 0.0; ruined = True
        eqs[i] = eq
    return eqs, taken

def stats(label, df, eqs, taken):
    t = df.t; pnl_taken = df.pnl.values[taken]
    peak = np.maximum.accumulate(np.r_[100, eqs]); dd = np.r_[100, eqs] - peak
    imin = np.argmin(dd); dd_pct = -dd[imin] / peak[imin] * 100 if peak[imin] > 0 else np.nan
    m = pd.DataFrame({"t": t, "eq": eqs}); m["ym"] = m.t.dt.to_period("M")
    months = pd.period_range(m.ym.min(), m.ym.max(), freq="M")
    end = m.groupby("ym").eq.last().reindex(months).ffill()
    start_eq = end.shift(1); start_eq.iloc[0] = 100.0
    mpct = (end - start_eq) / start_eq.replace(0, np.nan) * 100
    yrs = (t.max() - t.min()).days / 365.25
    return dict(label=label, n_trades=int(taken.sum()), trades_per_day=round(taken.sum() / max((t.max()-t.min()).days,1) * 7/5, 2),
        win_pct=round(100 * np.mean(pnl_taken > 0), 1) if len(pnl_taken) else np.nan,
        exp_per_trade_base=round(np.mean(pnl_taken), 3) if len(pnl_taken) else np.nan,
        final=round(eqs[-1], 0), peak=round(peak.max(), 0),
        avg_mo_pct=round(np.nanmean(mpct), 2), med_mo_pct=round(np.nanmedian(mpct), 2),
        pos_mo_pct=round(100 * np.nanmean(mpct > 0), 1), ge10_mo_pct=round(100 * np.nanmean(mpct >= 10), 1),
        worst_mo_pct=round(np.nanmin(mpct), 1), maxdd_pct=round(dd_pct, 1),
        n_months=len(months), years=round(yrs, 1)), end, mpct

def run(label, df, **kw):
    eqs, taken = simulate(df, **kw)
    st, end, mpct = stats(label, df, eqs, taken)
    return st, eqs, taken, end, mpct

# ---------- 1. stream table + correlation (daily pnl, LONG) ----------
rows = []
for n, d in S.items():
    for wname, w in [("2021-2026", LONG), ("2025-2026holdout", RECENT), ("2021-2024", ("2021-01-01", "2024-12-31"))]:
        o = window(d, w)
        if len(o) < 10: continue
        rows.append(dict(stream=n, window=wname, n=len(o), exp=round(o.pnl.mean(), 3),
            win_pct=round(100*(o.pnl>0).mean(),1), total=round(o.pnl.sum(),0), sd=round(o.pnl.std(),2),
            t_stat=round(o.pnl.mean()/(o.pnl.std()/np.sqrt(len(o))),2),
            trades_per_yr=round(len(o)/max((o.t.max()-o.t.min()).days/365.25,0.1),0)))
streams_df = pd.DataFrame(rows); streams_df.to_csv(f"{OUT}/streams.csv", index=False)
print(streams_df.to_string(index=False))

daily = {}
for n in ["london_ORB","meta_intraday","sweep_H1","SR_M15","OB_RR5_bestsaved","meta_Donchian_Rx2","scalp_M5"]:
    d = window(S[n], LONG if n != "scalp_M5" else RECENT)
    daily[n] = d.groupby(d.t.dt.date).pnl.sum()
dp = pd.DataFrame(daily).fillna(0)
corr_long = dp.drop(columns=["scalp_M5"]).corr().round(2)
corr_long.to_csv(f"{OUT}/correlation_daily_long.csv")
print("\nDaily-pnl correlation (2021-26, zero-filled non-trade days):\n", corr_long.to_string())
# overlap: same-day co-occurrence
print("\nDays with trades per stream (long):", {c: int((dp[c]!=0).sum()) for c in dp.columns})

# ---------- 2. portfolios ----------
P3 = ["london_ORB", "meta_intraday", "sweep_H1"]                    # credible long
P4 = P3 + ["OB_RR5_bestsaved"]                                       # + selection-inflated
P5 = P4 + ["SR_M15"]
PR = ["scalp_M5", "london_ORB", "meta_intraday", "sweep_H1"]         # recent w/ scalp
port_rows = []; monthly_store = {}
def add_port(label, names, w, weights=None):
    df = combine(names, w, weights)
    st, eqs, taken, end, mpct = run(label, df)
    st["streams"] = "+".join(names); st["weights"] = str(weights) if weights else "full1.0each"
    port_rows.append(st); monthly_store[label] = mpct
    return df, st

for n in ["london_ORB","meta_intraday","sweep_H1","SR_M15","OB_RR5_bestsaved"]:
    add_port(f"alone_{n}_LONG", [n], LONG)
add_port("P3_full_LONG", P3, LONG)
add_port("P3_split_LONG", P3, LONG, [1/3]*3)
add_port("P4inclOB_full_LONG", P4, LONG)
add_port("P4inclOB_split_LONG", P4, LONG, [1/4]*4)
add_port("P5_full_LONG", P5, LONG)
add_port("P3+Donchian_full_LONG", P3 + ["meta_Donchian_Rx2"], LONG)
add_port("P3split+Donchian_LONG", P3 + ["meta_Donchian_Rx2"], LONG, [1/3,1/3,1/3,1.0])
add_port("Donchian_alone_LONG", ["meta_Donchian_Rx2"], LONG)
for n in PR: add_port(f"alone_{n}_RECENT", [n], RECENT)
add_port("PR4scalp_full_RECENT", PR, RECENT)
add_port("PR4scalp_split_RECENT", PR, RECENT, [1/4]*4)
add_port("P3_full_RECENT", P3, RECENT)
ports = pd.DataFrame(port_rows); ports.to_csv(f"{OUT}/portfolios.csv", index=False)
print("\n", ports[["label","n_trades","trades_per_day","win_pct","final","peak","avg_mo_pct","med_mo_pct","pos_mo_pct","ge10_mo_pct","worst_mo_pct","maxdd_pct"]].to_string(index=False))
pd.DataFrame(monthly_store).to_csv(f"{OUT}/portfolio_monthly_pct.csv")

# ---------- 3. sizing variants on P3 full LONG (+ PR4 recent in CSV) ----------
def sizing_table(df, tag):
    variants = [("base_step_x1", {}),
        ("mult_0.5", dict(mult=0.5)), ("mult_1.5", dict(mult=1.5)),
        ("mult_2", dict(mult=2.0)), ("mult_3", dict(mult=3.0)),
        ("daily_target_+2", dict(daily_target=2)), ("daily_target_+5", dict(daily_target=5)),
        ("daily_target_+10", dict(daily_target=10)),
        ("daily_loss_-3", dict(daily_loss=3)), ("daily_loss_-5", dict(daily_loss=5)),
        ("daily_loss_-10", dict(daily_loss=10)),
        ("daily_+5/-5", dict(daily_target=5, daily_loss=5)),
        ("daily_+10/-10", dict(daily_target=10, daily_loss=10)),
        ("max1_per_day", dict(max_per_day=1)), ("max2_per_day", dict(max_per_day=2)),
        ("max3_per_day", dict(max_per_day=3)), ("max5_per_day", dict(max_per_day=5)),
        ("dd10_halfsize", dict(dd_half=0.10)), ("dd20_halfsize", dict(dd_half=0.20)),
        ("antimart_streak3_x1.5", dict(anti_mart="streak3")),
        ("antimart_atpeak_x1.5", dict(anti_mart="peak")),
        ("dd10half+streak", dict(dd_half=0.10, anti_mart="streak3")),
        ("weekly_target_+10", dict(weekly_target=10)), ("weekly_target_+25", dict(weekly_target=25)),
        ("weekly_loss_-10", dict(weekly_loss=10)), ("weekly_+25/-10", dict(weekly_target=25, weekly_loss=10))]
    rows = []
    for lab, kw in variants:
        st, *_ = run(f"{tag}:{lab}", df, **kw); st["variant"] = lab; rows.append(st)
    return pd.DataFrame(rows)

sz_long = sizing_table(combine(P3, LONG), "P3fullLONG")
sz_recent = sizing_table(combine(PR, RECENT), "PR4fullRECENT")
pd.concat([sz_long, sz_recent]).to_csv(f"{OUT}/sizing_variants.csv", index=False)
print("\nSIZING P3 full LONG:\n", sz_long[["variant","n_trades","win_pct","final","avg_mo_pct","pos_mo_pct","worst_mo_pct","maxdd_pct"]].to_string(index=False))
print("\nSIZING PR4 full RECENT:\n", sz_recent[["variant","n_trades","win_pct","final","avg_mo_pct","pos_mo_pct","worst_mo_pct","maxdd_pct"]].to_string(index=False))

# ---------- 4. walk-forward yearly + holdout ----------
wf = []
for lab, names, w in [("P3_full", P3, LONG), ("P4inclOB_full", P4, LONG), ("PR4scalp_full", PR, RECENT),
                      ("london_ORB", ["london_ORB"], LONG), ("scalp_M5", ["scalp_M5"], RECENT)]:
    df = combine(names, w)
    for y, g in df.groupby(df.t.dt.year):
        wf.append(dict(portfolio=lab, year=int(y), n=len(g), pnl_base_units=round(g.pnl.sum(),1),
                       win_pct=round(100*(g.pnl>0).mean(),1), exp=round(g.pnl.mean(),3)))
wf = pd.DataFrame(wf); wf.to_csv(f"{OUT}/walkforward_yearly.csv", index=False)
print("\n", wf.to_string(index=False))

# ---------- 5. Monte Carlo: trade bootstrap w/ step scaling; edge haircuts ----------
def mc(pnl, tpy, years, paths=20000, haircut=0.0):
    """haircut: shrink each pnl toward 0 by factor (1-haircut) on the mean:
       pnl' = pnl - haircut*mean(pnl). 1.0 = zero-edge null."""
    p = pnl - haircut * pnl.mean()
    steps = int(round(tpy * years)); final = np.zeros(paths)
    hit_half = np.zeros(paths, bool); hit_ruin = np.zeros(paths, bool); hit_200 = np.zeros(paths, bool)
    for c in range(0, paths, 2000):
        k = min(2000, paths - c); draws = rng.choice(p, size=(k, steps), replace=True)
        eq = np.full(k, 100.0); alive = np.ones(k, bool)
        hh = np.zeros(k, bool); hr = np.zeros(k, bool); h2 = np.zeros(k, bool)
        for i in range(steps):
            u = np.maximum(1.0, np.floor(eq / 100))
            eq = np.where(alive, eq + u * draws[:, i], eq); eq = np.maximum(eq, 0)
            alive = alive & (eq > 0)
            hh |= eq <= 50; hr |= eq <= 20; h2 |= eq >= 200
        final[c:c+k] = eq; hit_half[c:c+k] = hh; hit_ruin[c:c+k] = hr; hit_200[c:c+k] = h2
    return dict(median_final=round(np.median(final),0), p10=round(np.percentile(final,10),0),
                p90=round(np.percentile(final,90),0), p_halve=round(100*hit_half.mean(),1),
                p_ruin20=round(100*hit_ruin.mean(),1), p_reach200=round(100*hit_200.mean(),1),
                p_final_pos=round(100*np.mean(final>100),1))

mc_rows = []
for lab, names, w in [("P3_full_LONG", P3, LONG), ("P3_split_LONG", P3, LONG),
                      ("PR4scalp_full_RECENT", PR, RECENT), ("london_ORB_alone", ["london_ORB"], LONG),
                      ("scalp_alone_RECENT", ["scalp_M5"], RECENT)]:
    df = combine(names, w, [1/3]*3 if "split" in lab else None)
    tpy = len(df) / ((df.t.max()-df.t.min()).days/365.25)
    for yrs in [1, 3]:
        for hc in [0.0, 0.5, 1.0]:
            r = mc(df.pnl.values, tpy, yrs, haircut=hc)
            mc_rows.append(dict(portfolio=lab, years=yrs, edge_haircut=hc, trades_per_yr=round(tpy), **r))
    # positive-month probability: month-block bootstrap of monthly base pnl
    mp = df.groupby(df.t.dt.to_period("M")).pnl.sum().values
    draws = rng.choice(mp, size=(20000, 12), replace=True)
    mc_rows.append(dict(portfolio=lab, years=1, edge_haircut="monthblock",
                        p_pos_month=round(100*np.mean(mp>0),1),
                        p_pos_year_monthblock=round(100*np.mean(draws.sum(1)>0),1),
                        median_month_base=round(np.median(mp),2), mean_month_base=round(mp.mean(),2)))
mcdf = pd.DataFrame(mc_rows); mcdf.to_csv(f"{OUT}/monte_carlo.csv", index=False)
print("\n", mcdf.to_string(index=False))

# ---------- 6. selection accounting ----------
# Documented config counts from prior reports (see TRACK_REPORT.md for sources)
counts = [("research182 (Phase2/3 grid)",182),("trackE realtrader grid",576),("trackD gold grid",207),
          ("trackF scalp grid",48),("micro100 trackB",240),("micro100 trackD evaluations",929),
          ("phase4 github logics",5),("phase4 ML primary+meta variants",18),
          ("finsight_v2 variants (approx)",20),("scaling_bots track2 bots",24),
          ("monthly10 funded/sizing variants (approx)",30),("this track sizing variants x2 windows",52)]
tot = sum(c for _, c in counts)
sel = pd.DataFrame(counts, columns=["source","configs"]); sel.loc[len(sel)] = ["TOTAL documented (lower bound)", tot]
sel.to_csv(f"{OUT}/selection_count.csv", index=False)
from math import sqrt, log
print(f"\nSelection: total documented configs >= {tot}; expected max |t| under null ~ sqrt(2 ln N) = {sqrt(2*log(tot)):.2f}")
print("Bonferroni z (5% family-wise) approx 4.1-4.3 for N in 2000-3000")
print("DONE")
