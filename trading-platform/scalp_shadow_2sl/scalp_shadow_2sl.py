#!/usr/bin/env python3
"""M5 scalping paper-shadow with the user's 2-SL day-stop rule.

Pre-registered 2026-12-14 (see README.md), fresh start Tue 2026-12-15.
Exact candidate + simulator logic from ../multi_entry/multi_entry.py
variant c_2sl (the only config where the user's rule helped):
- Symbols EURUSD USDJPY GBPUSD AUDUSD USDCAD XAUUSD spot (never GC=F), M5.
- Entry: EMA9 retest in full 9>50>200 (long) / 9<50<200 (short)
  alignment, signal window 07:00-20:30 UTC, min 18 bars between
  signals per symbol, entry next M5 bar open, initial SL beyond EMA9
  (0.25*ATR), trailing stop activates at +0.5R, trails 0.5R behind peak.
  Forced exit at close of last bar starting before 21:00 UTC same day.
- User rule (2026-12-14): take every entry; once 2 initial stop-losses
  have hit that day, no new entries that day (open trades close
  normally; trailing-stop exits do not count as SL).
- One position per symbol, max 5 concurrent, margin check 1:100 approx
  (open margin <= realized equity), ruin stop equity < $20.
- $100 paper capital, lot = max(0.01, floor(equity/100)*0.01),
  long+short. Charges/swap NOT calculated (user rule) - raw P&L.

Usage:
  python3 scalp_shadow_2sl.py --refresh  # fetch complete M5 days, update
  python3 scalp_shadow_2sl.py            # update from data on disk
  python3 scalp_shadow_2sl.py --verify   # reproduce multi_entry c_2sl OOS
Demo/paper only. Nothing proven, no profit guaranteed.
"""
import gzip, json, math, os, struct, sys, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FG = "/home/hatch/workspace/forex-gold"
TP = "/home/hatch/workspace/trading-platform"
SYMS = ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD", "XAUUSD"]
LIQ = {s: k for k, s in enumerate(
    ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "XAUUSD"])}
START = pd.Timestamp("2026-12-15")   # first eligible entry date (Tue)
CAPITAL = 100.0


def risk01(sym, entry, sl_dist):
    if sym == "XAUUSD":
        return sl_dist
    if sym in ("USDJPY", "USDCAD"):
        return sl_dist * 1000.0 / entry
    return sl_dist * 1000.0


def margin01(sym, entry):
    if sym == "XAUUSD":
        return entry / 100.0
    return 10.0


