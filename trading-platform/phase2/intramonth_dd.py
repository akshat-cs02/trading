"""Phase 2 Track 3: true (daily-close MTM) intramonth drawdown.

Exactly 3 existing candidates, no new configs / no parameter changes:
  donchian20_w1 fixed_3r, donchian20_d1 atr_trail, donchian20_d1 fixed_3r
at 0.5% and 1% risk. OOS 2021-01..2026-11 primary; IS 2015-01..2020-12
also computed (cheap, labelled optional). XAUUSD spot only (canonical
series via research/engine.py load_canonical, same as analyze.py).

Method -- engine portfolio logic is reused, not re-derived:
  taken trades, sizing, concurrency (max 5, one per symbol) and the 5%
  open-risk cap all come from engine.portfolio() run on the existing
  research/results/trades_*.csv files, fresh 10,000 at period start,
  risk = risk_pct * realized equity at entry.

Daily MTM convention -- the engine's month-end formula generalised to
every calendar day D in the period:
  equity(D) = 10,000
    + sum risk_amt * r_net            for taken trades with exit_time <= D
    + sum risk_amt * (direction*(px-entry)/risk_dist - cost_r)
                                      for entry_time <= D < exit_time,
  where px = last D1 close with bar date <= D for that symbol
  (forward-filled over weekends/holidays; crypto trades daily, forex/gold
  D1 bars are Sun-Fri, so Sat/Sun marks carry Friday's close unless a
  Sunday stub bar exists). W1 positions are marked daily via D1 closes.
  Entry day: position is open and marked at that day's D1 close.
  Exit day: realized r_net is credited, position no longer marked.
  Dates are engine bar-date stamps: D1 entry/exit stamps are the bar date
  (entry at that bar's open, exit inside that bar). W1 stamps are the
  Friday bar date, so a W1 position first appears on its entry Friday
  (Mon-Thu of entry week not marked) and is marked through the Thursday
  before its exit Friday, uncapped vs SL/TP, with realized P&L credited
  on the exit Friday. This is exactly the convention the existing
  month-end files use, which is why month-end rows of the daily curve
  must (and do, asserted below) reproduce monthly_*_oos_1pct.csv.

Daily-close MTM still misses intraday extremes, so every drawdown here
is a lower bound on the true intramonth drawdown.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
TP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TP, "research"))
import engine as E  # noqa: E402

CAPITAL = 10000.0
CANDIDATES = [
    ("donchian20_w1", "fixed_3r"),
    ("donchian20_d1", "atr_trail"),
    ("donchian20_d1", "fixed_3r"),
]
PERIODS = {  # label: (start, end_exclusive) -- same as run_research.py
    "oos": ("2021-01-01", "2026-12-01"),
    "is": ("2015-01-01", "2021-01-01"),
}
RISKS = [0.005, 0.01]

# D1 closes, identical construction to research/analyze.py
d1_close = {}
for sym in E.SYMS:
    d = E.load_canonical(sym, "D1")
    d1_close[sym] = (d.datetime_utc.values.astype("datetime64[s]").astype(np.int64),
                     d.close.values.astype(float))


def daily_curve(taken, start, end):
    """Daily MTM equity for every calendar day in [start, end)."""
    dates = pd.date_range(start, pd.Timestamp(end) - pd.Timedelta(days=1),
                          freq="D")
    ts = dates.values.astype("datetime64[s]").astype(np.int64)
    # last D1 close <= each date, per symbol (forward fill weekends/holidays)
    px = {}
    for sym, (t, c) in d1_close.items():
        pos = np.searchsorted(t, ts, side="right") - 1
        px[sym] = c[np.maximum(pos, 0)]
    realized = np.full(len(dates), CAPITAL)
    unrealized = np.zeros(len(dates))
    n_open = np.zeros(len(dates), dtype=int)
    for p in taken:
        entry_ts = int(pd.Timestamp(p["entry_time"]).timestamp())
        exit_ts = int(pd.Timestamp(p["exit_time"]).timestamp())
        realized[ts >= exit_ts] += p["risk_amt"] * p["r_net"]
        m = (ts >= entry_ts) & (ts < exit_ts)
        if m.any():
            unrealized[m] += p["risk_amt"] * (
                p["direction"] * (px[p["symbol"]][m] - p["entry"])
                / p["risk_dist"] - p["cost_r"])
            n_open[m] += 1
    equity = realized + unrealized
    peak = np.maximum.accumulate(np.concatenate([[CAPITAL], equity]))[1:]
    return pd.DataFrame(dict(
        date=dates.strftime("%Y-%m-%d"), equity=equity,
        realized_equity=realized, unrealized_pnl=unrealized,
        open_positions=n_open, running_peak=peak,
        drawdown=equity / peak - 1.0))


def max_dd(dates, equity, start_date):
    """Max peak-to-trough DD including CAPITAL at start_date as first point.
    Peak date = first date the peak value was attained."""
    pts = [(start_date, CAPITAL)] + list(zip(dates, equity))
    peak_val, peak_date = pts[0][1], pts[0][0]
    best = dict(dd=0.0, peak_date=peak_date, peak=peak_val,
                trough_date=peak_date, trough=peak_val)
    for dt, eq in pts:
        if eq > peak_val:
            peak_val, peak_date = eq, dt
        dd = eq / peak_val - 1.0
        if dd < best["dd"]:
            best = dict(dd=float(dd), peak_date=peak_date,
                        peak=float(peak_val), trough_date=dt,
                        trough=float(eq))
    return best


def analyse(curve, monthly, start):
    """monthly: engine month-end frame (month, equity, ret)."""
    dates = list(curve.date)
    eq = curve.equity.values
    start_date = str((pd.Timestamp(start) - pd.Timedelta(days=1)).date())
    daily = max_dd(dates, eq, start_date)
    me_dates = [str(m.date()) for m in
                E.month_ends(pd.Timestamp(start),
                             pd.Timestamp(dates[-1]))]
    me_eq = curve.set_index("date").loc[me_dates, "equity"].values
    mend = max_dd(me_dates, me_eq, start_date)

    # intramonth: window = prev month-end point + daily points in month
    curve = curve.assign(month=curve.date.str[:7])
    prev_date, prev_eq = start_date, CAPITAL
    worst_dip = None        # largest peak-to-trough inside one month
    worst_low = None        # lowest intramonth low vs prev month-end
    per_month = {}
    for (month, me_date, me_val) in zip(monthly.month, me_dates, me_eq):
        sub = curve[curve.month == month]
        pts = [(prev_date, prev_eq)] + list(zip(sub.date, sub.equity))
        peak_val, peak_date = pts[0][1], pts[0][0]
        dip = dict(dd=0.0, peak_date=peak_date, peak=peak_val,
                   trough_date=peak_date, trough=peak_val)
        for dt, v in pts:
            if v > peak_val:
                peak_val, peak_date = v, dt
            dd = v / peak_val - 1.0
            if dd < dip["dd"]:
                dip = dict(dd=float(dd), peak_date=peak_date,
                           peak=float(peak_val), trough_date=dt,
                           trough=float(v))
        low_i = int(np.argmin(sub.equity.values))
        low_date, low_val = sub.date.iloc[low_i], float(sub.equity.iloc[low_i])
        rec = dict(month=month, prev_me_date=prev_date, prev_me=prev_eq,
                   me_date=me_date, me=float(me_val), dip=dip,
                   low_date=low_date, low=low_val,
                   low_vs_prev_me=low_val / prev_eq - 1.0,
                   low_vs_me=low_val / float(me_val) - 1.0)
        per_month[month] = rec
        if worst_dip is None or dip["dd"] < worst_dip["dip"]["dd"]:
            worst_dip = rec
        if worst_low is None or rec["low_vs_prev_me"] < worst_low["low_vs_prev_me"]:
            worst_low = rec
        prev_date, prev_eq = me_date, float(me_val)

    worst_month = monthly.loc[monthly.ret.idxmin()]
    wm = per_month[worst_month.month]
    return dict(
        daily_dd=daily, month_end_dd=mend, me_dates=me_dates, me_eq=me_eq,
        worst_dip=worst_dip, worst_low=worst_low,
        worst_month=worst_month.month, worst_month_ret=float(worst_month.ret),
        worst_month_rec=wm,
        pos_month_share=float((monthly.ret > 0).mean()),
        final=float(eq[-1]))


def main():
    rows, verify = [], []
    config = pd.read_csv(os.path.join(TP, "research", "results",
                                      "config_results.csv"))
    for strat, exit_kind in CANDIDATES:
        slug = f"{strat}__{exit_kind}"
        trades = pd.read_csv(
            os.path.join(TP, "research", "results", f"trades_{slug}.csv"),
            parse_dates=["signal_time", "entry_time", "exit_time"])
        for period, (start, end) in PERIODS.items():
            for risk in RISKS:
                summ, monthly, taken = E.portfolio(
                    trades, start, end, d1_close, risk_pct=risk)
                curve = daily_curve(taken, start, end)
                a = analyse(curve, monthly, start)
                risk_tag = "0.5pct" if risk == 0.005 else "1pct"
                curve.to_csv(os.path.join(
                    HERE, f"daily_equity_{slug}_{period}_{risk_tag}.csv"),
                    index=False)

                # ---- verification vs existing files
                v = dict(candidate=slug, period=period, risk_pct=risk)
                if risk == 0.01:
                    ref = pd.read_csv(os.path.join(
                        TP, "research", "results",
                        f"monthly_{slug}_{period}_1pct.csv"))
                    assert list(ref.month) == list(monthly.month)
                    v["monthly_file_max_abs_diff"] = float(
                        np.max(np.abs(ref.equity.values - a["me_eq"])))
                    v["monthly_file_months"] = len(ref)
                    assert v["monthly_file_max_abs_diff"] < 0.01, v
                if period == "oos" and risk == 0.005:
                    crow = config[(config.strategy == strat)
                                  & (config.exit == exit_kind)].iloc[0]
                    v["config_oos05_final_diff"] = float(
                        a["final"] - crow.port_oos05_final)
                    v["config_oos05_me_dd_diff"] = float(
                        a["month_end_dd"]["dd"] - crow.port_oos05_max_dd_monthly)
                    v["config_oos05_pos_diff"] = float(
                        a["pos_month_share"] - crow.port_oos05_pos_months_all)
                    assert abs(v["config_oos05_final_diff"]) < 0.01, v
                    assert abs(v["config_oos05_me_dd_diff"]) < 1e-9, v
                verify.append(v)

                d, m, wd, wl, wm = (a["daily_dd"], a["month_end_dd"],
                                    a["worst_dip"], a["worst_low"],
                                    a["worst_month_rec"])
                rows.append(dict(
                    candidate=slug, period=period, risk_pct=risk,
                    taken=summ["taken"], skipped=summ["skipped"],
                    n_days=len(curve), final_equity=a["final"],
                    pos_month_share=a["pos_month_share"],
                    worst_month=a["worst_month"],
                    worst_month_ret=a["worst_month_ret"],
                    month_end_dd=m["dd"], month_end_dd_peak_date=m["peak_date"],
                    month_end_dd_trough_date=m["trough_date"],
                    daily_dd=d["dd"], daily_dd_peak_date=d["peak_date"],
                    daily_dd_peak=d["peak"], daily_dd_trough_date=d["trough_date"],
                    daily_dd_trough=d["trough"],
                    worst_intramonth_dip=wd["dip"]["dd"],
                    worst_intramonth_dip_month=wd["month"],
                    worst_intramonth_dip_peak_date=wd["dip"]["peak_date"],
                    worst_intramonth_dip_peak=wd["dip"]["peak"],
                    worst_intramonth_dip_trough_date=wd["dip"]["trough_date"],
                    worst_intramonth_dip_trough=wd["dip"]["trough"],
                    worst_low_vs_prev_me=wl["low_vs_prev_me"],
                    worst_low_month=wl["month"], worst_low_date=wl["low_date"],
                    worst_low_equity=wl["low"],
                    worst_month_low_date=wm["low_date"],
                    worst_month_low_equity=wm["low"],
                    worst_month_low_vs_prev_me=wm["low_vs_prev_me"],
                    worst_month_low_vs_month_end=wm["low_vs_me"],
                    worst_month_end_equity=wm["me"]))
                print(slug, period, risk, "taken", summ["taken"],
                      "final", round(a["final"], 2),
                      "pos", round(a["pos_month_share"], 4),
                      "meDD", round(m["dd"], 4), "dailyDD", round(d["dd"], 4),
                      d["peak_date"], "->", d["trough_date"],
                      "dip", round(wd["dip"]["dd"], 4), wd["month"])
    summary = pd.DataFrame(rows)
    summary.to_csv(os.path.join(HERE, "intramonth_dd_summary.csv"), index=False)
    pd.DataFrame(verify).to_csv(
        os.path.join(HERE, "intramonth_dd_verification.csv"), index=False)
    print("\nverification:")
    print(pd.DataFrame(verify).to_string())
    return summary, verify


if __name__ == "__main__":
    main()
