#!/usr/bin/env python3
"""
Run 3 — feature builder for the OLD-format NSE FO Bhavcopy (2022-2023).

Why this file exists (22 Nov 2026, Sunday):
  Run 2 showed the v3 CALL rule was overfit on Jun 2025-Nov 2026 (61.1% recent
  vs 29.5% Jan 2024-May 2025). The honest next test is the rule on data it was
  never selected on: 2022-2023. Two facts verified live before writing this:
  - Old-format FO bhavcopy downloads fine for 2022 AND 2023
    (archives.nseindia.com/content/historical/DERIVATIVES/YYYY/MON/foDDMONYYYYbhav.csv.zip,
     checked 03-Jan-2022, 30-Dec-2022, 02-Jan-2023, 01-Jun-2023 — all HTTP 200).
  - It has NO underlying-price column, but the official daily index file
    archives.nseindia.com/content/indices/ind_close_all_DDMMYYYY.csv carries
    'Nifty 50' Closing Index Value (checked: 03-Jan-2022 -> 17625.7).
    That is the spot used here — NOT the futures close (03-Jan-2022 futures
    closed 17677.95, ~52 pts premium; using it would shift the ATM strike).

Method matches run2 exactly (no lookahead): Day T close OI -> Day T+1 prediction,
matched on Day T+1 spot close. Same feature names as run2/features_run2.csv so
the same predict_v1/v2/v3 functions apply unchanged.
"""
import urllib.request, zipfile, io, csv, os, sys, json, time
from datetime import date, timedelta
from collections import defaultdict

sys.path.insert(0, os.path.expanduser("~/workspace/trading-bot/run2"))
from run2_backtest import predict_v1, predict_v2, predict_v3, predict_v3_pcr, evaluate, summarise

OUT = os.path.expanduser("~/workspace/trading-bot/run3")
FEAT = os.path.join(OUT, "features_run3.csv")
START = date(2022, 1, 3)
END = date(2023, 12, 29)
HEADERS = {'User-Agent': 'Mozilla/5.0'}
MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']

def download(url):
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.read()
    except Exception:
        return None

def fetch_spot(d):
    """Official NIFTY 50 close from NSE daily index file."""
    ds = d.strftime("%d%m%Y")
    blob = download(f"https://archives.nseindia.com/content/indices/ind_close_all_{ds}.csv")
    if not blob:
        return None
    try:
        rows = list(csv.DictReader(io.StringIO(blob.decode('utf-8', errors='replace'))))
    except Exception:
        return None
    for r in rows:
        if (r.get('Index Name') or '').strip() == 'Nifty 50':
            try:
                return float(r['Closing Index Value'])
            except Exception:
                return None
    return None

def parse_day(d, blob, spot):
    z = zipfile.ZipFile(io.BytesIO(blob))
    rows = list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding='utf-8')))
    nifty = [r for r in rows if r.get('SYMBOL') == 'NIFTY' and r.get('INSTRUMENT') == 'OPTIDX']
    if not nifty:
        return None
    # NOTE: expiry strings are '06-Jan-2022' — plain sorted() would pick '03-Feb-2022'
    # over '27-Jan-2022' (string order, not date order). Parse to dates and take min.
    from datetime import datetime as _dt
    expiries = sorted(set(r['EXPIRY_DT'] for r in nifty if r.get('EXPIRY_DT')),
                      key=lambda s: _dt.strptime(s, '%d-%b-%Y'))
    if not expiries:
        return None
    expiry = expiries[0]
    chain = [r for r in nifty if r['EXPIRY_DT'] == expiry and r.get('OPTION_TYP') in ('CE', 'PE')]
    if not chain:
        return None
    oi = {}
    for r in chain:
        k = float(r['STRIKE_PR'])
        oi.setdefault(k, {'CE': 0.0, 'PE': 0.0, 'CE_chg': 0.0, 'PE_chg': 0.0,
                          'CE_close': 0.0, 'PE_close': 0.0})
        oi[k][r['OPTION_TYP']] = float(r['OPEN_INT'] or 0)
        oi[k][r['OPTION_TYP'] + '_chg'] = float(r['CHG_IN_OI'] or 0)
        oi[k][r['OPTION_TYP'] + '_close'] = float(r['CLOSE'] or 0)
    ce_oi = sum(v['CE'] for v in oi.values()); pe_oi = sum(v['PE'] for v in oi.values())
    ce_chg = sum(v['CE_chg'] for v in oi.values()); pe_chg = sum(v['PE_chg'] for v in oi.values())
    pe_chg_near = sum(v['PE_chg'] for k, v in oi.items() if spot - 600 <= k <= spot + 200)
    ce_chg_near = sum(v['CE_chg'] for k, v in oi.items() if spot - 200 <= k <= spot + 600)
    support = max(oi.items(), key=lambda x: x[1]['PE'])[0]
    resistance = max(oi.items(), key=lambda x: x[1]['CE'])[0]
    def pain(S):
        t = 0.0
        for k, v in oi.items():
            if S > k: t += v['CE'] * (S - k)
            if S < k: t += v['PE'] * (k - S)
        return t
    max_pain = min(sorted(oi.keys()), key=pain)
    atm = round(spot / 50) * 50
    atm_ce = oi.get(float(atm), {}).get('CE_close', 0.0)
    atm_pe = oi.get(float(atm), {}).get('PE_close', 0.0)
    fut_oi_chg = 0.0; fut_close = 0.0
    for r in rows:
        if r.get('SYMBOL') == 'NIFTY' and r.get('INSTRUMENT') == 'FUTIDX' and r.get('EXPIRY_DT') == expiry:
            fut_oi_chg = float(r['CHG_IN_OI'] or 0); fut_close = float(r['CLOSE'] or 0); break
    return dict(date=d.isoformat(), expiry=expiry, spot=spot, ce_oi=ce_oi, pe_oi=pe_oi,
                pcr=round(pe_oi / ce_oi, 3) if ce_oi else 0, ce_chg=ce_chg, pe_chg=pe_chg,
                pe_chg_near=pe_chg_near, ce_chg_near=ce_chg_near, support=support,
                resistance=resistance, max_pain=max_pain, atm=atm, atm_ce_close=atm_ce,
                atm_pe_close=atm_pe, fut_oi_chg=fut_oi_chg, fut_close=fut_close)

