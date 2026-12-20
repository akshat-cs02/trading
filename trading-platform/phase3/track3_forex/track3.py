"""Phase 3 Track 3: forex-only diagnosis + pre-registered regime filters.

Runs ONLY on the frozen snapshot in inputs/data/. Engine logic reused by
copy (inputs/engine_copy.py); shared files unmodified. Charges NOT
calculated: all R = engine r_gross (cost_r zeroed before portfolio sim).
Filters exactly as PREREGISTRATION.md (written before this script ran).
"""
import os, sys, json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "inputs"))
import engine_copy as E

OUT = os.path.join(HERE, "results")
os.makedirs(OUT, exist_ok=True)

SYMS = E.SYMS
FOREX = ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD"]
CLASS = {s: "forex" for s in FOREX}
CLASS["XAUUSD"] = "gold"
for s in ("BTC", "ETH", "SOL"):
    CLASS[s] = "crypto"

CANDIDATES = [("donchian20_w1", "W1", "fixed_3r"),
              ("donchian20_d1", "D1", "atr_trail"),
              ("donchian20_d1", "D1", "fixed_3r")]
FOLDS = [(2000, 2004), (2005, 2009), (2010, 2014), (2015, 2018),
         (2019, 2022), (2023, 2026)]
WINDOWS = {"IS": ("2015-01-01", "2021-01-01"),
           "OOS": ("2021-01-01", "2026-12-01")}

# ------------------------------------------------------------------ load
series = {}
for sym in SYMS:
    series[sym] = {}
    for tf in ("W1", "D1", "H1"):
        df = pd.read_csv(os.path.join(HERE, "inputs", "data",
                                      f"{sym}_{tf}.csv"),
                         parse_dates=["datetime_utc"])
        series[sym][tf] = E.Series(sym, tf, df=df)
d1_close = {sym: (series[sym]["D1"].t, series[sym]["D1"].c) for sym in SYMS}

# ------------------------------------------------- entry-known features
def atr_pctile_rank(atr_pct, win=252):
    """pct[i] = 100*mean(atr_pct[i-win+1..i] <= atr_pct[i]); NaN if i<win-1."""
    n = len(atr_pct)
    out = np.full(n, np.nan)
    if n >= win:
        w = np.lib.stride_tricks.sliding_window_view(atr_pct, win)
        out[win - 1:] = 100.0 * (w <= atr_pct[win - 1:, None]).mean(axis=1)
    return out

feat = {}   # per symbol: D1/W1 arrays
for sym in SYMS:
    d1, w1 = series[sym]["D1"], series[sym]["W1"]
    sma200 = pd.Series(d1.c).rolling(200).mean().values
    trend, vol = E.regime_series(d1)
    feat[sym] = dict(
        d1_dist=(d1.c - sma200) / d1.atr,          # unsigned, ATR units
        d1_atr_pctile=atr_pctile_rank(d1.atr / d1.c),
        d1_trend=trend, d1_vol=vol,
        w1_sma20=pd.Series(w1.c).rolling(20).mean().values,
    )

def signal_features(sym, tf, i, d):
    """All inputs knowable at signal bar i close. Returns dict."""
    s = series[sym][tf]
    f = feat[sym]
    ts = s.t[i]
    # last D1 bar stamped on/before signal date
    di = int(np.searchsorted(series[sym]["D1"].t, ts, side="right") - 1)
    wi = int(np.searchsorted(series[sym]["W1"].t, ts, side="right") - 1)
    width = (np.max(s.h[i - 20:i]) - np.min(s.l[i - 20:i])) / s.atr[i] \
        if i >= 20 else np.nan
    if i >= 20:
        denom = np.sum(np.abs(np.diff(s.c[i - 20:i + 1])))
        er = abs(s.c[i] - s.c[i - 20]) / denom if denom > 0 else np.nan
    else:
        er = np.nan
    w1 = series[sym]["W1"]
    htf_sign = 0
    if wi >= 19 and np.isfinite(f["w1_sma20"][wi]):
        htf_sign = int(np.sign(w1.c[wi] - f["w1_sma20"][wi]))
    return dict(
        sig_idx=i,
        signed_dist=float(d * f["d1_dist"][di]) if di >= 0 else np.nan,
        atr_pctile=float(f["d1_atr_pctile"][di]) if di >= 0 else np.nan,
        regime_trend=str(f["d1_trend"][di]) if di >= 0 else "unknown",
        regime_vol=str(f["d1_vol"][di]) if di >= 0 else "unknown",
        channel_width_atr=float(width), er20=float(er),
        htf_sign=htf_sign,
    )

