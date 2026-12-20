#!/usr/bin/env python3
"""Intraday micro paper-shadow: London opening-range breakout, $100 / 0.01 lot.

Pre-registered 2026-12-13 (see README.md). Exact replica of the Track B
config `or_london_m15_fix30_rr3` combined_first1_liq
(~/workspace/trading-platform/micro100/trackB_backtest/):
- Symbols EURUSD USDJPY GBPUSD AUDUSD USDCAD XAUUSD spot (never GC=F), M15.
- Opening range 07:00-08:00 UTC; breakout = first M15 close beyond
  range +/- 0.05*ATR14 (ewm alpha=1/14), signal window 08:00-16:00 UTC,
  first signal per day per direction per symbol.
- Entry next M15 bar open. SL 30 pips forex / $3 gold, TP 3R (RR 1:3).
  Both-hit intrabar = SL first; gap through SL/TP fills at bar open.
  Forced exit at close of last bar starting before 21:00 UTC same day.
- Combined: first signal chronologically each day across symbols;
  simultaneous tie-break liquidity EUR>GBP>JPY>AUD>CAD>gold. Max 1 trade/day.
- $100 paper capital, fixed 0.01 lot, long+short. Charges/swap NOT
  calculated (user rule). Ruin stop: realized equity < $20 => no new trades.
- Fresh start: only entry dates >= 2026-12-14 (Mon) count. Deterministic
  replay over canonical M15 + own refresh bars in ./data/.

Usage:
  python3 intraday_shadow.py --refresh   # fetch complete M15 days, then update
  python3 intraday_shadow.py             # update from data on disk
  python3 intraday_shadow.py --verify    # reproduce Track B OOS numbers
Demo/paper only. Nothing proven, no profit guaranteed.
"""
import gzip, json, math, os, struct, sys, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/hatch/workspace/trading-platform/research")
from engine import load_canonical  # noqa: E402

SYMS = ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD", "XAUUSD"]
PIP = {"EURUSD": 1e-4, "GBPUSD": 1e-4, "AUDUSD": 1e-4, "USDCAD": 1e-4,
       "USDJPY": 1e-2, "XAUUSD": 1.0}
LIQ = {s: k for k, s in enumerate(
    ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "XAUUSD"])}
START = pd.Timestamp("2026-12-14")   # first eligible entry date (Mon)
CAPITAL = 100.0


def pnl_dollars(sym, entry, exit_px, d):
    if sym in ("USDJPY", "USDCAD"):
        return 1000.0 * (exit_px - entry) * d / exit_px
    if sym == "XAUUSD":
        return 1.0 * (exit_px - entry) * d
    return 1000.0 * (exit_px - entry) * d


def load(sym):
    df = load_canonical(sym, "M15")
    own = os.path.join(HERE, "data", f"{sym}_M15_shadow_refresh.csv")
    if os.path.exists(own):
        r = pd.read_csv(own, parse_dates=["datetime_utc"])
        df = pd.concat([df, r], ignore_index=True)
    df = (df.sort_values("datetime_utc", kind="stable")
            .drop_duplicates("datetime_utc", keep="last")
            .reset_index(drop=True))
    return df[["datetime_utc", "open", "high", "low", "close", "volume"]]


class Series:
    def __init__(self, sym, df):
        self.sym = sym
        self.df = df
        dt = pd.to_datetime(df.datetime_utc)
        self.t = dt
        self.o, self.h, self.l, self.c = (
            df[x].values.astype(float) for x in ("open", "high", "low", "close"))
        self.n = len(df)
        self.hour = dt.dt.hour.values
        self.wd = dt.dt.weekday.values
        self.day = dt.dt.normalize()
        pc = np.roll(self.c, 1); pc[0] = self.c[0]
        tr = np.maximum(self.h - self.l,
                        np.maximum(np.abs(self.h - pc), np.abs(self.l - pc)))
        self.atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values
        self.eod = {}
        for i in np.where(self.hour < 21)[0]:
            self.eod[self.day.iloc[i]] = int(i)


def signals(s):
    """or_london: range 07-08 UTC, breakout close 08-16, +0.05 ATR buffer."""
    sub = pd.DataFrame({"day": s.day, "h": s.h, "l": s.l, "hour": s.hour})
    agg = sub[(sub.hour >= 7) & (sub.hour < 8)].groupby("day").agg(
        hi=("h", "max"), lo=("l", "min"))
    hi = s.day.map(agg.hi).values
    lo = s.day.map(agg.lo).values
    out, seen = [], set()
    idx = np.where((s.hour >= 8) & (s.hour < 16) & (s.wd < 5)
                   & np.isfinite(hi))[0]
    for i in idx:
        if i == 0 or i >= s.n - 1:
            continue
        a = s.atr[i]
        d = 0
        if s.c[i] > hi[i] + 0.05 * a and s.c[i - 1] <= hi[i] + 0.05 * s.atr[i - 1]:
            d = 1
        elif s.c[i] < lo[i] - 0.05 * a and s.c[i - 1] >= lo[i] - 0.05 * s.atr[i - 1]:
            d = -1
        if d and (s.day.iloc[i], d) not in seen:
            seen.add((s.day.iloc[i], d))
            out.append((int(i), d))
    return out


