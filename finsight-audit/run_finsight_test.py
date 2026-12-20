#!/usr/bin/env python3
"""
FinSight ML (XGBoost half) — honest re-test on OUR data.

What this is:
  Faithful re-implementation of FinSight's XGBoost pipeline
  (backend/app/training/dataset_builder.py + train_xgboost.py +
   backend/app/training/evaluate.py), adapted ONLY in data loading:
  the repo fetches daily OHLCV from yfinance; here we load our local CSVs.
  Strategy logic (features, horizon=1, 80/20 time split, XGB params) is
  unchanged. `ta` library is NOT installed here, so the 20 base features
  are re-implemented in pure pandas (EMA/SMA/RSI-Wilder/MACD/BB/ATR) —
  numerically equivalent to `ta` up to floating-point details.

  LSTM half is NOT run: TensorFlow is not installed and training 3-seed
  40-epoch LSTMs on this 1.5-CPU VM is not practical. The repo's live
  prediction is an LSTM+XGB ensemble, so these XGB-only numbers are an
  UPPER-BOUND-FREE standalone test of the XGB leg — see REPORT.md.

  Two scaler variants are run:
    (A) clean: MinMaxScaler fit on TRAIN only (correct, no leakage)
    (B) repo-faithful: MinMaxScaler fit on ALL rows incl. test
        (train_xgboost.py does `MinMaxScaler().fit(X_all[:, chosen_idx])`
         for the final scaler — test-distribution leakage, inflates a bit)
  Deviations from repo final model (documented): plain
  reg:squarederror objective (repo uses a direction-weighted custom
  objective + interaction constraints for the final fit), no Optuna
  (repo defaults n_estimators=300, max_depth=5, lr=0.05 used instead),
  no quantile/SHAP artefacts.

Data (local only, nothing downloaded):
  Daily: H1 ForexSB CSVs aggregated to UTC daily bars, 2021-11-29..2026-11-27
  H1:    ForexSB H1 CSVs directly, same 5y window.
  Symbols: EURUSD, GBPUSD, USDJPY, AUDUSD, USDCAD, XAUUSD (spot).

Metrics per symbol/variant:
  Repo's evaluate_regression directional accuracy (sign of diff of
  consecutive PREDICTED closes vs sign of diff of consecutive ACTUAL
  closes — note: this is NOT trade direction, see REPORT.md),
  PROPER directional accuracy (sign(pred-close_t) vs sign(close_{t+1}-close_t)),
  persistence baseline (always predict close_t), RMSE/MAE/MAPE/R2,
  and a direction strategy: +1 if pred>close_t else -1, earns actual
  next-bar return, no leverage, no costs (costs would only make it worse).
"""
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FOREXSB = os.path.expanduser("~/workspace/forex-gold/forexsb")
DAILY_YAHOO = os.path.expanduser("~/workspace/forex-gold")
OUT = os.path.join(HERE, "results")
os.makedirs(OUT, exist_ok=True)

SYMBOLS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "XAUUSD"]
START = "2021-11-29"
END = "2026-11-27"

FEATURE_COLS = [
    "open", "high", "low", "close", "volume", "daily_return",
    "sma_20", "sma_50", "ema_20", "ema_50",
    "rsi_14", "macd", "macd_signal", "macd_hist",
    "bb_upper", "bb_middle", "bb_lower",
    "atr_14", "volatility_20", "trend_strength",
]


def load_h1(symbol):
    p = os.path.join(FOREXSB, f"{symbol}_H1.csv")
    df = pd.read_csv(p, parse_dates=["datetime_utc"])
    df = df.rename(columns={"datetime_utc": "dt"})
    return df


def aggregate_daily(h1):
    h1 = h1.copy()
    h1["date"] = h1["dt"].dt.date
    g = h1.groupby("date")
    daily = pd.DataFrame({
        "open": g["open"].first(),
        "high": g["high"].max(),
        "low": g["low"].min(),
        "close": g["close"].last(),
        "volume": g["volume"].sum(),
    })
    daily.index = pd.to_datetime(daily.index)
    daily.index.name = "date"
    # Repo trains on yfinance daily bars = Mon-Fri trading days only.
    # ForexSB H1 also contains Sat/Sun bars — drop them for the D1 test
    # so the daily series matches the repo's (and Yahoo's) calendar.
    daily = daily[daily.index.day_of_week < 5]
    return daily


