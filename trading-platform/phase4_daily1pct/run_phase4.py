"""Phase 4: daily 1% / weekly 5-6% feasibility. Demo/paper only.

Gross (zero charges/swap) per user instruction: top-candidate trade files
from phase3/track1_gross (r_net == r_gross, cost_r == 0). Intraday
representatives regenerated with research/engine.py (same signals/exits as
the 182-config grid, NOT a re-grid) and converted to gross the same way;
validated against config_results cost expectancy.

Portfolio accounting replicates engine.portfolio / phase3 portfolio_explicit:
fresh 10,000, risk = risk_pct * realized equity at entry, one position per
symbol, max_conc concurrent, open-risk exposure cap. Cap rule for the
aggressive ladder: cap = max(5%, max_conc * risk_pct) so 0.5%/1% cells
reproduce published Phase 3 gross finals exactly, while 2%+ cells actually
raise total open-risk budget (a fixed 5% cap at 10% risk/trade would take
zero trades). Fixed-cap variants are reported separately.
Tie order: engine.portfolio default sort for singles (reproduces Phase 3);
combined: entry_time, prio (W1 before D1), symbol (tracker rule).
Ruin: if daily MTM equity <= 0, equity is floored at 0 from that day
(margin-call convention) and the cell is flagged ruined; new entries stop
once realized equity <= 0.
Weekly returns: consecutive 7-day blocks from period start on the daily
MTM curve (phase2 convention). IS 2015-01-01..2021-01-01 (313 weeks),
OOS 2021-01-01..2026-12-01 (308 weeks); tail days excluded from weekly
stats, included in final equity.
"""
import os, sys, json, time
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
TP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TP, "research"))
import engine as E  # noqa: E402

CAPITAL = 10000.0
PERIODS = {"is": ("2015-01-01", "2021-01-01"),
           "oos": ("2021-01-01", "2026-12-01")}
RNG = np.random.default_rng(20261213)
t0 = time.time()

d1_close = {}
for sym in E.SYMS:
    d = E.load_canonical(sym, "D1")
    d1_close[sym] = (d.datetime_utc.values.astype("datetime64[s]").astype(np.int64),
                     d.close.values.astype(float))
# precomputed daily px per period
DAILY_PX = {}
for label, (a, b) in PERIODS.items():
    dates = pd.date_range(a, pd.Timestamp(b) - pd.Timedelta(days=1), freq="D")
    ts = dates.values.astype("datetime64[s]").astype(np.int64)
    px = {}
    for sym, (t, c) in d1_close.items():
        pos = np.searchsorted(t, ts, side="right") - 1
        px[sym] = c[np.maximum(pos, 0)]
    DAILY_PX[label] = (dates, ts, px)

# ---------------------------------------------------------------- candidates
def load_gross(path):
    df = pd.read_csv(path, parse_dates=["signal_time", "entry_time", "exit_time"])
    assert (df.cost_r == 0).all() and np.allclose(df.r_net, df.r_gross)
    return df

CANDS = {}
for name, fn in [
    ("donchian20_w1__fixed_3r",
     "phase3/track1_gross/results/trades_donchian20_w1__fixed_3r__gross.csv"),
    ("donchian20_d1__atr_trail",
     "phase3/track1_gross/results/trades_donchian20_d1__atr_trail__gross.csv"),
    ("donchian20_d1__fixed_3r",
     "phase3/track1_gross/results/trades_donchian20_d1__fixed_3r__gross.csv"),
    ("combined_w1fixed3r_d1atrtrail",
     "phase3/track1_gross/results/trades_combined_main__gross.csv"),
]:
    CANDS[name] = load_gross(os.path.join(TP, fn))

