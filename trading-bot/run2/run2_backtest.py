#!/usr/bin/env python3
"""
OI-First NIFTY Backtest v1 -> v2 (iterative)
Method (NO lookahead):
  - Day T close ke baad, Day T ke option chain (nearest expiry) se OI features banao
  - Un features se Day T+1 ke liye prediction: CALL / PUT / NO TRADE + strike (ATM)
  - Day T+1 ke asli NIFTY move (close-to-close) se match karo = chart matching
  - Sath me ATM option premium proxy: T close pe buy, T+1 close pe sell
  - Galat predictions ko categories me todo, phir v2 rules me sudhar karke dobara chalao
Data: NSE FO Bhavcopy (UDiFF format, Jul-2024 ke baad wala). Isiliye range Jun-2025 se shuru.
"""
import urllib.request, zipfile, io, csv, os, sys, json, time
from datetime import date, timedelta
from collections import defaultdict

OUT = os.path.expanduser("~/workspace/trading-bot/run2")
FEAT = os.path.join(OUT, "features_run2.csv")
START = date(2024, 1, 2)   # Run 2: UDiFF format verified live 2024-01-02 se chalta hai
END = date(2026, 11, 20)   # last verified trading day
HEADERS = {'User-Agent': 'Mozilla/5.0'}

def download(d):
    ds = d.strftime("%Y%m%d")
    # UDiFF format
    url = f"https://nsearchives.nseindia.com/content/fo/BhavCopy_NSE_FO_0_0_0_{ds}_F_0000.csv.zip"
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.read()
    except Exception:
        return None

def parse_day(d, blob):
    z = zipfile.ZipFile(io.BytesIO(blob))
    rows = list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding='utf-8')))
    nifty = [r for r in rows if r.get('TckrSymb') == 'NIFTY']
    if not nifty:
        return None
    expiries = sorted(set(r['XpryDt'] for r in nifty if r.get('XpryDt')))
    if not expiries:
        return None
    expiry = expiries[0]
    chain = [r for r in nifty if r['XpryDt'] == expiry and r.get('OptnTp') in ('CE', 'PE')]
    if not chain:
        return None
    spot = None
    for r in chain:
        if r.get('UndrlygPric'):
            spot = float(r['UndrlygPric']); break
    if spot is None:
        return None
    oi = {}
    for r in chain:
        k = float(r['StrkPric'])
        oi.setdefault(k, {'CE': 0.0, 'PE': 0.0, 'CE_chg': 0.0, 'PE_chg': 0.0,
                          'CE_close': 0.0, 'PE_close': 0.0})
        oi[k][r['OptnTp']] = float(r['OpnIntrst'] or 0)
        oi[k][r['OptnTp'] + '_chg'] = float(r['ChngInOpnIntrst'] or 0)
        oi[k][r['OptnTp'] + '_close'] = float(r['ClsPric'] or 0)
    ce_oi = sum(v['CE'] for v in oi.values()); pe_oi = sum(v['PE'] for v in oi.values())
    ce_chg = sum(v['CE_chg'] for v in oi.values()); pe_chg = sum(v['PE_chg'] for v in oi.values())
    # near-spot writing (spot ke 600 points ke andar)
    pe_chg_near = sum(v['PE_chg'] for k, v in oi.items() if spot - 600 <= k <= spot + 200)
    ce_chg_near = sum(v['CE_chg'] for k, v in oi.items() if spot - 200 <= k <= spot + 600)
    support = max(oi.items(), key=lambda x: x[1]['PE'])[0]
    resistance = max(oi.items(), key=lambda x: x[1]['CE'])[0]
    # max pain
    def pain(S):
        t = 0.0
        for k, v in oi.items():
            if S > k: t += v['CE'] * (S - k)
            if S < k: t += v['PE'] * (k - S)
        return t
    max_pain = min(sorted(oi.keys()), key=pain)
    # ATM strike (50-point grid)
    atm = round(spot / 50) * 50
    atm_ce = oi.get(float(atm), {}).get('CE_close', 0.0)
    atm_pe = oi.get(float(atm), {}).get('PE_close', 0.0)
    # futures: nearest expiry, OptnTp blank
    fut_oi_chg = 0.0; fut_close = 0.0
    for r in nifty:
        if r['XpryDt'] == expiry and (r.get('OptnTp') in ('', None)) and 'FUT' in (r.get('FinInstrmNm') or ''):
            fut_oi_chg = float(r['ChngInOpnIntrst'] or 0); fut_close = float(r['ClsPric'] or 0)
    return dict(date=d.isoformat(), expiry=expiry, spot=spot, ce_oi=ce_oi, pe_oi=pe_oi,
                pcr=round(pe_oi / ce_oi, 3) if ce_oi else 0, ce_chg=ce_chg, pe_chg=pe_chg,
                pe_chg_near=pe_chg_near, ce_chg_near=ce_chg_near, support=support,
                resistance=resistance, max_pain=max_pain, atm=atm, atm_ce_close=atm_ce,
                atm_pe_close=atm_pe, fut_oi_chg=fut_oi_chg, fut_close=fut_close)

