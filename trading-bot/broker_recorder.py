#!/usr/bin/env python3
"""
Broker recorder — Upstox option chain (Plan C).

Why this file exists: direct NSE/BSE access from this VM is Akamai-blocked
(verified Wed 25 Nov 2026, market hours) and the browser route is blocked
too, so the only live route left for the Tue 1 Dec 2026 test is a broker API.
This adapter fetches the Upstox chain and normalises it into the SAME
summary shape as intraday_recorder.py, so the Tue reading / demo tracker
work unchanged whichever route supplied the chain.

Upstox shape — verified Fri 27 Nov 2026 from official docs
https://upstox.com/developer/api-documentation/get-pc-option-chain/ :
  GET https://api.upstox.com/v2/option/chain
      ?instrument_key=<key>&expiry_date=YYYY-MM-DD
  Header: Authorization: Bearer <access_token>
  Response: {"status": "success", "data": [ {
      "expiry": "2025-02-13", "strike_price": 21100,
      "underlying_spot_price": 22976.2,
      "call_options": {"market_data": {"oi": 750, "prev_oi": 1500,
                                       "ltp": ..., "volume": ...}},
      "put_options":  {"market_data": {"oi": ..., "prev_oi": ...}} } ]}
  Caveat (Upstox community): when all values are 0, "market_data" can come
  back as {} — parser must .get() with defaults, never assume keys exist.
  The docs sample "pcr" (7515.3) is not usable as-is; PCR is recomputed
  here as total PE OI / total CE OI, like intraday_recorder.py.

Underlying keys — resolved Thu 26 Nov 2026 (see TUESDAY_BRIEF.md):
  NIFTY     NSE_INDEX|Nifty 50        expiry 2026-12-22 (weekly)
  BANKNIFTY NSE_INDEX|Nifty Bank      expiry 2026-12-29 (monthly)
  SENSEX    BSE_INDEX|SENSEX          expiry 2026-12-17 (weekly)

Token: NEVER hardcode, NEVER paste in chat. Read from env
UPSTOX_ACCESS_TOKEN only. No order/trade call exists in this file —
read-only chain fetch, demo/paper only.

Usage (Mon 30 Nov night, test call):
  UPSTOX_ACCESS_TOKEN='<token>' python3 broker_recorder.py --test-call NIFTY
  UPSTOX_ACCESS_TOKEN='<token>' python3 broker_recorder.py --loop   # Tue 09:10-15:35, every 3 min
  python3 broker_recorder.py --selftest   # offline, docs-shape fixture only
"""
import json
import os
import sys
import time
import urllib.request
import urllib.parse
from datetime import date, datetime, time as dtime
from zoneinfo import ZoneInfo

# Market hours are IST; this VM runs on UTC, so naive local time would
# start recording at 14:40 IST and mislabel every snapshot timestamp.
IST = ZoneInfo("Asia/Kolkata")

BASE = os.path.expanduser("~/workspace/trading-bot/intraday")
API = "https://api.upstox.com/v2/option/chain"

KEYS = {
    "NIFTY": "NSE_INDEX|Nifty 50",
    "BANKNIFTY": "NSE_INDEX|Nifty Bank",
    "SENSEX": "BSE_INDEX|SENSEX",
}
# Next expiry per index (updated Wed 16 Dec 2026 evening; NIFTY rolled 2026-12-15 -> 2026-12-22, SENSEX 2026-12-17 still upcoming).
EXPIRIES = {
    "NIFTY": "2026-12-22",
    "BANKNIFTY": "2026-12-29",
    "SENSEX": "2026-12-17",
}


def recording_cutoff(symbol, on_date):
    """Last IST snapshot time for a symbol on a given date.

    From Mon 7 Dec 2026 (SEBI revised timings): index derivatives trade
    till 15:45, but contracts expiring that day stop at 15:30. Before
    7 Dec everything stopped at 15:30.
    """
    if on_date < date(2026, 12, 7):
        return dtime(15, 30)
    if EXPIRIES[symbol] == on_date.isoformat():
        return dtime(15, 30)
    return dtime(15, 45)


def _md(leg):
    """market_data dict or {} — Upstox sometimes returns {} when all zero."""
    if not isinstance(leg, dict):
        return {}
    md = leg.get("market_data") or {}
    return md if isinstance(md, dict) else {}


