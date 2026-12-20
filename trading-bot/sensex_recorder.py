#!/usr/bin/env python3
"""
SENSEX intraday option-chain recorder (BSE DerivOptionChain).

Source of the endpoint/fields: Strike & Hedge repo, copilot/bse.py
(MIT, github.com/85599/Strike-and-Hedge), read 21 Nov 2026 12:43 IST.
  GET https://api.bseindia.com/BseIndiaAPI/api/DerivOptionChain/w
      ?scrip_cd=1&ProductType=IO&Expiry=26 Nov 2026   (%d %b %Y — dash
      format silently returns an empty Table)
  Rows under j["Table"]; timestamp under j["ASON"][0]["DT_TM"].
  Strike: Strike_Price; spot: UlaValue (first row that has it).
  CE OI: C_Open_Interest; PE OI: Open_Interest (PE cols unprefixed).
  BSE sends Absolute_Change_OI = 0 intraday ("not published yet", not
  flat) — so fresh writing is ALWAYS computed as OI_t - OI_{t-3min}
  between our own snapshots, never from the BSE day-change field.
Transport: curl_cffi with Chrome TLS fingerprint + warm cookies from
https://www.bseindia.com/ (plain requests gets 403 behind Akamai).
Run with the project venv: ~/workspace/trading-bot/.venv/bin/python

Status: DRAFT written Sat 21 Nov 2026, tested offline on a synthetic
payload. NEVER tested live — market was closed. First live test is
Mon 23 Nov 2026 09:15 IST. SENSEX expiry is Thursday, next is
26 Nov 2026 (monthly), so Monday is NOT an expiry day for SENSEX.
Lot 20, strike step 100. Demo only — no real money.
"""
import json, os, sys, time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
BASE = os.path.expanduser("~/workspace/trading-bot/intraday")
API = "https://api.bseindia.com/BseIndiaAPI/api/DerivOptionChain/w"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
HEADERS = {
    "User-Agent": UA,
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.bseindia.com/derivatives/OptionChain",
    "Origin": "https://www.bseindia.com",
}
SCRIP_CD = 1  # SENSEX

try:
    from curl_cffi import requests as _req
    _IMPERSONATE = "chrome"
except ImportError:
    import requests as _req
    _IMPERSONATE = None


def _num(v):
    try:
        return float(v) if v is not None and v != "" else 0
    except (TypeError, ValueError):
        return 0


def _upcoming_thursdays(count=6, now=None):
    now = now or datetime.now(IST)
    out, d = [], now.date()
    while len(out) < count:
        if d.weekday() == 3:  # Thursday
            out.append(d)
        d += timedelta(days=1)
    return out


def _fresh_session():
    s = _req.Session(impersonate=_IMPERSONATE) if _IMPERSONATE else _req.Session()
    s.headers.update(HEADERS)
    try:
        s.get("https://www.bseindia.com/", timeout=12)
    except Exception:
        pass  # warm-up is best-effort; the API call itself decides
    return s


def fetch_rows(session, expiry_date):
    """One DerivOptionChain call. Returns (rows, as_of, status_note)."""
    params = {"scrip_cd": SCRIP_CD, "ProductType": "IO",
              "Expiry": expiry_date.strftime("%d %b %Y")}
    r = session.get(API, params=params, timeout=20)
    body = r.text or ""
    if r.status_code in (401, 403) or body.lstrip().startswith("<"):
        raise LookupError(f"BSE HTTP {r.status_code} (blocked/HTML, "
                          f"body starts: {body[:80]!r})")
    if not body.lstrip().startswith(("{", "[")):
        raise LookupError(f"BSE has no endpoint at DerivOptionChain/w "
                          f"(body starts: {body[:80]!r})")
    j = json.loads(body)
    return j.get("Table") or [], (j.get("ASON") or [{}])[0].get("DT_TM"), j


