#!/usr/bin/env python3
"""
Download intraday forex + gold bars from ForexSB / Dukascopy and convert to CSV.

Source:
  Info: https://data.forexsb.com/datafeed/info/dukascopy.json.gz
  Data: https://data.forexsb.com/datafeed/data/dukascopy/{SYMBOL}{PERIOD}.lb.gz
        PERIOD = numeric minutes (1, 5, 15, 30). Gzipped binary bars.
Binary format (from ForexSB app.js):
  Each bar is 24 bytes (no spread) or 28 bytes (with spread).
  Little-endian int32 fields:
    [time_min_since_2000-01-01_UTC, open, high, low, close, volume, (spread)]
  price = int / priceScale, volume = ceil(int / volumeScale) (0 -> 1).
  Spread-record check: file size % 28 == 0 AND times strictly increasing
  -> 28-byte format, otherwise 24-byte.
H1/H2/H4 have NO direct file: aggregated from M30 (H1=60m, H2=120m, H4=240m),
buckets aligned to UTC midnight. H2 is NOT a native ForexSB period — it is
custom-aggregated here.
Timezone: UTC throughout, no shift.

Symbols (volume order, top-5 majors + gold):
  EURUSD, USDJPY, GBPUSD, AUDUSD, USDCAD, XAUUSD (USDINR is NOT on ForexSB).
Output: ~/workspace/forex-gold/forexsb/{SYMBOL}_{PERIOD}.csv
  columns: datetime_utc,open,high,low,close,volume
  datetime format: YYYY-MM-DD HH:MM:SS (UTC)

Usage:
  python3 download_forexsb.py                # all symbols
  python3 download_forexsb.py AUDUSD USDCAD  # only the given symbols
Re-runnable: re-downloads and overwrites the forexsb/*.csv files only.
It does NOT touch the Yahoo daily files in ~/workspace/forex-gold/*.csv.
"""
import csv
import gzip
import io
import math
import os
import struct
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # spot-max/ (refresh copy; original forexsb/ files untouched)
INFO_URL = "https://data.forexsb.com/datafeed/info/dukascopy.json.gz"
DATA_URL = "https://data.forexsb.com/datafeed/data/dukascopy/{symbol}{period}.lb.gz"
HEADERS = {"X-Client": "data-app", "User-Agent": "Mozilla/5.0"}

SYMBOLS = ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD", "XAUUSD"]
NATIVE_PERIODS = {1: "M1", 5: "M5", 15: "M15", 30: "M30"}  # minutes -> label
AGG_PERIODS = {60: "H1", 120: "H2", 240: "H4"}              # aggregated from M30
EPOCH = datetime(2000, 1, 1, tzinfo=timezone.utc)


def fetch_bytes(url, retries=1):
    """GET url with ForexSB header; retry once on failure. Returns bytes."""
    last_err = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=120) as resp:
                if resp.status != 200:
                    raise RuntimeError(f"HTTP {resp.status}")
                return resp.read()
        except Exception as e:  # noqa: BLE001 - retry then report
            last_err = e
            print(f"  attempt {attempt + 1} failed for {url}: {e}", file=sys.stderr)
    raise RuntimeError(f"failed after {retries + 1} attempts: {url}: {last_err}")


def get_info(symbols):
    import json
    raw = fetch_bytes(INFO_URL)
    data = json.loads(gzip.decompress(raw).decode("utf-8"))
    info = {}
    for sym in symbols:
        entry = data[sym]
        info[sym] = {
            "priceScale": int(entry["priceScale"]),
            "volumeScale": int(entry.get("volumeScale", 1)),
            "digits": int(entry.get("digits", 5)),
        }
    return info