# ---- intraday representatives regenerated (2 configs, not a re-grid)
def regen(strategy, exit_kind):
    tf, fn = E.STRATEGIES[strategy]
    trades = []
    for sym in E.SYMS:
        s = E.Series(sym, tf)
        lower = E.Series(sym, E.LOWER[tf]) if E.LOWER[tf] else None
        trades += E.simulate(s, fn(s), exit_kind, lower=lower)
    df = pd.DataFrame(trades)
    df["regime_trend"] = "unknown"; df["regime_vol"] = "unknown"
    return df

intraday_meta = []
config = pd.read_csv(os.path.join(TP, "research/results/config_results.csv"))
for strat in ["donchian20_h1", "session_range_m15"]:
    raw = regen(strat, "fixed_3r")
    raw.to_csv(os.path.join(HERE, f"trades_{strat}__fixed_3r__withcost.csv"),
               index=False)
    ref = config[(config.strategy == strat) & (config.exit == "fixed_3r")].iloc[0]
    for per, sub in [("is_all_pre2021", raw[raw.entry_time < "2021-01-01"]),
                     ("oos", raw[raw.entry_time >= "2021-01-01"])]:
        intraday_meta.append(dict(
            config=f"{strat}|fixed_3r", period=per, n=len(sub),
            exp_r_cost=float(sub.r_net.mean()), exp_r_gross=float(sub.r_gross.mean()),
            avg_cost_r=float(sub.cost_r.mean()), win_gross=float((sub.r_gross > 0).mean()),
            ref_n=int(ref.is_n if per.startswith("is") else ref.oos_n),
            ref_exp_r_cost=float(ref.is_exp_r if per.startswith("is") else ref.oos_exp_r)))
    gross = raw.copy()
    gross["r_net"] = gross["r_gross"]; gross["cost_r"] = 0.0
    CANDS[f"{strat}__fixed_3r"] = gross
    print(strat, "regen n=", len(raw), round(time.time() - t0, 1), "s", flush=True)
pd.DataFrame(intraday_meta).to_csv(
    os.path.join(HERE, "intraday_regen_validation.csv"), index=False)

MAIN4 = ["donchian20_w1__fixed_3r", "donchian20_d1__atr_trail",
         "donchian20_d1__fixed_3r", "combined_w1fixed3r_d1atrtrail"]
INTRA = ["donchian20_h1__fixed_3r", "session_range_m15__fixed_3r"]

# ---------------------------------------------------------------- portfolio
def portfolio_sim(trades, period, risk_pct, max_conc=5, cap=None):
    a, b = PERIODS[period]
    start, end = pd.Timestamp(a), pd.Timestamp(b)
    if cap is None:
        cap = max(0.05, max_conc * risk_pct)
    df = trades[(trades.entry_time >= start) & (trades.entry_time < end)].copy()
    if "prio" in df.columns:
        df = df.sort_values(["entry_time", "prio", "symbol"], kind="stable")
    else:
        # engine.portfolio verbatim: default-kind sort on file-order input.
        # This reproduces published Phase 3 singles finals exactly; tie
        # order among same-date entries is a known selection-noise source.
        df = df.sort_values(["entry_time"])
    equity, open_pos, taken, ruined_entry = CAPITAL, [], [], False
    for tr in df.itertuples():
        still = []
        for p in open_pos:
            if p["exit_time"] <= tr.entry_time:
                equity += p["risk_amt"] * p["r_net"]
            else:
                still.append(p)
        open_pos = still
        if equity <= 0:
            ruined_entry = True
            break
        if len(open_pos) >= max_conc:
            continue
        if any(p["symbol"] == tr.symbol for p in open_pos):
            continue
        risk_amt = risk_pct * equity
        if sum(p["risk_amt"] for p in open_pos) + risk_amt > cap * equity + 1e-9:
            continue
        p = dict(symbol=tr.symbol, direction=tr.direction,
                 entry_time=tr.entry_time, exit_time=tr.exit_time,
                 entry=tr.entry, risk_dist=tr.risk_dist, cost_r=tr.cost_r,
                 r_net=tr.r_net, risk_amt=risk_amt)
        open_pos.append(p); taken.append(p)
    # daily MTM curve (phase2 convention), floored at ruin
    dates, ts, px = DAILY_PX[period]
    realized = np.full(len(dates), CAPITAL)
    unreal = np.zeros(len(dates))
    for p in taken:
        ets = int(pd.Timestamp(p["entry_time"]).timestamp())
        xts = int(pd.Timestamp(p["exit_time"]).timestamp())
        realized[ts >= xts] += p["risk_amt"] * p["r_net"]
        m = (ts >= ets) & (ts < xts)
        if m.any():
            unreal[m] += p["risk_amt"] * (
                p["direction"] * (px[p["symbol"]][m] - p["entry"])
                / p["risk_dist"] - p["cost_r"])
    eq = realized + unreal
    ruin_date = None
    bad = np.where(eq <= 0)[0]
    if len(bad):
        ruin_date = str(dates[bad[0]].date())
        eq = eq.copy(); eq[bad[0]:] = 0.0
    return dict(df=df, taken=taken, dates=dates, equity=eq, cap=cap,
                ruin_date=ruin_date, ruined_entry=ruined_entry)

