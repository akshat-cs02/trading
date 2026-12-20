"""End-to-end spot checks: source CSV row -> server API -> standalone payload.
Server must be running on PORT (started by caller)."""
import json
import os
import subprocess
import sys
import urllib.request

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_data import load_canonical

PORT = 18766
BASE = f"http://127.0.0.1:{PORT}"


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=30) as r:
        return r.status, r.read()


def main():
    # symbols endpoint: canonical counts
    status, body = get("/api/symbols")
    syms = {s["symbol"]: {t["tf"]: t for t in s["timeframes"]}
            for s in json.loads(body)["symbols"]}
    print("GET /api/symbols", status, sorted(syms))
    assert syms["XAUUSD"]["D1"]["bars"] == 5833, syms["XAUUSD"]["D1"]
    assert syms["EURUSD"]["D1"]["bars"] == 12114
    assert syms["BTCUSDT"]["M15"]["bars"] == 326302
    print("canonical counts OK: XAUUSD D1 5833 (incl 30 hole-patch),",
          "EURUSD D1 12114, BTCUSDT M15 326302 (2026-12-13 refresh)")
    print("XAUUSD D1 range:", syms["XAUUSD"]["D1"]["start"], "->",
          syms["XAUUSD"]["D1"]["end"])

    payload = json.load(open("/home/hatch/workspace/trading-platform/platform/data_payload.json"))
    samples = [
        # (api_symbol, payload_symbol, tf, date) — incl hole-patch + refresh bars
        ("XAUUSD", "XAUUSD", "D1", "2025-09-22"),   # patched hole bar
        ("XAUUSD", "XAUUSD", "D1", "2026-12-09"),   # refresh bar
        ("EURUSD", "EURUSD", "H4", "2026-12-10 08:00"),
        ("BTCUSDT", "BTC", "D1", "2026-12-09"),
        ("USDJPY", "USDJPY", "D1", "2024-06-03"),
        ("SOLUSDT", "SOL", "H1", "2026-12-09 23:00"),
        ("XAUUSD", "XAUUSD", "D1", "2026-12-11"),   # 2026-12-13 refresh, Fri close
        ("EURUSD", "EURUSD", "H4", "2026-12-11 20:00"),
        ("BTCUSDT", "BTC", "D1", "2026-12-12"),     # complete Sat UTC day
        ("SOLUSDT", "SOL", "H1", "2026-12-12 23:00"),
        ("EURUSD", "EURUSD", "W1", "2026-12-11"),
    ]
    for api_sym, pay_sym, tf, date in samples:
        df, _, _ = load_canonical(pay_sym, tf)
        row = df[df.datetime_utc == pd.Timestamp(date)]
        assert len(row) == 1, (pay_sym, tf, date, len(row))
        row = row.iloc[0]
        csv_ohlc = [float(row.open), float(row.high), float(row.low), float(row.close)]
        # API: window starting at that date
        status, body = get(f"/api/bars?symbol={api_sym}&tf={tf}&start={date.replace(' ', '%20')}&limit=1")
        api = json.loads(body)
        api_bar = api["bars"][0]
        api_ohlc = api_bar[1:5]
        # standalone payload
        ts = int(pd.Timestamp(date).timestamp())
        pay_bar = [b for b in payload["data"][pay_sym][tf] if b[0] == ts]
        assert pay_bar, (pay_sym, tf, date, "not in payload")
        pay_ohlc = pay_bar[0][1:5]
        ok = csv_ohlc == api_ohlc == pay_ohlc
        print(f"SPOT {pay_sym} {tf} {date} source={row.source} OHLC={csv_ohlc} "
              f"api_match={csv_ohlc == api_ohlc} payload_match={csv_ohlc == pay_ohlc}")
        assert ok
    # page + standalone served
    for path in ["/", "/app.js", "/overlays.js", "/scale_math.js",
                 "/style.css", "/standalone.html"]:
        status, body = get(path)
        print("GET", path, status, len(body), "bytes")
        assert status == 200
    print("ALL SPOT CHECKS PASS")
    extra_checks()



