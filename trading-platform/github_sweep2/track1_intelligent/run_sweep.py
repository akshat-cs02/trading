import json, time, os
import numpy as np, pandas as pd
from reimplement import load, walk_forward, trade, summarize, OUT

SIG = [0.0, 0.015, 0.03, 0.05, 0.08]
results = []
def run(sym, tf, windows, thr, tol, horizon, kind="lc", cap=40000, step=2, min_train=2.0, tag=""):
    key = f"{sym}_{tf}_{kind}_thr{thr}_tol{tol}_h{horizon}{tag}"
    cache = os.path.join(OUT, "scores", key + ".npz")
    df = load(sym, tf)
    t0 = time.time()
    if os.path.exists(cache):
        z = np.load(cache); score = z["score"]; acc = json.loads(str(z["acc"])); meta = json.loads(str(z["meta"]))
    else:
        r = walk_forward(df, windows, thr, tol, horizon, kind, train_cap=cap, step=step, min_train_years=min_train)
        score, acc = r["score"], r["acc"]
        meta = dict(folds=r["folds"], oos_start=r["oos_start"], oos_end=r["oos_end"], n_oos=r["n_oos"],
                    data_start=str(df.datetime_utc.iloc[0]), data_end=str(df.datetime_utc.iloc[-1]), rows=len(df))
        np.savez_compressed(cache, score=score, acc=json.dumps(acc), meta=json.dumps(meta))
    for st in SIG:
        tr, eq, dd = trade(df, score, sym, st)
        s = summarize(tr, eq, dd); s.pop("month_rows", None)
        row = dict(key=key, sym=sym, tf=tf, kind=kind, label_thr=thr, tol=tol, horizon=horizon,
                   sig_thr=st, auc_high=acc["high"]["auc"], auc_low=acc["low"]["auc"],
                   acc_high=acc["high"]["acc"]*100, acc_low=acc["low"]["acc"]*100,
                   base_high=acc["high"]["base"]*100, base_low=acc["low"]["base"]*100, **meta, **s)
        results.append(row)
    best = max([r for r in results if r["key"] == key], key=lambda r: r["final"])
    print(f"{key}: AUC {acc['high']['auc']:.3f}/{acc['low']['auc']:.3f} base {acc['high']['base']*100:.1f}% "
          f"bestSig {best['sig_thr']} final ${best['final']:.2f} win {best['win']:.1f}% trades {best['trades']} "
          f"mo {best['monthly_pct']:.2f}% worst {best['worst_month_pct']:.1f}% DD {best['dd']:.1f}% [{time.time()-t0:.0f}s]", flush=True)
    pd.DataFrame(results).to_csv(os.path.join(OUT, "results.csv"), index=False)
    return df, score

if __name__ == "__main__":
    # BTC
    for thr in [0.5, 1.0, 2.0, 3.0]:
        run("BTCUSDT", "M5", [1,5,10,15,60], thr, 0.2, 120, cap=60000, step=3, min_train=2.0)
    for thr in [0.5, 1.0, 2.0, 3.0]:
        run("BTCUSDT", "M15", [1,3,6,12,24,60], thr, 0.2, 48, cap=60000, step=2, min_train=2.0)
    for thr in [0.5, 1.0, 2.0, 3.0]:
        run("BTCUSDT", "H1", [1,3,6,12,24,168], thr, 0.05, 24, cap=26280, step=1, min_train=2.0)
    run("BTCUSDT", "H1", [1,3,6,12,24,168], 2.0, 0.2, 24, cap=26280, step=1, min_train=2.0)
    run("BTCUSDT", "H1", [1,3,6,12,24,168], 3.0, 0.05, 24, kind="svc", cap=6000, step=4, min_train=2.0, tag="_smalltrain")
    run("BTCUSDT", "H1", [1,3,6,12,24,168], 1.0, 0.05, 24, kind="gb", cap=26280, step=1, min_train=2.0)
    # Forex + gold
    for sym in ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD", "XAUUSD"]:
        thrs = [0.25, 0.5, 1.0] if sym == "XAUUSD" else [0.1, 0.25, 0.5]
        for thr in thrs:
            run(sym, "M15", [1,3,6,12,24,60], thr, 0.2, 48, cap=40000, step=3, min_train=3.0)
        for thr in thrs:
            run(sym, "H1", [1,3,6,12,24,168], thr, 0.2, 24, cap=26280, step=1, min_train=8.0)
    print("DONE", len(results))
