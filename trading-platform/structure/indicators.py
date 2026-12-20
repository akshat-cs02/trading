"""Causal (replay-safe) indicators. Every value at index i uses bars <= i
only; warm-up values are NaN. Arrays in/out are float numpy arrays.

Conventions (documented in INDICATORS.md):
- EMA: k=2/(n+1), seeded with SMA of first n values at index n-1.
- ATR/RSI: Wilder smoothing, seeded with simple mean of first n values
  (TR / gains / losses over indices 1..n), first value at index n.
  TR[0] = high-low (no prior close) but is excluded from the seed.
- Bollinger: SMA +/- mult * population std (ddof=0), window incl. current.
- Donchian: by default EXCLUDES current bar (prior-n channel) so a close
  beyond it is a genuine breakout signal knowable at that close.
- Session VWAP: resets each UTC calendar day; typical price (H+L+C)/3.
  Meaningful only intraday; forex/gold volume is a tick-count proxy.
"""
import numpy as np


def _a(x):
    return np.asarray(x, dtype=float)


def sma(x, n):
    x = _a(x); out = np.full(len(x), np.nan)
    if len(x) >= n:
        cs = np.concatenate([[0.0], np.cumsum(x)])
        out[n - 1:] = (cs[n:] - cs[:-n]) / n
    return out


def ema(x, n):
    x = _a(x); out = np.full(len(x), np.nan)
    if len(x) < n:
        return out
    k = 2.0 / (n + 1)
    out[n - 1] = x[:n].mean()
    for i in range(n, len(x)):
        out[i] = x[i] * k + out[i - 1] * (1 - k)
    return out


def true_range(h, l, c):
    h, l, c = _a(h), _a(l), _a(c)
    tr = h - l
    if len(c) > 1:
        pc = c[:-1]
        tr[1:] = np.maximum(h[1:] - l[1:],
                            np.maximum(np.abs(h[1:] - pc), np.abs(l[1:] - pc)))
    return tr


def atr(h, l, c, n=14):
    tr = true_range(h, l, c)
    out = np.full(len(tr), np.nan)
    if len(tr) > n:
        out[n] = tr[1:n + 1].mean()
        for i in range(n + 1, len(tr)):
            out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


def rsi(c, n=14):
    c = _a(c); out = np.full(len(c), np.nan)
    if len(c) <= n:
        return out
    d = np.diff(c)
    gain = np.maximum(d, 0.0); loss = np.maximum(-d, 0.0)
    ag = gain[:n].mean(); al = loss[:n].mean()
    out[n] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    for i in range(n, len(d)):
        ag = (ag * (n - 1) + gain[i]) / n
        al = (al * (n - 1) + loss[i]) / n
        out[i + 1] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    return out


def macd(c, fast=12, slow=26, signal=9):
    """Returns (macd_line, signal_line, histogram). Signal is EMA of the
    MACD line over its valid segment, seeded by SMA of first `signal`
    MACD values."""
    ef, es = ema(c, fast), ema(c, slow)
    line = ef - es
    sig = np.full(len(line), np.nan)
    valid = np.where(~np.isnan(line))[0]
    if len(valid) >= signal:
        seg = ema(line[valid], signal)
        sig[valid] = seg
    return line, sig, line - sig


def bollinger(c, n=20, mult=2.0):
    c = _a(c); mid = sma(c, n)
    sd = np.full(len(c), np.nan)
    if len(c) >= n:
        cs = np.concatenate([[0.0], np.cumsum(c)])
        cs2 = np.concatenate([[0.0], np.cumsum(c * c)])
        mean = (cs[n:] - cs[:-n]) / n
        var = np.maximum((cs2[n:] - cs2[:-n]) / n - mean ** 2, 0.0)
        sd[n - 1:] = np.sqrt(var)
    return mid, mid + mult * sd, mid - mult * sd


def donchian(h, l, n=20, exclude_current=True):
    """Prior-n channel (default): upper[i]=max(high[i-n:i]).
    exclude_current=False gives the conventional incl-current channel."""
    h, l = _a(h), _a(l)
    up = np.full(len(h), np.nan); lo = np.full(len(h), np.nan)
    if exclude_current:
        for i in range(n, len(h)):
            up[i] = h[i - n:i].max(); lo[i] = l[i - n:i].min()
    else:
        for i in range(n - 1, len(h)):
            up[i] = h[i - n + 1:i + 1].max(); lo[i] = l[i - n + 1:i + 1].min()
    return up, lo


def session_vwap(times, h, l, c, v):
    """UTC-day-reset VWAP. `times` = pandas DatetimeIndex or datetime64 array.
    NaN while cumulative volume of the day is 0."""
    import pandas as pd
    t = pd.DatetimeIndex(times)
    tp = (_a(h) + _a(l) + _a(c)) / 3.0
    v = _a(v)
    day = t.normalize()
    out = np.full(len(tp), np.nan)
    # group boundaries (times are sorted)
    starts = np.where(np.concatenate([[True], day[1:] != day[:-1]]))[0]
    bounds = np.concatenate([starts, [len(tp)]])
    for s, e in zip(bounds[:-1], bounds[1:]):
        cv = np.cumsum(v[s:e])
        with np.errstate(invalid="ignore", divide="ignore"):
            out[s:e] = np.where(cv > 0, np.cumsum(tp[s:e] * v[s:e]) / np.where(cv > 0, cv, 1), np.nan)
    return out


def relative_volume(v, n=20):
    """v[i] / mean(v[i-n:i]) — prior window excl. current."""
    v = _a(v); out = np.full(len(v), np.nan)
    base = sma(v, n)
    # base[i-1] is mean of v[i-n:i]
    denom = np.concatenate([[np.nan], base[:-1]])
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.where(denom > 0, v / np.where(denom > 0, denom, 1), np.nan)
    return out


def ema_set(c, periods=(9, 21, 50, 200)):
    return {f"ema{p}": ema(c, p) for p in periods}