def build_features():
    done = {}
    if os.path.exists(FEAT):
        with open(FEAT) as f:
            for row in csv.DictReader(f):
                done[row['date']] = row
    rows = list(done.values())
    d = START; fetched = 0
    while d <= END:
        if d.weekday() < 5 and d.isoformat() not in done:
            blob = download(d)
            if blob:
                try:
                    rec = parse_day(d, blob)
                except Exception as e:
                    rec = None; print("parse err", d, e, flush=True)
                if rec:
                    rows.append(rec); fetched += 1
                    print(f"{d} spot={rec['spot']} pcr={rec['pcr']} sup={rec['support']} res={rec['resistance']}", flush=True)
            time.sleep(0.15)
        d += timedelta(days=1)
    rows.sort(key=lambda x: x['date'])
    if rows:
        with open(FEAT, 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"FEATURES DONE: {len(rows)} trading days, {fetched} new", flush=True)
    return rows

# ---------- Prediction rules ----------
def predict_v1(f, prev):
    """Original v1: total OI change + PCR + support/resistance distance"""
    score = 0.0; reasons = []
    if f['pe_chg'] > 3_000_000 and f['pe_chg'] > f['ce_chg']:
        score += 2; reasons.append("PE writing zyada")
    if f['ce_chg'] > 3_000_000 and f['ce_chg'] > f['pe_chg']:
        score -= 2; reasons.append("CE writing zyada")
    if f['ce_chg'] < -3_000_000:
        score += 1; reasons.append("CE unwinding")
    if f['pe_chg'] < -3_000_000:
        score -= 1; reasons.append("PE unwinding")
    if f['pcr'] > 1.3: score += 1; reasons.append(f"PCR high {f['pcr']}")
    if f['pcr'] < 0.7: score -= 1; reasons.append(f"PCR low {f['pcr']}")
    if prev and f['support'] > prev['support']: score += 1; reasons.append("Support shift up")
    if prev and f['resistance'] < prev['resistance']: score -= 1; reasons.append("Resistance shift down")
    return score, reasons

def predict_v2(f, prev):
    """Improved v2: NEAR-spot writing ko asli signal mano (door ke strikes noise hain),
    PCR extreme pe ulta caution, Max Pain pull expiry ke paas, support/resistance se
    distance dekh ke - deewar ke bilkul paas trade mat karo."""
    score = 0.0; reasons = []
    # 1) Near-spot fresh writing - sabse important
    if f['pe_chg_near'] > 2_000_000 and f['pe_chg_near'] > f['ce_chg_near']:
        score += 2.5; reasons.append("Spot ke paas PE writing (writers support bana rahe)")
    if f['ce_chg_near'] > 2_000_000 and f['ce_chg_near'] > f['pe_chg_near']:
        score -= 2.5; reasons.append("Spot ke paas CE writing (writers resistance bana rahe)")
    if f['ce_chg_near'] < -2_000_000:
        score += 1.5; reasons.append("Paas wali CE unwinding (deewar toot rahi)")
    if f['pe_chg_near'] < -2_000_000:
        score -= 1.5; reasons.append("Paas wali PE unwinding (support kamzor)")
    # 2) Support / resistance shift
    if prev:
        if f['support'] > prev['support']: score += 1.5; reasons.append("Support upar shift")
        if f['support'] < prev['support']: score -= 1.0; reasons.append("Support neeche shift")
        if f['resistance'] < prev['resistance']: score -= 1.5; reasons.append("Resistance neeche shift")
        if f['resistance'] > prev['resistance']: score += 1.0; reasons.append("Resistance upar shift (jagah khuli)")
    # 3) PCR - extreme pe contrarian caution (v1 ki galti sudhari)
    if 0.9 <= f['pcr'] <= 1.4: score += 0.5 if f['pe_chg_near'] >= f['ce_chg_near'] else -0.5; reasons.append(f"PCR normal {f['pcr']}")
    elif f['pcr'] > 1.6: score -= 0.5; reasons.append(f"PCR extreme high {f['pcr']} - overcrowded, caution")
    elif f['pcr'] < 0.6: score += 0.5; reasons.append(f"PCR extreme low {f['pcr']} - oversold, caution")
    # 4) Deewar se distance: resistance se <150 door hote hue CALL mat do (aur ulta)
    if f['resistance'] - f['spot'] < 150 and score > 0:
        score -= 1.5; reasons.append("Resistance bohot paas hai - CALL risky")
    if f['spot'] - f['support'] < 150 and score < 0:
        score += 1.5; reasons.append("Support bohot paas hai - PUT risky")
    return score, reasons