def engineer_features(df):
    """Replicates dataset_builder.engineer_features (base 20 cols)."""
    df = df.copy()
    close, high, low, vol = df["close"], df["high"], df["low"], df["volume"]
    df["daily_return"] = close.pct_change()
    df["sma_20"] = close.rolling(20).mean()
    df["sma_50"] = close.rolling(50).mean()
    df["ema_20"] = close.ewm(span=20, adjust=False).mean()
    df["ema_50"] = close.ewm(span=50, adjust=False).mean()
    # RSI-14, Wilder smoothing (as in `ta`)
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    avg_loss = loss.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["rsi_14"] = 100 - 100 / (1 + rs)
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    df["macd"] = ema12 - ema26
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["macd_hist"] = df["macd"] - df["macd_signal"]
    sma20 = close.rolling(20).mean()
    sd20 = close.rolling(20).std()
    df["bb_upper"] = sma20 + 2 * sd20
    df["bb_middle"] = sma20
    df["bb_lower"] = sma20 - 2 * sd20
    tr = pd.concat([
        high - low,
        (high - close.shift(1)).abs(),
        (low - close.shift(1)).abs(),
    ], axis=1).max(axis=1)
    df["atr_14"] = tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    df["volatility_20"] = df["daily_return"].rolling(20).std()
    df["trend_strength"] = close / df["sma_50"]
    return df


def build_xy(df):
    feat = engineer_features(df)
    feat = feat.dropna()
    X = feat[FEATURE_COLS].to_numpy(dtype=np.float64)
    y = feat["close"].shift(-1).loc[feat.index].to_numpy(dtype=np.float64)
    valid = ~np.isnan(y)
    return X[valid], y[valid], feat.index[valid], feat["close"].to_numpy(dtype=np.float64)[valid]


def repo_directional_accuracy(y_true, y_pred):
    dt = np.sign(np.diff(y_true))
    dp = np.sign(np.diff(y_pred))
    return float(np.mean(dt == dp)) if len(dt) else 0.0


def max_dd(equity):
    peak = np.maximum.accumulate(equity)
    dd = (equity - peak) / np.where(peak == 0, 1e-9, peak)
    return float(-dd.min()) if len(dd) else 0.0