# ------------------------------------------------------- filter rules
def passes(fname, tf, d, ft):
    if fname == "base":
        return True
    if fname == "F1_HTF_ALIGN":            # D1 candidates only
        return ft["htf_sign"] == d
    if fname == "F2_ATR_PCT_BAND":
        return np.isfinite(ft["atr_pctile"]) and 20 <= ft["atr_pctile"] <= 80
    if fname == "F3_CHANNEL_WIDTH_MIN":
        return np.isfinite(ft["channel_width_atr"]) and \
            ft["channel_width_atr"] >= 4.0
    if fname == "F4_ER20_MIN":
        return np.isfinite(ft["er20"]) and ft["er20"] >= 0.30
    raise ValueError(fname)

FILTERS = ["base", "F1_HTF_ALIGN", "F2_ATR_PCT_BAND",
           "F3_CHANNEL_WIDTH_MIN", "F4_ER20_MIN"]

# ------------------------------------------------------------------ run
all_trades = {}   # (candidate_label, filter) -> DataFrame with features
for name, tf, exit_kind in CANDIDATES:
    label = f"{name}|{exit_kind}"
    lower_tf = E.LOWER[tf]
    sig_by_sym, feat_by_sym = {}, {}
    for sym in SYMS:
        sigs = E.sig_donchian(series[sym][tf], 20)
        sig_by_sym[sym] = sigs
        feat_by_sym[sym] = {(series[sym][tf].t[i], d):
                            signal_features(sym, tf, i, d)
                            for (i, d, _sl, _m) in sigs}
    for fname in FILTERS:
        if fname == "F1_HTF_ALIGN" and tf == "W1":
            continue  # pre-registered N/A
        trades = []
        for sym in SYMS:
            keep = [sg for sg in sig_by_sym[sym]
                    if passes(fname, tf, sg[1],
                              feat_by_sym[sym][(series[sym][tf].t[sg[0]],
                                                 sg[1])])]
            lower = series[sym][lower_tf] if lower_tf else None
            trades += E.simulate(series[sym][tf], keep, exit_kind,
                                 lower=lower)
        df = pd.DataFrame(trades)
        # charges NOT calculated: gross R everywhere
        df["r_net"] = df["r_gross"]
        df["cost_r"] = 0.0
        rows = []
        for tr in df.itertuples():
            ft = feat_by_sym[tr.symbol][(int(tr.signal_time.timestamp()),
                                          int(tr.direction))]
            rows.append(ft)
        fdf = pd.DataFrame(rows)
        df = pd.concat([df.reset_index(drop=True), fdf], axis=1)
        df["candidate"] = label
        df["filter"] = fname
        df["asset_class"] = df.symbol.map(CLASS)
        df["period"] = np.where(df.entry_time < "2021-01-01", "IS", "OOS")
        all_trades[(label, fname)] = df
        print(label, fname, len(df), flush=True)