def predict_v3(f, prev):
    """RECONSTRUCTION (REPORT.md se, original v3 code save nahi tha):
    CALL sirf jab teeno mile: support upar shift + spot ke paas fresh PE writing
    + support-resistance band >= 800. Baaki sab NO TRADE. PUT kabhi nahi."""
    band = f['resistance'] - f['support']
    if prev and f['support'] > prev['support'] and f['pe_chg_near'] > 2_000_000 and band >= 800:
        return 3.0, ["Support shift up", "Near PE writing", f"Band {band:.0f} >= 800"]
    return 0.0, []

def predict_v3_pcr(f, prev):
    """v3 + PCR > 1 filter (REPORT: 22 signals pe 68.2%, sample chhota)."""
    band = f['resistance'] - f['support']
    if prev and f['support'] > prev['support'] and f['pe_chg_near'] > 2_000_000 and band >= 800 and f['pcr'] > 1:
        return 3.0, ["Support shift up", "Near PE writing", f"Band {band:.0f} >= 800", f"PCR {f['pcr']} > 1"]
    return 0.0, []

def evaluate(rows, fn, thresh=3.0):
    out = []
    for i in range(len(rows) - 1):
        f = {k: (float(v) if k not in ('date', 'expiry') else v) for k, v in rows[i].items()}
        prev = None
        if i > 0:
            prev = {k: (float(v) if k not in ('date', 'expiry') else v) for k, v in rows[i - 1].items()}
        nxt = rows[i + 1]
        score, reasons = fn(f, prev)
        sig = 'CALL' if score >= thresh else ('PUT' if score <= -thresh else 'NO TRADE')
        actual_move = float(nxt['spot']) - f['spot']
        actual_pct = actual_move / f['spot'] * 100
        actual_dir = 'UP' if actual_pct > 0.15 else ('DOWN' if actual_pct < -0.15 else 'FLAT')
        correct = None
        if sig == 'CALL': correct = (actual_dir == 'UP')
        if sig == 'PUT': correct = (actual_dir == 'DOWN')
        # ATM premium proxy: aaj close pe buy, kal usi strike ke close pe sell (expiry same ho tabhi valid)
        prem_pnl = None
        if sig in ('CALL', 'PUT') and nxt['expiry'] == rows[i]['expiry']:
            # kal ki chain me wahi strike dhoondo - features me sirf kal ka ATM hai, isliye proxy:
            # kal ke ATM premium se tulna approximate hai; sahi hisab ke liye strike-wise file chahiye.
            # v1 run ke liye direction accuracy hi main metric hai.
            prem_pnl = None
        out.append(dict(date=f['date'], spot=f['spot'], score=round(score, 2), signal=sig,
                        reasons="; ".join(reasons), next_spot=float(nxt['spot']),
                        actual_pct=round(actual_pct, 3), actual_dir=actual_dir, correct=correct,
                        expiry=f['expiry'], pcr=f['pcr'], support=f['support'], resistance=f['resistance']))
    return out