def parse_bars(raw, price_scale, volume_scale):
    """Parse gunzipped binary bars. Returns list of (datetime, o, h, l, c, vol)."""
    n = len(raw)
    rec_size = None
    if n % 28 == 0 and n % 24 != 0:
        rec_size = 28
    elif n % 24 == 0 and n % 28 != 0:
        rec_size = 24
    elif n % 28 == 0 and n % 24 == 0:
        # Ambiguous (divisible by 168): check 28-byte times strictly increasing.
        times28 = [struct.unpack_from("<i", raw, i * 28)[0]
                   for i in range(min(n // 28, 1000))]
        if all(b > a for a, b in zip(times28, times28[1:])):
            rec_size = 28
        else:
            rec_size = 24
    elif n % 24 == 0:
        rec_size = 24
    else:
        raise ValueError(f"file size {n} not divisible by 24 or 28")

    fmt = "<7i" if rec_size == 28 else "<6i"
    bars = []
    for vals in struct.iter_unpack(fmt, raw):
        t_min, o, h, l, c, vol = vals[0], vals[1], vals[2], vals[3], vals[4], vals[5]
        dt = EPOCH + timedelta(minutes=t_min)
        volume = math.ceil(vol / volume_scale) if vol else 1
        bars.append((dt, o / price_scale, h / price_scale,
                     l / price_scale, c / price_scale, volume))
    # Sanity: times should be strictly increasing in the chosen format.
    if not all(b[0] > a[0] for a, b in zip(bars, bars[1:])):
        raise ValueError(f"times not strictly increasing with rec_size={rec_size}")
    return bars


def aggregate(bars, agg_minutes):
    """Aggregate M30 bars into H1/H2/H4, buckets aligned to UTC midnight.
    Epoch 2000-01-01 is a UTC midnight, so floor(minutes/agg)*agg aligns."""
    buckets = {}
    order = []
    for dt, o, h, l, c, vol in bars:
        mins = int((dt - EPOCH).total_seconds() // 60)
        bucket_min = (mins // agg_minutes) * agg_minutes
        if bucket_min not in buckets:
            buckets[bucket_min] = [EPOCH + timedelta(minutes=bucket_min),
                                   o, h, l, c, vol]
            order.append(bucket_min)
        else:
            b = buckets[bucket_min]
            b[2] = max(b[2], h)
            b[3] = min(b[3], l)
            b[4] = c
            b[5] += vol
    return [tuple(buckets[m]) for m in sorted(order)]


def write_csv(path, bars, digits):
    fmt = f"%.{digits}f"
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["datetime_utc", "open", "high", "low", "close", "volume"])
        for dt, o, h, l, c, vol in bars:
            w.writerow([dt.strftime("%Y-%m-%d %H:%M:%S"),
                        fmt % o, fmt % h, fmt % l, fmt % c, vol])
    return len(bars)


def main(argv=None):
    requested = list(argv if argv is not None else sys.argv[1:])
    symbols = requested if requested else SYMBOLS
    unknown = [s for s in symbols if s not in SYMBOLS]
    if unknown:
        print(f"Unknown symbol(s): {unknown}. Known: {SYMBOLS}", file=sys.stderr)
        return 2
    os.makedirs(BASE_DIR, exist_ok=True)
    info = get_info(symbols)
    print("info OK:", {s: info[s] for s in symbols})
    summary = []
    failed = []
    for sym in symbols:
        digits = info[sym]["digits"]
        price_scale = info[sym]["priceScale"]
        volume_scale = info[sym]["volumeScale"]
        m30_bars = None
        for minutes, label in NATIVE_PERIODS.items():
            out = os.path.join(BASE_DIR, f"{sym}_{label}.csv")
            try:
                raw_gz = fetch_bytes(DATA_URL.format(symbol=sym, period=minutes))
                raw = gzip.decompress(raw_gz)
                bars = parse_bars(raw, price_scale, volume_scale)
                n = write_csv(out, bars, digits)
                print(f"{sym}_{label}: {n} rows, "
                      f"{bars[0][0]} -> {bars[-1][0]}, last close {bars[-1][4]}")
                summary.append((sym, label, n, bars[0][0], bars[-1][0], bars[-1][4]))
                if minutes == 30:
                    m30_bars = bars
            except Exception as e:  # noqa: BLE001 - record and continue
                print(f"FAILED {sym}_{label}: {e}", file=sys.stderr)
                failed.append((sym, label, str(e)))
        # Aggregated periods from M30
        if m30_bars:
            for minutes, label in AGG_PERIODS.items():
                out = os.path.join(BASE_DIR, f"{sym}_{label}.csv")
                try:
                    bars = aggregate(m30_bars, minutes)
                    n = write_csv(out, bars, digits)
                    print(f"{sym}_{label}: {n} rows (agg from M30), "
                          f"{bars[0][0]} -> {bars[-1][0]}, last close {bars[-1][4]}")
                    summary.append((sym, label, n, bars[0][0], bars[-1][0], bars[-1][4]))
                except Exception as e:  # noqa: BLE001
                    print(f"FAILED {sym}_{label}: {e}", file=sys.stderr)
                    failed.append((sym, label, str(e)))
        else:
            for label in AGG_PERIODS.values():
                failed.append((sym, label, "no M30 bars to aggregate from"))
    print(f"\nDone: {len(summary)} files OK, {len(failed)} failed.")
    if failed:
        for sym, label, err in failed:
            print(f"  FAILED: {sym}_{label}: {err}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