# ------------------------------------------- base replication check
repl = []
for name, tf, exit_kind in CANDIDATES:
    label = f"{name}|{exit_kind}"
    slug = label.replace("|", "__")
    old = pd.read_csv(os.path.join(HERE, "inputs", f"trades_{slug}.csv"),
                      parse_dates=["signal_time", "entry_time"])
    new = all_trades[(label, "base")]
    key_old = set(zip(old.symbol, old.signal_time.astype(str),
                      old.direction))
    key_new = set(zip(new.symbol, new.signal_time.astype(str),
                      new.direction))
    repl.append(dict(candidate=label, old_n=len(old), new_n=len(new),
                     signals_match=len(key_old & key_new),
                     old_gross_total_r=float(old.r_gross.sum()),
                     new_gross_total_r=float(new.r_gross.sum()),
                     old_net_exp=float(old.r_net.mean()),
                     new_gross_exp=float(new.r_gross.mean())))
repl = pd.DataFrame(repl)
repl.to_csv(f"{OUT}/replication_check.csv", index=False)
print(repl.to_string())

def metrics(df):
    if len(df) == 0:
        return dict(n=0, win=np.nan, exp_r=np.nan, total_r=0.0, pf=np.nan,
                    avg_win=np.nan, avg_loss=np.nan)
    r = df.r_gross.values
    pos, neg = r[r > 0], r[r < 0]
    return dict(n=int(len(df)), win=float((r > 0).mean()),
                exp_r=float(r.mean()), total_r=float(r.sum()),
                pf=float(pos.sum() / -neg.sum()) if len(neg) else np.nan,
                avg_win=float(pos.mean()) if len(pos) else np.nan,
                avg_loss=float(neg.mean()) if len(neg) else np.nan)

# ------------------------------------------------------------- diagnosis
per_sym, class_dir, regime_rows = [], [], []
for (label, fname), df in all_trades.items():
    if fname != "base":
        continue
    df.to_csv(f"{OUT}/diagnosis_trades_{label.replace('|','__')}.csv",
              index=False)
    for period in ("IS", "OOS"):
        sub = df[df.period == period]
        for sym in SYMS:
            ssub = sub[sub.symbol == sym]
            m = metrics(ssub)
            ml = metrics(ssub[ssub.direction == 1])
            ms = metrics(ssub[ssub.direction == -1])
            per_sym.append(dict(candidate=label, period=period, symbol=sym,
                                asset_class=CLASS[sym], **m,
                                long_n=ml["n"], long_exp=ml["exp_r"],
                                long_total_r=ml["total_r"],
                                short_n=ms["n"], short_exp=ms["exp_r"],
                                short_total_r=ms["total_r"]))
        for cls in ("all", "forex", "gold", "crypto", "gold_crypto"):
            if cls == "all":
                csub = sub
            elif cls == "gold_crypto":
                csub = sub[sub.asset_class.isin(["gold", "crypto"])]
            else:
                csub = sub[sub.asset_class == cls]
            for dname, dsub in (("all", csub),
                                ("long", csub[csub.direction == 1]),
                                ("short", csub[csub.direction == -1])):
                m = metrics(dsub)
                top5 = dsub.nlargest(5, "r_gross").r_gross.sum() \
                    if len(dsub) else 0.0
                class_dir.append(dict(
                    candidate=label, period=period, asset_class=cls,
                    direction=dname, **m,
                    share_of_candidate_trades=len(dsub) / len(sub)
                    if len(sub) else np.nan,
                    top5_r=float(top5),
                    top5_share_of_total=float(top5 / m["total_r"])
                    if m["total_r"] > 0 else np.nan))
    # regime splits
    df2 = df.copy()
    df2["trend_strength"] = np.select(
        [df2.signed_dist < 0, df2.signed_dist <= 2],
        ["counter", "aligned_weak"], default="aligned_strong")
    df2.loc[df2.signed_dist.isna(), "trend_strength"] = "unknown"
    df2["vol_bucket"] = np.select(
        [df2.atr_pctile < 33, df2.atr_pctile <= 67],
        ["low", "mid"], default="high")
    df2.loc[df2.atr_pctile.isna(), "vol_bucket"] = "unknown"
    for split in ("trend_strength", "vol_bucket", "regime_trend",
                  "regime_vol"):
        for period in ("IS", "OOS"):
            sub = df2[df2.period == period]
            for cls in ("all", "forex", "gold", "crypto", "gold_crypto"):
                if cls == "all":
                    csub = sub
                elif cls == "gold_crypto":
                    csub = sub[sub.asset_class.isin(["gold", "crypto"])]
                else:
                    csub = sub[sub.asset_class == cls]
                for bucket, bsub in csub.groupby(split):
                    regime_rows.append(dict(
                        candidate=label, split=split, bucket=bucket,
                        asset_class=cls, period=period,
                        share_of_class_trades=len(bsub) / len(csub)
                        if len(csub) else np.nan, **metrics(bsub)))

