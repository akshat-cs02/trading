#!/usr/bin/env python3
"""Local candlestick backtesting platform server (stdlib only).

Serves the static frontend and a small JSON API over the user's existing
historical CSVs (read-only). No external dependencies, no CDN.

Run:  python3 server.py [--host 127.0.0.1] [--port 8765]
"""
import argparse
import calendar
import csv
import json
import os
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

PLATFORM_DIR = Path(__file__).resolve().parent
WORKSPACE = PLATFORM_DIR.parents[1]  # ~/workspace
MULTI = WORKSPACE / "forex-gold" / "multi-asset" / "data"
SPOT = WORKSPACE / "forex-gold" / "spot-max"
REFRESH = PLATFORM_DIR.parent / "data"  # gap refreshes (2026-12-10, 2026-12-13), merged keep-last
FOREXSB = WORKSPACE / "forex-gold" / "forexsb"  # M30/M5/M1 sub-bars, forex+gold

TIMEFRAMES = ["W1", "D1", "H4", "H1", "M15"]
# Lower timeframes served only as intrabar-replay sub-bars (not chart TFs).
# Forex/gold: M30 from 2010, M5 from 2024-02/03, M1 ~2026-05..
# (200k-bar source cap) + 2026-12-13 refresh gap files to Fri
# 2026-12-11 close (M1 21:59 UTC). Crypto (Binance USDT spot archive):
# M5 full history from listing (BTC/ETH 2017-08-17, SOL 2020-08-11),
# M1 recent window 2026-06-01.., both + 2026-12-13 refresh to
# 2026-12-12 23:55/23:59 UTC; no crypto M30 (400). Outside sub-bar
# coverage the UI steps M15 bar-by-bar, labelled as such.
LOWER_TIMEFRAMES = ["M30", "M5", "M1"]
PLAIN_SYMBOLS = ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD",
                 "BTCUSDT", "ETHUSDT", "SOLUSDT"]

# Whitelist: symbol -> tf -> csv path. Gold is SPOT only (never futures).
FILES = {}
for sym in PLAIN_SYMBOLS:
    FILES[sym] = {tf: MULTI / f"{sym}_{tf}.csv" for tf in TIMEFRAMES}
FILES["XAUUSD"] = {
    "W1": SPOT / "XAUUSD_W1_from_D1.csv",
    "D1": SPOT / "XAUUSD_D1_long.csv",
    "H4": SPOT / "XAUUSD_H4_merged.csv",
    "H1": SPOT / "XAUUSD_H1_merged.csv",
    "M15": SPOT / "XAUUSD_M15_merged.csv",
}
# XAUUSD D1 hole 2025-09-13..2025-10-14 patched from ForexSB H1-aggregated D1
XAU_D1_PATCH = SPOT / "forexsb_XAUUSD_D1_from_H1.csv"
for sym in ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD"]:
    for tf in LOWER_TIMEFRAMES:
        FILES[sym][tf] = FOREXSB / f"{sym}_{tf}.csv"
for tf in LOWER_TIMEFRAMES:
    FILES["XAUUSD"][tf] = SPOT / f"XAUUSD_{tf}_merged.csv"
for sym in ["BTCUSDT", "ETHUSDT", "SOLUSDT"]:
    for tf in ["M5", "M1"]:  # Binance archive sub-bars in ../data/
        FILES[sym][tf] = REFRESH / f"{sym}_{tf}.csv"

MAX_LIMIT = 10000
DEFAULT_LIMIT = 2000

_bars_cache = {}   # (symbol, tf) -> list of [epoch, o, h, l, c, v]
_meta_cache = {}   # (symbol, tf) -> dict
_times_cache = {}  # (symbol, tf) -> [epoch,...] for bisect range queries
import threading
_cache_lock = threading.RLock()  # ThreadingHTTPServer: one loader at a time


def parse_dt(s):
    """'YYYY-MM-DD[ HH:MM[:SS]]' (UTC) -> epoch seconds, or None."""
    s = s.strip().replace("T", " ").rstrip("Z")
    if "." in s:  # fractional seconds (e.g. off-grid Binance stamps)
        s = s.split(".")[0]
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(s, fmt)
            return calendar.timegm(dt.timetuple())
        except ValueError:
            continue
    return None


def fmt_dt(epoch):
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _read_csv_bars(path):
    bars = []
    if not path.exists():
        return bars
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            try:
                ts = parse_dt(row["datetime_utc"])
                if ts is None:
                    continue
                bars.append([ts, float(row["open"]), float(row["high"]),
                             float(row["low"]), float(row["close"]),
                             float(row.get("volume") or 0)])
            except (KeyError, TypeError, ValueError):
                continue
    return bars


