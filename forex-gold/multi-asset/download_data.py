#!/usr/bin/env python3
"""Download/build multi-asset spot data: 7 forex majors + 7 crypto majors.
Gold XAUUSD is reused from ../spot-max (not copied/downloaded here).

Forex: ForexSB/Dukascopy M15+M30 (UTC) -> H1/H4 aggregated from M30,
union-merged with existing ../forexsb files for top-5 (earliest start kept,
fresh wins on duplicate timestamps). Daily long history: Kaggle
stefansiegler/forex-daily-1980-2023 MT5 D1 (raw_kaggle/stefan.zip, already
downloaded) spliced with ForexSB H1-aggregated D1 after Kaggle end
(2023-01-10). Early flat-OHLC fixing era (USDJPY/USDCHF pre-1988) trimmed:
series starts when trailing-250d flat-bar share first falls below 10%.
Weekly W-FRI aggregated from D1_long, incomplete final week dropped.

Crypto: Binance spot archive data.binance.vision monthly klines
(1d/1h/15m, USDT pairs) from listing month to 2026-11, plus 2026-12-01
daily-archive files (latest complete day; 2 Dec partial skipped).
H4 aggregated from H1 (UTC buckets), W1 W-FRI from D1.
api.binance.com returns HTTP 451 from this VM, hence the archive.

Output: data/{SYMBOL}_{TF}.csv, columns datetime_utc,open,high,low,close,volume.
Existing ../forexsb and ../spot-max files are never overwritten.
"""
import csv, gzip, io, json, math, os, struct, sys, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
FOREXSB_OLD = os.path.join(BASE, "..", "forexsb")
os.makedirs(DATA, exist_ok=True)

FOREX = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "AUDUSD", "USDCAD", "NZDUSD"]
CRYPTO = {  # symbol -> first monthly archive (listing month)
    "BTCUSDT": "2017-08", "ETHUSDT": "2017-08", "BNBUSDT": "2017-11",
    "XRPUSDT": "2018-05", "ADAUSDT": "2018-04", "DOGEUSDT": "2019-07",
    "SOLUSDT": "2020-08",
}
EPOCH = datetime(2000, 1, 1, tzinfo=timezone.utc)
HEADERS = {"X-Client": "data-app", "User-Agent": "Mozilla/5.0"}


def fetch(url, headers=None, retries=2):
    last = None
    for _ in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            last = e
    raise RuntimeError(f"fetch failed {url}: {last}")


def save(df, name):
    df = df.sort_values("datetime_utc").drop_duplicates("datetime_utc", keep="last")
    df = df.reset_index(drop=True)
    df.to_csv(os.path.join(DATA, name), index=False,
              date_format="%Y-%m-%d %H:%M:%S")
    print(f"{name}: {len(df)} rows {df.datetime_utc.iloc[0]} -> "
          f"{df.datetime_utc.iloc[-1]} last close {df.close.iloc[-1]}")
    return df


def agg(df, rule):
    out = (df.set_index("datetime_utc").resample(rule)
             .agg(open=("open", "first"), high=("high", "max"),
                  low=("low", "min"), close=("close", "last"),
                  volume=("volume", "sum"))
             .dropna(subset=["close"]).reset_index())
    return out


def weekly(d1):
    w = agg(d1, "W-FRI")
    if len(w) and w.datetime_utc.iloc[-1] > d1.datetime_utc.iloc[-1]:
        w = w.iloc[:-1].reset_index(drop=True)
    return w


# ------------------------------------------------------------------ ForexSB
def forexsb_info(symbols):
    raw = fetch("https://data.forexsb.com/datafeed/info/dukascopy.json.gz", HEADERS)
    data = json.loads(gzip.decompress(raw).decode("utf-8"))
    return {s: (int(data[s]["priceScale"]), int(data[s].get("volumeScale", 1)))
            for s in symbols}