def weekly_returns(sim):
    eq = sim["equity"]
    nwk = len(eq) // 7
    ends = eq[7 * np.arange(1, nwk + 1) - 1]
    prev = np.concatenate([[CAPITAL], ends[:-1]])
    with np.errstate(divide="ignore", invalid="ignore"):
        rets = np.where(prev > 0, ends / np.where(prev > 0, prev, 1) - 1, np.nan)
    active = rets[~np.isnan(rets)]          # up to & incl. ruin week
    return active, ends, nwk

def sim_stats(name, period, risk_pct, max_conc=5, cap=None, cap_mode="scaled"):
    sim = portfolio_sim(CANDS[name], period, risk_pct, max_conc, cap)
    eq, dates = sim["equity"], sim["dates"]
    wk, wk_ends, nwk_full = weekly_returns(sim)
    a, b = PERIODS[period]
    years = (pd.Timestamp(b) - pd.Timestamp(a)).days / 365.25
    # daily DD incl. capital point
    curve = np.concatenate([[CAPITAL], eq])
    peak = np.maximum.accumulate(curve)
    dd = curve / peak - 1
    # month-end from daily curve
    s = pd.Series(eq, index=dates)
    me = s.resample("M").last()
    me_ret = me.values / np.concatenate([[CAPITAL], me.values[:-1]]) - 1
    taken_r = np.array([p["r_net"] for p in sim["taken"]], dtype=float)
    sig = sim["df"]
    geo_wk = float(np.exp(np.mean(np.log1p(np.maximum(wk, -1 + 1e-12))))) - 1 \
        if len(wk) and (wk > -1).all() else (float("nan") if len(wk) == 0 else -1.0)
    if sim["ruin_date"]:
        geo_wk = -1.0 if wk[-1] <= -1 else geo_wk
    row = dict(
        candidate=name, period=period, risk_pct=risk_pct, max_conc=max_conc,
        exposure_cap=sim["cap"], cap_mode=cap_mode,
        signals=len(sig), signal_exp_r=float(sig.r_net.mean()) if len(sig) else np.nan,
        taken=len(sim["taken"]), skipped=len(sig) - len(sim["taken"]),
        taken_per_week=len(sim["taken"]) / nwk_full,
        taken_exp_r=float(taken_r.mean()) if len(taken_r) else np.nan,
        taken_win=float((taken_r > 0).mean()) if len(taken_r) else np.nan,
        taken_r_sd=float(taken_r.std(ddof=1)) if len(taken_r) > 1 else np.nan,
        final=float(eq[-1]), final_mult=float(eq[-1] / CAPITAL),
        cagr=float((eq[-1] / CAPITAL) ** (1 / years) - 1) if eq[-1] > 0 else -1.0,
        weeks_full=nwk_full, weeks_active=len(wk),
        wk_mean=float(np.mean(wk)) if len(wk) else np.nan,
        wk_median=float(np.median(wk)) if len(wk) else np.nan,
        wk_geo=geo_wk, wk_sd=float(np.std(wk, ddof=1)) if len(wk) > 1 else np.nan,
        wk_p10=float(np.percentile(wk, 10)) if len(wk) else np.nan,
        wk_p90=float(np.percentile(wk, 90)) if len(wk) else np.nan,
        wk_pct_pos=float((wk > 0).mean()) if len(wk) else np.nan,
        wk_pct_ge_5pct=float((wk >= 0.05).mean()) if len(wk) else np.nan,
        wk_pct_ge_1pct=float((wk >= 0.01).mean()) if len(wk) else np.nan,
        wk_pct_le_m5pct=float((wk <= -0.05).mean()) if len(wk) else np.nan,
        wk_worst=float(np.min(wk)) if len(wk) else np.nan,
        wk_best=float(np.max(wk)) if len(wk) else np.nan,
        ann_from_wk_geo=float((1 + geo_wk) ** 52 - 1) if geo_wk > -1 else -1.0,
        daily_max_dd=float(np.min(dd)),
        min_equity=float(np.min(eq)),
        pos_months=float((me_ret > 0).mean()), worst_month=float(np.min(me_ret)),
        ruined=bool(sim["ruin_date"]), ruin_date=sim["ruin_date"] or "",
    )
    return row, sim, wk

