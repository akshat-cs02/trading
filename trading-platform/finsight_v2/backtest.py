#!/usr/bin/env python3
"""
Backtest + addon ablation harness for the clean-room FinSight ICT strategy
(strategy.py). Run with a python that has pandas/numpy; scikit-learn only
needed for addon (f) ML direction agreement (guarded import).

Frame (user): intraday, ~1 trade/day, $100 capital, 0.01 lot forex/gold,
RR>=1, long+short, NO charges/swap calculated, demo/paper only.
Exits: SL 1.5*ATR, TP = RR*SL, flat by 21:00 UTC same day, SL-first on
ambiguous bars (M5 sub-bar path for M15 trades when M5 data exists, 2024+).
Selection baseline: max 1 trade/day across symbols, best confluence score
first (NOTE: picking the day's best after the fact is a mild hindsight
selection; a chronological-first variant is reported alongside).
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strategy import generate_signals, htf_bias_series, h4_trend_series, load_csv

HOME = os.path.expanduser("~")
OUT = os.path.join(HOME, "workspace/trading-platform/finsight_v2")
SYMBOLS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "XAUUSD"]
START = "2018-01-01"
IS_END = pd.Timestamp("2020-12-31", tz="UTC")
OOS_START = pd.Timestamp("2021-01-01", tz="UTC")
END = pd.Timestamp("2026-12-02", tz="UTC")

# Addons kept in the final config (decided from ablation.csv, see REPORT.md).
FINAL_ADDONS: list[str] = ["ml55"]  # only addon surviving ablation (see REPORT.md)
FINAL_RR = 2.0
FINAL_TF = "M15"


def data_path(sym: str, tf: str) -> str:
    if sym == "XAUUSD":
        m = {"M15": "XAUUSD_M15_merged.csv", "H1": "XAUUSD_H1_merged.csv",
             "H4": "XAUUSD_H4_merged.csv", "D1": "XAUUSD_D1_long.csv"}
        return os.path.join(HOME, "workspace/forex-gold/spot-max", m[tf])
    return os.path.join(HOME, "workspace/forex-gold/multi-asset/data", f"{sym}_{tf}.csv")


def units_usd(sym: str, price: float) -> float:
    """USD P&L per 1.0 price move at 0.01 lot.
    EUR/GBP/AUD: 1000 units USD-quoted -> $1000/unit ($0.10/pip).
    USDJPY/USDCAD: 1000 units foreign -> 1000/price USD per unit.
    XAUUSD: 0.01 lot = 1 oz -> $1 per $1 move."""
    if sym in ("EURUSD", "GBPUSD", "AUDUSD"):
        return 1000.0
    if sym in ("USDJPY", "USDCAD"):
        return 1000.0 / price
    if sym == "XAUUSD":
        return 1.0
    raise ValueError(sym)


class Market:
    def __init__(self, tf: str):
        self.tf = tf
        self.bars, self.m5 = {}, {}
        for sym in SYMBOLS:
            self.bars[sym] = load_csv(data_path(sym, tf))
            if tf == "M15":
                p = os.path.join(HOME, "workspace/forex-gold/forexsb", f"{sym}_M5.csv")
                if os.path.exists(p):
                    self.m5[sym] = load_csv(p)

    def candidates(self) -> pd.DataFrame:
        frames = []
        for sym in SYMBOLS:
            bias = htf_bias_series(load_csv(data_path(sym, "D1")))
            h4t = h4_trend_series(load_csv(data_path(sym, "H4")))
            sig = generate_signals(self.bars[sym], sym, d1_bias=bias,
                                   h4_trend=h4t, start=START)
            # ML features: trailing returns at signal bar
            close = self.bars[sym]["close"]
            for k in (1, 4, 16):
                ret = close.pct_change(k)
                sig[f"ret{k}"] = ret.iloc[sig["bar_idx"].to_numpy()].to_numpy()
            sig["tf"] = self.tf
            frames.append(sig)
            print(f"{self.tf} {sym}: {len(sig)} candidates")
        return pd.concat(frames, ignore_index=True)

    def simulate(self, cand: pd.DataFrame, rr: float) -> pd.DataFrame:
        rows = []
        arr = {}
        for sym, df in self.bars.items():
            dates = df.index.normalize()
            # last bar index per date with hour<21
            ok = np.where(df.index.hour < 21)[0]
            last = {}
            for idx in ok:
                last[dates[idx]] = idx
            arr[sym] = (df["open"].to_numpy(float), df["high"].to_numpy(float),
                        df["low"].to_numpy(float), df["close"].to_numpy(float),
                        df.index, last)
        for r in cand.itertuples(index=False):
            op, hi_a, lo_a, cl, times, last = arr[r.symbol]
            ei = r.bar_idx + 1
            if ei >= len(times):
                continue
            entry_time = times[ei]
            if entry_time.date() != r.signal_time.date() or entry_time.hour >= 21:
                continue
            end = last.get(entry_time.normalize(), ei - 1)
            if end < ei:
                continue
            entry = float(op[ei])
            sl_dist = 1.5 * r.atr
            if sl_dist <= 0:
                continue
            d = r.direction
            sl = entry - d * sl_dist
            tp = entry + d * rr * sl_dist
            hi = hi_a[ei:end + 1]; lo = lo_a[ei:end + 1]
            hit_sl = (lo <= sl) if d > 0 else (hi >= sl)
            hit_tp = (hi >= tp) if d > 0 else (lo <= tp)
            i_sl = int(np.argmax(hit_sl)) if hit_sl.any() else None
            i_tp = int(np.argmax(hit_tp)) if hit_tp.any() else None
            if i_sl is None and i_tp is None:
                j, reason, exit_price = end, "EOD", float(cl[end])
            elif i_tp is None or (i_sl is not None and i_sl < i_tp):
                j, reason, exit_price = ei + i_sl, "SL", sl
            elif i_sl is None or i_tp < i_sl:
                j, reason, exit_price = ei + i_tp, "TP", tp
            else:  # same bar both hit
                j = ei + i_sl
                first = self._m5_first(r.symbol, times[j], sl, tp, d) \
                    if self.tf == "M15" else None
                reason = first or "SL"
                exit_price = sl if reason == "SL" else tp
            pnl_price = d * (exit_price - entry)
            rows.append({
                **{k: getattr(r, k) for k in cand.columns},
                "entry_time": entry_time, "entry": entry, "sl": sl, "tp": tp,
                "exit_time": times[j], "exit": exit_price, "exit_reason": reason,
                "rr": rr, "r_multiple": pnl_price / sl_dist,
                "pnl_usd": pnl_price * units_usd(r.symbol, entry),
                "risk_usd": sl_dist * units_usd(r.symbol, entry),
            })
        return pd.DataFrame(rows)

    def _m5_first(self, sym, bar_time, sl, tp, d):
        m5 = self.m5.get(sym)
        if m5 is None:
            return None
        sub = m5.loc[bar_time:bar_time + pd.Timedelta(minutes=14)]
        if len(sub) < 3:
            return None
        for _, b in sub.iterrows():
            hit_sl = b["low"] <= sl if d > 0 else b["high"] >= sl
            hit_tp = b["high"] >= tp if d > 0 else b["low"] <= tp
            if hit_sl and hit_tp:
                return "SL"
            if hit_sl:
                return "SL"
            if hit_tp:
                return "TP"
        return None


# ------------------------------------------------------------------ selection
def select(trades: pd.DataFrame, mode: str = "cap1_best") -> pd.DataFrame:
    if trades.empty:
        return trades
    t = trades.copy()
    t["date"] = t["entry_time"].dt.normalize()
    if mode == "cap1_best":        # best confluence of the day (hindsight-flagged)
        idx = t.sort_values(["date", "score"], ascending=[True, False]) \
               .groupby("date").head(1).index
        return t.loc[idx].sort_values("entry_time").reset_index(drop=True)
    if mode == "cap1_chrono":      # first signal of the day (live-realistic)
        idx = t.sort_values(["date", "entry_time"]).groupby("date").head(1).index
        return t.loc[idx].sort_values("entry_time").reset_index(drop=True)
    if mode == "per_symbol_cap":   # best per symbol per day
        idx = t.sort_values(["date", "symbol", "score"],
                            ascending=[True, True, False]) \
               .groupby(["date", "symbol"]).head(1).index
        return t.loc[idx].sort_values("entry_time").reset_index(drop=True)
    if mode == "unlimited":        # all, non-overlapping per symbol
        keep = []
        for _, g in t.sort_values("entry_time").groupby("symbol"):
            busy_until = None
            for i, r in g.iterrows():
                if busy_until is None or r["entry_time"] > busy_until:
                    keep.append(i)
                    busy_until = r["exit_time"]
        return t.loc[keep].sort_values("entry_time").reset_index(drop=True)
    raise ValueError(mode)


def apply_addons(trades: pd.DataFrame, addons: list[str]) -> pd.DataFrame:
    t = trades
    for a in addons:
        if a == "htf":
            aligned = ((t.direction > 0) & (t.htf_bias == "BULLISH")) | \
                      ((t.direction < 0) & (t.htf_bias == "BEARISH"))
            t = t[aligned & (t.h4_trend == t.direction)]
        elif a == "killzone":
            t = t[t.kill_zone != "NONE"]
        elif a == "volband":
            t = t[t.atr_pct.between(0.30, 0.80)]
        elif a == "conf75":
            t = t[t.confidence >= 75]
        elif a == "conf85":
            t = t[t.confidence >= 85]
        elif a == "ml":
            t = t[t.ml_prob_dir > 0.5]
        elif a == "ml55":
            t = t[t.ml_prob_dir >= 0.55]
        else:
            raise ValueError(a)
    return t


# -------------------------------------------------------------------- metrics
def period_bounds(name: str):
    return {"IS": (pd.Timestamp(START, tz="UTC"), IS_END),
            "OOS": (OOS_START, END),
            "ALL": (pd.Timestamp(START, tz="UTC"), END)}[name]


def metrics(trades: pd.DataFrame, period: str) -> dict:
    lo, hi = period_bounds(period)
    t = trades[(trades.entry_time >= lo) & (trades.entry_time <= hi + pd.Timedelta(days=1))]
    n_weekdays = int(np.busday_count(lo.date(), (hi + pd.Timedelta(days=1)).date()))
    mondays = pd.date_range(lo - pd.Timedelta(days=lo.weekday()), hi, freq="W-MON", tz="UTC")
    if len(t):
        wk = t.groupby(t.entry_time.dt.normalize()
                       - pd.to_timedelta(t.entry_time.dt.day_of_week, unit="D"))["pnl_usd"].sum()
        wk = wk.reindex(mondays, fill_value=0.0)
        day = t.groupby(t.entry_time.dt.normalize())["pnl_usd"].sum()
        equity = 100 + t.sort_values("entry_time")["pnl_usd"].cumsum()
        maxdd = float((equity - equity.cummax().clip(lower=100)).min())
    else:
        wk = pd.Series(0.0, index=mondays)
        day = pd.Series(dtype=float)
        maxdd = 0.0
    total = float(t.pnl_usd.sum()) if len(t) else 0.0
    return {
        "period": period, "trades": len(t),
        "win_rate": round(100 * (t.pnl_usd > 0).mean(), 1) if len(t) else np.nan,
        "exp_r": round(float(t.r_multiple.mean()), 3) if len(t) else np.nan,
        "exp_usd": round(float(t.pnl_usd.mean()), 3) if len(t) else np.nan,
        "total_usd": round(total, 2),
        "avg_usd_day": round(total / n_weekdays, 3),
        "avg_usd_week": round(total / len(mondays), 3),
        "pct_weeks_ge5": round(100 * (wk >= 5).mean(), 1),
        "pct_days_ge1": round(100 * (day >= 1).sum() / n_weekdays, 1),
        "worst_week": round(float(wk.min()), 2),
        "max_dd_usd": round(maxdd, 2),
        "final_equity": round(100 + total, 2),
    }


def fold_metrics(trades: pd.DataFrame) -> list[dict]:
    folds = [("2018-2020", "2018-01-01", "2020-12-31"),
             ("2021-2022", "2021-01-01", "2022-12-31"),
             ("2023-2024", "2023-01-01", "2024-12-31"),
             ("2025-2026", "2025-01-01", "2026-12-02")]
    out = []
    for name, a, b in folds:
        lo, hi = pd.Timestamp(a, tz="UTC"), pd.Timestamp(b, tz="UTC") + pd.Timedelta(days=1)
        t = trades[(trades.entry_time >= lo) & (trades.entry_time < hi)]
        out.append({"fold": name, "trades": len(t),
                    "win_rate": round(100 * (t.pnl_usd > 0).mean(), 1) if len(t) else np.nan,
                    "exp_r": round(float(t.r_multiple.mean()), 3) if len(t) else np.nan,
                    "total_usd": round(float(t.pnl_usd.sum()), 2)})
    return out


def ruin_mc(pnl: np.ndarray, n_paths: int = 20000, seed: int = 42) -> dict:
    if len(pnl) == 0:
        return {}
    rng = np.random.default_rng(seed)
    draws = rng.choice(pnl, size=(n_paths, len(pnl)), replace=True)
    equity = 100 + np.cumsum(draws, axis=1)
    return {"p_ruin_below50": round(float((equity.min(axis=1) < 50).mean()), 4),
            "p_final_below50": round(float((equity[:, -1] < 50).mean()), 4),
            "p_final_below100": round(float((equity[:, -1] < 100).mean()), 4),
            "median_final": round(float(np.median(equity[:, -1])), 2)}


# ------------------------------------------------------------------------- ML
def add_ml_prob(cand: pd.DataFrame, market: Market) -> pd.DataFrame:
    """Logreg direction model, trained IS (<=2020) on M15 candidates pooled.
    Label: sign(close of last bar before 21:00 same day - entry open).
    Adds ml_prob_dir = P(move in signal direction). OOS is honest; IS rows
    get in-sample probabilities (flagged, ablation judged on OOS)."""
    cand = cand.copy()
    cand["ml_prob_dir"] = np.nan
    try:
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
    except ImportError:
        print("sklearn unavailable -> ML addon skipped")
        return cand
    labels = []
    for r in cand.itertuples(index=False):
        df = market.bars[r.symbol]
        ei = r.bar_idx + 1
        if ei >= len(df):
            labels.append(np.nan)
            continue
        day = df.index[ei].date()
        j = ei
        while j + 1 < len(df) and df.index[j + 1].date() == day and df.index[j + 1].hour < 21:
            j += 1
        labels.append(float(df["close"].iloc[j]) - float(df["open"].iloc[ei]))
    cand["label_move"] = labels
    feat = pd.DataFrame({
        "rsi": cand.rsi, "atr_pct": cand.atr_pct, "confidence": cand.confidence,
        "components": cand.components, "ema21_dist_atr": cand.ema21_dist_atr,
        "ret1": cand.ret1, "ret4": cand.ret4, "ret16": cand.ret16,
        "h4_trend": cand.h4_trend,
        "htf_code": cand.htf_bias.map({"BULLISH": 1, "BEARISH": -1}).fillna(0),
        "hour_sin": np.sin(2 * np.pi * cand.signal_time.dt.hour / 24),
        "hour_cos": np.cos(2 * np.pi * cand.signal_time.dt.hour / 24),
    })
    for s in SYMBOLS:
        feat[f"sym_{s}"] = (cand.symbol == s).astype(float)
    X = feat.replace([np.inf, -np.inf], np.nan).fillna(0).to_numpy(float)
    y = (cand.label_move > 0).astype(int).to_numpy()
    train = (cand.signal_time <= IS_END).to_numpy() & np.isfinite(cand.label_move)
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, C=1.0))
    model.fit(X[train], y[train])
    p_up = model.predict_proba(X)[:, 1]
    cand["ml_prob_dir"] = np.where(cand.direction > 0, p_up, 1 - p_up)
    oos = (cand.signal_time >= OOS_START).to_numpy() & np.isfinite(cand.label_move)
    acc = ((p_up[oos] > 0.5) == (y[oos] == 1)).mean()
    print(f"ML logreg: train n={train.sum()}, OOS candidate direction acc={acc:.3f} (n={oos.sum()})")
    return cand


# ----------------------------------------------------------------------- main
def main():
    ablation_rows = []

    def record(name, trades_sel):
        for period in ("IS", "OOS"):
            ablation_rows.append({"config": name, **metrics(trades_sel, period)})

    import pickle
    cache = "/tmp/finsight_v2_cache.pkl"
    if os.path.exists(cache) and "--refresh" not in sys.argv:
        with open(cache, "rb") as f:
            cand, sims = pickle.load(f)
        print("loaded cache", cache)
    else:
        markets, cand, sims = {}, {}, {}
        for tf in ("M15", "H1"):
            markets[tf] = Market(tf)
            cand[tf] = markets[tf].candidates()
        cand["M15"] = add_ml_prob(cand["M15"], markets["M15"])
        cand["H1"]["ml_prob_dir"] = np.nan
        for tf in ("M15", "H1"):
            sims[(tf, 2.0)] = markets[tf].simulate(cand[tf], 2.0)
        for rr in (1.0, 1.5, 1.67, 3.0):
            sims[("M15", rr)] = markets["M15"].simulate(cand["M15"], rr)
        with open(cache, "wb") as f:
            pickle.dump((cand, sims), f)

    base = sims[("M15", 2.0)]
    record("baseline_M15_RR2_cap1best", select(base))
    record("baseline_M15_RR2_cap1chrono", select(base, "cap1_chrono"))
    record("baseline_M15_RR2_persymbol", select(base, "per_symbol_cap"))
    record("baseline_M15_RR2_unlimited", select(base, "unlimited"))
    record("baseline_H1_RR2_cap1best", select(sims[("H1", 2.0)]))
    record("baseline_H1_RR2_unlimited", select(sims[("H1", 2.0)], "unlimited"))
    for rr in (1.0, 1.5, 1.67, 3.0):
        record(f"baseline_M15_RR{rr}_cap1best", select(sims[("M15", rr)]))
    for addon in ("htf", "killzone", "volband", "conf75", "conf85", "ml", "ml55"):
        record(f"addon_{addon}", select(apply_addons(base, [addon])))
    for combo in (["killzone", "ml"], ["killzone", "ml55"], ["conf85", "ml55"],
                  ["htf", "ml55"], ["volband", "ml55"], ["killzone", "conf85", "ml55"]):
        record("combo_" + "+".join(combo), select(apply_addons(base, combo)))
    for addon in ("htf", "killzone", "volband", "conf85", "ml", "ml55"):
        record(f"addon_{addon}_chrono", select(apply_addons(base, [addon]), "cap1_chrono"))
    record("combo_killzone+ml55_chrono",
           select(apply_addons(base, ["killzone", "ml55"]), "cap1_chrono"))
    # forex-only (gold excluded) sanity: gold risk/trade is ~6x forex at 0.01 lot
    record("baseline_M15_RR2_cap1best_forexonly", select(base[base.symbol != "XAUUSD"]))
    record("addon_ml55_forexonly",
           select(apply_addons(base[base.symbol != "XAUUSD"], ["ml55"])))
    record("addon_ml55_goldonly",
           select(apply_addons(base[base.symbol == "XAUUSD"], ["ml55"])))
    # leave-one-out will be added once FINAL_ADDONS is set; combined final:
    final_trades = select(apply_addons(sims[(FINAL_TF, FINAL_RR)], FINAL_ADDONS)) \
        if FINAL_TF == "M15" else select(sims[(FINAL_TF, FINAL_RR)])
    record("FINAL_" + ("+".join(FINAL_ADDONS) if FINAL_ADDONS else "baseline"), final_trades)
    for a in FINAL_ADDONS:
        rest = [x for x in FINAL_ADDONS if x != a]
        record(f"final_minus_{a}", select(apply_addons(base, rest)))

    abl = pd.DataFrame(ablation_rows)
    abl.to_csv(os.path.join(OUT, "ablation.csv"), index=False)
    pd.set_option("display.width", 250)
    print(abl.to_string(index=False))

    print("\nFINAL folds:", fold_metrics(final_trades))
    oos_final = final_trades[final_trades.entry_time >= OOS_START]
    print("FINAL OOS ruin MC:", ruin_mc(oos_final.pnl_usd.to_numpy(float)))
    print("FINAL OOS by symbol:")
    print(oos_final.groupby("symbol").agg(
        trades=("pnl_usd", "size"), win_rate=("pnl_usd", lambda s: round(100 * (s > 0).mean(), 1)),
        exp_r=("r_multiple", "mean"), total_usd=("pnl_usd", "sum"),
        avg_risk_usd=("risk_usd", "mean")).round(3).to_string())
    print("FINAL OOS exit reasons:", oos_final.exit_reason.value_counts().to_dict())

    cols = ["symbol", "strategy", "tf", "signal_time", "entry_time", "direction",
            "entry", "sl", "tp", "exit_time", "exit", "exit_reason", "rr",
            "r_multiple", "pnl_usd", "risk_usd", "confidence", "components",
            "score", "htf_bias", "h4_trend", "kill_zone", "atr_pct", "ml_prob_dir"]
    final_trades[cols].to_csv(os.path.join(OUT, "trades_final.csv"), index=False)

    lo, hi = period_bounds("OOS")
    mondays = pd.date_range(lo - pd.Timedelta(days=lo.weekday()), hi, freq="W-MON", tz="UTC")
    wk = oos_final.groupby(oos_final.entry_time.dt.normalize()
                           - pd.to_timedelta(oos_final.entry_time.dt.day_of_week, unit="D")) \
        .agg(trades=("pnl_usd", "size"), pnl_usd=("pnl_usd", "sum"))
    wk = wk.reindex(mondays, fill_value=0).rename_axis("week_monday").reset_index()
    wk["cum_pnl_usd"] = wk.pnl_usd.cumsum()
    wk["equity_usd"] = 100 + wk.cum_pnl_usd
    wk.to_csv(os.path.join(OUT, "weekly_final.csv"), index=False)
    print(f"\nwrote ablation.csv, trades_final.csv ({len(final_trades)} trades), weekly_final.csv")


if __name__ == "__main__":
    main()