def parse_bars(raw, price_scale, volume_scale):
    n = len(raw)
    if n % 28 == 0 and n % 24 != 0:
        rec = 28
    elif n % 24 == 0 and n % 28 != 0:
        rec = 24
    elif n % 168 == 0:
        times28 = [struct.unpack_from("<i", raw, i * 28)[0]
                   for i in range(min(n // 28, 1000))]
        rec = 28 if all(b > a for a, b in zip(times28, times28[1:])) else 24
    else:
        raise ValueError(f"bad size {n}")
    fmt = "<7i" if rec == 28 else "<6i"
    rows = []
    for v in struct.iter_unpack(fmt, raw):
        rows.append((EPOCH + timedelta(minutes=v[0]), v[1] / price_scale,
                     v[2] / price_scale, v[3] / price_scale,
                     v[4] / price_scale,
                     math.ceil(v[5] / volume_scale) if v[5] else 1))
    df = pd.DataFrame(rows, columns=["datetime_utc", "open", "high", "low",
                                     "close", "volume"])
    df["datetime_utc"] = pd.to_datetime(df["datetime_utc"]).dt.tz_localize(None)
    if not df.datetime_utc.is_monotonic_increasing:
        raise ValueError("times not increasing")
    return df


def union_old(sym, tf, fresh):
    old_path = os.path.join(FOREXSB_OLD, f"{sym}_{tf}.csv")
    if os.path.exists(old_path):
        old = pd.read_csv(old_path, parse_dates=["datetime_utc"])
        return pd.concat([old, fresh], ignore_index=True)
    return fresh


def build_forex():
    info = forexsb_info(FOREX)
    stefan = zipfile.ZipFile(os.path.join(DATA, "raw_kaggle", "stefan.zip"))
    stefan_paths = {
        "EURUSD": "Forex_D1/Major/EURUSD.csv", "GBPUSD": "Forex_D1/Major/GBPUSD.csv",
        "USDJPY": "Forex_D1/Major/USDJPY.csv", "USDCHF": "Forex_D1/Major/USDCHF.csv",
        "AUDUSD": "Forex_D1/Minor/AUDUSD.csv", "USDCAD": "Forex_D1/Major/USDCAD.csv",
        "NZDUSD": "Forex_D1/Minor/NZDUSD.csv"}
    for sym in FOREX:
        ps, vs = info[sym]
        frames = {}
        for minutes, label in [(15, "M15"), (30, "M30")]:
            raw = gzip.decompress(fetch(
                f"https://data.forexsb.com/datafeed/data/dukascopy/{sym}{minutes}.lb.gz",
                HEADERS))
            frames[label] = parse_bars(raw, ps, vs)
        h1 = agg(frames["M30"], "1h")
        h4 = agg(frames["M30"], "4h")
        save(union_old(sym, "M15", frames["M15"]), f"{sym}_M15.csv")
        h1 = save(union_old(sym, "H1", h1), f"{sym}_H1.csv")
        save(union_old(sym, "H4", h4), f"{sym}_H4.csv")
        d1_fsb = agg(h1, "1D")
        # Kaggle long daily, trim flat-fixing era, splice ForexSB after its end
        kg = pd.read_csv(io.BytesIO(stefan.read(stefan_paths[sym])),
                         parse_dates=["time"])
        kg = kg.rename(columns={"time": "datetime_utc", "tick_volume": "volume"})
        kg = kg[["datetime_utc", "open", "high", "low", "close", "volume"]]
        flat_share = (kg.high == kg.low).rolling(250).mean()
        ok = kg.loc[flat_share < 0.10, "datetime_utc"]
        if len(ok):
            kg = kg[kg.datetime_utc >= ok.iloc[0]]
        splice_after = kg.datetime_utc.max()
        d1 = pd.concat([kg, d1_fsb[d1_fsb.datetime_utc > splice_after]],
                       ignore_index=True)
        # cross-check overlap closes
        ov = kg.merge(d1_fsb, on="datetime_utc", suffixes=("_kg", "_fsb"))
        if len(ov):
            diff = (ov.close_kg / ov.close_fsb - 1) * 100
            print(f"  {sym} D1 cross-check Kaggle vs ForexSB: {len(ov)} days, "
                  f"median diff {diff.median():+.3f}%, mean|diff| {diff.abs().mean():.3f}%")
        d1 = save(d1, f"{sym}_D1.csv")
        save(weekly(d1), f"{sym}_W1.csv")


# ------------------------------------------------------------------- crypto
def months(start, end="2026-11"):
    y, m = map(int, start.split("-"))
    out = []
    while f"{y:04d}-{m:02d}" <= end:
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return out


def parse_kline_zip(raw):
    z = zipfile.ZipFile(io.BytesIO(raw))
    name = z.namelist()[0]
    df = pd.read_csv(io.BytesIO(z.read(name)), header=None,
                     usecols=[0, 1, 2, 3, 4, 5],
                     names=["ts", "open", "high", "low", "close", "volume"],
                     dtype={"ts": str})
    df = df[pd.to_numeric(df.ts, errors="coerce").notna()].copy()
    ts = df.ts.astype(np.int64)
    # Binance archives switched some timestamps to microseconds in 2025
    ts = np.where(ts > 10**15, ts // 1000, ts)
    df["datetime_utc"] = pd.to_datetime(ts, unit="ms")
    for c in ["open", "high", "low", "close", "volume"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df[["datetime_utc", "open", "high", "low", "close", "volume"]].dropna()


def crypto_file(args):
    sym, interval, period = args
    if len(period) == 7:
        url = (f"https://data.binance.vision/data/spot/monthly/klines/"
               f"{sym}/{interval}/{sym}-{interval}-{period}.zip")
    else:
        url = (f"https://data.binance.vision/data/spot/daily/klines/"
               f"{sym}/{interval}/{sym}-{interval}-{period}.zip")
    try:
        return parse_kline_zip(fetch(url, retries=1))
    except Exception as e:  # noqa: BLE001 - missing month = pre-listing
        print(f"  skip {sym} {interval} {period}: {e}", file=sys.stderr)
        return None


def build_crypto():
    for sym, start in CRYPTO.items():
        jobs = [(sym, iv, mo) for iv in ["1d", "1h", "15m"]
                for mo in months(start)]
        jobs += [(sym, iv, "2026-12-01") for iv in ["1d", "1h", "15m"]]
        with ThreadPoolExecutor(max_workers=16) as ex:
            parts = list(ex.map(crypto_file, jobs))
        by_iv = {"1d": [], "1h": [], "15m": []}
        for (s, iv, mo), df in zip(jobs, parts):
            if df is not None and len(df):
                by_iv[iv].append(df)
        d1 = save(pd.concat(by_iv["1d"], ignore_index=True), f"{sym}_D1.csv")
        h1 = save(pd.concat(by_iv["1h"], ignore_index=True), f"{sym}_H1.csv")
        save(pd.concat(by_iv["15m"], ignore_index=True), f"{sym}_M15.csv")
        save(agg(h1, "4h"), f"{sym}_H4.csv")
        save(weekly(d1), f"{sym}_W1.csv")


if __name__ == "__main__":
    build_forex()
    build_crypto()
    print("done")