# ---------------------------------------------------------------- 1) compounding math
rows = []
for label, rate, n, unit in [("1%/day x 252 trading days", 0.01, 252, "day"),
                             ("5%/week x 52 weeks", 0.05, 52, "week"),
                             ("6%/week x 52 weeks", 0.06, 52, "week"),
                             ("1%/day x 5 days (=weekly equiv)", 0.01, 5, "day"),
                             ("5%/week x 260 weeks (5y)", 0.05, 260, "week"),
                             ("5%/week x 520 weeks (10y)", 0.05, 520, "week")]:
    mult = (1 + rate) ** n
    rows.append(dict(scenario=label, rate=rate, periods=n, unit=unit,
                     multiple=mult, final_on_10000=CAPITAL * mult,
                     implied_annual_return=(mult ** (252 / n) - 1) if unit == "day"
                     else (mult ** (52 / n) - 1)))
for ann, label in [(0.20, "benchmark ~20%/yr (top hedge funds, approx)"),
                   (0.30, "benchmark ~30%/yr (elite long-term, approx)"),
                   (0.39, "benchmark ~39%/yr net (Medallion long-term, approx)")]:
    rows.append(dict(scenario=label, rate=ann, periods=1, unit="year",
                     multiple=1 + ann, final_on_10000=CAPITAL * (1 + ann),
                     implied_annual_return=ann,
                     weekly_equiv=(1 + ann) ** (1 / 52) - 1,
                     daily_equiv_252=(1 + ann) ** (1 / 252) - 1,
                     multiple_10y=(1 + ann) ** 10))
for loss in [0.05, 0.10, 0.20, 0.50, 0.80, 0.90, 0.99]:
    rows.append(dict(scenario=f"recovery after -{loss:.0%} loss", rate=-loss,
                     periods=1, unit="loss", multiple=1 - loss,
                     final_on_10000=CAPITAL * (1 - loss),
                     gain_needed_to_recover=1 / (1 - loss) - 1))
for target_mult, label in [(100, "10,000 -> 1,000,000 (100x)"),
                           (100000, "10,000 -> 1,000,000,000 (100,000x)")]:
    rows.append(dict(scenario=f"weeks at exactly +5%/wk: {label}", rate=0.05,
                     periods=float(np.log(target_mult) / np.log(1.05)),
                     unit="week", multiple=target_mult,
                     final_on_10000=CAPITAL * target_mult))
pd.DataFrame(rows).to_csv(os.path.join(HERE, "compounding_math.csv"), index=False)

