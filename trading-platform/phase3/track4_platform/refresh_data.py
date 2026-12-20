#!/usr/bin/env python3
"""Phase 3 Track 4 data refresh 2026-12-13 (Sun IST / 08:xx UTC).

Same public routes/conventions as 2026-12-10 refresh + crypto sub-bars:
- Forex + XAUUSD spot: ForexSB/Dukascopy native M1/M5/M15/M30
  (https://data.forexsb.com/datafeed/data/dukascopy/{SYM}{PERIOD}.lb.gz,
  header X-Client: data-app). H1/H4 aggregated from M30 UTC buckets,
  D1 from H1 UTC day (Sunday-evening stub kept, no Saturday),
  W1 = W-FRI from D1. Cutoff: bars opening before 2026-12-12 00:00 UTC
  (last complete session Fri 2026-12-11; weekend closed).
- Crypto BTC/ETH/SOL USDT spot: Binance public archive daily klines
  2026-12-09..12 (Dec 9 fetched only for overlap validation; saved gap
  starts Dec 10). 1d/1h/15m/5m/1m native; H4 from H1; W1 W-FRI from D1.
  Cutoff: complete UTC day Sat 2026-12-12.
- Saved: data/{SYM}_{TF}_refresh_2026-12-13.csv gap files (chart TFs
  W1/D1/H4/H1/M15 for all 9 symbols + M30/M5/M1 sub-bars for forex/gold
  + M5/M1 for crypto). Forex chart/sub-bar slices start at the previous
  canonical last timestamp inclusive (merge dedupe keep-last, same as
  2026-12-10 convention); overlap vs previous canonical is validated
  exact before writing and reported in refresh_overlap.json.
- HTTP 429 = hard stop, no retry. No API keys/login. XAUUSD spot only.
Prices never altered; only complete bars kept.
"""
import gzip
import io
import json
import math
import os
import struct
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

TP = "/home/hatch/workspace/trading-platform"
DATA = f"{TP}/data"
OUTDIR = f"{TP}/phase3/track4_platform"
sys.path.insert(0, TP)
from validate_data import load_canonical  # noqa: E402  (pre-refresh canonical)

FX = ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD", "XAUUSD"]
CRYPTO = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
EPOCH = datetime(2000, 1, 1, tzinfo=timezone.utc)
FX_CUTOFF = pd.Timestamp("2026-12-12 00:00:00")   # keep open < this
CR_CUTOFF = pd.Timestamp("2026-12-13 00:00:00")   # keep open < this
HEADERS = {"X-Client": "data-app", "User-Agent": "Mozilla/5.0"}


class RateLimited(Exception):
    pass