def extra_checks():
    """Intrabar replay API + standalone payload checks."""
    import calendar as _cal
    from datetime import datetime as _dt

    def epoch(s):
        return _cal.timegm(_dt.strptime(s, "%Y-%m-%d %H:%M").timetuple())

    # Sub-bar range API: XAUUSD D1 2026-12-09 forms from its 24 H1 bars,
    # aggregate must equal the canonical D1 bar exactly (refresh era).
    lo, hi = epoch("2026-12-09 00:00"), epoch("2026-12-10 00:00")
    status, body = get(f"/api/bars?symbol=XAUUSD&tf=H1&from={lo}&to={hi}&limit=100")
    data = json.loads(body)
    subs = data["bars"]
    assert status == 200 and len(subs) == 23, (status, len(subs))  # gold break: 22:00 missing
    agg = [subs[0][1], max(b[2] for b in subs), min(b[3] for b in subs), subs[-1][4]]
    status, body = get("/api/bars?symbol=XAUUSD&tf=D1&start=2026-12-09&limit=1")
    canon = json.loads(body)["bars"][0][1:5]
    print("FORMING XAUUSD D1 2026-12-09 from", len(subs), "H1 agg", agg, "canonical", canon)
    assert agg == canon, "H1 aggregate != canonical D1"
    # progressive forming: first 3 H1 only
    agg3 = [subs[0][1], max(b[2] for b in subs[:3]),
            min(b[3] for b in subs[:3]), subs[2][4]]
    assert agg3[3] == subs[2][4] and agg3 != canon
    print("FORMING first-3-H1 aggregate", agg3, "(differs from final, no lookahead)")

    # W1 from D1: week labelled Fri 2026-12-04, D1 in (2026-11-27, 2026-12-04]
    lo, hi = epoch("2026-11-27 00:00") + 1, epoch("2026-12-04 00:00") + 1
    status, body = get(f"/api/bars?symbol=EURUSD&tf=D1&from={lo}&to={hi}&limit=100")
    subs = json.loads(body)["bars"]
    agg = [subs[0][1], max(b[2] for b in subs), min(b[3] for b in subs), subs[-1][4]]
    status, body = get("/api/bars?symbol=EURUSD&tf=W1&start=2026-12-04&limit=1")
    canon = json.loads(body)["bars"][0][1:5]
    print("FORMING EURUSD W1 2026-12-04 from", len(subs), "D1 agg", agg, "canonical", canon)
    assert agg == canon

    # M15 sub-bars: forex/gold M5+M1+M30; crypto M5 full history + M1
    # recent window (Binance archive, 2026-12-11), crypto M30 absent (400)
    for tf in ["M5", "M1", "M30"]:
        status, body = get(f"/api/bars?symbol=EURUSD&tf={tf}&limit=5")
        d = json.loads(body)
        assert status == 200 and d["count"] == 5 and d["series_first"], (tf, status)
        print(f"SUBBAR EURUSD {tf} total={d['total']} series_first={d['series_first']}")
    crypto_m5_totals = {"BTCUSDT": 978889, "ETHUSDT": 978889, "SOLUSDT": 666365}
    for sym, total in crypto_m5_totals.items():
        status, body = get(f"/api/bars?symbol={sym}&tf=M5&limit=5")
        d = json.loads(body)
        assert status == 200 and d["total"] == total, (sym, status, d["total"])
        status, body = get(f"/api/bars?symbol={sym}&tf=M1&limit=5")
        d1 = json.loads(body)
        assert status == 200 and d1["total"] == 280800, (sym, status, d1["total"])
        print(f"SUBBAR {sym} M5 total={d['total']} M1 total={d1['total']} "
              f"M5 series {d['series_first']}..{d['series_last']}")
    try:
        get("/api/bars?symbol=BTCUSDT&tf=M30&limit=5")
        raise AssertionError("crypto M30 should 400 (no data on disk)")
    except Exception as e:
        assert "400" in str(e), e
        print("SUBBAR BTCUSDT M30 -> 400 as expected (no crypto M30)")

    # Date jump out of range clamps anchor + flags it
    status, body = get("/api/bars?symbol=XAUUSD&tf=D1&start=2999-01-01&before=600&limit=5000")
    d = json.loads(body)
    assert d["anchor_out_of_range"] == "after", d["anchor_out_of_range"]
    assert 0 <= d["anchor_index"] < d["count"], d["anchor_index"]
    status, body = get("/api/bars?symbol=XAUUSD&tf=D1&start=1900-01-01&before=600&limit=5000")
    d = json.loads(body)
    assert d["anchor_out_of_range"] == "before" and d["anchor_index"] == 0
    print("ANCHOR out-of-range clamp + flag OK")

    # Standalone: replay UI (Live forming + Skip + bottom bar) + M5 embedded
    status, body = get("/standalone.html")
    html = body.decode()
    for marker in ['id="skip"', "Skip ⏭", 'id="modeLive"', "Live forming",
                   'id="modeBar"', "Bar-by-bar", 'id="replayBar"', 'id="scrub"',
                   'id="speed"', 'id="jumpDate"', "aggregateForming",
                   "chooseSubbars", "granularityLabel",
                   # auto overlays + indicators integration
                   'id="ovBtn"', 'id="ovPanel"', "computeOverlays",
                   "Auto S/R", "BOS/CHoCH + sweeps", "EMA 9/21/50/200",
                   "overlayData", "indicatorLegend"]:
        assert marker in html, f"standalone missing {marker}"
    assert "__OVERLAYS__" not in html and "__SCALE_MATH__" not in html \
        and "__DATA__" not in html, "unreplaced build placeholder in standalone"
    print("STANDALONE replay + overlay UI markers present, bytes", len(body))
    # server index loads overlays.js before app.js; ovBar present
    status, body = get("/")
    index = body.decode()
    assert 'id="ovBar"' in index and 'id="ovToggle"' in index
    assert index.index("overlays.js") < index.index("app.js"), \
        "overlays.js must load before app.js"
    print("SERVER index overlay wiring OK")
    payload = json.load(open("/home/hatch/workspace/trading-platform/platform/data_payload.json"))
    assert "M5" in payload["data"]["XAUUSD"] and len(payload["data"]["XAUUSD"]["M5"]) == 4000
    for sym in ["BTC", "ETH", "SOL"]:
        assert len(payload["data"][sym]["M5"]) == 4000, (sym, "crypto M5 embed")
    # M5 payload spot-check vs source CSV last embedded bar
    import csv as _csv
    rows = list(_csv.DictReader(open(
        "/home/hatch/workspace/trading-platform/data/XAUUSD_M5_refresh_2026-12-13.csv")))
    src = rows[-1]
    pay = payload["data"]["XAUUSD"]["M5"][-1]
    assert pay[1:5] == [float(src[k]) for k in ["open", "high", "low", "close"]], (pay, src)
    print("PAYLOAD XAUUSD M5 last embedded exact vs CSV:", src["datetime_utc"], pay[1:5])
    for sym in ["BTC", "ETH", "SOL"]:
        rows = list(_csv.DictReader(open(
            f"/home/hatch/workspace/trading-platform/data/{sym}USDT_M5_refresh_2026-12-13.csv")))
        src = rows[-1]
        pay = payload["data"][sym]["M5"][-1]
        assert pay[1:5] == [float(src[k]) for k in ["open", "high", "low", "close"]], (sym, pay, src)
        assert src["datetime_utc"] == "2026-12-12 23:55:00", (sym, src)
        print(f"PAYLOAD {sym} M5 4000 embedded, last exact vs CSV:",
              src["datetime_utc"], pay[1:5])
    # H1 pre-M15 era forms from M30 (2 sub-bars), exact aggregate
    lo, hi = epoch("2015-06-01 10:00"), epoch("2015-06-01 11:00")
    status, body = get(f"/api/bars?symbol=EURUSD&tf=M15&from={lo}&to={hi}&limit=100")
    assert json.loads(body)["count"] == 0, "M15 should not exist in 2015"
    status, body = get(f"/api/bars?symbol=EURUSD&tf=M30&from={lo}&to={hi}&limit=100")
    subs = json.loads(body)["bars"]
    agg = [subs[0][1], max(b[2] for b in subs), min(b[3] for b in subs), subs[-1][4]]
    status, body = get("/api/bars?symbol=EURUSD&tf=H1&start=2015-06-01%2010:00&limit=1")
    canon = json.loads(body)["bars"][0][1:5]
    print("FORMING EURUSD H1 2015-06-01 10:00 from", len(subs), "M30 agg", agg, "canonical", canon)
    assert len(subs) == 2 and agg == canon
    # M15 from M5 exact
    lo, hi = epoch("2026-11-20 10:00"), epoch("2026-11-20 10:15")
    status, body = get(f"/api/bars?symbol=EURUSD&tf=M5&from={lo}&to={hi}&limit=100")
    subs = json.loads(body)["bars"]
    agg = [subs[0][1], max(b[2] for b in subs), min(b[3] for b in subs), subs[-1][4]]
    status, body = get("/api/bars?symbol=EURUSD&tf=M15&start=2026-11-20%2010:00&limit=1")
    canon = json.loads(body)["bars"][0][1:5]
    print("FORMING EURUSD M15 2026-11-20 10:00 from", len(subs), "M5 agg", agg, "canonical", canon)
    assert len(subs) == 3 and agg == canon
    # Crypto M15 from M5 exact: last canonical bucket (refresh seam era),
    # an old bucket, and SOL; plus crypto M15 from M1 (recent window)
    for sym, when in [("BTCUSDT", "2026-12-09 23:45"),
                      ("BTCUSDT", "2020-01-01 00:00"),
                      ("ETHUSDT", "2026-12-09 23:45"),
                      ("SOLUSDT", "2026-12-09 23:45")]:
        lo = epoch(when)
        status, body = get(f"/api/bars?symbol={sym}&tf=M5&from={lo}&to={lo + 900}&limit=100")
        subs = json.loads(body)["bars"]
        agg = [subs[0][1], max(b[2] for b in subs),
               min(b[3] for b in subs), subs[-1][4]]
        status, body = get(f"/api/bars?symbol={sym}&tf=M15&start={when.replace(' ', '%20')}&limit=1")
        canon = json.loads(body)["bars"][0][1:5]
        print(f"FORMING {sym} M15 {when} from {len(subs)} M5 agg {agg} canonical {canon}")
        assert len(subs) == 3 and agg == canon
        # progressive: first M5 only differs from / is subset of final
        assert subs[0][1] == canon[0]
    lo = epoch("2026-12-09 23:45")
    status, body = get(f"/api/bars?symbol=BTCUSDT&tf=M1&from={lo}&to={lo + 900}&limit=100")
    subs = json.loads(body)["bars"]
    agg = [subs[0][1], max(b[2] for b in subs),
           min(b[3] for b in subs), subs[-1][4]]
    status, body = get("/api/bars?symbol=BTCUSDT&tf=M15&start=2026-12-09%2023:45&limit=1")
    canon = json.loads(body)["bars"][0][1:5]
    print(f"FORMING BTCUSDT M15 2026-12-09 23:45 from {len(subs)} M1 agg {agg} canonical {canon}")
    assert len(subs) == 15 and agg == canon
    print("ALL EXTRA PLATFORM CHECKS PASS")


if __name__ == "__main__":
    main()