pd.DataFrame(per_sym).to_csv(f"{OUT}/per_symbol.csv", index=False)
pd.DataFrame(class_dir).to_csv(f"{OUT}/class_direction.csv", index=False)
pd.DataFrame(regime_rows).to_csv(f"{OUT}/regime_splits.csv", index=False)

# portfolio by asset-class subset (base) + filtered portfolios
port_rows = []
SUBSETS = {"all": SYMS, "forex": FOREX, "gold": ["XAUUSD"],
           "crypto": ["BTC", "ETH", "SOL"],
           "no_crypto": FOREX + ["XAUUSD"],
           "gold_crypto": ["XAUUSD", "BTC", "ETH", "SOL"]}
for (label, fname), df in all_trades.items():
    subsets = SUBSETS if fname == "base" else {"all": SYMS,
                                               "forex": FOREX}
    for sname, syms in subsets.items():
        sub = df[df.symbol.isin(syms)]
        for period, (a, b) in WINDOWS.items():
            for risk in (0.005, 0.01):
                s, _mon, _taken = E.portfolio(sub, a, b, d1_close,
                                              risk_pct=risk)
                port_rows.append(dict(candidate=label, filter=fname,
                                      subset=sname, period=period,
                                      risk_pct=risk, **s))
port = pd.DataFrame(port_rows)
port.to_csv(f"{OUT}/portfolio_by_class.csv", index=False)

# buy-and-hold per symbol / class (beta yardstick)
bh_rows = []
for period, (a, b) in WINDOWS.items():
    end = pd.Timestamp(b) - pd.Timedelta(days=1)  # month-end of window
    for sym in SYMS:
        t, c = d1_close[sym]
        p0 = c[max(np.searchsorted(t, pd.Timestamp(a).timestamp(),
                                   side="right") - 1, 0)]
        p1 = c[max(np.searchsorted(t, end.timestamp(), side="right") - 1, 0)]
        bh_rows.append(dict(period=period, symbol=sym,
                            asset_class=CLASS[sym], start_px=float(p0),
                            end_px=float(p1), bh_ret=float(p1 / p0 - 1)))
bh = pd.DataFrame(bh_rows)
bh.to_csv(f"{OUT}/buyhold_by_symbol.csv", index=False)
bh_class = bh.groupby(["period", "asset_class"]).bh_ret.mean().reset_index()
bh_class.to_csv(f"{OUT}/buyhold_by_class.csv", index=False)