def fetch(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            if r.status == 429:
                raise RateLimited(url)
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise RateLimited(url)
        raise


# ---------- ForexSB ----------
def forexsb_info():
    raw = fetch("https://data.forexsb.com/datafeed/info/dukascopy.json.gz", HEADERS)
    data = json.loads(gzip.decompress(raw).decode("utf-8"))
    return {s: dict(priceScale=int(data[s]["priceScale"]),
                    volumeScale=int(data[s].get("volumeScale", 1)),
                    digits=int(data[s].get("digits", 5))) for s in FX}


def parse_lb(raw, price_scale, volume_scale):
    n = len(raw)
    if n % 28 == 0 and n % 24 != 0:
        rec = 28
    elif n % 24 == 0 and n % 28 != 0:
        rec = 24
    elif n % 28 == 0 and n % 24 == 0:
        t28 = [struct.unpack_from("<i", raw, i * 28)[0] for i in range(min(n // 28, 1000))]
        rec = 28 if all(b > a for a, b in zip(t28, t28[1:])) else 24
    else:
        raise ValueError(f"lb size {n} not divisible by 24/28")
    fmt = "<7i" if rec == 28 else "<6i"
    rows = []
    for vals in struct.iter_unpack(fmt, raw):
        t_min, o, h, l, c, vol = vals[:6]
        dt = EPOCH + timedelta(minutes=t_min)
        rows.append((dt.replace(tzinfo=None), o / price_scale, h / price_scale,
                     l / price_scale, c / price_scale,
                     math.ceil(vol / volume_scale) if vol else 1))
    df = pd.DataFrame(rows, columns=["datetime_utc", "open", "high", "low", "close", "volume"])
    assert df.datetime_utc.is_monotonic_increasing and not df.datetime_utc.duplicated().any()
    return df


def agg(df, rule):
    g = df.set_index("datetime_utc").resample(rule).agg(
        open=("open", "first"), high=("high", "max"), low=("low", "min"),
        close=("close", "last"), volume=("volume", "sum")).dropna().reset_index()
    return g


def w1_from_d1(d1):
    g = (d1.set_index("datetime_utc")
         .resample("W-FRI", label="right", closed="right")
         .agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
              close=("close", "last"), volume=("volume", "sum"))
         .dropna().reset_index())
    return g


# ---------- Binance ----------
def binance_daily(sym, interval, day):
    """day: 'YYYY-MM-DD'. Cached in data/binance_raw (existing convention)."""
    name = f"{sym}-{interval}-{day}.zip"
    path = os.path.join(DATA, "binance_raw", sym, interval, name)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        raw = open(path, "rb").read()
        how = "cached"
    else:
        url = f"https://data.binance.vision/data/spot/daily/klines/{sym}/{interval}/{name}"
        raw = fetch(url)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".part", "wb") as f:
            f.write(raw)
        os.replace(path + ".part", path)
        how = f"downloaded {len(raw)}B"
    z = zipfile.ZipFile(io.BytesIO(raw))
    df = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), header=None,
                     usecols=[0, 1, 2, 3, 4, 5],
                     names=["ts", "open", "high", "low", "close", "volume"],
                     dtype={"ts": str})
    df = df[pd.to_numeric(df.ts, errors="coerce").notna()].copy()
    ts = df.ts.astype(np.int64)
    ts = np.where(ts > 10**15, ts // 1000, ts)
    df["datetime_utc"] = pd.to_datetime(ts, unit="ms")
    for c in ["open", "high", "low", "close", "volume"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df[["datetime_utc", "open", "high", "low", "close", "volume"]], how


# ---------- overlap validation ----------
def overlap_check(new, old, label, report):
    m = new.merge(old, on="datetime_utc", suffixes=("_new", "_old"))
    if len(m) == 0:
        report[label] = dict(compared=0, exact=0, mismatch=0)
        print(f"OVERLAP {label}: 0 compared")
        return
    exact = ((m.open_new == m.open_old) & (m.high_new == m.high_old) &
             (m.low_new == m.low_old) & (m.close_new == m.close_old))
    vol_exact = (m.volume_new == m.volume_old)
    bad = m[~exact]
    report[label] = dict(compared=int(len(m)), exact=int(exact.sum()),
                         mismatch=int((~exact).sum()),
                         volume_exact=int(vol_exact.sum()),
                         first=str(m.datetime_utc.iloc[0]),
                         last=str(m.datetime_utc.iloc[-1]),
                         mismatch_examples=[
                             dict(ts=str(r.datetime_utc),
                                  new=[r.open_new, r.high_new, r.low_new, r.close_new],
                                  old=[r.open_old, r.high_old, r.low_old, r.close_old])
                             for r in bad.head(5).itertuples()])
    print(f"OVERLAP {label}: {int(exact.sum())}/{len(m)} exact OHLC, "
          f"volume exact {int(vol_exact.sum())}/{len(m)}, "
          f"{m.datetime_utc.iloc[0]}..{m.datetime_utc.iloc[-1]}")


def save(df, sym, tf, saved):
    path = f"{DATA}/{sym}_{tf}_refresh_2026-12-13.csv"
    df.to_csv(path, index=False, date_format="%Y-%m-%d %H:%M:%S")
    saved.append(dict(symbol=sym, tf=tf, rows=len(df),
                      first=str(df.datetime_utc.iloc[0]),
                      last=str(df.datetime_utc.iloc[-1]), file=os.path.basename(path)))
    print(f"SAVED {os.path.basename(path)}: {len(df)} rows "
          f"{df.datetime_utc.iloc[0]} -> {df.datetime_utc.iloc[-1]}")


def main():
    report, saved, source_tails = {}, [], {}
    # ---- forex/gold ----
    info = forexsb_info()
    print("forexsb info:", info)
    for sym in FX:
        native = {}
        for period, tf in [(1, "M1"), (5, "M5"), (15, "M15"), (30, "M30")]:
            raw = gzip.decompress(fetch(
                f"https://data.forexsb.com/datafeed/data/dukascopy/{sym}{period}.lb.gz",
                HEADERS))
            df = parse_lb(raw, info[sym]["priceScale"], info[sym]["volumeScale"])
            source_tails[f"{sym}_{tf}"] = str(df.datetime_utc.iloc[-1])
            print(f"FETCH {sym} {tf}: {len(df)} bars {df.datetime_utc.iloc[0]} -> {df.datetime_utc.iloc[-1]}")
            native[tf] = df[df.datetime_utc < FX_CUTOFF].reset_index(drop=True)
            time.sleep(0.3)
        h1 = agg(native["M30"], "1h")
        series = {"M1": native["M1"], "M5": native["M5"], "M15": native["M15"],
                  "M30": native["M30"], "H1": h1, "H4": agg(native["M30"], "4h"),
                  "D1": agg(h1, "1D")}
        # W1 from old canonical D1 tail + new D1 (week needs Sun stub etc.)
        old_d1, _, _ = load_canonical(sym, "D1")
        d1_all = (pd.concat([old_d1[["datetime_utc", "open", "high", "low", "close", "volume"]],
                             series["D1"]], ignore_index=True)
                  .sort_values("datetime_utc", kind="stable")
                  .drop_duplicates("datetime_utc", keep="last"))
        series["W1"] = w1_from_d1(d1_all)
        for tf in ["W1", "D1", "H4", "H1", "M15"]:
            old, _, _ = load_canonical(sym, tf)
            recent_old = old[old.datetime_utc >= "2026-11-01"]
            overlap_check(series[tf], recent_old, f"{sym}_{tf}", report)
            if tf == "W1":
                gap = series[tf][series[tf].datetime_utc > old.datetime_utc.iloc[-1]]
            else:
                gap = series[tf][series[tf].datetime_utc >= old.datetime_utc.iloc[-1]]
            save(gap.reset_index(drop=True), sym, tf, saved)
        # sub-bars M30/M5/M1: old series on disk (server paths)
        for tf in ["M30", "M5", "M1"]:
            if sym == "XAUUSD":
                old_path = f"/home/hatch/workspace/forex-gold/spot-max/XAUUSD_{tf}_merged.csv"
            else:
                old_path = f"/home/hatch/workspace/forex-gold/forexsb/{sym}_{tf}.csv"
            old = pd.read_csv(old_path, parse_dates=["datetime_utc"])
            recent_old = old[old.datetime_utc >= old.datetime_utc.iloc[-1] - pd.Timedelta(days=7)]
            overlap_check(series[tf], recent_old, f"{sym}_{tf}_subbar", report)
            gap = series[tf][series[tf].datetime_utc >= old.datetime_utc.iloc[-1]]
            save(gap.reset_index(drop=True), sym, tf, saved)

    # ---- crypto ----
    for sym in CRYPTO:
        short = sym.replace("USDT", "")
        fetched = {}
        for interval, tf in [("1d", "D1"), ("1h", "H1"), ("15m", "M15"),
                             ("5m", "M5"), ("1m", "M1")]:
            parts = []
            for day in ["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-12"]:
                df, how = binance_daily(sym, interval, day)
                print(f"FETCH {sym} {interval} {day}: {len(df)} bars ({how})")
                parts.append(df)
                time.sleep(0.2)
            all_df = (pd.concat(parts, ignore_index=True)
                      .sort_values("datetime_utc", kind="stable")
                      .drop_duplicates("datetime_utc", keep="last"))
            fetched[tf] = all_df[all_df.datetime_utc < CR_CUTOFF].reset_index(drop=True)
            source_tails[f"{sym}_{tf}"] = str(fetched[tf].datetime_utc.iloc[-1])
        series = dict(fetched)
        series["H4"] = agg(fetched["H1"], "4h")
        old_d1, _, _ = load_canonical(short, "D1")
        d1_all = (pd.concat([old_d1[["datetime_utc", "open", "high", "low", "close", "volume"]],
                             fetched["D1"]], ignore_index=True)
                  .sort_values("datetime_utc", kind="stable")
                  .drop_duplicates("datetime_utc", keep="last"))
        # W1 only complete weeks: label <= Fri 2026-12-11
        series["W1"] = w1_from_d1(d1_all)
        series["W1"] = series["W1"][series["W1"].datetime_utc <= "2026-12-11"]
        for tf in ["W1", "D1", "H4", "H1", "M15"]:
            old, _, _ = load_canonical(short, tf)
            overlap_check(series[tf], old[old.datetime_utc >= "2026-12-01"],
                          f"{sym}_{tf}", report)
            gap = series[tf][series[tf].datetime_utc > old.datetime_utc.iloc[-1]]
            save(gap.reset_index(drop=True), sym, tf, saved)
        for tf in ["M5", "M1"]:
            old = pd.read_csv(f"{DATA}/{sym}_{tf}.csv", parse_dates=["datetime_utc"],
                              usecols=["datetime_utc", "open", "high", "low", "close", "volume"])
            # only tail needed for overlap; full read is ~1M rows, fine
            recent_old = old[old.datetime_utc >= "2026-12-09"]
            overlap_check(series[tf], recent_old, f"{sym}_{tf}_subbar", report)
            gap = series[tf][series[tf].datetime_utc > old.datetime_utc.iloc[-1]]
            save(gap.reset_index(drop=True), sym, tf, saved)

    with open(f"{OUTDIR}/refresh_overlap.json", "w") as f:
        json.dump(dict(source_tails=source_tails, overlap=report, saved=saved), f, indent=1)
    print("DONE", len(saved), "files")


if __name__ == "__main__":
    try:
        main()
    except RateLimited as e:
        print(f"HTTP 429 hard stop: {e}", file=sys.stderr)
        sys.exit(2)