def summarise(name, res):
    traded = [r for r in res if r['signal'] in ('CALL', 'PUT')]
    wins = [r for r in traded if r['correct']]
    calls = [r for r in traded if r['signal'] == 'CALL']; puts = [r for r in traded if r['signal'] == 'PUT']
    cw = [r for r in calls if r['correct']]; pw = [r for r in puts if r['correct']]
    # galtiyon ka breakdown
    wrong = [r for r in traded if not r['correct']]
    flat_wrong = [r for r in wrong if r['actual_dir'] == 'FLAT']
    s = dict(version=name, total_days=len(res), signals=len(traded),
             calls=len(calls), puts=len(puts), no_trade=len(res) - len(traded),
             wins=len(wins), accuracy=round(len(wins) / len(traded) * 100, 1) if traded else 0,
             call_accuracy=round(len(cw) / len(calls) * 100, 1) if calls else 0,
             put_accuracy=round(len(pw) / len(puts) * 100, 1) if puts else 0,
             wrong=len(wrong), wrong_on_flat_days=len(flat_wrong))
    print(json.dumps(s, indent=1), flush=True)
    return s

if __name__ == '__main__':
    rows = build_features()
    if len(rows) < 30:
        print("Not enough data"); sys.exit(1)
    r1 = evaluate(rows, predict_v1)
    s1 = summarise("v1", r1)
    with open(os.path.join(OUT, "predictions_v1.csv"), 'w', newline='') as fp:
        w = csv.DictWriter(fp, fieldnames=list(r1[0].keys())); w.writeheader(); w.writerows(r1)
    r2 = evaluate(rows, predict_v2)
    s2 = summarise("v2_improved", r2)
    with open(os.path.join(OUT, "predictions_v2.csv"), 'w', newline='') as fp:
        w = csv.DictWriter(fp, fieldnames=list(r2[0].keys())); w.writeheader(); w.writerows(r2)
    r3 = evaluate(rows, predict_v3)
    s3 = summarise("v3_confluence_band800_CALLonly_reconstructed", r3)
    with open(os.path.join(OUT, "predictions_v3.csv"), 'w', newline='') as fp:
        w = csv.DictWriter(fp, fieldnames=list(r3[0].keys())); w.writeheader(); w.writerows(r3)
    r3p = evaluate(rows, predict_v3_pcr)
    s3p = summarise("v3_pcr_gt1", r3p)
    with open(os.path.join(OUT, "predictions_v3_pcr.csv"), 'w', newline='') as fp:
        w = csv.DictWriter(fp, fieldnames=list(r3p[0].keys())); w.writeheader(); w.writerows(r3p)
    # period split: purana (2024-01..2025-05) vs naya (2025-06..2026-11) - overfit/stability check
    import json as _json
    split = {}
    for name, res in [("v2", r2), ("v3", r3), ("v3_pcr", r3p)]:
        for label, cond in [("2024_Jan-May2025", lambda d: d < "2025-06-02"),
                            ("2025_Jun-Nov2026", lambda d: d >= "2025-06-02")]:
            sub = [r for r in res if cond(r['date'])]
            tr = [r for r in sub if r['signal'] in ('CALL', 'PUT')]
            wn = [r for r in tr if r['correct']]
            split[f"{name}_{label}"] = dict(days=len(sub), signals=len(tr),
                accuracy=round(len(wn)/len(tr)*100, 1) if tr else 0)
    print("PERIOD_SPLIT:", _json.dumps(split, indent=1), flush=True)
    with open(os.path.join(OUT, "run2_summary.json"), 'w') as fp:
        _json.dump({"v1": s1, "v2": s2, "v3": s3, "v3_pcr": s3p, "period_split": split}, fp, indent=1)
    # galat predictions ke samples v2 ke
    wrong2 = [r for r in r2 if r['signal'] in ('CALL', 'PUT') and not r['correct']][:15]
    print("\nV2 GALAT SAMPLES:", flush=True)
    for r in wrong2:
        print(f" {r['date']} signal={r['signal']} score={r['score']} actual={r['actual_dir']} {r['actual_pct']}% | {r['reasons']}", flush=True)
    with open(os.path.join(OUT, "backtest_summary.json"), 'w') as fp:
        json.dump({"v1": s1, "v2": s2}, fp, indent=1)
    print("BACKTEST DONE", flush=True)