# ---------------------------------------------------------------- 2) required expectancy
# representative R distribution for variance drag: combined OOS taken @1%
_, comb_sim_1pct, _ = sim_stats("combined_w1fixed3r_d1atrtrail", "oos", 0.01)
comb_R = np.array([p["r_net"] for p in comb_sim_1pct["taken"]])
_, w1_sim_1pct, _ = sim_stats("donchian20_w1__fixed_3r", "oos", 0.01)
w1_R = np.array([p["r_net"] for p in w1_sim_1pct["taken"]])

def required_shift(R, f, n, target=0.05):
    """mean R needed if distribution shape = R shifted, sequential trades,
    E[log(1+f*R')] = log(1+target)/n. Bisection."""
    goal = np.log1p(target) / n
    lo, hi = -0.99 / f - R.min() + 1e-6, 50.0
    # ensure bracket: value at lo very negative
    for _ in range(200):
        mid = (lo + hi) / 2
        v = np.mean(np.log(np.maximum(1 + f * (R + mid), 1e-12)))
        if v < goal:
            lo = mid
        else:
            hi = mid
    return float(R.mean() + (lo + hi) / 2)

req = []
for target in [0.05, 0.06]:
    for n in [1, 2, 5, 10, 20]:
        for f in [0.005, 0.01, 0.02, 0.05]:
            approx = target / (n * f)
            det = ((1 + target) ** (1 / n) - 1) / f
            req.append(dict(
                target_weekly=target, trades_per_week=n, risk_pct=f,
                required_exp_r_approx=approx,
                required_exp_r_deterministic_compounding=det,
                required_exp_r_variance_adj_combinedR=required_shift(comb_R, f, n, target),
                required_exp_r_variance_adj_w1R=required_shift(w1_R, f, n, target),
                implied_win_at_fixed_3r_approx=(approx + 1) / 4,
                implied_win_at_1r_approx=(approx + 1) / 2))
pd.DataFrame(req).to_csv(os.path.join(HERE, "required_expectancy.csv"), index=False)

# actual candidate trade rates / expectancy (signal + taken @0.5/1%)
rate_rows = []
for name in MAIN4 + INTRA:
    for period in ["is", "oos"]:
        for risk in [0.005, 0.01]:
            r, _, _ = sim_stats(name, period, risk)
            rate_rows.append({k: r[k] for k in
                              ["candidate", "period", "risk_pct", "signals",
                               "signal_exp_r", "taken", "taken_per_week",
                               "taken_exp_r", "taken_win", "taken_r_sd",
                               "weeks_full"]})
pd.DataFrame(rate_rows).to_csv(os.path.join(HERE, "candidate_rates.csv"), index=False)

# ---------------------------------------------------------------- 3) main aggressive grid
main_rows, weekly_store, taken_store = [], {}, {}
for name in MAIN4 + INTRA:
    risks = [0.005, 0.01, 0.02, 0.05, 0.10, 0.15, 0.20, 0.30] if name in MAIN4 \
        else [0.005, 0.01, 0.02, 0.05, 0.10]
    for period in ["is", "oos"]:
        for risk in risks:
            r, sim, wk = sim_stats(name, period, risk)
            main_rows.append(r)
            weekly_store[(name, period, risk)] = wk
            taken_store[(name, period, risk)] = np.array(
                [p["r_net"] for p in sim["taken"]], dtype=float)
main = pd.DataFrame(main_rows)
main.to_csv(os.path.join(HERE, "aggressive_grid.csv"), index=False)
print("main grid", len(main), round(time.time() - t0, 1), "s", flush=True)

# weekly return series for headline cells (auditability)
wk_frames = []
for name in MAIN4 + INTRA:
    for period in ["oos", "is"]:
        for risk in [0.005, 0.01, 0.02, 0.05, 0.10]:
            wk = weekly_store[(name, period, risk)]
            wk_frames.append(pd.DataFrame(dict(
                candidate=name, period=period, risk_pct=risk,
                week_idx=np.arange(1, len(wk) + 1), weekly_ret=wk)))
