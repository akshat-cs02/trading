"""Build platform/standalone.html: single-file app with embedded canonical
bars (exact OHLC values from validated CSVs, most recent N per TF).
Also writes platform/data_payload.json (same data, for artifact builders)."""
import csv
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_data import load_canonical, SYMS, TFS

TP = "/home/hatch/workspace/trading-platform"
CAPS = {"W1": 800, "D1": 1500, "H4": 2000, "H1": 2000, "M15": 2000}
# M5 sub-bars so M15 candles can form live in the standalone file
# (4000/symbol, all 9 symbols). Base M5 CSV + data/*_M5_refresh_*.csv
# gap files merged keep-last (2026-12-13 refresh: forex/gold M5 to
# 2026-12-11 21:55 UTC, crypto M5 to 2026-12-12 23:55 UTC — both
# complete the last canonical M15 bucket).
M5_CAP = 4000
M5_PATH = {
    sym: f"/home/hatch/workspace/forex-gold/forexsb/{sym}_M5.csv"
    for sym in ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD"]
}
M5_PATH["XAUUSD"] = "/home/hatch/workspace/forex-gold/spot-max/XAUUSD_M5_merged.csv"
for _sym in ["BTC", "ETH", "SOL"]:
    M5_PATH[_sym] = f"{TP}/data/{_sym}USDT_M5.csv"

data, meta = {}, {}
for sym in SYMS:
    data[sym], meta[sym] = {}, {}
    for tf in TFS:
        df, _, _ = load_canonical(sym, tf)
        tail = df.tail(CAPS[tf])
        bars = [[int(t.timestamp()), float(o), float(h), float(l), float(c)]
                for t, o, h, l, c in zip(tail.datetime_utc, tail.open,
                                         tail.high, tail.low, tail.close)]
        data[sym][tf] = bars
        meta[sym][tf] = dict(embedded=len(bars), total=len(df),
                             first=str(df.datetime_utc.iloc[0]),
                             last=str(df.datetime_utc.iloc[-1]),
                             embedded_first=str(tail.datetime_utc.iloc[0]))
        print(sym, tf, "embedded", len(bars), "of", len(df))
    if sym in M5_PATH:
        import glob as _glob
        _file = {"BTC": "BTCUSDT", "ETH": "ETHUSDT", "SOL": "SOLUSDT"}.get(sym, sym)
        by_ts = {}
        for _path in [M5_PATH[sym]] + sorted(_glob.glob(
                f"{TP}/data/{_file}_M5_refresh_*.csv")):
            with open(_path, newline="") as f:
                for r in csv.DictReader(f):
                    by_ts[r["datetime_utc"]] = r
        rows = [by_ts[k] for k in sorted(by_ts)]
        tail = rows[-M5_CAP:]
        bars = [[int(datetime.strptime(r["datetime_utc"], "%Y-%m-%d %H:%M:%S")
                      .replace(tzinfo=timezone.utc).timestamp()),
                 float(r["open"]), float(r["high"]),
                 float(r["low"]), float(r["close"])] for r in tail]
        data[sym]["M5"] = bars
        meta[sym]["M5"] = dict(embedded=len(bars), total=len(rows),
                               first=rows[0]["datetime_utc"],
                               last=rows[-1]["datetime_utc"],
                               embedded_first=tail[0]["datetime_utc"])
        print(sym, "M5 embedded", len(bars), "of", len(rows))

tpl = open(f"{TP}/platform/standalone_template.html").read()
scale_math = open(f"{TP}/platform/scale_math.js").read()
overlays = open(f"{TP}/platform/overlays.js").read()
html = tpl.replace("__SCALE_MATH__", scale_math)
html = html.replace("__OVERLAYS__", overlays)
html = html.replace("__DATA__", json.dumps(data, separators=(",", ":")))
html = html.replace("__META__", json.dumps(meta, separators=(",", ":")))
with open(f"{TP}/platform/standalone.html", "w") as f:
    f.write(html)
with open(f"{TP}/platform/data_payload.json", "w") as f:
    json.dump({"data": data, "meta": meta}, f, separators=(",", ":"))
print("standalone.html bytes:", os.path.getsize(f"{TP}/platform/standalone.html"))
print("data_payload.json bytes:", os.path.getsize(f"{TP}/platform/data_payload.json"))