def atr(h, l, c, n=14):
    pc = np.roll(c, 1); pc[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    return pd.Series(tr).ewm(alpha=1 / n, adjust=False).mean().values


def load_m5(sym):
    df = pd.read_csv(f"{FG}/forexsb/{sym}_M5.csv", parse_dates=["datetime_utc"])
    for ref in (f"{TP}/data/{sym}_M5_refresh_2026-12-13.csv",
                os.path.join(HERE, "data", f"{sym}_M5_shadow_refresh.csv")):
        if os.path.exists(ref):
            df = pd.concat([df, pd.read_csv(ref, parse_dates=["datetime_utc"])],
                           ignore_index=True)
    return (df.sort_values("datetime_utc", kind="stable")
              .drop_duplicates("datetime_utc", keep="last")
              .reset_index(drop=True))


def scalp_candidates(window_start):
    """Exact multi_entry scalp candidates; signal loop starts 2 days
    before window_start (EMA/ATR still computed over full history, and
    the 18-bar signal spacing makes this identical inside the window)."""
    rows = []
    loop_from = window_start - pd.Timedelta(days=2)
    for sym in SYMS:
        df = load_m5(sym)
        c, h, l, o = df.close.values, df.high.values, df.low.values, df.open.values
        cs = pd.Series(c)
        e9 = cs.ewm(span=9, adjust=False).mean().values
        e50 = cs.ewm(span=50, adjust=False).mean().values
        e200 = cs.ewm(span=200, adjust=False).mean().values
        a = atr(h, l, c)
        t = df.datetime_utc; day = t.dt.normalize()
        hm = (t.dt.hour * 60 + t.dt.minute).values
        eod = {}
        for i in np.where(t.dt.hour.values < 21)[0]:
            eod[day.iloc[i]] = int(i)
        i0 = max(210, int(np.searchsorted(t.values, np.datetime64(loop_from))))
        last_sig = -10**9
        for i in range(i0, len(df) - 1):
            if not (420 <= hm[i] <= 1230):
                continue
            for d in (1, -1):
                if d > 0 and not (e9[i] > e50[i] > e200[i]):
                    continue
                if d < 0 and not (e9[i] < e50[i] < e200[i]):
                    continue
                ema = e9[i]
                if d > 0:
                    touch = l[i] <= ema + 0.1 * a[i] and l[i] >= ema - 0.5 * a[i] \
                        and c[i] > ema and c[i] > o[i]
                    away = np.max(c[i-6:i] - e9[i-6:i]) >= 0.5 * a[i]
                    sl = ema - 0.25 * a[i]
                else:
                    touch = h[i] >= ema - 0.1 * a[i] and h[i] <= ema + 0.5 * a[i] \
                        and c[i] < ema and c[i] < o[i]
                    away = np.max(e9[i-6:i] - c[i-6:i]) >= 0.5 * a[i]
                    sl = ema + 0.25 * a[i]
                if not (touch and away):
                    continue
                entry = o[i + 1]; dist = abs(entry - sl)
                if not (0.3 * a[i] <= dist <= 2.0 * a[i]):
                    continue
                if i - last_sig < 18:
                    continue
                last_sig = i
                e = i + 1; last = eod.get(day.iloc[e], e)
                if last < e or day.iloc[e] != day.iloc[i]:
                    break
                fav = (d * ((h[e:last+1] if d > 0 else l[e:last+1]) - entry) / dist)
                adv = (d * ((l[e:last+1] if d > 0 else h[e:last+1]) - entry) / dist)
                cls = (d * (c[e:last+1] - entry) / dist)
                stop, peak, R, jj = -1.0, -np.inf, None, last
                for k in range(len(fav)):
                    if adv[k] <= stop:
                        R, jj = stop, e + k; break
                    peak = max(peak, fav[k])
                    if peak >= 0.5:
                        stop = max(stop, peak - 0.5)
                    if adv[k] <= stop:
                        R, jj = stop, e + k; break
                if R is None:
                    R, jj = float(cls[-1]), last
                rows.append(dict(
                    symbol=sym, direction="LONG" if d == 1 else "SHORT",
                    entry_time=t.iloc[e],
                    exit_time=t.iloc[jj] + pd.Timedelta(minutes=5),
                    entry=float(entry), sl_dist=float(dist), R=float(R),
                    pnl01=R * risk01(sym, entry, dist),
                    risk01=risk01(sym, entry, dist),
                    is_sl=(R <= -0.999), margin01=margin01(sym, entry),
                    prio=LIQ[sym]))
                break
    cols = ["symbol", "direction", "entry_time", "exit_time", "entry",
            "sl_dist", "R", "pnl01", "risk01", "is_sl", "margin01", "prio"]
    return pd.DataFrame(rows, columns=cols)


def simulate(cand, start, end):
    """Exact multi_entry chronological simulator, variant c_2sl:
    all entries, 2 initial-SL day-stop, conc cap 5, margin on,
    scaling lot, ruin stop equity < $20."""
    df = cand[(cand.entry_time >= start) & (cand.entry_time < end)].copy()
    df = df.sort_values(["entry_time", "prio"], kind="stable").reset_index(drop=True)
    eq = CAPITAL; open_pos = []
    taken, sl_count, day_n = [], {}, {}
    trigger_days = set()

    def process_exits(upto):
        nonlocal eq
        still = []
        for p in sorted(open_pos, key=lambda x: x["exit"]):
            if p["exit"] <= upto:
                eq += p["pnl_scaled"]
                if p["is_sl"]:
                    sl_count[p["day"]] = sl_count.get(p["day"], 0) + 1
                    if sl_count[p["day"]] >= 2:
                        trigger_days.add(p["day"])
            else:
                still.append(p)
        open_pos[:] = still

    for _, r in df.iterrows():
        t = r.entry_time; day = t.normalize()
        process_exits(t)
        if eq < 20.0:
            break
        if sl_count.get(day, 0) >= 2:
            continue
        if any(p["symbol"] == r.symbol for p in open_pos):
            continue
        if len(open_pos) >= 5:
            continue
        units = max(1, math.floor(eq / 100.0))
        marg = r.margin01 * units
        if sum(p["margin"] for p in open_pos) + marg > eq:
            continue
        pnl_scaled = r.pnl01 * units
        open_pos.append(dict(exit=r.exit_time, symbol=r.symbol, margin=marg,
                             pnl_scaled=pnl_scaled, is_sl=bool(r.is_sl), day=day))
        day_n[day] = day_n.get(day, 0) + 1
        taken.append(dict(
            symbol=r.symbol, direction=r.direction,
            entry_time=str(t), exit_time=str(r.exit_time),
            entry=float(r.entry), sl_dist=float(r.sl_dist), R=float(r.R),
            is_sl=bool(r.is_sl), lot=round(0.01 * units, 2),
            pnl_usd_001=round(float(r.pnl01), 4),
            pnl_usd=round(float(pnl_scaled), 4),
            equity_before=round(eq, 2)))
    process_exits(pd.Timestamp("2100-01-01"))
    # equity_after in exit order is not entry order; store final only.
    return taken, eq, trigger_days


def verify():
    cand = scalp_candidates(pd.Timestamp("2025-01-01"))
    taken, eq, trig = simulate(cand, pd.Timestamp("2025-01-01"),
                               pd.Timestamp("2026-12-01"))
    win = 100 * np.mean([t["pnl_usd"] > 0 for t in taken]) if taken else 0
    print(f"verify c_2sl 2025-01..2026-11: trades={len(taken)} "
          f"win={win:.1f}% final=${eq:.2f} trigger_days={len(trig)}")
    print("expected (multi_entry report): trades=2691 win=60.9% "
          "final=$192 trigger_days=496")


def refresh():
    """Fetch complete M5 days (date < today UTC) from ForexSB/Dukascopy.
    Same route as intraday_shadow M15 refresh. Overlap bars must
    reproduce existing OHLC exactly or nothing is written.
    HTTP 429 = hard stop, no retry."""
    today = datetime.now(timezone.utc).date()
    head = {"X-Client": "data-app", "User-Agent": "Mozilla/5.0"}

    def get(url):
        req = urllib.request.Request(url, headers=head)
        with urllib.request.urlopen(req, timeout=120) as r:
            if r.status != 200:
                raise RuntimeError(f"HTTP {r.status} {url}")
            return r.read()

    new_rows = {}
    try:
        info = json.loads(gzip.decompress(get(
            "https://data.forexsb.com/datafeed/info/dukascopy.json.gz")))
        epoch = datetime(2000, 1, 1)
        for sym in SYMS:
            have = load_m5(sym).set_index("datetime_utc")
            cutoff = have.index.max()
            raw = gzip.decompress(get(
                "https://data.forexsb.com/datafeed/data/dukascopy/"
                f"{sym}5.lb.gz"))
            ps = int(info[sym]["priceScale"])
            vs = int(info[sym].get("volumeScale", 1))
            n = len(raw)
            if n % 28 == 0 and n % 24 != 0:
                rec = 28
            elif n % 24 == 0 and n % 28 != 0:
                rec = 24
            elif n % 28 == 0 and n % 24 == 0:
                t28 = [struct.unpack_from("<i", raw, i * 28)[0]
                       for i in range(min(n // 28, 1000))]
                rec = 28 if all(b > a for a, b in zip(t28, t28[1:])) else 24
            else:
                rec = 24
            fmt = "<7i" if rec == 28 else "<6i"
            rows = []
            for vals in struct.iter_unpack(fmt, raw):
                dt = epoch + timedelta(minutes=vals[0])
                if dt < cutoff - pd.Timedelta(days=2):
                    continue
                if dt.date() >= today:
                    continue
                row = dict(datetime_utc=pd.Timestamp(dt),
                           open=vals[1] / ps, high=vals[2] / ps,
                           low=vals[3] / ps, close=vals[4] / ps,
                           volume=math.ceil(vals[5] / vs) if vals[5] else 1)
                if row["datetime_utc"] in have.index:
                    ref = have.loc[row["datetime_utc"]]
                    if any(row[k] != ref[k]
                           for k in ("open", "high", "low", "close")):
                        raise RuntimeError(
                            f"{sym} overlap mismatch {dt}: aborted, "
                            "nothing written")
                else:
                    rows.append(row)
            new_rows[sym] = rows
            print(f"{sym}: {len(rows)} new complete M5 bars "
                  f"(cutoff was {cutoff})")
    except urllib.error.HTTPError as e:
        print(f"refresh stopped: HTTP {e.code} (no files written)")
        return False
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    for sym, rows in new_rows.items():
        if not rows:
            continue
        path = os.path.join(HERE, "data", f"{sym}_M5_shadow_refresh.csv")
        df = pd.DataFrame(rows)
        if os.path.exists(path):
            df = pd.concat([pd.read_csv(path, parse_dates=["datetime_utc"]),
                            df], ignore_index=True)
        df = (df.sort_values("datetime_utc", kind="stable")
                .drop_duplicates("datetime_utc", keep="last"))
        df.to_csv(path, index=False)
    return True


def update():
    cand = scalp_candidates(START)
    taken, eq, trig = simulate(cand, START, pd.Timestamp("2100-01-01"))
    cols = ["symbol", "direction", "entry_time", "exit_time", "entry",
            "sl_dist", "R", "is_sl", "lot", "pnl_usd_001", "pnl_usd",
            "equity_before"]
    pd.DataFrame(taken, columns=cols).to_csv(
        os.path.join(HERE, "trades.csv"), index=False)
    wins = sum(1 for t in taken if t["pnl_usd"] > 0)
    state = dict(
        strategy="m5_ema9_retest_trail05_05 all-entries 2sl-daystop scaling-lot",
        start=str(START.date()), capital_start=CAPITAL,
        equity=round(eq, 2), n_trades=len(taken), wins=wins,
        win_pct=round(100 * wins / len(taken), 1) if taken else None,
        total_pnl_usd=round(eq - CAPITAL, 2),
        trigger_days=len(trig), ruin_stop=bool(eq < 20.0 and taken),
        last_trade=taken[-1] if taken else None,
        judge="100+ closed trades (~1 month at ~5/day); expectancy, "
              "$/week, win rate; demo/paper only")
    with open(os.path.join(HERE, "state.json"), "w") as f:
        json.dump(state, f, indent=2)
    print(json.dumps(state, indent=2))


if __name__ == "__main__":
    if "--verify" in sys.argv:
        verify()
    else:
        if "--refresh" in sys.argv:
            refresh()
        update()
