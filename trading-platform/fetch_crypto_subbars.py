#!/usr/bin/env python3
"""Fetch Binance spot M5 (full history) + M1 (recent window) sub-bars for
BTCUSDT/ETHUSDT/SOLUSDT from the public archive (data.binance.vision),
matching the canonical M15 source/pair conventions (USDT spot, UTC,
bar-open, columns datetime_utc,open,high,low,close,volume).

Why: crypto M15 live-forming replay needs M1/M5 sub-bars; none were on
disk, so crypto M15 replay stepped bar-by-bar. M5 = listing month ->
2026-11 monthly archives + 2026-12-01..09 daily archives (canonical M15
ends 2026-12-09 23:45 UTC, so M5 through 2026-12-09 23:55 completes the
last canonical bucket; no bars past the canonical cutoff are kept).
M1 = recent window only, 2026-06 -> 2026-11 monthly + 2026-12-01..09
daily (server-only finer forming, like forex/gold M1; standalone embeds
M5 only, same as forex/gold).

Raw zips are cached under data/binance_raw/ (resume-safe: existing
non-empty zips are not re-downloaded). HTTP 429 = hard stop, no retry.
Prices are never altered; rows are only parsed, sorted, deduped
keep-last on duplicate timestamps (count reported).
api.binance.com returns HTTP 451 from this VM, hence the archive.
"""
import io
import os
import sys
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta

import numpy as np
import pandas as pd

TP = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(TP, "data", "binance_raw")
OUT = os.path.join(TP, "data")
BASE = "https://data.binance.vision/data/spot"
LISTING = {"BTCUSDT": "2017-08", "ETHUSDT": "2017-08", "SOLUSDT": "2020-08"}
M5_MONTHS_END = "2026-11"
M1_MONTHS = ("2026-06", "2026-11")
DAILY = [date(2026, 12, 1) + timedelta(days=i) for i in range(9)]  # ..12-09
CUTOFF = pd.Timestamp("2026-12-09 23:59:59")  # canonical M15 last bucket end


def months(start, end):
    y, m = map(int, start.split("-"))
    out = []
    while f"{y:04d}-{m:02d}" <= end:
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return out


def jobs():
    """(symbol, interval, kind, period, url, cache_path)"""
    out = []
    for sym, listing in LISTING.items():
        for interval, mons in [("5m", months(listing, M5_MONTHS_END)),
                               ("1m", months(*M1_MONTHS))]:
            for mon in mons:
                name = f"{sym}-{interval}-{mon}.zip"
                out.append((sym, interval, "monthly", mon,
                            f"{BASE}/monthly/klines/{sym}/{interval}/{name}",
                            os.path.join(RAW, sym, interval, name)))
            for d in DAILY:
                name = f"{sym}-{interval}-{d.isoformat()}.zip"
                out.append((sym, interval, "daily", d.isoformat(),
                            f"{BASE}/daily/klines/{sym}/{interval}/{name}",
                            os.path.join(RAW, sym, interval, name)))
    return out


class RateLimited(Exception):
    pass


def fetch(job):
    sym, interval, kind, period, url, path = job
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return job, "cached"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=120) as r:
                raw = r.read()
            tmp = path + ".part"
            with open(tmp, "wb") as f:
                f.write(raw)
            os.replace(tmp, path)
            return job, f"downloaded {len(raw)}B"
        except urllib.error.HTTPError as e:
            if e.code == 429:
                raise RateLimited(f"HTTP 429 on {url} — hard stop")
            last = e
            if e.code in (403, 404, 451):
                raise RuntimeError(f"HTTP {e.code} on {url}")
        except Exception as e:  # noqa: BLE001 - transient network
            last = e
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"fetch failed {url}: {last}")


def parse_kline_zip(path):
    """Same parsing as multi-asset/download_data.py parse_kline_zip."""
    z = zipfile.ZipFile(path)
    name = z.namelist()[0]
    df = pd.read_csv(io.BytesIO(z.read(name)), header=None,
                     usecols=[0, 1, 2, 3, 4, 5],
                     names=["ts", "open", "high", "low", "close", "volume"],
                     dtype={"ts": str})
    df = df[pd.to_numeric(df.ts, errors="coerce").notna()].copy()
    ts = df.ts.astype(np.int64)
    ts = np.where(ts > 10**15, ts // 1000, ts)  # 2025+ archives: microseconds
    df["datetime_utc"] = pd.to_datetime(ts, unit="ms")
    for c in ["open", "high", "low", "close", "volume"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df[["datetime_utc", "open", "high", "low", "close", "volume"]]


def main():
    all_jobs = jobs()
    print(f"{len(all_jobs)} archive files "
          f"(M5 full + M1 {M1_MONTHS[0]}..{M1_MONTHS[1]} + daily to 2026-12-09)")
    done = cached = 0
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(fetch, j): j for j in all_jobs}
        for fut in as_completed(futs):
            try:
                job, how = fut.result()
            except RateLimited as e:
                print(e, file=sys.stderr)
                ex.shutdown(wait=False, cancel_futures=True)
                sys.exit(2)
            done += 1
            cached += how == "cached"
            if done % 50 == 0 or done == len(all_jobs):
                print(f"  {done}/{len(all_jobs)} ({cached} cached)")
    for sym in LISTING:
        for interval, tf in [("5m", "M5"), ("1m", "M1")]:
            paths = sorted(p for (s, i, _k, _p, _u, p) in all_jobs
                           if s == sym and i == interval)
            df = pd.concat([parse_kline_zip(p) for p in paths],
                           ignore_index=True)
            raw_rows = len(df)
            df = df.sort_values("datetime_utc", kind="stable")
            dup = int(df.duplicated("datetime_utc").sum())
            df = df.drop_duplicates("datetime_utc", keep="last")
            over = int((df.datetime_utc > CUTOFF).sum())
            df = df[df.datetime_utc <= CUTOFF].reset_index(drop=True)
            out = os.path.join(OUT, f"{sym}_{tf}.csv")
            df.to_csv(out, index=False, date_format="%Y-%m-%d %H:%M:%S")
            print(f"{sym} {tf}: {len(df)} rows {df.datetime_utc.iloc[0]} -> "
                  f"{df.datetime_utc.iloc[-1]} (raw {raw_rows}, dup {dup}, "
                  f"past-cutoff dropped {over}) -> {out} "
                  f"({os.path.getsize(out)} bytes)")


if __name__ == "__main__":
    main()