def summarise(payload, symbol):
    """Normalise one Upstox chain response to the intraday summary shape.

    Returns None when the payload has no usable strikes (empty data, or
    every market_data empty) — same contract as intraday_recorder.summarise.
    """
    if not isinstance(payload, dict):
        return None
    data = payload.get("data") or []
    if not data:
        return None
    spot = None
    expiry = None
    ce_oi = pe_oi = ce_chg = pe_chg = 0
    oi = {}
    fresh = {}
    for row in data:
        if not isinstance(row, dict):
            continue
        strike = row.get("strike_price")
        if strike is None:
            continue
        if spot is None:
            spot = row.get("underlying_spot_price")
        if expiry is None:
            expiry = row.get("expiry")
        ce = _md(row.get("call_options"))
        pe = _md(row.get("put_options"))
        ce_o = ce.get("oi") or 0
        pe_o = pe.get("oi") or 0
        ce_f = ce_o - (ce.get("prev_oi") or 0)
        pe_f = pe_o - (pe.get("prev_oi") or 0)
        ce_oi += ce_o
        pe_oi += pe_o
        ce_chg += ce_f
        pe_chg += pe_f
        oi[strike] = {"CE": ce_o, "PE": pe_o, "CE_chg": ce_f, "PE_chg": pe_f}
        fresh[strike] = {"CE_fresh": ce_f, "PE_fresh": pe_f}
    if not oi:
        return None
    if ce_oi == 0 and pe_oi == 0:
        # Every leg empty/zero (e.g. all market_data {}) — no usable chain.
        return None
    support = max(oi.items(), key=lambda x: x[1]["PE"])[0]
    resistance = max(oi.items(), key=lambda x: x[1]["CE"])[0]
    fresh_support = max(fresh.items(), key=lambda x: x[1]["PE_fresh"])[0]
    fresh_resistance = max(fresh.items(), key=lambda x: x[1]["CE_fresh"])[0]
    return dict(
        symbol=symbol, spot=spot, expiry=expiry,
        pcr=round(pe_oi / ce_oi, 3) if ce_oi else 0,
        ce_oi=ce_oi, pe_oi=pe_oi, ce_chg_day=ce_chg, pe_chg_day=pe_chg,
        support=support, resistance=resistance,
        fresh_support=fresh_support, fresh_resistance=fresh_resistance,
    )


