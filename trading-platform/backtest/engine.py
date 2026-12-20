"""Backtest engine: forex/gold/crypto, long+short, RR>=1, no lookahead.

Conventions
- Signal on closed bar i; entry at open of bar i+1.
- Intrabar: if SL and TP both touched in a bar, SL fills first (conservative).
- Gap through SL/TP: fill at bar open.
- Costs: round-trip % of entry price, converted to R (cost_pct*entry/sl_dist).
- One open position per symbol per strategy-config (signals skipped while in trade).
- Forex/gold bars >= 2026-12-02 dropped (partial bar on download day);
  crypto through 2026-12-01 complete bars.
"""
import os
import numpy as np
import pandas as pd

BASE = "/home/hatch/workspace/forex-gold"
SYMBOLS = ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD",
           "XAUUSD", "BTC", "ETH", "SOL"]
CRYPTO = {"BTC", "ETH", "SOL"}
FILEMAP = {"BTC": "BTCUSDT", "ETH": "ETHUSDT", "SOL": "SOLUSDT"}

COST_PCT = {  # round-trip, fraction of price
    "forex": {"D1": 0.0002, "H4": 0.0002, "H1": 0.0003},
    "gold":  {"D1": 0.0003, "H4": 0.0003, "H1": 0.0004},
    "crypto": {"D1": 0.0020, "H4": 0.0020, "H1": 0.0020},
}
MAX_HOLD = {"D1": 60, "H4": 120, "H1": 240}


def asset_class(sym):
    if sym in CRYPTO:
        return "crypto"
    if sym == "XAUUSD":
        return "gold"
    return "forex"


def load(sym, tf):
    if sym == "XAUUSD":
        name = {"D1": "XAUUSD_D1_long", "H4": "XAUUSD_H4", "H1": "XAUUSD_H1"}[tf]
        path = f"{BASE}/spot-max/{name}.csv"
    else:
        path = f"{BASE}/multi-asset/data/{FILEMAP.get(sym, sym)}_{tf}.csv"
    df = pd.read_csv(path, parse_dates=["datetime_utc"])
    df = df.rename(columns={"datetime_utc": "time"})
    df = df.drop_duplicates("time").sort_values("time").reset_index(drop=True)
    if sym not in CRYPTO:
        df = df[df.time < "2026-12-02"].reset_index(drop=True)
    return df


