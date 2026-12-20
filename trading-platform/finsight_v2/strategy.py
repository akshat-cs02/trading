#!/usr/bin/env python3
"""
FinSight ICT logic — clean-room reimplementation (pandas/numpy only).

Source of the logic (READ only, repo code never executed/imported):
  ~/workspace/finsight/backend/app/services/signal_service.py
  ~/workspace/finsight/backend/app/services/indicators_service.py
  ~/workspace/finsight/backend/app/services/prediction_service.py
  ~/workspace/finsight/REPORT.md, CLASSIFIER_TEST.md

What signal_service.py actually contains (and what is reimplemented here):
  * Per-asset strategy mapping: EURUSD/GBPUSD/USDJPY/USDCAD -> "MSS_OrderBlock",
    AUDUSD + gold (repo: GC=F futures; here XAUUSD SPOT per user rule) -> "RSI_OTE",
    BTC/ETH/TSLA -> "BOS_FVG" (not in our universe; implemented for completeness).
  * Kill zones (UTC): LONDON 07:00-10:00, NY 13:00-16:00. In the repo these only
    add confidence points; they do NOT block signals.
  * HTF daily bias: close > EMA20 > EMA50 -> BULLISH, close < EMA20 < EMA50 ->
    BEARISH, else NEUTRAL. In the repo this only adds confidence; no hard filter.
  * Confidence: 50 + 20 (HTF aligned) + 15 (kill zone) + 10 (RSI in zone:
    BUY 40<RSI<65, SELL 35<RSI<60) + 5 (ATR > 1.2x its 20-bar mean), cap 98.
  * Levels: SL = 1.5*ATR, TP = 2.5*ATR in signal/prediction service (RR 1.67);
    the repo ICT backtests used TP = 2R (REPORT.md §5). Default here: TP=2R,
    RR is a parameter.
  * RSI/HTF fallback when ICT says HOLD exists in the repo for dashboard
    display only (confidence 35, NOT persisted). It is NOT traded here.

IMPORTANT SIMPLIFICATION / FIDELITY NOTE:
  signal_service.py delegates the actual ICT detection to
  backtesting_service.get_live_signal(), which was outside the allowed read
  set for this task. REPORT.md §5 records that the repo's live rules are
  simplified vs textbook ICT ("OTE is an EMA-band proxy, not a 62-79% Fib
  retracement; order-block detection is largely a candle-colour pattern").
  The detectors below are therefore a clean, documented reconstruction of the
  NAMED concepts (BOS/CHOCH-MSS, order block, FVG, liquidity sweep, RSI+EMA
  OTE proxy) using standard definitions — faithful to everything visible in
  signal_service.py, but the exact internal thresholds of get_live_signal
  could not be verified. Every threshold used is stated in code.

Detector definitions (bar i = last CLOSED bar; entry = open of bar i+1):
  * Swing high/low: 5-bar fractal (high[i] highest of i-2..i+2), usable only
    after confirmation at i+2 (no lookahead).
  * BOS: close crosses the last confirmed swing high (bullish) / swing low
    (bearish). MSS/CHOCH = BOS against the previous BOS direction.
  * Order block: last opposite-colour candle within the 5 bars before the
    BOS bar; zone = that candle's [low, high].
  * FVG: bullish low[i] > high[i-2] (bearish mirrored), checked on BOS bar.
  * Liquidity sweep: within 10 bars before BOS, a wick beyond the prior
    opposite swing (sell-side sweep before bullish BOS) closing back inside.
  * MSS_OrderBlock entry: after BOS with an OB, first retrace touching the
    OB zone within 20 bars -> signal at that bar, entry next open. Once only.
  * RSI_OTE entry: EMA21/EMA55 trend + price dipping to the EMA21 band
    (low <= EMA21 + 0.25*ATR, close > EMA21 for longs) + RSI14 in 40-65 and
    rising (mirror for shorts). Cooldown 16 bars between signals/symbol.
  * BOS_FVG entry: BOS bar that also leaves an FVG in the BOS direction.

Exits (backtest harness): SL 1.5*ATR, TP = RR * SL distance, same-day exit
by 21:00 UTC, SL-first if both hit in one bar (M5 sub-bar path used for M15
trades when M5 data exists, 2024+).

CLI (standalone, runs on any PC with pandas/numpy):
  python strategy.py --data-dir <dir with SYM_M15.csv etc> --tf M15 \
      --symbols EURUSD,GBPUSD,USDJPY,AUDUSD,USDCAD,XAUUSD --out signals.csv
  CSV format expected: datetime_utc,open,high,low,close,volume (UTC bar-open).
  HTF bias needs SYM_D1.csv in the same dir (optional; NEUTRAL if absent).
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np
import pandas as pd

# Repo mapping (signal_service.ASSET_STRATEGY), gold spot instead of GC=F.
ASSET_STRATEGY = {
    "EURUSD": "MSS_OrderBlock",
    "GBPUSD": "MSS_OrderBlock",
    "USDJPY": "MSS_OrderBlock",
    "USDCAD": "MSS_OrderBlock",
    "AUDUSD": "RSI_OTE",
    "XAUUSD": "RSI_OTE",
}
DEFAULT_STRATEGY = "MSS_OrderBlock"


# ---------------------------------------------------------------- indicators
def ema(s: pd.Series, span: int) -> pd.Series:
    return s.ewm(span=span, adjust=False, min_periods=span).mean()


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    d = close.diff()
    gain = d.clip(lower=0).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    loss = (-d.clip(upper=0)).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    pc = df["close"].shift(1)
    tr = pd.concat([df["high"] - df["low"], (df["high"] - pc).abs(),
                    (df["low"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()


def kill_zone(hour: int) -> str:
    if 7 <= hour < 10:
        return "LONDON"
    if 13 <= hour < 16:
        return "NY"
    return "NONE"


def confidence(direction: int, rsi_val: float, htf_bias: str, kz: str,
               atr_ratio: float) -> float:
    """Verbatim formula from signal_service._compute_confidence."""
    score = 50.0
    if (direction > 0 and htf_bias == "BULLISH") or (direction < 0 and htf_bias == "BEARISH"):
        score += 20
    if kz in ("LONDON", "NY"):
        score += 15
    if direction > 0 and 40 < rsi_val < 65:
        score += 10
    elif direction < 0 and 35 < rsi_val < 60:
        score += 10
    if atr_ratio > 1.2:
        score += 5
    return min(score, 98.0)


def htf_bias_series(d1: pd.DataFrame) -> pd.Series:
    """Daily bias per repo rule, shifted 1 day (only completed days used)."""
    close = d1["close"]
    e20, e50 = ema(close, 20), ema(close, 50)
    bias = pd.Series("NEUTRAL", index=d1.index, dtype=object)
    bias[(close > e20) & (e20 > e50)] = "BULLISH"
    bias[(close < e20) & (e20 < e50)] = "BEARISH"
    return bias.shift(1)


def h4_trend_series(h4: pd.DataFrame) -> pd.Series:
    """+1/-1/0 from EMA21 vs EMA55 on completed H4 bars (for addon tests)."""
    e21, e55 = ema(h4["close"], 21), ema(h4["close"], 55)
    t = pd.Series(0, index=h4.index)
    t[(h4["close"] > e21) & (e21 > e55)] = 1
    t[(h4["close"] < e21) & (e21 < e55)] = -1
    return t


# ------------------------------------------------------------------- signals
def generate_signals(df: pd.DataFrame, symbol: str,
                     d1_bias: pd.Series | None = None,
                     h4_trend: pd.Series | None = None,
                     start: str = "2018-01-01") -> pd.DataFrame:
    """Return candidate signals for one symbol/timeframe.

    df indexed by UTC bar-open timestamps with open/high/low/close/volume.
    One row per signal: trigger bar time (entry = next bar open), direction,
    strategy, confidence, confluence components, ATR, RSI, HTF bias, etc.
    """
    strategy = ASSET_STRATEGY.get(symbol, DEFAULT_STRATEGY)
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    times = df.index
    n = len(df)
    atr_s = atr(df)
    atr_v = atr_s.to_numpy(float)
    atr_ratio = (atr_s / atr_s.rolling(20).mean()).to_numpy(float)
    atr_pct = atr_s.rolling(500, min_periods=100).rank(pct=True).to_numpy(float)
    rsi_v = rsi(df["close"]).to_numpy(float)
    ema21 = ema(df["close"], 21).to_numpy(float)
    ema55 = ema(df["close"], 55).to_numpy(float)

    if d1_bias is not None:
        bias_by_day = d1_bias.copy()
        bias_by_day.index = pd.DatetimeIndex(bias_by_day.index).normalize()
        bias_v = bias_by_day.reindex(times.normalize()).fillna("NEUTRAL").to_numpy(object)
    else:
        bias_v = np.array(["NEUTRAL"] * n, dtype=object)
    if h4_trend is not None:
        # last H4 bar that has fully closed before this bar opens
        h4_close_times = pd.DatetimeIndex(h4_trend.index) + pd.Timedelta(hours=4)
        pos = np.searchsorted(h4_close_times.values, times.values, side="right") - 1
        h4_v = np.where(pos >= 0, h4_trend.to_numpy(float)[np.clip(pos, 0, None)], 0.0)
    else:
        h4_v = np.zeros(n)

    start_ts = pd.Timestamp(start, tz="UTC") if times.tz is not None else pd.Timestamp(start)

    rows = []
    last_swing_high = last_swing_low = np.nan
    last_bos_dir = 0
    pending = None          # dict for MSS_OrderBlock retrace watch
    cooldown_until = -1

    def emit(i, direction, components, extra=None):
        kz = kill_zone(times[i].hour)
        conf = confidence(direction, rsi_v[i], bias_v[i], kz,
                          atr_ratio[i] if np.isfinite(atr_ratio[i]) else 1.0)
        row = {
            "symbol": symbol, "strategy": strategy,
            "signal_time": times[i], "bar_idx": i, "direction": direction,
            "confidence": conf, "components": components,
            "score": conf + 5 * components,
            "atr": atr_v[i], "rsi": rsi_v[i], "htf_bias": bias_v[i],
            "h4_trend": int(h4_v[i]), "kill_zone": kz,
            "atr_pct": atr_pct[i], "close": c[i],
            "ema21_dist_atr": (c[i] - ema21[i]) / atr_v[i] if atr_v[i] > 0 else np.nan,
        }
        if extra:
            row.update(extra)
        rows.append(row)

    for i in range(60, n - 1):
        # confirm fractal swing centred at i-2
        j = i - 2
        if h[j] == max(h[j - 2:j + 3]):
            last_swing_high = h[j]
        if l[j] == min(l[j - 2:j + 3]):
            last_swing_low = l[j]
        if times[i] < start_ts or not np.isfinite(atr_v[i]) or atr_v[i] <= 0:
            continue

        # ---- BOS detection (close crossing last confirmed swing) ----
        bos = 0
        if np.isfinite(last_swing_high) and c[i - 1] <= last_swing_high < c[i]:
            bos = 1
        elif np.isfinite(last_swing_low) and c[i - 1] >= last_swing_low > c[i]:
            bos = -1

        if bos != 0:
            is_mss = (last_bos_dir != 0 and bos != last_bos_dir)
            # order block: last opposite-colour candle in prior 5 bars
            ob = None
            for k in range(i - 1, max(i - 6, 0), -1):
                if (bos > 0 and c[k] < o[k]) or (bos < 0 and c[k] > o[k]):
                    ob = (l[k], h[k])
                    break
            # FVG on BOS bar
            fvg = (bos > 0 and l[i] > h[i - 2]) or (bos < 0 and h[i] < l[i - 2])
            # liquidity sweep in prior 10 bars (wick beyond opposite swing,
            # close back inside) — swing level approximated by 20-bar extreme
            sweep = False
            if bos > 0:
                ref = np.min(l[max(0, i - 30):i - 10]) if i > 40 else np.nan
                sweep = bool(np.isfinite(ref) and np.min(l[i - 10:i]) < ref
                             and c[i - 1] > ref)
            else:
                ref = np.max(h[max(0, i - 30):i - 10]) if i > 40 else np.nan
                sweep = bool(np.isfinite(ref) and np.max(h[i - 10:i]) > ref
                             and c[i - 1] < ref)
            displacement = abs(c[i] - o[i]) > 0.5 * atr_v[i]
            comps = int(is_mss) + int(ob is not None) + int(fvg) + int(sweep) + int(displacement)
            extra = {"is_mss": is_mss, "has_ob": ob is not None, "has_fvg": bool(fvg),
                     "has_sweep": sweep, "displacement": bool(displacement)}
            if strategy == "MSS_OrderBlock" and ob is not None:
                pending = {"dir": bos, "ob_lo": ob[0], "ob_hi": ob[1],
                           "expiry": i + 20, "components": comps, "extra": extra}
            elif strategy == "BOS_FVG" and fvg and i > cooldown_until:
                emit(i, bos, comps, extra)
                cooldown_until = i + 16
            last_bos_dir = bos

        # ---- MSS_OrderBlock retrace trigger ----
        if pending is not None:
            if i > pending["expiry"]:
                pending = None
            elif strategy == "MSS_OrderBlock" and i > cooldown_until:
                d = pending["dir"]
                touched = (d > 0 and l[i] <= pending["ob_hi"] and c[i] >= pending["ob_lo"]) or \
                          (d < 0 and h[i] >= pending["ob_lo"] and c[i] <= pending["ob_hi"])
                if touched:
                    emit(i, d, pending["components"], pending["extra"])
                    cooldown_until = i + 16
                    pending = None

        # ---- RSI_OTE (EMA-band proxy, per REPORT.md) ----
        if strategy == "RSI_OTE" and i > cooldown_until and np.isfinite(rsi_v[i]):
            long_ok = (ema21[i] > ema55[i] and c[i] > ema21[i]
                       and l[i] <= ema21[i] + 0.25 * atr_v[i]
                       and 40 <= rsi_v[i] <= 65 and rsi_v[i] > rsi_v[i - 1])
            short_ok = (ema21[i] < ema55[i] and c[i] < ema21[i]
                        and h[i] >= ema21[i] - 0.25 * atr_v[i]
                        and 35 <= rsi_v[i] <= 60 and rsi_v[i] < rsi_v[i - 1])
            if long_ok or short_ok:
                d = 1 if long_ok else -1
                kz = kill_zone(times[i].hour)
                comps = 1 + int(kz != "NONE") + int(
                    (d > 0 and bias_v[i] == "BULLISH") or (d < 0 and bias_v[i] == "BEARISH"))
                emit(i, d, comps, {"is_mss": False, "has_ob": False,
                                   "has_fvg": False, "has_sweep": False,
                                   "displacement": False})
                cooldown_until = i + 16

    return pd.DataFrame(rows)


def load_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["datetime_utc"])
    df = df.rename(columns={"datetime_utc": "time"}).set_index("time").sort_index()
    if df.index.tz is None:
        df.index = df.index.tz_localize("UTC")
    return df[~df.index.duplicated(keep="last")]


def main(argv=None):
    ap = argparse.ArgumentParser(description="FinSight clean-room ICT signal generator")
    ap.add_argument("--data-dir", required=True, help="dir with SYM_TF.csv files")
    ap.add_argument("--tf", default="M15", choices=["M15", "H1"])
    ap.add_argument("--symbols", default="EURUSD,GBPUSD,USDJPY,AUDUSD,USDCAD,XAUUSD")
    ap.add_argument("--start", default="2018-01-01")
    ap.add_argument("--out", default="signals.csv")
    args = ap.parse_args(argv)

    all_rows = []
    for sym in [s.strip() for s in args.symbols.split(",") if s.strip()]:
        path = os.path.join(args.data_dir, f"{sym}_{args.tf}.csv")
        if not os.path.exists(path):
            print(f"skip {sym}: {path} not found", file=sys.stderr)
            continue
        df = load_csv(path)
        d1_path = os.path.join(args.data_dir, f"{sym}_D1.csv")
        bias = htf_bias_series(load_csv(d1_path)) if os.path.exists(d1_path) else None
        sig = generate_signals(df, sym, d1_bias=bias, start=args.start)
        sig["tf"] = args.tf
        all_rows.append(sig)
        print(f"{sym} {args.tf}: {len(sig)} signals")
    out = pd.concat(all_rows, ignore_index=True) if all_rows else pd.DataFrame()
    out.to_csv(args.out, index=False)
    print(f"wrote {len(out)} signals -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