def evaluate_symbol(symbol, df, label, variant_scaler):
    from sklearn.preprocessing import MinMaxScaler
    import xgboost as xgb

    X, y, idx, close_t = build_xy(df)
    n = len(X)
    split = int(n * 0.8)
    if n < 200 or split < 50 or n - split < 20:
        return {"symbol": symbol, "tf": label, "error": f"too few rows: {n}"}
    if variant_scaler == "repo_all":
        scaler = MinMaxScaler().fit(X)
    else:
        scaler = MinMaxScaler().fit(X[:split])
    Xs = scaler.transform(X)
    Xtr, Xte, ytr, yte = Xs[:split], Xs[split:], y[:split], y[split:]
    ctr_te = close_t[split:]
    model = xgb.XGBRegressor(n_estimators=300, max_depth=5, learning_rate=0.05,
                             objective="reg:squarederror", random_state=42,
                             tree_method="hist", n_jobs=-1)
    model.fit(Xtr, ytr)
    pred = model.predict(Xte)
    err = yte - pred
    rmse = float(np.sqrt(np.mean(err ** 2)))
    mae = float(np.mean(np.abs(err)))
    mape = float(np.mean(np.abs(err) / np.abs(yte)) * 100)
    ss_res = float(np.sum(err ** 2))
    ss_tot = float(np.sum((yte - np.mean(yte)) ** 2))
    r2 = 1 - ss_res / ss_tot if ss_tot > 1e-10 else 0.0
    # Proper direction: predicted move from today's close vs actual move
    pred_dir = np.sign(pred - ctr_te)
    true_dir = np.sign(yte - ctr_te)
    mask = true_dir != 0
    proper_acc = float(np.mean(pred_dir[mask] == true_dir[mask])) if mask.sum() else 0.0
    # Persistence baseline: predict close_t -> direction = 0 (no move); use
    # "up-day rate" as the no-skill benchmark for proper accuracy
    up_rate = float(np.mean(true_dir[mask] > 0)) if mask.sum() else 0.0
    persist_acc = max(up_rate, 1 - up_rate)  # best constant guess
    # Direction strategy, no leverage, no costs
    sig = np.where(pred > ctr_te, 1.0, -1.0)
    ret = sig * (yte - ctr_te) / ctr_te
    wins = ret > 0
    equity = np.cumprod(1 + ret)
    net_ret = float(equity[-1] - 1) if len(equity) else 0.0
    # Sharpe annualisation: D1 -> 252; H1 -> ~24*5 bars/week * 52 = 6240/yr
    per_year = 252 if label == "D1" else 6240
    sharpe = float(ret.mean() / ret.std() * math.sqrt(per_year)) if ret.std() > 0 else 0.0
    return {
        "symbol": symbol, "tf": label, "scaler": variant_scaler,
        "rows_total": int(n), "rows_train": int(split), "rows_test": int(n - split),
        "test_from": str(idx[split].date()) if hasattr(idx[split], "date") else str(idx[split]),
        "test_to": str(idx[-1].date()) if hasattr(idx[-1], "date") else str(idx[-1]),
        "rmse": round(rmse, 6), "mae": round(mae, 6), "mape": round(mape, 4),
        "r2": round(float(r2), 4),
        "dir_acc_repo_def": round(repo_directional_accuracy(yte, pred), 4),
        "dir_acc_proper": round(proper_acc, 4),
        "persistence_best_constant": round(persist_acc, 4),
        "up_day_rate": round(up_rate, 4),
        "n_signals": int(len(ret)),
        "win_rate": round(float(np.mean(wins)), 4),
        "n_wins": int(wins.sum()), "n_losses": int((~wins).sum()),
        "avg_win_pct": round(float(ret[wins].mean() * 100), 4) if wins.any() else 0.0,
        "avg_loss_pct": round(float(ret[~wins].mean() * 100), 4) if (~wins).any() else 0.0,
        "net_return_pct": round(net_ret * 100, 2),
        "max_drawdown_pct": round(max_dd(equity) * 100, 2),
        "sharpe": round(sharpe, 2),
    }


def main():
    only = sys.argv[1:] or None
    results = []
    for symbol in SYMBOLS:
        if only and symbol not in only:
            continue
        h1 = load_h1(symbol)
        h1w = h1[(h1["dt"] >= START) & (h1["dt"] < "2026-11-28")]
        daily = aggregate_daily(h1w)
        print(f"[{symbol}] daily bars {len(daily)} ({daily.index[0].date()}..{daily.index[-1].date()}), "
              f"H1 bars {len(h1w)}", flush=True)
        for label, df in (("D1", daily), ("H1", h1w.set_index("dt"))):
            df = df[["open", "high", "low", "close", "volume"]].copy()
            for variant in ("clean_train", "repo_all"):
                r = evaluate_symbol(symbol, df, label, variant)
                results.append(r)
                print(f"  {label} {variant}: dir_proper={r.get('dir_acc_proper')} "
                      f"dir_repo={r.get('dir_acc_repo_def')} win={r.get('win_rate')} "
                      f"net={r.get('net_return_pct')}% dd={r.get('max_drawdown_pct')}% "
                      f"n_test={r.get('rows_test')}", flush=True)
    with open(os.path.join(OUT, "xgb_results.json"), "w") as f:
        json.dump(results, f, indent=2)
    print("WROTE", os.path.join(OUT, "xgb_results.json"))


if __name__ == "__main__":
    main()