pd.concat(wk_frames).to_csv(os.path.join(HERE, "weekly_returns.csv"), index=False)

# concurrency / fixed-cap variants
var_rows = []
for name in MAIN4 + INTRA:
    for period in ["is", "oos"]:
        for risk in [0.01, 0.02, 0.05, 0.10]:
            for conc in [3, 5, 9]:
                r, _, _ = sim_stats(name, period, risk, max_conc=conc)
                var_rows.append(r)
            if risk >= 0.02:
                r, _, _ = sim_stats(name, period, risk, max_conc=5, cap=0.05,
                                    cap_mode="fixed_5pct")
                var_rows.append(r)
pd.DataFrame(var_rows).to_csv(os.path.join(HERE, "concurrency_variants.csv"),
                              index=False)
print("variants done", round(time.time() - t0, 1), "s", flush=True)

# ---------------------------------------------------------------- intraday family reuse (182 configs, cost basis as published)
fam = []
for tf in ["W1", "D1", "H4", "H1", "M15"]:
    sub = config[config.tf == tf]
    fam.append(dict(scope=f"all {tf} configs", tf=tf, n_configs=len(sub),
                    median_is_exp_r=float(sub.is_exp_r.median()),
                    median_oos_exp_r=float(sub.oos_exp_r.median()),
                    max_oos_exp_r=float(sub.oos_exp_r.max()),
                    pct_oos_positive=float((sub.oos_exp_r > 0).mean()),
                    best_oos_config="|".join(sub.loc[sub.oos_exp_r.idxmax(),
                                                     ["strategy", "exit"]])))
for strat in ["donchian20_h1", "ma_pullback_h1", "session_range_h1",
              "session_range_m15", "ict_sweep_mss_h1", "ict_sweep_mss_m15_kz"]:
    sub = config[config.strategy == strat]
    fam.append(dict(scope=f"family {strat} (7 exits)", tf=sub.tf.iloc[0],
                    n_configs=len(sub),
                    median_is_exp_r=float(sub.is_exp_r.median()),
                    median_oos_exp_r=float(sub.oos_exp_r.median()),
                    max_oos_exp_r=float(sub.oos_exp_r.max()),
                    pct_oos_positive=float((sub.oos_exp_r > 0).mean()),
                    best_oos_config="|".join(sub.loc[sub.oos_exp_r.idxmax(),
                                                     ["strategy", "exit"]])))
# best implied geometric weekly at 1% risk anywhere in grid (IS = curve-fit check)
for per, col, wk_n in [("is", "port_is_final", 313), ("oos", "port_oos_final", 308)]:
    g = (config[col] / CAPITAL) ** (1 / wk_n) - 1
    i = g.idxmax()
    fam.append(dict(scope=f"best {per.upper()} portfolio geo weekly @1% risk (182 configs)",
                    tf=config.loc[i, "tf"], n_configs=len(config),
                    median_is_exp_r=np.nan, median_oos_exp_r=np.nan,
                    max_oos_exp_r=float(config.loc[i, "oos_exp_r"]),
                    pct_oos_positive=np.nan,
                    best_oos_config="|".join(config.loc[i, ["strategy", "exit"]]),
                    best_geo_weekly=float(g.max()), best_final=float(config.loc[i, col])))
pd.DataFrame(fam).to_csv(os.path.join(HERE, "intraday_family_summary.csv"),
                         index=False)

