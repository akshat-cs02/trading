#!/usr/bin/env python3
"""
FinSight follow-up: direction CLASSIFIER test (the repo's own unused leg).

Why: REPORT.md §8(a) — the repo ships build_xgb_classifier (binary:logistic,
P(next close > current close)) but nothing calls it; the tested leg was a price
REGRESSOR with direction derived as pred > close. This test asks the honest
next question: does training directly on direction fix the ~48-50% coin toss?

Method (kept comparable to run_finsight_test.py):
  - Same 20 features (engineer_features), same symbols, same 5y window
    (2021-11-29..2026-11-27), same 80/20 TIME-based split, same test window.
  - Same XGB params as the repo defaults: 300 trees, depth 5, lr 0.05.
  - Scaler fit on TRAIN only (clean — the repo's fit-on-all leak was worth
    0.000 in the regressor test, so only the clean variant is run here).
  - Target y = 1 if close_{t+1} > close_t else 0. Signal: long if p>0.5.
  - Extra check: accuracy on high-confidence predictions (|p-0.5|>=0.1 and
    >=0.2) — does filtering by confidence rescue any edge?
  - Breakeven cost per trade = mean return per trade: pay more than this
    per round trip and the strategy is net-negative even before slippage.
  - No costs in the headline net return (same as the regressor test).
  - LSTM still NOT run (same reason as REPORT.md §4).
"""
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_finsight_test as base  # noqa: E402

OUT = os.path.join(HERE, "results")
os.makedirs(OUT, exist_ok=True)


def build_xy_dir(df):
    feat = base.engineer_features(df)
    feat = feat.dropna()
    close = feat["close"].to_numpy(dtype=np.float64)
    nxt = feat["close"].shift(-1).to_numpy(dtype=np.float64)
    valid = ~np.isnan(nxt)
    X = feat[base.FEATURE_COLS].to_numpy(dtype=np.float64)[valid]
    y = (nxt[valid] > close[valid]).astype(int)
    return X, y, feat.index[valid], close[valid]


def max_dd(equity):
    peak = np.maximum.accumulate(equity)
    dd = (equity - peak) / np.where(peak == 0, 1e-9, peak)
    return float(-dd.min()) if len(dd) else 0.0


def evaluate(symbol, df, label):
    from sklearn.preprocessing import MinMaxScaler
    import xgboost as xgb

    X, y, idx, close_t = build_xy_dir(df)
    n = len(X)
    split = int(n * 0.8)
    if n < 200 or split < 50 or n - split < 20:
        return {"symbol": symbol, "tf": label, "error": f"too few rows: {n}"}
    scaler = MinMaxScaler().fit(X[:split])
    Xs = scaler.transform(X)
    Xtr, Xte, ytr, yte = Xs[:split], Xs[split:], y[:split], y[split:]
    ctr_te = close_t[split:]
    # Repo's build_xgb_classifier defaults, verbatim (backend/app/ml/xgboost_model.py)
    model = xgb.XGBClassifier(
        n_estimators=300, max_depth=5, learning_rate=0.05,
        objective="binary:logistic", eval_metric="logloss",
        random_state=42, tree_method="hist", n_jobs=-1,
    )
    model.fit(Xtr, ytr)
    proba = model.predict_proba(Xte)[:, 1]
    pred = (proba > 0.5).astype(int)
    acc = float(np.mean(pred == yte))
    up_rate = float(np.mean(yte == 1))
    persist = max(up_rate, 1 - up_rate)  # best constant guess
    # actual next-bar returns from the close series, aligned on feat index
    feat_idx = base.engineer_features(df).dropna().index
    close_s = df["close"].reindex(feat_idx)
    next_ret_all = close_s.pct_change().shift(-1).loc[idx].to_numpy(dtype=np.float64)
    next_ret = next_ret_all[split:]  # test rows only, matching pred/y_te
    sig = np.where(pred == 1, 1.0, -1.0)
    ret = sig * next_ret
    wins = ret > 0
    equity = np.cumprod(1 + ret)
    net_ret = float(equity[-1] - 1) if len(equity) else 0.0
    per_year = 252 if label == "D1" else 6240
    sharpe = float(ret.mean() / ret.std() * math.sqrt(per_year)) if ret.std() > 0 else 0.0
    conf = np.abs(proba - 0.5)
    hc10 = conf >= 0.1
    hc20 = conf >= 0.2
    return {
        "symbol": symbol, "tf": label, "scaler": "clean_train",
        "rows_total": int(n), "rows_train": int(split), "rows_test": int(n - split),
        "test_from": str(idx[split].date()) if hasattr(idx[split], "date") else str(idx[split]),
        "test_to": str(idx[-1].date()) if hasattr(idx[-1], "date") else str(idx[-1]),
        "dir_acc": round(acc, 4),
        "persistence_best_constant": round(persist, 4),
        "up_rate": round(up_rate, 4),
        "n_signals": int(len(ret)),
        "win_rate": round(float(np.mean(wins)), 4),
        "n_wins": int(wins.sum()), "n_losses": int((~wins).sum()),
        "avg_win_pct": round(float(ret[wins].mean() * 100), 4) if wins.any() else 0.0,
        "avg_loss_pct": round(float(ret[~wins].mean() * 100), 4) if (~wins).any() else 0.0,
        "mean_ret_per_trade_pct": round(float(ret.mean() * 100), 4),
        "breakeven_cost_per_trade_pct": round(float(ret.mean() * 100), 4),
        "net_return_pct": round(net_ret * 100, 2),
        "max_drawdown_pct": round(max_dd(equity) * 100, 2),
        "sharpe": round(sharpe, 2),
        "conf_ge_0.1_n": int(hc10.sum()),
        "conf_ge_0.1_acc": round(float(np.mean(pred[hc10] == yte[hc10])), 4) if hc10.sum() else None,
        "conf_ge_0.2_n": int(hc20.sum()),
        "conf_ge_0.2_acc": round(float(np.mean(pred[hc20] == yte[hc20])), 4) if hc20.sum() else None,
        "mean_proba": round(float(proba.mean()), 4),
    }


def main():
    only = sys.argv[1:] or None
    results = []
    for symbol in base.SYMBOLS:
        if only and symbol not in only:
            continue
        h1 = base.load_h1(symbol)
        h1w = h1[(h1["dt"] >= base.START) & (h1["dt"] < "2026-11-28")]
        daily = base.aggregate_daily(h1w)
        print(f"[{symbol}] daily {len(daily)}, H1 {len(h1w)}", flush=True)
        for label, df in (("D1", daily), ("H1", h1w.set_index("dt"))):
            df = df[["open", "high", "low", "close", "volume"]].copy()
            r = evaluate(symbol, df, label)
            results.append(r)
            print(f"  {label}: acc={r.get('dir_acc')} win={r.get('win_rate')} "
                  f"net={r.get('net_return_pct')}% dd={r.get('max_drawdown_pct')}% "
                  f"n={r.get('rows_test')} hc10={r.get('conf_ge_0.1_n')}@{r.get('conf_ge_0.1_acc')} "
                  f"hc20={r.get('conf_ge_0.2_n')}@{r.get('conf_ge_0.2_acc')}", flush=True)
    with open(os.path.join(OUT, "xgb_classifier_results.json"), "w") as f:
        json.dump(results, f, indent=2)
    print("WROTE", os.path.join(OUT, "xgb_classifier_results.json"))


if __name__ == "__main__":
    main()
