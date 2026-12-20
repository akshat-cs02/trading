#!/usr/bin/env python3
"""
Intraday Option Chain Recorder
Har 3 minute NSE live chain ka snapshot save karta hai taaki hamara apna
intraday OI database bane (historical intraday chain free me nahi milta).
Somvaar 23 Nov 2026, 9:15 IST se pehla live test/run.

Endpoints (order me try honge):
 1. https://www.nseindia.com/api/option-chain-v3?type=Indices&symbol=NIFTY
 2. Browser fallback (haath se / alag script se) - yahan sirf API wala hai
Snapshot: intraday/YYYY-MM-DD/HHMMSS_SYMBOL.json + summary.csv me ek row
"""
import urllib.request, http.cookiejar, json, gzip, os, sys, time
from datetime import datetime

BASE = os.path.expanduser("~/workspace/trading-bot/intraday")
HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36',
           'Accept': 'application/json', 'Accept-Language': 'en-US,en;q=0.9',
           'Accept-Encoding': 'gzip', 'Referer': 'https://www.nseindia.com/option-chain'}

def make_opener():
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    req = urllib.request.Request('https://www.nseindia.com/option-chain', headers=HEADERS)
    op.open(req, timeout=30).read()
    return op

def fetch_chain(op, symbol):
    url = f'https://www.nseindia.com/api/option-chain-v3?type=Indices&symbol={symbol}'
    req = urllib.request.Request(url, headers=HEADERS)
    r = op.open(req, timeout=30)
    data = r.read()
    if data[:2] == b'\x1f\x8b':
        data = gzip.decompress(data)
    j = json.loads(data)
    return j

def _row_expiry(d):
    # v3 rows have carried both names over time: 'expiryDate' (sample
    # responses) and 'expiryDates' (what NseIndiaApi v5 reads). Accept either.
    return d.get('expiryDate') or d.get('expiryDates')

def summarise(j, symbol):
    # v3 shape seen in the wild varies: records.data (old sample) vs
    # filtered.data (NseIndiaApi v5 compile path) vs top-level data.
    # The v3 endpoint has NEVER returned live data in our tests yet
    # (weekend => {}), so parse tolerantly instead of assuming one shape.
    rec = j.get('records') or {}
    data = rec.get('data') or (j.get('filtered') or {}).get('data') or j.get('data') or []
    if not data:
        return None
    expiries = rec.get('expiryDates') or j.get('expiryDates') or []
    if not expiries:
        expiries = sorted({_row_expiry(d) for d in data if _row_expiry(d)})
    expiry = expiries[0] if expiries else None
    # Spot: records.underlyingValue exists in live v3 (NseIndiaApi reads
    # it), but the published v3 sample omits it and only carries
    # underlyingValue inside each CE/PE leg. Fall back to the legs.
    spot = rec.get('underlyingValue') or j.get('underlyingValue')
    ce_oi = pe_oi = ce_chg = pe_chg = 0
    oi = {}
    for d in data:
        if expiry is not None and _row_expiry(d) != expiry:
            continue
        k = d.get('strikePrice')
        ce = d.get('CE') or {}; pe = d.get('PE') or {}
        if spot is None:
            spot = ce.get('underlyingValue') or pe.get('underlyingValue')
        ce_oi += ce.get('openInterest', 0); pe_oi += pe.get('openInterest', 0)
        ce_chg += ce.get('changeinOpenInterest', 0); pe_chg += pe.get('changeinOpenInterest', 0)
        oi[k] = {'CE': ce.get('openInterest', 0), 'PE': pe.get('openInterest', 0),
                 'CE_chg': ce.get('changeinOpenInterest', 0), 'PE_chg': pe.get('changeinOpenInterest', 0)}
    if not oi:
        return None
    support = max(oi.items(), key=lambda x: x[1]['PE'])[0]
    resistance = max(oi.items(), key=lambda x: x[1]['CE'])[0]
    return dict(symbol=symbol, spot=spot, expiry=expiry, pcr=round(pe_oi / ce_oi, 3) if ce_oi else 0,
                ce_oi=ce_oi, pe_oi=pe_oi, ce_chg_day=ce_chg, pe_chg_day=pe_chg,
                support=support, resistance=resistance)

def snapshot(symbols=('NIFTY', 'BANKNIFTY')):
    now = datetime.now()
    day_dir = os.path.join(BASE, now.strftime('%Y-%m-%d'))
    os.makedirs(day_dir, exist_ok=True)
    op = make_opener()
    rows = []
    for sym in symbols:
        try:
            j = fetch_chain(op, sym)
            s = summarise(j, sym)
            if s is None:
                # Log the shape we got so Monday debugging is possible:
                # {} on weekends is expected; a populated-but-unparsed
                # response on a trading day is a parser bug, not "no data".
                keys = list(j.keys()) if isinstance(j, dict) else type(j).__name__
                rec_keys = list((j.get('records') or {}).keys()) if isinstance(j, dict) else []
                print(f"{now:%H:%M:%S} {sym}: khaali/unparsed data (top keys={keys} records keys={rec_keys})", flush=True)
                continue
            fn = os.path.join(day_dir, f"{now:%H%M%S}_{sym}.json")
            with open(fn, 'w') as f:
                json.dump(j, f)
            s['time'] = now.strftime('%H:%M:%S')
            rows.append(s)
            print(f"{s['time']} {sym} spot={s['spot']} PCR={s['pcr']} Sup={s['support']} Res={s['resistance']} saved {fn}", flush=True)
        except Exception as e:
            print(f"{now:%H:%M:%S} {sym} ERR {type(e).__name__} {e}", flush=True)
    if rows:
        summ = os.path.join(day_dir, 'summary.csv')
        new = not os.path.exists(summ)
        with open(summ, 'a') as f:
            if new:
                f.write('time,symbol,spot,expiry,pcr,ce_oi,pe_oi,ce_chg_day,pe_chg_day,support,resistance\n')
            for s in rows:
                f.write(f"{s['time']},{s['symbol']},{s['spot']},{s['expiry']},{s['pcr']},{s['ce_oi']},{s['pe_oi']},{s['ce_chg_day']},{s['pe_chg_day']},{s['support']},{s['resistance']}\n")
    return rows

if __name__ == '__main__':
    if '--loop' in sys.argv:
        # 09:10 - 15:35 IST ke beech har 3 min (chalane wali machine ki local time = IST maan ke)
        while True:
            now = datetime.now()
            if now.hour == 15 and now.minute > 35:
                print("Market band, recorder ruk raha hai", flush=True); break
            if (now.hour == 9 and now.minute >= 10) or now.hour in (10, 11, 12, 13, 14) or (now.hour == 15 and now.minute <= 35):
                snapshot()
            time.sleep(180)
    else:
        snapshot()