# ---------------------------------------------------------------- 4) Monte Carlo ruin
def mc_weekly(wk, npaths=50000, weeks=52, block=1):
    wk = np.asarray(wk, dtype=float)
    wk = wk[np.isfinite(wk)]
    if len(wk) == 0:
        return {}
    if block == 1:
        draws = RNG.choice(wk, size=(npaths, weeks), replace=True)
    else:
        nb = int(np.ceil(weeks / block))
        starts = RNG.integers(0, len(wk), size=(npaths, nb))
        idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % len(wk)
        draws = wk[idx].reshape(npaths, nb * block)[:, :weeks]
    eq = np.cumprod(1 + draws, axis=1)
    eq = np.maximum(eq, 0.0)
    # once <=0 stays 0 (ruin absorbing) -- cumprod with a -100% week already 0;
    # weeks < -100% cannot occur in floored series except ruin week = -100%ish
    final, mn = eq[:, -1], eq.min(axis=1)
    return dict(
        mc_method=f"weekly_bootstrap_block{block}", mc_paths=npaths, mc_weeks=weeks,
        p_final_below_start=float((final < 1).mean()),
        p_min_le_50pct=float((mn <= 0.5).mean()),
        p_min_le_20pct=float((mn <= 0.2).mean()),
        p_final_le_50pct=float((final <= 0.5).mean()),
        p_final_le_20pct=float((final <= 0.2).mean()),
        median_final_mult=float(np.median(final)),
        p5_final_mult=float(np.percentile(final, 5)),
        p95_final_mult=float(np.percentile(final, 95)),
        mean_final_mult=float(np.mean(final)),
        p_final_ge_5pct_per_week=float((final >= 1.05 ** 52).mean()),
        median_geo_weekly=float(np.median(final) ** (1 / 52) - 1)
        if np.median(final) > 0 else -1.0)