def load_bars(symbol, tf):
    """Canonical series: primary CSV + all *_refresh_*.csv gap files merged
    in date order (dedupe keep-last). XAUUSD D1 hole patched. Prices
    never altered. Lower TFs: M30/M5/M1 ForexSB/merged (forex/gold),
    M5/M1 Binance archive (crypto, ../data/), same refresh merging."""
    key = (symbol, tf)
    with _cache_lock:
        if key in _bars_cache:
            return _bars_cache[key]
        return _load_bars_locked(symbol, tf)


def _load_bars_locked(symbol, tf):
    key = (symbol, tf)
    by_ts = {}
    for bar in _read_csv_bars(FILES[symbol][tf]):
        by_ts[bar[0]] = bar
    if symbol == "XAUUSD" and tf == "D1":
        lo, hi = parse_dt("2025-09-01"), parse_dt("2025-10-31")
        for bar in _read_csv_bars(XAU_D1_PATCH):
            if lo <= bar[0] <= hi and bar[0] not in by_ts:
                by_ts[bar[0]] = bar
    # All gap-refresh files in date order (2026-12-10, 2026-12-13, ...),
    # later files win. Applies to chart TFs and M30/M5/M1 sub-bars alike.
    for refresh in sorted(REFRESH.glob(f"{symbol}_{tf}_refresh_*.csv")):
        for bar in _read_csv_bars(refresh):
            by_ts[bar[0]] = bar
    if symbol == "XAUUSD" and tf == "W1":
        # Rebuild the 8 Friday-anchored weeks around the 2025-09/10 D1 hole
        # (4 missing + 4 partial) from canonical D1 incl. hole patch.
        # W-FRI aggregation reproduces 1166/1170 existing W1 bars exactly;
        # the 4 exceptions are these partial weeks. Volume kept from the
        # existing W1 bar where present (patch D1 volume is a bar count,
        # not tick volume), else 0. Mirrors validate_data.load_canonical.
        lo = parse_dt("2025-09-12")
        hi = parse_dt("2025-10-31")
        weeks = {}
        for ts, o, h, l, c, _v in load_bars("XAUUSD", "D1"):
            dt = datetime.fromtimestamp(ts, tz=timezone.utc)
            label = ts + ((4 - dt.weekday()) % 7) * 86400  # Friday 00:00 UTC
            if lo <= label <= hi:
                w = weeks.get(label)
                if w is None:
                    weeks[label] = [label, o, h, l, c,
                                    by_ts[label][5] if label in by_ts else 0.0]
                else:
                    w[2] = max(w[2], h)
                    w[3] = min(w[3], l)
                    w[4] = c
        by_ts.update(weeks)
    bars = [by_ts[ts] for ts in sorted(by_ts)]
    _bars_cache[key] = bars
    return bars


_validation = None


def meta(symbol, tf):
    """Counts/ranges from ../validation.json (canonical merged series,
    computed by validate_data.py) — avoids parsing millions of rows."""
    global _validation
    key = (symbol, tf)
    if key in _meta_cache:
        return _meta_cache[key]
    if _validation is None:
        try:
            import json as _json
            with open(PLATFORM_DIR.parent / "validation.json") as f:
                _validation = {(r["symbol"], r["tf"]): r
                               for r in _json.load(f)["series"]}
        except Exception:
            _validation = {}
    vsym = {"BTCUSDT": "BTC", "ETHUSDT": "ETH", "SOLUSDT": "SOL"}.get(symbol, symbol)
    r = _validation.get((vsym, tf))
    if r:
        result = {"tf": tf, "available": True, "bars": r["rows"],
                  "start": r["first"], "end": r["last"],
                  "file": str(FILES[symbol][tf])}
    else:
        bars = load_bars(symbol, tf)
        result = {"tf": tf, "available": bool(bars), "bars": len(bars),
                  "start": fmt_dt(bars[0][0]) if bars else None,
                  "end": fmt_dt(bars[-1][0]) if bars else None,
                  "file": str(FILES[symbol][tf])}
    _meta_cache[key] = result
    return result


def resolve_index(bars, value, default):
    """value: integer index (may be negative = from end) or date string.
    Date -> index of first bar >= that date. Returns clamped index."""
    if value is None or value == "":
        return default
    try:
        idx = int(value)
        if idx < 0:
            idx = len(bars) + idx
        return max(0, min(len(bars), idx))
    except ValueError:
        pass
    ts = parse_dt(value)
    if ts is None:
        return default
    # binary search first bar >= ts
    lo, hi = 0, len(bars)
    while lo < hi:
        mid = (lo + hi) // 2
        if bars[mid][0] < ts:
            lo = mid + 1
        else:
            hi = mid
    return lo


STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/scale_math.js": ("scale_math.js", "text/javascript; charset=utf-8"),
    "/overlays.js": ("overlays.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/standalone.html": ("standalone.html", "text/html; charset=utf-8"),
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # keep console quiet

    def send_json(self, obj, status=200):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        try:
            if path in STATIC:
                name, ctype = STATIC[path]
                data = (PLATFORM_DIR / name).read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            elif path == "/api/symbols":
                symbols = []
                for sym in sorted(FILES):
                    symbols.append({
                        "symbol": sym,
                        "timeframes": [meta(sym, tf) for tf in TIMEFRAMES],
                    })
                self.send_json({"symbols": symbols})
            elif path == "/api/bars":
                self.handle_bars(qs)
            else:
                self.send_json({"error": "not found"}, 404)
        except (BrokenPipeError, ConnectionResetError):
            pass  # client went away mid-response
        except FileNotFoundError as e:
            self.send_json({"error": f"data file missing: {e.filename}"}, 404)
        except Exception as e:  # never crash the server on one request
            try:
                self.send_json({"error": str(e)}, 500)
            except Exception:
                pass

    def do_HEAD(self):
        parsed = urlparse(self.path)
        if parsed.path in STATIC:
            name, ctype = STATIC[parsed.path]
            try:
                size = (PLATFORM_DIR / name).stat().st_size
            except FileNotFoundError:
                self.send_response(404); self.end_headers(); return
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(size))
            self.end_headers()
        else:
            self.send_response(404); self.end_headers()

    def handle_bars(self, qs):
        symbol = (qs.get("symbol") or "").upper()
        tf = (qs.get("tf") or "").upper()
        if symbol not in FILES or tf not in FILES.get(symbol, {}):
            self.send_json({"error": "unknown symbol/tf",
                            "symbols": sorted(FILES),
                            "timeframes": TIMEFRAMES + LOWER_TIMEFRAMES,
                            "lower_timeframes_note":
                                "M30 exists for forex/gold only; "
                                "M5/M1 for forex/gold + crypto"}, 400)
            return
        try:
            limit = int(qs.get("limit", DEFAULT_LIMIT))
        except ValueError:
            limit = DEFAULT_LIMIT
        limit = max(1, min(MAX_LIMIT, limit))
        try:
            before = max(0, min(MAX_LIMIT, int(qs.get("before", 0))))
        except ValueError:
            before = 0

        bars = load_bars(symbol, tf)
        total = len(bars)
        anchor = None
        anchor_out = None  # "before" | "after" | None (date jump range)
        truncated = False
        if "from" in qs or "to" in qs:
            # Epoch range [from, to) — intrabar replay sub-bar windows.
            try:
                lo_ts = int(qs["from"]) if "from" in qs else None
                hi_ts = int(qs["to"]) if "to" in qs else None
            except ValueError:
                self.send_json({"error": "from/to must be epoch seconds"}, 400)
                return
            import bisect
            times = _times_cache.get((symbol, tf))
            if times is None:
                times = [b[0] for b in bars]
                _times_cache[(symbol, tf)] = times
            if True:
                start_idx = bisect.bisect_left(times, lo_ts) if lo_ts is not None else 0
                end_idx = bisect.bisect_left(times, hi_ts) if hi_ts is not None else total
            if end_idx - start_idx > limit:
                end_idx = start_idx + limit
                truncated = True
        elif "start" in qs:
            anchor = resolve_index(bars, qs["start"], 0)
            if total and anchor >= total:
                anchor_out = "after"   # requested date past last bar
                anchor = total - 1
            elif total and anchor == 0:
                ts = parse_dt(qs["start"])
                if ts is not None and ts < bars[0][0]:
                    anchor_out = "before"
            start_idx = max(0, anchor - before)
            end_idx = min(total, start_idx + limit)
            # keep the anchor inside the returned window
            if anchor - start_idx >= end_idx - start_idx and end_idx > start_idx:
                start_idx = max(0, end_idx - limit)
        elif "end" in qs:
            # window of `limit` bars ending at index/date `end` (exclusive)
            end_idx = resolve_index(bars, qs["end"], total)
            start_idx = max(0, end_idx - limit)
        else:
            end_idx = total
            start_idx = max(0, end_idx - limit)

        window = bars[start_idx:end_idx]
        self.send_json({
            "symbol": symbol, "tf": tf, "total": total,
            "start_index": start_idx, "end_index": end_idx,
            "anchor_index": (anchor - start_idx) if anchor is not None else None,
            "anchor_out_of_range": anchor_out,
            "truncated": truncated,
            "series_first": bars[0][0] if bars else None,
            "series_last": bars[-1][0] if bars else None,
            "count": len(window),
            # bars: [epoch_utc, open, high, low, close, volume]
            "bars": window,
        })


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Trading platform: http://{args.host}:{args.port}/  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