# ---------------------------------------------------------- filter results
fsum, ffolds = [], []
for (label, fname), df in all_trades.items():
    base = all_trades[(label, "base")]
    for period in ("IS", "OOS"):
        sub, bsub = df[df.period == period], base[base.period == period]
        m = metrics(sub)
        row = dict(candidate=label, filter=fname, period=period, **m,
                   base_n=len(bsub), removed_net=int(len(bsub) - len(sub)),
                   retained_pct=len(sub) / len(bsub) if len(bsub) else np.nan,
                   base_exp_r=float(bsub.r_gross.mean()) if len(bsub) else np.nan)
        row["exp_delta_vs_base"] = row["exp_r"] - row["base_exp_r"]
        for cls in ("forex", "gold", "crypto"):
            cm = metrics(sub[sub.asset_class == cls])
            row[f"{cls}_n"], row[f"{cls}_exp_r"] = cm["n"], cm["exp_r"]
            row[f"{cls}_total_r"] = cm["total_r"]
        for dname, dv in (("long", 1), ("short", -1)):
            dm = metrics(sub[sub.direction == dv])
            row[f"{dname}_n"], row[f"{dname}_exp_r"] = dm["n"], dm["exp_r"]
        fsum.append(row)
    for a, b in FOLDS:
        fsub = df[(df.entry_time.dt.year >= a) & (df.entry_time.dt.year <= b)]
        fbase = base[(base.entry_time.dt.year >= a) &
                     (base.entry_time.dt.year <= b)]
        ffolds.append(dict(candidate=label, filter=fname,
                           fold=f"{a}-{b}", n=len(fsub),
                           exp_r=float(fsub.r_gross.mean()) if len(fsub) else np.nan,
                           base_n=len(fbase),
                           base_exp_r=float(fbase.r_gross.mean())
                           if len(fbase) else np.nan))
fsum = pd.DataFrame(fsum)
fsum.to_csv(f"{OUT}/filter_summary.csv", index=False)
pd.DataFrame(ffolds).to_csv(f"{OUT}/filter_folds.csv", index=False)

# filtered trades combined (audit)
pd.concat([df.assign(candidate=k[0], filter=k[1])
           for k, df in all_trades.items() if k[1] != "base"],
          ignore_index=True).to_csv(f"{OUT}/filtered_trades.csv", index=False)

# ------------------------------------------------- pre-registered verdict
verdicts = []
for fname in FILTERS[1:]:
    rows = fsum[fsum["filter"] == fname]
    cands = sorted(rows.candidate.unique())
    checks, detail = {}, []
    oos = rows[rows.period == "OOS"].set_index("candidate")
    isr = rows[rows.period == "IS"].set_index("candidate")
    checks["a_oos_improve_2plus"] = bool(
        (oos.exp_delta_vs_base >= 0.03).sum() >= 2 and
        (oos.exp_delta_vs_base >= -0.02).all())
    checks["b_is_not_worse"] = bool((isr.exp_delta_vs_base >= -0.02).all())
    checks["d_retained_50pct"] = bool((oos.retained_pct >= 0.50).all())
    c_ok = True
    for cand in cands:
        pf = port[(port.candidate == cand) & (port["filter"] == fname) &
                  (port.subset == "all") & (port.period == "OOS") &
                  (port.risk_pct == 0.005)].iloc[0]
        pb = port[(port.candidate == cand) & (port["filter"] == "base") &
                  (port.subset == "all") & (port.period == "OOS") &
                  (port.risk_pct == 0.005)].iloc[0]
        ok = (pf.pos_months_all >= pb.pos_months_all - 0.028 and
              pf.worst_month >= pb.worst_month - 0.01)
        c_ok = c_ok and bool(ok)
        detail.append(f"{cand}: pos {pb.pos_months_all:.1%}->{pf.pos_months_all:.1%}, "
                      f"worst {pb.worst_month:.1%}->{pf.worst_month:.1%}")
    checks["c_portfolio_months"] = bool(c_ok)
    verdict = "KEEP-for-paper-watch" if all(checks.values()) else "KILLED"
    verdicts.append(dict(filter=fname, candidates=";".join(cands),
                         **checks, verdict=verdict,
                         portfolio_detail=" | ".join(detail),
                         forex_oos_exp_min=float(oos.forex_exp_r.min()),
                         forex_oos_exp_max=float(oos.forex_exp_r.max())))
verdicts = pd.DataFrame(verdicts)
verdicts.to_csv(f"{OUT}/filter_verdicts.csv", index=False)
print(verdicts.to_string())
print(fsum[["candidate", "filter", "period", "n", "removed_net",
            "exp_r", "exp_delta_vs_base", "forex_exp_r"]].to_string())
print("DONE")