def atr(df, n=14):
    h, l, c = df.high.values, df.low.values, df.close.values
    pc = np.roll(c, 1); pc[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    out = np.full(len(df), np.nan)
    if len(df) > n:
        out[n] = tr[1:n + 1].mean()
        for i in range(n + 1, len(df)):
            out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


def ema(x, n):
    k = 2 / (n + 1)
    out = np.full(len(x), np.nan)
    if len(x) == 0:
        return out
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = x[i] * k + out[i - 1] * (1 - k)
    out[:n] = np.nan
    return out


def swings(df, k=2):
    """Fractal swing highs/lows. Swing at i is only CONFIRMED at bar i+k.
    Returns arrays swing_high_price[i], swing_low_price[i] = most recent
    confirmed swing as of bar i (nan until first)."""
    h, l = df.high.values, df.low.values
    n = len(df)
    sh = np.full(n, np.nan); sl = np.full(n, np.nan)
    last_h = np.nan; last_l = np.nan
    # confirm events: at bar j, swing centered j-k becomes known
    for j in range(n):
        i = j - k
        if i >= k:
            if h[i] == h[i - k:i + k + 1].max() and (h[i - k:i + k + 1] == h[i]).sum() == 1:
                last_h = h[i]
            if l[i] == l[i - k:i + k + 1].min() and (l[i - k:i + k + 1] == l[i]).sum() == 1:
                last_l = l[i]
        sh[j] = last_h; sl[j] = last_l
    return sh, sl


def rolling_max_prior(x, n):
    s = pd.Series(x)
    return s.shift(1).rolling(n).max().values


def rolling_min_prior(x, n):
    s = pd.Series(x)
    return s.shift(1).rolling(n).min().values


class Bars:
    def __init__(self, sym, tf):
        self.sym, self.tf = sym, tf
        df = load(sym, tf)
        self.df = df
        self.time = df.time.values
        self.o, self.h, self.l, self.c = (df.open.values, df.high.values,
                                          df.low.values, df.close.values)
        self.atr = atr(df)
        self.ema20 = ema(self.c, 20)
        self.ema50 = ema(self.c, 50)
        self.sh, self.sl_ = swings(df, 2)
        self.cost_pct = COST_PCT[asset_class(sym)][tf]
        self.max_hold = MAX_HOLD[tf]

    def __len__(self):
        return len(self.df)


# ---------------- signal generators ----------------
# Each returns list of (signal_idx, direction +1/-1, sl_price)
# sl_price may be None -> use 1.5*ATR.

def sig_donchian(b, n=20):
    hi = rolling_max_prior(b.h, n); lo = rolling_min_prior(b.l, n)
    out = []
    for i in range(n + 1, len(b) - 1):
        if np.isnan(b.atr[i]):
            continue
        if b.c[i] > hi[i] and b.c[i - 1] <= hi[i - 1]:
            out.append((i, 1, None))
        elif b.c[i] < lo[i] and b.c[i - 1] >= lo[i - 1]:
            out.append((i, -1, None))
    return out


def sig_ma_pullback(b):
    out = []
    for i in range(60, len(b) - 1):
        if np.isnan(b.ema50[i]) or np.isnan(b.atr[i]):
            continue
        up = b.ema20[i] > b.ema50[i] and b.c[i] > b.ema50[i]
        dn = b.ema20[i] < b.ema50[i] and b.c[i] < b.ema50[i]
        # pullback: prior bar touched EMA20, this bar closes back in trend dir
        if up and b.l[i - 1] <= b.ema20[i - 1] and b.c[i] > b.o[i] and b.c[i] > b.ema20[i]:
            out.append((i, 1, min(b.l[i - 1], b.l[i]) - 0.1 * b.atr[i]))
        elif dn and b.h[i - 1] >= b.ema20[i - 1] and b.c[i] < b.o[i] and b.c[i] < b.ema20[i]:
            out.append((i, -1, max(b.h[i - 1], b.h[i]) + 0.1 * b.atr[i]))
    return out


def sig_sr_break_retest(b, n=60, window=10):
    hi = rolling_max_prior(b.h, n); lo = rolling_min_prior(b.l, n)
    out = []
    pending = []  # (level, dir, expiry_idx)
    for i in range(n + 1, len(b) - 1):
        if np.isnan(b.atr[i]):
            continue
        if b.c[i] > hi[i] and b.c[i - 1] <= hi[i - 1]:
            pending.append((hi[i], 1, i + window))
        elif b.c[i] < lo[i] and b.c[i - 1] >= lo[i - 1]:
            pending.append((lo[i], -1, i + window))
        still = []
        for level, d, exp in pending:
            if i > exp:
                continue
            if d == 1 and b.l[i] <= level * 1.001 and b.c[i] > level and b.c[i] > b.o[i]:
                out.append((i, 1, level - 0.5 * b.atr[i]))
            elif d == -1 and b.h[i] >= level * 0.999 and b.c[i] < level and b.c[i] < b.o[i]:
                out.append((i, -1, level + 0.5 * b.atr[i]))
            else:
                still.append((level, d, exp))
        pending = still
    return out


def sig_trendline_break(b):
    """Resistance line through last two confirmed swing highs (lower highs);
    long on close above line. Mirror for support. Simplified: track swing
    points with their center index; line value extrapolated to bar i."""
    h, l = b.h, b.l
    k = 2
    pts_h, pts_l = [], []  # (center_idx, price), known k bars later
    out = []
    for j in range(len(b) - 1):
        i = j - k
        if i >= k:
            if h[i] == h[i - k:i + k + 1].max() and (h[i - k:i + k + 1] == h[i]).sum() == 1:
                pts_h.append((i, h[i]))
            if l[i] == l[i - k:i + k + 1].min() and (l[i - k:i + k + 1] == l[i]).sum() == 1:
                pts_l.append((i, l[i]))
        if j < 60 or np.isnan(b.atr[j]):
            continue
        if len(pts_h) >= 2:
            (x1, y1), (x2, y2) = pts_h[-2], pts_h[-1]
            if y2 < y1 and x2 > x1 and j - x2 <= 60:
                line = y2 + (y2 - y1) / (x2 - x1) * (j - x2)
                line_prev = y2 + (y2 - y1) / (x2 - x1) * (j - 1 - x2)
                if b.c[j] > line and b.c[j - 1] <= line_prev and b.c[j] > b.ema50[j]:
                    out.append((j, 1, b.l[j] - 0.1 * b.atr[j]))
                    pts_h = pts_h[-1:]
        if len(pts_l) >= 2:
            (x1, y1), (x2, y2) = pts_l[-2], pts_l[-1]
            if y2 > y1 and x2 > x1 and j - x2 <= 60:
                line = y2 + (y2 - y1) / (x2 - x1) * (j - x2)
                line_prev = y2 + (y2 - y1) / (x2 - x1) * (j - 1 - x2)
                if b.c[j] < line and b.c[j - 1] >= line_prev and b.c[j] < b.ema50[j]:
                    out.append((j, -1, b.h[j] + 0.1 * b.atr[j]))
                    pts_l = pts_l[-1:]
    return out


def sig_bos_displacement(b, bias=None):
    """Close beyond last confirmed swing with displacement body>=0.8ATR."""
    out = []
    for i in range(30, len(b) - 1):
        if np.isnan(b.atr[i]) or np.isnan(b.sh[i]) or np.isnan(b.sl_[i]):
            continue
        body = abs(b.c[i] - b.o[i])
        if body < 0.8 * b.atr[i]:
            continue
        if b.c[i] > b.sh[i] and b.c[i] > b.o[i] and b.c[i - 1] <= b.sh[i]:
            if bias is None or bias[i] >= 0:
                out.append((i, 1, b.l[i] - 0.1 * b.atr[i]))
        elif b.c[i] < b.sl_[i] and b.c[i] < b.o[i] and b.c[i - 1] >= b.sl_[i]:
            if bias is None or bias[i] <= 0:
                out.append((i, -1, b.h[i] + 0.1 * b.atr[i]))
    return out


def sig_liquidity_sweep(b, n=20):
    """Wick beyond prior n-bar high/low, close back inside (reclaim)."""
    hi = rolling_max_prior(b.h, n); lo = rolling_min_prior(b.l, n)
    out = []
    for i in range(n + 1, len(b) - 1):
        if np.isnan(b.atr[i]):
            continue
        if b.h[i] > hi[i] and b.c[i] < hi[i] and b.c[i] < b.o[i]:
            out.append((i, -1, b.h[i] + 0.1 * b.atr[i]))
        elif b.l[i] < lo[i] and b.c[i] > lo[i] and b.c[i] > b.o[i]:
            out.append((i, 1, b.l[i] - 0.1 * b.atr[i]))
    return out


def sig_fvg(b, valid=20):
    """Bullish FVG: low[i] > high[i-2]. Entry signal when price retraces
    into gap within `valid` bars and closes above gap mid. Mirror bearish."""
    out = []
    gaps = []  # (lo, hi, dir, expiry)
    for i in range(2, len(b) - 1):
        if np.isnan(b.atr[i]):
            continue
        if b.l[i] > b.h[i - 2] and (b.l[i] - b.h[i - 2]) > 0.1 * b.atr[i]:
            gaps.append((b.h[i - 2], b.l[i], 1, i + valid))
        if b.h[i] < b.l[i - 2] and (b.l[i - 2] - b.h[i]) > 0.1 * b.atr[i]:
            gaps.append((b.h[i], b.l[i - 2], -1, i + valid))
        still = []
        for lo, hi, d, exp in gaps:
            if i > exp:
                continue
            mid = (lo + hi) / 2
            if d == 1 and b.l[i] <= hi and b.c[i] > mid and b.c[i] > b.o[i]:
                out.append((i, 1, lo - 0.1 * b.atr[i]))
            elif d == -1 and b.h[i] >= lo and b.c[i] < mid and b.c[i] < b.o[i]:
                out.append((i, -1, hi + 0.1 * b.atr[i]))
            else:
                still.append((lo, hi, d, exp))
        gaps = still[-50:]
    return out


def sig_order_block(b, valid=30):
    """Displacement break of swing; OB = last opposite candle before the
    displacement leg (searched back up to 5 bars). Signal on retest of OB
    zone with close back in direction."""
    out = []
    zones = []  # (lo, hi, dir, expiry)
    for i in range(30, len(b) - 1):
        if np.isnan(b.atr[i]) or np.isnan(b.sh[i]) or np.isnan(b.sl_[i]):
            continue
        body = abs(b.c[i] - b.o[i])
        if body >= 0.8 * b.atr[i]:
            if b.c[i] > b.sh[i] and b.c[i] > b.o[i]:
                for j in range(i - 1, max(i - 6, 0), -1):
                    if b.c[j] < b.o[j]:
                        zones.append((b.l[j], b.h[j], 1, i + valid))
                        break
            elif b.c[i] < b.sl_[i] and b.c[i] < b.o[i]:
                for j in range(i - 1, max(i - 6, 0), -1):
                    if b.c[j] > b.o[j]:
                        zones.append((b.l[j], b.h[j], -1, i + valid))
                        break
        still = []
        for lo, hi, d, exp in zones:
            if i > exp:
                continue
            if d == 1 and b.l[i] <= hi and b.c[i] > hi and b.c[i] > b.o[i]:
                out.append((i, 1, lo - 0.1 * b.atr[i]))
            elif d == -1 and b.h[i] >= lo and b.c[i] < lo and b.c[i] < b.o[i]:
                out.append((i, -1, hi + 0.1 * b.atr[i]))
            else:
                still.append((lo, hi, d, exp))
        zones = still[-50:]
    return out


def sig_premium_discount(b, bias, n=60):
    """HTF bias + price in discount (<40% of n-bar range) + bullish close
    for longs; premium (>60%) + bearish close for shorts."""
    hi = pd.Series(b.h).rolling(n).max().values
    lo = pd.Series(b.l).rolling(n).min().values
    out = []
    for i in range(n, len(b) - 1):
        if np.isnan(b.atr[i]) or hi[i] == lo[i]:
            continue
        pos = (b.c[i] - lo[i]) / (hi[i] - lo[i])
        if bias[i] > 0 and pos < 0.4 and b.c[i] > b.o[i] and b.c[i] > b.h[i - 1]:
            out.append((i, 1, b.l[i] - 0.1 * b.atr[i]))
        elif bias[i] < 0 and pos > 0.6 and b.c[i] < b.o[i] and b.c[i] < b.l[i - 1]:
            out.append((i, -1, b.h[i] + 0.1 * b.atr[i]))
    return out


def sig_vol_breakout(b, n=10):
    """ATR contraction (5-bar mean TR < 0.7*ATR14) then close beyond
    prior n-bar high/low."""
    hi = rolling_max_prior(b.h, n); lo = rolling_min_prior(b.l, n)
    tr = b.h - b.l
    tr5 = pd.Series(tr).rolling(5).mean().values
    out = []
    for i in range(30, len(b) - 1):
        if np.isnan(b.atr[i]) or np.isnan(tr5[i - 1]):
            continue
        if tr5[i - 1] >= 0.7 * b.atr[i - 1]:
            continue
        if b.c[i] > hi[i]:
            out.append((i, 1, None))
        elif b.c[i] < lo[i]:
            out.append((i, -1, None))
    return out


def _session_ranges(b):
    """For H1 bars: Asian range (00-07 UTC) and London range (07-12 UTC)
    of the current UTC day, computed only from bars already closed."""
    times = pd.DatetimeIndex(b.time)
    hour = times.hour.values
    day = times.normalize().values
    return hour, day


def sig_killzone_sweep(b, start_h, end_h, range_hours):
    """During kill zone [start_h,end_h) UTC, sweep of the reference range
    (range_hours tuple) high/low with reclaim close -> fade."""
    hour, day = _session_ranges(b)
    out = []
    # reference range per day
    ref = {}
    for i in range(len(b)):
        if range_hours[0] <= hour[i] < range_hours[1]:
            key = day[i]
            if key in ref:
                ref[key][0] = max(ref[key][0], b.h[i])
                ref[key][1] = min(ref[key][1], b.l[i])
            else:
                ref[key] = [b.h[i], b.l[i]]
    for i in range(30, len(b) - 1):
        if not (start_h <= hour[i] < end_h) or np.isnan(b.atr[i]):
            continue
        r = ref.get(day[i])
        if not r:
            continue
        rhi, rlo = r
        if b.h[i] > rhi and b.c[i] < rhi and b.c[i] < b.o[i]:
            out.append((i, -1, b.h[i] + 0.1 * b.atr[i]))
        elif b.l[i] < rlo and b.c[i] > rlo and b.c[i] > b.o[i]:
            out.append((i, 1, b.l[i] - 0.1 * b.atr[i]))
    return out


def sig_session_breakout(b):
    """London hours (07-12 UTC): displacement close beyond Asian range
    (00-07 UTC) in breakout direction (continuation)."""
    hour, day = _session_ranges(b)
    ref = {}
    for i in range(len(b)):
        if 0 <= hour[i] < 7:
            key = day[i]
            if key in ref:
                ref[key][0] = max(ref[key][0], b.h[i])
                ref[key][1] = min(ref[key][1], b.l[i])
            else:
                ref[key] = [b.h[i], b.l[i]]
    out = []
    for i in range(30, len(b) - 1):
        if not (7 <= hour[i] < 12) or np.isnan(b.atr[i]):
            continue
        r = ref.get(day[i])
        if not r:
            continue
        rhi, rlo = r
        if b.c[i] > rhi and b.c[i - 1] <= rhi and (b.c[i] - b.o[i]) > 0.5 * b.atr[i]:
            out.append((i, 1, rlo if (b.c[i] - rlo) < 3 * b.atr[i] else None))
        elif b.c[i] < rlo and b.c[i - 1] >= rlo and (b.o[i] - b.c[i]) > 0.5 * b.atr[i]:
            out.append((i, -1, rhi if (rhi - b.c[i]) < 3 * b.atr[i] else None))
    return out


def d1_bias(sym, target_times):
    """+1 if last completed D1 close > D1 EMA50, -1 if below, else 0.
    Mapped onto target timeframe bars without lookahead (D1 bar dated d
    is complete at end of day d; usable for bars with time >= d+1day)."""
    d1 = Bars(sym, "D1")
    bias_d1 = np.where(d1.c > d1.ema50, 1, np.where(d1.c < d1.ema50, -1, 0))
    avail = pd.DatetimeIndex(d1.time) + pd.Timedelta(days=1)
    idx = avail.searchsorted(pd.DatetimeIndex(target_times), side="right") - 1
    out = np.zeros(len(target_times))
    ok = idx >= 0
    out[ok] = bias_d1[idx[ok]]
    out[np.isnan(d1.ema50)[np.maximum(idx, 0)]] = 0
    return out


STRATEGIES = {
    # name: (timeframe, generator(bars) -> signals)
    "donchian20_d1": ("D1", lambda b: sig_donchian(b, 20)),
    "ma_pullback_d1": ("D1", sig_ma_pullback),
    "sr_break_retest_d1": ("D1", sig_sr_break_retest),
    "trendline_break_d1": ("D1", sig_trendline_break),
    "bos_displacement_h4": ("H4", lambda b: sig_bos_displacement(b)),
    "bos_mtf_h4": ("H4", lambda b: sig_bos_displacement(b, bias=d1_bias(b.sym, b.time))),
    "liquidity_sweep_h4": ("H4", lambda b: sig_liquidity_sweep(b, 20)),
    "fvg_entry_h4": ("H4", sig_fvg),
    "order_block_h4": ("H4", sig_order_block),
    "premium_discount_h4": ("H4", lambda b: sig_premium_discount(b, d1_bias(b.sym, b.time))),
    "vol_breakout_h4": ("H4", sig_vol_breakout),
    "ma_pullback_h4": ("H4", sig_ma_pullback),
    "donchian20_h4": ("H4", lambda b: sig_donchian(b, 20)),
    "killzone_london_h1": ("H1", lambda b: sig_killzone_sweep(b, 7, 10, (0, 7))),
    "killzone_ny_h1": ("H1", lambda b: sig_killzone_sweep(b, 12, 15, (7, 12))),
    "session_breakout_h1": ("H1", sig_session_breakout),
    "liquidity_sweep_h1": ("H1", lambda b: sig_liquidity_sweep(b, 20)),
}

EXITS = ["fixed_1r", "fixed_1.5r", "fixed_2r", "fixed_3r",
         "be1r_tp3r", "atr_trail", "swing_trail"]


def simulate_trade(b, sig_idx, direction, sl_price, exit_kind):
    """Returns dict or None. Entry next bar open."""
    e = sig_idx + 1
    if e >= len(b):
        return None
    entry = b.o[e]
    atr_e = b.atr[sig_idx]
    if np.isnan(atr_e) or atr_e <= 0:
        return None
    if sl_price is None:
        sl_dist = 1.5 * atr_e
    else:
        sl_dist = abs(entry - sl_price)
        sl_dist = max(sl_dist, 0.5 * atr_e)
        if sl_dist > 3.0 * atr_e:
            return None  # structural stop too wide; skip (risk discipline)
    if sl_dist <= 0:
        return None
    d = direction
    sl = entry - d * sl_dist
    rr = {"fixed_1r": 1.0, "fixed_1.5r": 1.5, "fixed_2r": 2.0,
          "fixed_3r": 3.0, "be1r_tp3r": 3.0}.get(exit_kind)
    tp = entry + d * rr * sl_dist if rr else None
    if exit_kind in ("atr_trail", "swing_trail"):
        tp = entry + d * 5.0 * sl_dist  # hard cap 5R
    cost_r = b.cost_pct * entry / sl_dist
    extreme = entry
    be_done = False
    last = min(e + b.max_hold, len(b) - 1)
    exit_price, exit_idx, reason = None, last, "time"
    for j in range(e, last + 1):
        o, h, l = b.o[j], b.h[j], b.l[j]
        # gap fills at open (check SL gap first, conservative)
        if d == 1 and o <= sl:
            exit_price, exit_idx, reason = o, j, "sl_gap"; break
        if d == -1 and o >= sl:
            exit_price, exit_idx, reason = o, j, "sl_gap"; break
        if tp is not None:
            if d == 1 and o >= tp:
                exit_price, exit_idx, reason = o, j, "tp_gap"; break
            if d == -1 and o <= tp:
                exit_price, exit_idx, reason = o, j, "tp_gap"; break
        hit_sl = (l <= sl) if d == 1 else (h >= sl)
        hit_tp = tp is not None and ((h >= tp) if d == 1 else (l <= tp))
        if hit_sl:  # SL first if both
            exit_price, exit_idx, reason = sl, j, "sl"; break
        if hit_tp:
            exit_price, exit_idx, reason = tp, j, "tp"; break
        # update trailing / breakeven using this bar's extreme (applies next bar)
        if d == 1:
            extreme = max(extreme, h)
        else:
            extreme = min(extreme, l)
        fav_r = d * (extreme - entry) / sl_dist
        if exit_kind == "be1r_tp3r" and not be_done and fav_r >= 1.0:
            sl = entry; be_done = True
        elif exit_kind == "atr_trail" and fav_r >= 1.0:
            trail = extreme - d * 1.5 * b.atr[j] if not np.isnan(b.atr[j]) else sl
            sl = max(sl, trail) if d == 1 else min(sl, trail)
        elif exit_kind == "swing_trail" and fav_r >= 1.0:
            sw = b.sl_[j] if d == 1 else b.sh[j]
            if not np.isnan(sw):
                sl = max(sl, sw) if d == 1 else min(sl, sw)
    if exit_price is None:
        exit_price = b.c[last]
    r = d * (exit_price - entry) / sl_dist - cost_r
    return {
        "symbol": b.sym, "tf": b.tf, "direction": d,
        "entry_time": pd.Timestamp(b.time[e]),
        "exit_time": pd.Timestamp(b.time[exit_idx]),
        "entry": entry, "exit": exit_price, "sl_dist": sl_dist,
        "r": r, "reason": reason, "bars_held": exit_idx - e,
        "_exit_idx": exit_idx, "_entry_idx": e,
    }


def run_config(sym, strategy, exit_kind, bars_cache):
    tf, gen = STRATEGIES[strategy]
    key = (sym, tf)
    if key not in bars_cache:
        bars_cache[key] = Bars(sym, tf)
    b = bars_cache[key]
    sig_key = (sym, strategy)
    if sig_key not in bars_cache:
        bars_cache[sig_key] = gen(b)
    signals = bars_cache[sig_key]
    trades = []
    busy_until = -1
    for sig_idx, direction, sl_price in signals:
        if sig_idx + 1 <= busy_until:
            continue
        t = simulate_trade(b, sig_idx, direction, sl_price, exit_kind)
        if t is None:
            continue
        t["strategy"] = strategy
        t["exit_kind"] = exit_kind
        trades.append(t)
        busy_until = t["_exit_idx"]
    return trades