def fetch_chain(token, symbol, expiry=None):
    expiry = expiry or EXPIRIES[symbol]
    qs = urllib.parse.urlencode(
        {"instrument_key": KEYS[symbol], "expiry_date": expiry})
    req = urllib.request.Request(
        f"{API}?{qs}",
        headers={"Content-Type": "application/json",
                 "Accept": "application/json",
                 "Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def save_snapshot(symbol, payload, summary):
    now = datetime.now(IST)
    day_dir = os.path.join(BASE, now.strftime("%Y-%m-%d"))
    os.makedirs(day_dir, exist_ok=True)
    fn = os.path.join(day_dir, f"{now:%H%M%S}_{symbol}_upstox.json")
    with open(fn, "w") as f:
        json.dump(payload, f)
    summ = os.path.join(day_dir, "summary.csv")
    new = not os.path.exists(summ)
    with open(summ, "a") as f:
        if new:
            f.write("time,symbol,spot,expiry,pcr,ce_oi,pe_oi,ce_chg_day,"
                    "pe_chg_day,support,resistance,fresh_support,"
                    "fresh_resistance,source\n")
        s = summary
        f.write(f"{now:%H:%M:%S},{s['symbol']},{s['spot']},{s['expiry']},"
                f"{s['pcr']},{s['ce_oi']},{s['pe_oi']},{s['ce_chg_day']},"
                f"{s['pe_chg_day']},{s['support']},{s['resistance']},"
                f"{s['fresh_support']},{s['fresh_resistance']},upstox\n")
    return fn


def one_snapshot(token, symbol):
    payload = fetch_chain(token, symbol)
    s = summarise(payload, symbol)
    if s is None:
        print(f"{symbol}: khaali/unparsed chain "
              f"(top keys={list(payload.keys()) if isinstance(payload, dict) else type(payload).__name__})",
              flush=True)
        return None
    fn = save_snapshot(symbol, payload, s)
    print(f"{s['symbol']} spot={s['spot']} PCR={s['pcr']} "
          f"Sup={s['support']} (fresh {s['fresh_support']}) "
          f"Res={s['resistance']} (fresh {s['fresh_resistance']}) saved {fn}",
          flush=True)
    return s


def selftest():
    """Offline check on a fixture built from the official-docs sample shape,
    plus the empty-market_data edge case from the Upstox community."""
    fixture = {"status": "success", "data": [
        {"expiry": "2026-12-01", "strike_price": 25800,
         "underlying_spot_price": 25840.0,
         "call_options": {"market_data": {"oi": 1000, "prev_oi": 800,
                                          "ltp": 120.0, "volume": 5000}},
         "put_options": {"market_data": {"oi": 5000, "prev_oi": 4000,
                                         "ltp": 90.0, "volume": 6000}}},
        {"expiry": "2026-12-01", "strike_price": 25900,
         "underlying_spot_price": 25840.0,
         "call_options": {"market_data": {"oi": 6000, "prev_oi": 5500,
                                          "ltp": 60.0, "volume": 7000}},
         "put_options": {"market_data": {"oi": 2000, "prev_oi": 1800,
                                         "ltp": 150.0, "volume": 4000}}},
        # Edge case: all-zero leg comes back as {} — must not crash.
        {"expiry": "2026-12-01", "strike_price": 26000,
         "underlying_spot_price": 25840.0,
         "call_options": {"market_data": {}},
         "put_options": {"market_data": {}}},
    ]}
    s = summarise(fixture, "NIFTY")
    assert s is not None, "fixture parsed to None"
    assert s["spot"] == 25840.0, s
    assert s["ce_oi"] == 7000 and s["pe_oi"] == 7000, s
    assert s["pcr"] == 1.0, s
    assert s["support"] == 25800 and s["resistance"] == 25900, s
    assert s["fresh_support"] == 25800, s  # PE fresh +1000 at 25800
    assert s["fresh_resistance"] == 25900, s  # CE fresh +500 at 25900
    assert summarise({"status": "success", "data": []}, "NIFTY") is None
    assert summarise({"status": "success", "data": [
        {"strike_price": 25800, "call_options": {"market_data": {}},
         "put_options": {"market_data": {}}}]}, "NIFTY") is None
    # IST clock + 7 Dec 2026 timing change: expiring index stops 15:30,
    # non-expiring index derivatives run to 15:45.
    assert datetime.now(IST).utcoffset().total_seconds() == 5.5 * 3600
    assert recording_cutoff("NIFTY", date(2026, 12, 22)) == dtime(15, 30)
    assert recording_cutoff("SENSEX", date(2026, 12, 22)) == dtime(15, 45)
    assert recording_cutoff("SENSEX", date(2026, 12, 17)) == dtime(15, 30)
    assert recording_cutoff("NIFTY", date(2026, 12, 4)) == dtime(15, 30)
    print("selftest OK: spot/PCR/support/resistance/fresh + empty-market_data "
          "edge case + IST cutoff pass", flush=True)
    return True


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    token = os.environ.get("UPSTOX_ACCESS_TOKEN", "").strip()
    if not token:
        print("UPSTOX_ACCESS_TOKEN env var nahi mila — token chat me mat bhejo, "
              "env var se do. Live test ke liye Mon 30 Nov raat ko chahiye.",
              file=sys.stderr)
        sys.exit(2)
    if "--test-call" in sys.argv:
        idx = sys.argv.index("--test-call")
        symbol = sys.argv[idx + 1].upper() if idx + 1 < len(sys.argv) else "NIFTY"
        if symbol not in KEYS:
            print(f"Unknown symbol {symbol}; choose from {sorted(KEYS)}",
                  file=sys.stderr)
            sys.exit(2)
        sys.exit(0 if one_snapshot(token, symbol) else 1)
    if "--loop" in sys.argv:
        symbols = ("NIFTY", "BANKNIFTY", "SENSEX")
        while True:
            now = datetime.now(IST)
            if now.time() > dtime(15, 45):
                print("Market band, recorder ruk raha hai", flush=True)
                break
            if now.time() >= dtime(9, 10):
                for sym in symbols:
                    if now.time() > recording_cutoff(sym, now.date()):
                        continue
                    try:
                        one_snapshot(token, sym)
                    except Exception as e:  # noqa: BLE001 — keep loop alive
                        print(f"{now:%H:%M:%S} {sym} ERR {type(e).__name__} {e}",
                              flush=True)
            time.sleep(180)
    else:
        print("Usage: --selftest | --test-call NIFTY | --loop", file=sys.stderr)
        sys.exit(2)