def summarise(rows, expiry_date):
    if not rows:
        return None
    spot, ce_oi, pe_oi = None, 0, 0
    oi = {}
    for row in rows:
        k = _num(row.get("Strike_Price"))
        if not k:
            continue
        if spot is None:
            spot = _num(row.get("UlaValue")) or None
        ce, pe = _num(row.get("C_Open_Interest")), _num(row.get("Open_Interest"))
        ce_oi += ce
        pe_oi += pe
        oi[k] = {"CE": ce, "PE": pe,
                 "CE_ltp": _num(row.get("C_Last_Trd_Price")),
                 "PE_ltp": _num(row.get("Last_Trd_Price"))}
    if not oi:
        return None
    support = max(oi.items(), key=lambda x: x[1]["PE"])[0]
    resistance = max(oi.items(), key=lambda x: x[1]["CE"])[0]
    return dict(symbol="SENSEX", spot=spot,
                expiry=expiry_date.strftime("%d-%b-%Y"),
                pcr=round(pe_oi / ce_oi, 3) if ce_oi else 0,
                ce_oi=int(ce_oi), pe_oi=int(pe_oi),
                ce_chg_day=0, pe_chg_day=0,  # BSE day-change is 0 intraday — see header
                support=int(support), resistance=int(resistance))


def snapshot(expiry_hint=None):
    now = datetime.now(IST)
    day_dir = os.path.join(BASE, now.strftime("%Y-%m-%d"))
    os.makedirs(day_dir, exist_ok=True)
    session = _fresh_session()
    candidates = ([expiry_hint] if expiry_hint else []) + _upcoming_thursdays(6, now)
    probed = []
    for d in candidates:
        try:
            rows, as_of, raw = fetch_rows(session, d)
        except Exception as e:
            print(f"{now:%H:%M:%S} SENSEX {d:%d %b %Y} ERR {type(e).__name__} {e}", flush=True)
            probed.append(f"{d:%d-%b-%Y}:error")
            continue
        probed.append(f"{d:%d-%b-%Y}:{len(rows)} rows")
        if not rows:
            continue  # not a live expiry (or market closed) — try next Thursday
        s = summarise(rows, d)
        if s is None:
            print(f"{now:%H:%M:%S} SENSEX {d:%d %b %Y}: Table non-empty but unparsable", flush=True)
            continue
        fn = os.path.join(day_dir, f"{now:%H%M%S}_SENSEX.json")
        with open(fn, "w") as f:
            json.dump(raw, f)
        s["time"] = now.strftime("%H:%M:%S")
        summ = os.path.join(day_dir, "summary.csv")
        new = not os.path.exists(summ)
        with open(summ, "a") as f:
            if new:
                f.write("time,symbol,spot,expiry,pcr,ce_oi,pe_oi,ce_chg_day,pe_chg_day,support,resistance\n")
            f.write(f"{s['time']},{s['symbol']},{s['spot']},{s['expiry']},{s['pcr']},"
                    f"{s['ce_oi']},{s['pe_oi']},{s['ce_chg_day']},{s['pe_chg_day']},"
                    f"{s['support']},{s['resistance']}\n")
        print(f"{s['time']} SENSEX spot={s['spot']} PCR={s['pcr']} Sup={s['support']} "
              f"Res={s['resistance']} expiry={s['expiry']} as_of={as_of} saved {fn}", flush=True)
        return s
    print(f"{now:%H:%M:%S} SENSEX: no live expiry found. Probed: {probed}", flush=True)
    return None


if __name__ == "__main__":
    if "--loop" in sys.argv:
        while True:
            now = datetime.now(IST)
            if now.hour == 15 and now.minute > 35:
                print("Market band, recorder ruk raha hai", flush=True)
                break
            if (now.hour == 9 and now.minute >= 10) or now.hour in (10, 11, 12, 13, 14) \
                    or (now.hour == 15 and now.minute <= 35):
                snapshot()
            time.sleep(180)
    else:
        snapshot()