def raw_trades(s, sigs, window):
    """One position/symbol sequential simulation, exactly as Track B."""
    w0, w1 = window
    trades, busy = [], -1
    for i, d in sigs:
        e = i + 1
        if e >= s.n or e <= busy:
            continue
        if not (w0 <= s.t.iloc[e] < w1):
            continue
        entry = s.o[e]
        dist = 3.0 if s.sym == "XAUUSD" else 30 * PIP[s.sym]
        sl, tp = entry - d * dist, entry + d * 3 * dist
        last = s.eod.get(s.day.iloc[e], e)
        if last < e:
            continue
        o, h, l = s.o[e:last + 1], s.h[e:last + 1], s.l[e:last + 1]
        if d == 1:
            gap_sl, gap_tp, hit_sl, hit_tp = o <= sl, o >= tp, l <= sl, h >= tp
        else:
            gap_sl, gap_tp, hit_sl, hit_tp = o >= sl, o <= tp, h >= sl, l <= tp
        ev = gap_sl | gap_tp | hit_sl | hit_tp
        if ev.any():
            j = int(np.argmax(ev)); jj = e + j
            if gap_sl[j]:
                px, reason = o[j], "gap_sl"
            elif gap_tp[j]:
                px, reason = o[j], "gap_tp"
            elif hit_sl[j]:
                px, reason = sl, "sl"
            else:
                px, reason = tp, "tp"
        else:
            jj, px, reason = last, s.c[last], "eod21"
        busy = jj
        trades.append(dict(
            symbol=s.sym, direction="LONG" if d == 1 else "SHORT",
            signal_time=str(s.t.iloc[i]), entry_time=str(s.t.iloc[e]),
            exit_time=str(s.t.iloc[jj]), entry=float(entry), sl=float(sl),
            tp=float(tp), exit=float(px), reason=reason,
            pnl_usd=float(pnl_dollars(s.sym, entry, px, d)),
            risk_usd=float(abs(pnl_dollars(s.sym, entry, sl, d)))))
    return trades


def combined(window):
    """First signal/day across symbols, liquidity tie-break, ruin stop."""
    all_t = []
    for sym in SYMS:
        s = Series(sym, load(sym))
        all_t += raw_trades(s, signals(s), window)
    all_t.sort(key=lambda t: (t["entry_time"], LIQ[t["symbol"]]))
    taken, equity, seen_days, ruin = [], CAPITAL, set(), False
    for t in all_t:
        day = t["entry_time"][:10]
        if day in seen_days:
            continue
        if equity < 20.0:
            ruin = True
            break
        seen_days.add(day)
        t = dict(t, equity_before=round(equity, 2))
        equity += t["pnl_usd"]
        t["equity_after"] = round(equity, 2)
        taken.append(t)
    return taken, equity, ruin


def verify():
    """Reproduce Track B OOS: 1543 trades, +$340.84, win 43.88%."""
    taken, equity, _ = combined(
        (pd.Timestamp("2021-01-01"), pd.Timestamp("2026-12-11")))
    pnl = sum(t["pnl_usd"] for t in taken)
    win = 100 * np.mean([t["pnl_usd"] > 0 for t in taken]) if taken else 0
    print(f"verify OOS 2021-01-01..2026-12-10: trades={len(taken)} "
          f"pnl=${pnl:.2f} win={win:.2f}% final=${equity:.2f}")
    print("expected (Track B):            trades=1543 pnl=$340.84 "
          "win=43.88% final=$440.84")


def refresh():
    """Fetch complete M15 days (date < today UTC) from ForexSB/Dukascopy.

    Same route as paper_tracker refresh. Overlap bars must reproduce
    existing OHLC exactly or nothing is written. HTTP 429 = hard stop.
    """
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
            have = load(sym).set_index("datetime_utc")
            cutoff = have.index.max()
            raw = gzip.decompress(get(
                "https://data.forexsb.com/datafeed/data/dukascopy/"
                f"{sym}15.lb.gz"))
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
            print(f"{sym}: {len(rows)} new complete M15 bars "
                  f"(cutoff was {cutoff})")
    except urllib.error.HTTPError as e:
        print(f"refresh stopped: HTTP {e.code} (no files written)")
        return False
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    for sym, rows in new_rows.items():
        if not rows:
            continue
        path = os.path.join(HERE, "data", f"{sym}_M15_shadow_refresh.csv")
        df = pd.DataFrame(rows)
        if os.path.exists(path):
            df = pd.concat([pd.read_csv(path, parse_dates=["datetime_utc"]),
                            df], ignore_index=True)
        df = (df.sort_values("datetime_utc", kind="stable")
                .drop_duplicates("datetime_utc", keep="last"))
        df.to_csv(path, index=False)
    return True


def update():
    taken, equity, ruin = combined((START, pd.Timestamp("2100-01-01")))
    cols = ["symbol", "direction", "signal_time", "entry_time", "exit_time",
            "entry", "sl", "tp", "exit", "reason", "pnl_usd", "risk_usd",
            "equity_before", "equity_after"]
    pd.DataFrame(taken, columns=cols).to_csv(
        os.path.join(HERE, "trades.csv"), index=False)
    wins = sum(1 for t in taken if t["pnl_usd"] > 0)
    state = dict(
        strategy="or_london_m15_fix30_rr3 combined_first1_liq",
        start=str(START.date()), capital_start=CAPITAL,
        equity=round(equity, 2), n_trades=len(taken), wins=wins,
        win_pct=round(100 * wins / len(taken), 1) if taken else None,
        total_pnl_usd=round(equity - CAPITAL, 2), ruin_stop=ruin,
        last_trade=taken[-1] if taken else None,
        judge="30-50 closed trades; expectancy and $/week, demo/paper only")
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