def mc_trades(R, risk, trades_per_week, npaths=20000, weeks=52):
    R = np.asarray(R, dtype=float)
    n = int(round(trades_per_week * weeks))
    if len(R) == 0 or n == 0:
        return {}
    finals, mins = [], []
    chunk = max(1, int(2e7 // max(n, 1)))
    done = 0
    while done < npaths:
        m = min(chunk, npaths - done)
        draws = RNG.choice(R, size=(m, n), replace=True)
        eq = np.cumprod(np.maximum(1 + risk * draws, 0.0), axis=1)
        finals.append(eq[:, -1]); mins.append(eq.min(axis=1))
        done += m
    final = np.concatenate(finals); mn = np.concatenate(mins)
    return dict(
        mc_method="trade_r_bootstrap_sequential", mc_paths=npaths, mc_weeks=weeks,
        mc_trades_per_year=n,
        p_final_below_start=float((final < 1).mean()),
        p_min_le_50pct=float((mn <= 0.5).mean()),
        p_min_le_20pct=float((mn <= 0.2).mean()),
        p_final_le_50pct=float((final <= 0.5).mean()),
        p_final_le_20pct=float((final <= 0.2).mean()),
        median_final_mult=float(np.median(final)),
        p5_final_mult=float(np.percentile(final, 5)),
        p95_final_mult=float(np.percentile(final, 95)),
        mean_final_mult=float(np.mean(final)),
        p_final_ge_5pct_per_week=float((final >= 1.05 ** 52).mean()),
        median_geo_weekly=float(np.median(final) ** (1 / 52) - 1)
        if np.median(final) > 0 else -1.0)

mc_rows = []
for name in MAIN4 + INTRA:
    for period in (["oos", "is"] if name in MAIN4 else ["oos"]):
        for risk in [0.005, 0.01, 0.02, 0.05, 0.10]:
            wk = weekly_store[(name, period, risk)]
            base = dict(candidate=name, period=period, risk_pct=risk,
                        source_weeks=len(wk))
            mc_rows.append({**base, **mc_weekly(wk, block=1)})
            if period == "oos":
                mc_rows.append({**base, **mc_weekly(wk, block=4)})
                tpw = float(main[(main.candidate == name) & (main.period == period)
                                 & (main.risk_pct == risk)].taken_per_week.iloc[0])
                mc_rows.append({**base, **mc_trades(
                    taken_store[(name, period, risk)], risk, tpw)})
mc = pd.DataFrame(mc_rows)
mc.to_csv(os.path.join(HERE, "montecarlo_ruin.csv"), index=False)
print("mc done", round(time.time() - t0, 1), "s", flush=True)

# ---------------------------------------------------------------- required risk / Kelly
kelly_rows = []
for name in MAIN4 + INTRA:
    for period in ["is", "oos"]:
        sub = main[(main.candidate == name) & (main.period == period)]
        base = sub[sub.risk_pct == 0.01].iloc[0]
        R = taken_store[(name, period, 0.01)]
        mu, sd = float(R.mean()), float(R.std(ddof=1))
        # risk that arithmetic-averages 5%/wk at observed taken rate & exp
        denom = base.taken_per_week * base.taken_exp_r
        risk_arith_5 = 0.05 / denom if denom > 0 else np.inf
        # best geometric weekly in tested grid and its risk
        ok = sub[np.isfinite(sub.wk_geo)]
        i = ok.wk_geo.idxmax()
        kelly_rows.append(dict(
            candidate=name, period=period,
            taken_per_week_at_1pct=float(base.taken_per_week),
            taken_exp_r_at_1pct=float(base.taken_exp_r), taken_r_sd=sd,
            kelly_approx_mu_over_var=mu / sd ** 2 if sd > 0 else np.nan,
            risk_for_arith_5pct_week=float(risk_arith_5),
            best_geo_weekly_in_grid=float(ok.loc[i, "wk_geo"]),
            risk_at_best_geo=float(ok.loc[i, "risk_pct"]),
            daily_dd_at_best_geo=float(ok.loc[i, "daily_max_dd"]),
            geo_weekly_at_10pct=float(sub[sub.risk_pct == 0.10].wk_geo.iloc[0]),
            daily_dd_at_10pct=float(sub[sub.risk_pct == 0.10].daily_max_dd.iloc[0]),
        ))
pd.DataFrame(kelly_rows).to_csv(os.path.join(HERE, "required_risk_kelly.csv"),
                                index=False)

# ---------------------------------------------------------------- verification vs Phase 3 gross
phase3 = pd.read_csv(os.path.join(
    TP, "phase3/track1_gross/results/portfolio_summary.csv"))
name_map = {"donchian20_w1__fixed_3r": "donchian20_w1|fixed_3r|gross",
            "donchian20_d1__atr_trail": "donchian20_d1|atr_trail|gross",
            "donchian20_d1__fixed_3r": "donchian20_d1|fixed_3r|gross",
            "combined_w1fixed3r_d1atrtrail": "combined_main|gross"}
checks = []
for name, cfg in name_map.items():
    for period in ["is", "oos"]:
        for risk in [0.005, 0.01]:
            ref = phase3[(phase3.config == cfg) & (phase3.period == period)
                         & (phase3.risk_pct == risk)]
            if len(ref) == 0:
                continue
            mine = main[(main.candidate == name) & (main.period == period)
                        & (main.risk_pct == risk)].iloc[0]
            checks.append(dict(candidate=name, period=period, risk_pct=risk,
                               ref_final=float(ref.final.iloc[0]),
                               my_final=float(mine.final),
                               diff=float(mine.final - ref.final.iloc[0]),
                               ref_taken=int(ref.taken.iloc[0]),
                               my_taken=int(mine.taken)))
chk = pd.DataFrame(checks)
chk.to_csv(os.path.join(HERE, "verification_vs_phase3.csv"), index=False)
print(chk.to_string(index=False))
print("elapsed", round(time.time() - t0, 1), "s")
with open(os.path.join(HERE, "run_meta.json"), "w") as f:
    json.dump(dict(seed=20261213, capital=CAPITAL, periods=PERIODS,
                   cap_rule="max(5%, max_conc*risk_pct)",
                   weekly="7-day blocks from period start, daily MTM",
                   gross="zero charges/swap per user instruction"), f, indent=1)