def fetch_one(d):
    """One trading day: FO bhavcopy + index close -> feature row or None."""
    mon = MONTHS[d.month - 1]
    url = (f"https://archives.nseindia.com/content/historical/DERIVATIVES/"
           f"{d.year}/{mon}/fo{d.day:02d}{mon}{d.year}bhav.csv.zip")
    blob = download(url)
    if not blob:
        return d.isoformat(), None
    spot = fetch_spot(d)
    if not spot:
        print("no spot", d, flush=True)
        return d.isoformat(), None
    try:
        rec = parse_day(d, blob, spot)
    except Exception as e:
        print("parse err", d, e, flush=True)
        rec = None
    if rec:
        print(f"{d} spot={rec['spot']} pcr={rec['pcr']} sup={rec['support']} res={rec['resistance']}", flush=True)
    return d.isoformat(), rec

def build_features(start=START, end=END):
    done = {}
    if os.path.exists(FEAT):
        with open(FEAT) as f:
            for row in csv.DictReader(f):
                done[row['date']] = row
    rows = list(done.values())
    todo = []
    d = start
    while d <= end:
        if d.weekday() < 5 and d.isoformat() not in done:
            todo.append(d)
        d += timedelta(days=1)
    # Threaded fetch: NSE archives are slow (~2s/file); 6 workers cut the
    # ~500-day 2022-2023 pull from ~45 min to ~8 min. Same URLs, same parsing.
    from concurrent.futures import ThreadPoolExecutor
    fetched = 0; missing = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        for iso, rec in ex.map(fetch_one, todo):
            if rec:
                rows.append(rec); fetched += 1
            else:
                missing.append(iso)
    rows.sort(key=lambda x: x['date'])
    if rows:
        with open(FEAT, 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"FEATURES DONE: {len(rows)} trading days, {fetched} new, missing={missing}", flush=True)
    return rows

if __name__ == '__main__':
    sample = os.environ.get('RUN3_SAMPLE')
    if sample:
        # e.g. RUN3_SAMPLE=2022-01-31 -> only build Jan 2022, to a separate file
        FEAT = os.path.join(OUT, "features_run3_sample_jan2022.csv")
        rows = build_features(START, date.fromisoformat(sample))
    else:
        rows = build_features()
    if len(rows) < 30:
        print("Not enough data"); sys.exit(1)
    results = {}
    for name, fn, fname in [("v1", predict_v1, "predictions_v1.csv"),
                            ("v2_improved", predict_v2, "predictions_v2.csv"),
                            ("v3_confluence_band800_CALLonly_reconstructed", predict_v3, "predictions_v3.csv"),
                            ("v3_pcr_gt1", predict_v3_pcr, "predictions_v3_pcr.csv")]:
        r = evaluate(rows, fn)
        results[name] = summarise(name, r)
        outname = ("predictions_sample_" + fname) if sample else fname
        with open(os.path.join(OUT, outname), 'w', newline='') as fp:
            w = csv.DictWriter(fp, fieldnames=list(r[0].keys())); w.writeheader(); w.writerows(r)
    with open(os.path.join(OUT, "run3_summary.json" if not sample else "run3_sample_summary.json"), 'w') as f:
        json.dump(results, f, indent=1)
    print(json.dumps(results, indent=1))
