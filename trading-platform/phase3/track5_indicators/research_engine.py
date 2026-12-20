"""Deep strategy research engine (Track C). Read-only on canonical data.

Canonical series = primary CSV + 2026-12-10 refresh merged keep-last,
XAUUSD D1/W1 hole patch -- same logic as ../validate_data.py (replicated
here so this folder is self-contained; source data never modified).
XAUUSD is SPOT only, never GC=F.

Execution model (no lookahead):
- Signal computed on closed bar i (indicators/swings use bars <= i;
  fractal swings centred at c are only usable from bar c+2).
- Entry at open of bar i+1. SL is either a structure price known at
  signal time or entry -/+ k*ATR14(signal bar).
- Intrabar SL/TP ordering: if a bar touches both, the lower-timeframe
  path inside that bar decides (D1->H1, H4->M15, H1->M15, W1->D1);
  if unavailable/ambiguous (incl. all M15), conservative SL-first.
  Ambiguity counts are recorded per trade.
- Gaps through SL/TP fill at bar open.
- Trailing/BE stops update at bar close, effective next bar; a bar that
  touches the pre-existing stop exits there even if it also reached
  +1R (conservative).
- Costs: round-trip % of entry price deducted in R terms.
  forex/gold 0.02% (W1/D1/H4), 0.03% H1, 0.04% M15 (gold +0.01pp);
  crypto 0.20% all TFs (0.1% fee x2 + slippage). Swap/funding excluded.
- RR >= 1:1 always. No martingale/grid. One position per symbol per
  config at a time (signals while in a trade are skipped).
"""
import os
import numpy as np
import pandas as pd

FG = "/home/hatch/workspace/forex-gold"
TP = "/home/hatch/workspace/trading-platform"
SYMS = ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD", "XAUUSD",
        "BTC", "ETH", "SOL"]
FILE = {"BTC": "BTCUSDT", "ETH": "ETHUSDT", "SOL": "SOLUSDT"}
CRYPTO = {"BTC", "ETH", "SOL"}
TF_MIN = {"W1": 7 * 1440, "D1": 1440, "H4": 240, "H1": 60, "M15": 15}
LOWER = {"W1": "D1", "D1": "H1", "H4": "M15", "H1": "M15", "M15": None}
START = {"W1": "2000-01-01", "D1": "2000-01-01", "H4": "2011-01-01",
         "H1": "2011-01-01", "M15": "2019-01-01"}
MAX_HOLD = {"W1": 52, "D1": 90, "H4": 180, "H1": 240, "M15": 384}
COOLDOWN = {"W1": 2, "D1": 5, "H4": 6, "H1": 8, "M15": 16}


def primary_path(sym, tf):
    if sym == "XAUUSD":
        name = {"W1": "XAUUSD_W1_from_D1", "D1": "XAUUSD_D1_long",
                "H4": "XAUUSD_H4_merged", "H1": "XAUUSD_H1_merged",
                "M15": "XAUUSD_M15_merged"}[tf]
        return f"{FG}/spot-max/{name}.csv"
    return f"{FG}/multi-asset/data/{FILE.get(sym, sym)}_{tf}.csv"


def load_canonical(sym, tf):
    df = pd.read_csv(primary_path(sym, tf), parse_dates=["datetime_utc"])
    refresh = f"{TP}/data/{FILE.get(sym, sym)}_{tf}_refresh_2026-12-10.csv"
    if os.path.exists(refresh):
        r = pd.read_csv(refresh, parse_dates=["datetime_utc"])
        df = pd.concat([df, r], ignore_index=True)
    if sym == "XAUUSD" and tf in ("D1", "W1"):
        alt = pd.read_csv(f"{FG}/spot-max/forexsb_XAUUSD_D1_from_H1.csv",
                          parse_dates=["datetime_utc"])
        if tf == "D1":
            have = set(df.datetime_utc)
            add = alt[(alt.datetime_utc >= "2025-09-01") &
                      (alt.datetime_utc <= "2025-10-31") &
                      (~alt.datetime_utc.isin(have))]
            df = pd.concat([df, add], ignore_index=True)
        else:
            d1 = load_canonical("XAUUSD", "D1")
            agg = (d1.set_index("datetime_utc")
                   .resample("W-FRI", label="right", closed="right")
                   .agg(open=("open", "first"), high=("high", "max"),
                        low=("low", "min"), close=("close", "last"),
                        volume=("volume", "sum")).dropna().reset_index())
            add = agg[(agg.datetime_utc >= "2025-09-12") &
                      (agg.datetime_utc <= "2025-10-31")]
            df = pd.concat([df, add], ignore_index=True)
    df = df.sort_values("datetime_utc", kind="stable")
    df = df.drop_duplicates("datetime_utc", keep="last").reset_index(drop=True)
    return df[["datetime_utc", "open", "high", "low", "close", "volume"]]


def cost_frac(sym, tf):
    if sym in CRYPTO:
        return 0.0020
    base = {"W1": 0.0002, "D1": 0.0002, "H4": 0.0002,
            "H1": 0.0003, "M15": 0.0004}[tf]
    return base + (0.0001 if sym == "XAUUSD" else 0.0)


class Series:
    """One symbol/TF with indicators, confirmed swings, HTF bias, regime."""

    def __init__(self, sym, tf, bias_src=None, df=None):
        self.sym, self.tf = sym, tf
        if df is None:
            df = load_canonical(sym, tf)
        df = df.reset_index(drop=True)
        self.df = df
        self.t = df.datetime_utc.values.astype("datetime64[s]").astype(np.int64)
        self.o, self.h, self.l, self.c = (df[x].values.astype(float)
                                          for x in ("open", "high", "low", "close"))
        self.n = len(df)
        pc = np.roll(self.c, 1); pc[0] = self.c[0]
        tr = np.maximum(self.h - self.l,
                        np.maximum(np.abs(self.h - pc), np.abs(self.l - pc)))
        self.atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values
        cs = pd.Series(self.c)
        self.ema20 = cs.ewm(span=20, adjust=False).mean().values
        self.ema50 = cs.ewm(span=50, adjust=False).mean().values
        self.ema200 = cs.ewm(span=200, adjust=False).mean().values
        # fractal swings k=2, confirmed at centre+2
        h, l = self.h, self.l
        sh = np.zeros(self.n, bool); sl = np.zeros(self.n, bool)
        sh[2:-2] = (h[2:-2] > h[1:-3]) & (h[2:-2] > h[:-4]) & \
                   (h[2:-2] >= h[3:-1]) & (h[2:-2] >= h[4:])
        sl[2:-2] = (l[2:-2] < l[1:-3]) & (l[2:-2] < l[:-4]) & \
                   (l[2:-2] <= l[3:-1]) & (l[2:-2] <= l[4:])
        self.swing_highs = [(int(i), float(h[i])) for i in np.where(sh)[0]]
        self.swing_lows = [(int(i), float(l[i])) for i in np.where(sl)[0]]
        # last confirmed swing price/centre usable at each bar
        self.last_sh = np.full(self.n, np.nan); self.last_sh_c = np.full(self.n, -1)
        self.last_sl = np.full(self.n, np.nan); self.last_sl_c = np.full(self.n, -1)
        for arr_p, arr_c, swings in ((self.last_sh, self.last_sh_c, self.swing_highs),
                                     (self.last_sl, self.last_sl_c, self.swing_lows)):
            idx = np.array([c + 2 for c, _ in swings])
            pos = np.searchsorted(idx, np.arange(self.n), side="right") - 1
            ok = pos >= 0
            arr_p[ok] = [swings[p][1] for p in pos[ok]]
            arr_c[ok] = [swings[p][0] for p in pos[ok]]
        self.bias = np.zeros(self.n)  # HTF bias sign, 0 = none/neutral
        if bias_src is not None:
            avail = bias_src.t + TF_MIN[bias_src.tf] * 60  # bar close time
            bsign = np.sign(bias_src.c - bias_src.ema50)
            pos = np.searchsorted(avail, self.t, side="right") - 1
            ok = pos >= 0
            self.bias[ok] = bsign[pos[ok]]


def regime_series(d1):
    """Per-D1-bar regime (known at bar close): trend bull/bear/range + vol."""
    ma200 = pd.Series(d1.c).rolling(200).mean().values
    slope = np.full(d1.n, np.nan); slope[20:] = ma200[20:] - ma200[:-20]
    atr_pct = d1.atr / d1.c
    hi = pd.Series(atr_pct).rolling(252).quantile(0.7).values
    lo = pd.Series(atr_pct).rolling(252).quantile(0.3).values
    trend = np.array(["range"] * d1.n, dtype=object)
    trend[(d1.c > ma200) & (slope > 0)] = "bull"
    trend[(d1.c < ma200) & (slope < 0)] = "bear"
    vol = np.array(["mid_vol"] * d1.n, dtype=object)
    vol[atr_pct > hi] = "high_vol"; vol[atr_pct < lo] = "low_vol"
    return trend, vol


# ---------------------------------------------------------------- signals
# signal = (bar_idx, direction +1/-1, sl_abs or None, atr_mult or None)

def _dedupe(sigs, cooldown):
    out, last = [], {}
    for s in sorted(sigs):
        if s[0] - last.get(s[1], -10 ** 9) >= cooldown:
            out.append(s); last[s[1]] = s[0]
    return out


def sig_donchian(s, n=20):
    hs = pd.Series(s.h).rolling(n).max().shift(1).values
    ls = pd.Series(s.l).rolling(n).min().shift(1).values
    sigs = []
    for i in range(n + 1, s.n - 1):
        if s.c[i] > hs[i] and s.c[i - 1] <= hs[i - 1]:
            sigs.append((i, 1, None, 1.5))
        elif s.c[i] < ls[i] and s.c[i - 1] >= ls[i - 1]:
            sigs.append((i, -1, None, 1.5))
    return _dedupe(sigs, COOLDOWN[s.tf])


def sig_ma_pullback(s):
    sigs = []
    for i in range(210, s.n - 1):
        a = s.atr[i]
        if s.ema50[i] > s.ema200[i] and s.l[i] <= s.ema20[i] + 0.3 * a \
                and s.c[i] > s.ema20[i] and s.c[i] > s.h[i - 1] and s.c[i] > s.o[i]:
            sigs.append((i, 1, None, 1.5))
        elif s.ema50[i] < s.ema200[i] and s.h[i] >= s.ema20[i] - 0.3 * a \
                and s.c[i] < s.ema20[i] and s.c[i] < s.l[i - 1] and s.c[i] < s.o[i]:
            sigs.append((i, -1, None, 1.5))
    return _dedupe(sigs, COOLDOWN[s.tf])


def sig_sr_break_retest(s):
    """Confirmed swing level: close breaks it, retest within 15 bars holds."""
    sigs, pending = [], []  # (level, dir, expiry)
    sh = dict(s.swing_highs); sll = dict(s.swing_lows)
    levels_h, levels_l = [], []  # (centre, price) confirmed so far
    for i in range(10, s.n - 1):
        if i - 2 in sh: levels_h.append((i - 2, sh[i - 2]))
        if i - 2 in sll: levels_l.append((i - 2, sll[i - 2]))
        a = s.atr[i]
        for c0, lev in levels_h[-12:]:
            if s.c[i] > lev + 0.1 * a and s.c[i - 1] <= lev + 0.1 * s.atr[i - 1] \
                    and i - c0 <= 120:
                pending.append((lev, 1, i + 15, i))
        for c0, lev in levels_l[-12:]:
            if s.c[i] < lev - 0.1 * a and s.c[i - 1] >= lev - 0.1 * s.atr[i - 1] \
                    and i - c0 <= 120:
                pending.append((lev, -1, i + 15, i))
        keep = []
        for lev, d, exp, born in pending:
            if i > exp:
                continue
            if i > born and d == 1 and s.l[i] <= lev + 0.25 * a \
                    and s.c[i] > lev and s.c[i] > s.o[i]:
                sigs.append((i, 1, lev - 0.5 * a, None)); continue
            if i > born and d == -1 and s.h[i] >= lev - 0.25 * a \
                    and s.c[i] < lev and s.c[i] < s.o[i]:
                sigs.append((i, -1, lev + 0.5 * a, None)); continue
            keep.append((lev, d, exp, born))
        pending = keep[-40:]
    return _dedupe(sigs, COOLDOWN[s.tf])


def sig_trendline_break(s):
    """Line through last two confirmed swing highs (descending) / lows
    (ascending), extrapolated; close through it = breakout."""
    sigs = []
    sh, sll = s.swing_highs, s.swing_lows
    import bisect
    sh_c = [c for c, _ in sh]; sl_c = [c for c, _ in sll]
    for i in range(30, s.n - 1):
        a = s.atr[i]
        k = bisect.bisect_right(sh_c, i - 2) - 1
        if k >= 1:
            (c1, p1), (c2, p2) = sh[k - 1], sh[k]
            if c2 - c1 >= 5 and i - c2 <= 60 and p2 < p1:
                slope = (p2 - p1) / (c2 - c1)
                line, line_prev = p2 + slope * (i - c2), p2 + slope * (i - 1 - c2)
                if s.c[i] > line + 0.05 * a and s.c[i - 1] <= line_prev + 0.05 * a:
                    sigs.append((i, 1, float(np.min(s.l[i - 4:i + 1])) - 0.1 * a, None))
                    continue
        k = bisect.bisect_right(sl_c, i - 2) - 1
        if k >= 1:
            (c1, p1), (c2, p2) = sll[k - 1], sll[k]
            if c2 - c1 >= 5 and i - c2 <= 60 and p2 > p1:
                slope = (p2 - p1) / (c2 - c1)
                line, line_prev = p2 + slope * (i - c2), p2 + slope * (i - 1 - c2)
                if s.c[i] < line - 0.05 * a and s.c[i - 1] >= line_prev - 0.05 * a:
                    sigs.append((i, -1, float(np.max(s.h[i - 4:i + 1])) + 0.1 * a, None))
    return _dedupe(sigs, COOLDOWN[s.tf])


def sig_vol_squeeze(s):
    """Bollinger-width compression (bottom quintile of trailing 100 bars,
    shifted) then close beyond prior 10-bar range."""
    cs = pd.Series(s.c)
    width = (cs.rolling(20).std() / cs.rolling(20).mean()).values
    q20 = pd.Series(width).rolling(100).quantile(0.2).shift(1).values
    hs = pd.Series(s.h).rolling(10).max().shift(1).values
    ls = pd.Series(s.l).rolling(10).min().shift(1).values
    sigs = []
    for i in range(130, s.n - 1):
        if not (width[i - 1] <= q20[i - 1]):
            continue
        if s.c[i] > hs[i] and s.c[i - 1] <= hs[i - 1]:
            sigs.append((i, 1, None, 1.5))
        elif s.c[i] < ls[i] and s.c[i - 1] >= ls[i - 1]:
            sigs.append((i, -1, None, 1.5))
    return _dedupe(sigs, COOLDOWN[s.tf])


def sig_ict_sweep_mss(s, killzone=False):
    """Liquidity sweep of last confirmed swing (wick beyond, close back
    inside) then MSS: close beyond opposing confirmed swing within
    6 bars, in reversal direction. SL beyond sweep extreme."""
    sigs, pending = [], []  # (dir, sweep_extreme, mss_level, expiry)
    hours = pd.to_datetime(s.df.datetime_utc).dt.hour.values
    for i in range(20, s.n - 1):
        a = s.atr[i]
        sh, sll = s.last_sh[i], s.last_sl[i]
        if np.isfinite(sh) and i - s.last_sh_c[i] <= 60 \
                and s.h[i] > sh and s.c[i] < sh and np.isfinite(sll):
            pending.append((-1, s.h[i], sll, i + 6, i))
        if np.isfinite(sll) and i - s.last_sl_c[i] <= 60 \
                and s.l[i] < sll and s.c[i] > sll and np.isfinite(sh):
            pending.append((1, s.l[i], sh, i + 6, i))
        keep = []
        for d, ext, lvl, exp, born in pending:
            if i > exp:
                continue
            hit = (d == 1 and s.c[i] > lvl) or (d == -1 and s.c[i] < lvl)
            if hit and born < i <= exp:  # MSS strictly after sweep bar
                if killzone and not (7 <= hours[i] < 10 or 13 <= hours[i] < 16):
                    keep.append((d, ext, lvl, exp, born)); continue
                sl = ext - 0.1 * a if d == 1 else ext + 0.1 * a
                sigs.append((i, d, float(sl), None)); continue
            keep.append((d, ext, lvl, exp, born))
        pending = keep[-20:]
    return _dedupe(sigs, COOLDOWN[s.tf])


def sig_fvg_retest(s):
    """3-bar fair-value gap; retest into gap within 30 bars with a
    same-direction close, HTF-bias aligned. SL beyond far gap edge."""
    sigs, active = [], []  # (dir, top, bottom, expiry)
    for i in range(20, s.n - 1):
        a = s.atr[i]
        if s.l[i] > s.h[i - 2] and s.l[i] - s.h[i - 2] > 0.1 * a:
            active.append((1, s.l[i], s.h[i - 2], i + 30, i))
        if s.h[i] < s.l[i - 2] and s.l[i - 2] - s.h[i] > 0.1 * a:
            active.append((-1, s.l[i - 2], s.h[i], i + 30, i))
        keep = []
        for d, top, bot, exp, born in active:
            if i > exp or i == born:
                if i <= exp: keep.append((d, top, bot, exp, born))
                continue
            if d == 1:
                if s.c[i] < bot: continue  # invalidated
                if s.l[i] <= top and s.c[i] > bot and s.c[i] > s.o[i] \
                        and s.bias[i] >= 0:
                    sigs.append((i, 1, float(bot - 0.1 * a), None)); continue
            else:
                if s.c[i] > top: continue
                if s.h[i] >= bot and s.c[i] < top and s.c[i] < s.o[i] \
                        and s.bias[i] <= 0:
                    sigs.append((i, -1, float(top + 0.1 * a), None)); continue
            keep.append((d, top, bot, exp, born))
        active = keep[-60:]
    return _dedupe(sigs, COOLDOWN[s.tf])


def sig_ob_retest(s):
    """Order block: last opposite candle before a BOS close through the
    confirmed swing; retest of its range within 30 bars + rejection
    close, HTF-bias aligned. SL beyond OB far edge."""
    sigs, active = [], []  # (dir, top, bottom, expiry, born)
    for i in range(20, s.n - 1):
        a = s.atr[i]
        sh, sll = s.last_sh[i], s.last_sl[i]
        if np.isfinite(sh) and s.c[i] > sh and s.c[i - 1] <= sh:
            for j in range(i - 1, max(i - 11, 0), -1):
                if s.c[j] < s.o[j]:
                    active.append((1, s.h[j], s.l[j], i + 30, i)); break
        if np.isfinite(sll) and s.c[i] < sll and s.c[i - 1] >= sll:
            for j in range(i - 1, max(i - 11, 0), -1):
                if s.c[j] > s.o[j]:
                    active.append((-1, s.h[j], s.l[j], i + 30, i)); break
        keep = []
        for d, top, bot, exp, born in active:
            if i > exp:
                continue
            if i == born:
                keep.append((d, top, bot, exp, born)); continue
            if d == 1:
                if s.c[i] < bot: continue
                if s.l[i] <= top and s.c[i] > bot and s.c[i] > s.o[i] \
                        and s.bias[i] >= 0:
                    sigs.append((i, 1, float(bot - 0.1 * a), None)); continue
            else:
                if s.c[i] > top: continue
                if s.h[i] >= bot and s.c[i] < top and s.c[i] < s.o[i] \
                        and s.bias[i] <= 0:
                    sigs.append((i, -1, float(top + 0.1 * a), None)); continue
            keep.append((d, top, bot, exp, born))
        active = keep[-60:]
    return _dedupe(sigs, COOLDOWN[s.tf])


def sig_premium_discount(s):
    """HTF (D1) bias + price in discount (<40% of prior 60-bar range)
    for longs / premium (>60%) for shorts + sweep of prior 10-bar
    extreme with close back inside."""
    hs = pd.Series(s.h).rolling(60).max().shift(1).values
    ls = pd.Series(s.l).rolling(60).min().shift(1).values
    h10 = pd.Series(s.h).rolling(10).max().shift(1).values
    l10 = pd.Series(s.l).rolling(10).min().shift(1).values
    sigs = []
    for i in range(70, s.n - 1):
        rng = hs[i] - ls[i]
        if rng <= 0:
            continue
        pos = (s.c[i] - ls[i]) / rng
        a = s.atr[i]
        if s.bias[i] > 0 and pos < 0.4 and s.l[i] < l10[i] and s.c[i] > l10[i]:
            sigs.append((i, 1, float(s.l[i] - 0.1 * a), None))
        elif s.bias[i] < 0 and pos > 0.6 and s.h[i] > h10[i] and s.c[i] < h10[i]:
            sigs.append((i, -1, float(s.h[i] + 0.1 * a), None))
    return _dedupe(sigs, COOLDOWN[s.tf])


def sig_session_range(s):
    """Asian range 00:00-07:00 UTC; first close beyond it 07:00-16:00
    UTC (London/NY), one per day per direction. SL at range midpoint."""
    sigs = []
    dates = pd.to_datetime(s.df.datetime_utc)
    day = dates.dt.date.values; hour = dates.dt.hour.values
    cur, hi, lo, done = None, -np.inf, np.inf, set()
    for i in range(s.n - 1):
        if day[i] != cur:
            cur, hi, lo, done = day[i], -np.inf, np.inf, set()
        if hour[i] < 7:
            hi = max(hi, s.h[i]); lo = min(lo, s.l[i])
        elif hour[i] < 16 and np.isfinite(hi) and hi > lo:
            a = s.atr[i]; mid = 0.5 * (hi + lo)
            if 1 not in done and s.c[i] > hi + 0.05 * a:
                sigs.append((i, 1, float(mid), None)); done.add(1)
            elif -1 not in done and s.c[i] < lo - 0.05 * a:
                sigs.append((i, -1, float(mid), None)); done.add(-1)
    return _dedupe(sigs, COOLDOWN[s.tf])


STRATEGIES = {
    "donchian20_w1": ("W1", lambda s: sig_donchian(s, 20)),
    "donchian20_d1": ("D1", lambda s: sig_donchian(s, 20)),
    "donchian55_d1": ("D1", lambda s: sig_donchian(s, 55)),
    "donchian20_h4": ("H4", lambda s: sig_donchian(s, 20)),
    "donchian20_h1": ("H1", lambda s: sig_donchian(s, 20)),
    "ma_pullback_d1": ("D1", sig_ma_pullback),
    "ma_pullback_h4": ("H4", sig_ma_pullback),
    "ma_pullback_h1": ("H1", sig_ma_pullback),
    "sr_break_retest_d1": ("D1", sig_sr_break_retest),
    "sr_break_retest_h4": ("H4", sig_sr_break_retest),
    "trendline_break_d1": ("D1", sig_trendline_break),
    "trendline_break_h4": ("H4", sig_trendline_break),
    "vol_squeeze_d1": ("D1", sig_vol_squeeze),
    "vol_squeeze_h4": ("H4", sig_vol_squeeze),
    "ict_sweep_mss_h4": ("H4", lambda s: sig_ict_sweep_mss(s, False)),
    "ict_sweep_mss_h1": ("H1", lambda s: sig_ict_sweep_mss(s, False)),
    "ict_sweep_mss_h1_kz": ("H1", lambda s: sig_ict_sweep_mss(s, True)),
    "ict_sweep_mss_m15_kz": ("M15", lambda s: sig_ict_sweep_mss(s, True)),
    "fvg_retest_h4": ("H4", sig_fvg_retest),
    "fvg_retest_h1": ("H1", sig_fvg_retest),
    "fvg_retest_m15": ("M15", sig_fvg_retest),
    "ob_retest_h4": ("H4", sig_ob_retest),
    "ob_retest_h1": ("H1", sig_ob_retest),
    "premium_discount_h4": ("H4", sig_premium_discount),
    "session_range_h1": ("H1", sig_session_range),
    "session_range_m15": ("M15", sig_session_range),
}
EXITS = ["fixed_1r", "fixed_1.5r", "fixed_2r", "fixed_3r",
         "atr_trail", "swing_trail", "be1r_tp3r"]


# ---------------------------------------------------------------- execution

def _resolve_ambiguous(lower, t0, t1, d, sl, tp):
    """Lower-TF path inside [t0,t1): 'sl'/'tp'/None(ambiguous)."""
    if lower is None:
        return None
    a = np.searchsorted(lower.t, t0); b = np.searchsorted(lower.t, t1)
    for j in range(a, b):
        hit_sl = lower.l[j] <= sl if d == 1 else lower.h[j] >= sl
        hit_tp = lower.h[j] >= tp if d == 1 else lower.l[j] <= tp
        if hit_sl and hit_tp:
            return None
        if hit_sl: return "sl"
        if hit_tp: return "tp"
    return None


def simulate(s, signals, exit_kind, lower=None, atr_mult_override=None,
             cost_mult=1.0):
    """Sequential per-symbol sim; returns list of trade dicts."""
    trades, busy_until = [], -1
    start_ts = pd.Timestamp(START[s.tf]).timestamp()
    cf = cost_frac(s.sym, s.tf) * cost_mult
    for (i, d, sl_abs, atr_mult) in signals:
        e = i + 1
        if e >= s.n or e <= busy_until or s.t[i] < start_ts:
            continue
        entry = s.o[e]; a = s.atr[i]
        if sl_abs is not None:
            sl = sl_abs
        else:
            m = atr_mult_override if atr_mult_override else atr_mult
            sl = entry - d * m * a
        risk = d * (entry - sl)
        if risk < 0.3 * a or risk > 4.0 * a or risk <= 0:
            continue
        rr = {"fixed_1r": 1.0, "fixed_1.5r": 1.5, "fixed_2r": 2.0,
              "fixed_3r": 3.0, "be1r_tp3r": 3.0}.get(exit_kind)
        tp = entry + d * rr * risk if rr else None
        stop, extreme, be_done = sl, entry, False
        exit_px = exit_i = None; reason = "timeout"; amb = resolved = 0
        last = min(s.n - 1, e + MAX_HOLD[s.tf])
        for j in range(e, last + 1):
            o, h, l, c = s.o[j], s.h[j], s.l[j], s.c[j]
            # gap through stop/target at open
            if d == 1 and o <= stop: exit_px, exit_i, reason = o, j, "gap_sl"; break
            if d == -1 and o >= stop: exit_px, exit_i, reason = o, j, "gap_sl"; break
            if tp is not None and d == 1 and o >= tp: exit_px, exit_i, reason = o, j, "gap_tp"; break
            if tp is not None and d == -1 and o <= tp: exit_px, exit_i, reason = o, j, "gap_tp"; break
            hit_sl = l <= stop if d == 1 else h >= stop
            hit_tp = tp is not None and (h >= tp if d == 1 else l <= tp)
            if hit_sl and hit_tp:
                amb += 1
                r = _resolve_ambiguous(lower, s.t[j], s.t[j] + TF_MIN[s.tf] * 60,
                                       d, stop, tp)
                if r == "tp":
                    resolved += 1; exit_px, exit_i, reason = tp, j, "tp"
                else:
                    if r == "sl": resolved += 1
                    exit_px, exit_i, reason = stop, j, "sl"
                break
            if hit_sl:
                exit_px, exit_i, reason = stop, j, "sl"; break
            if hit_tp:
                exit_px, exit_i, reason = tp, j, "tp"; break
            # close-of-bar stop updates (effective next bar)
            extreme = max(extreme, h) if d == 1 else min(extreme, l)
            if exit_kind == "atr_trail":
                cand = extreme - d * 2.5 * a
                stop = max(stop, cand) if d == 1 else min(stop, cand)
            elif exit_kind == "swing_trail":
                sw = s.last_sl[j] if d == 1 else s.last_sh[j]
                if np.isfinite(sw):
                    cand = sw - d * 0.1 * a
                    stop = max(stop, cand) if d == 1 else min(stop, cand)
            elif exit_kind == "be1r_tp3r" and not be_done:
                if d * (extreme - entry) >= risk:
                    stop, be_done = entry, True
            if j == last:
                exit_px, exit_i, reason = c, j, "timeout"
        if exit_px is None:
            continue
        busy_until = exit_i
        r_gross = d * (exit_px - entry) / risk
        cost_r = cf * entry / risk
        trades.append(dict(
            symbol=s.sym, tf=s.tf, direction=d,
            signal_time=pd.Timestamp(s.t[i], unit="s"),
            entry_time=pd.Timestamp(s.t[e], unit="s"),
            exit_time=pd.Timestamp(s.t[exit_i], unit="s"),
            entry=float(entry), exit=float(exit_px), sl=float(sl),
            risk_dist=float(risk), atr=float(a),
            r_gross=float(r_gross), cost_r=float(cost_r),
            r_net=float(r_gross - cost_r), reason=reason,
            ambiguous=int(amb), amb_resolved=int(resolved),
            bars_held=int(exit_i - e)))
    return trades


# ---------------------------------------------------------------- portfolio
def month_ends(start, end):
    return pd.date_range(start, end, freq="M")


def portfolio(trades, start, end, d1_close, risk_pct=0.01, max_conc=5,
              kill_pct=None, exposure_cap=0.05, capital=10000.0):
    """trades: DataFrame. Fresh capital at `start`; entries in [start,end).
    Monthly kill-switch: block new entries once realized P&L of exits in
    the calendar month <= -kill_pct * month-start realized equity."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    df = trades[(trades.entry_time >= start) &
                (trades.entry_time < end)].sort_values("entry_time")
    equity, open_pos, taken = capital, [], []
    month_realized, month_start_eq, cur_month = 0.0, capital, None
    for tr in df.itertuples():
        # settle exits up to this entry
        still = []
        for p in open_pos:
            if p["exit_time"] <= tr.entry_time:
                pnl = p["risk_amt"] * p["r_net"]; equity += pnl
                if (p["exit_time"].year, p["exit_time"].month) == \
                        (tr.entry_time.year, tr.entry_time.month):
                    month_realized += pnl
            else:
                still.append(p)
        open_pos = still
        m = (tr.entry_time.year, tr.entry_time.month)
        if m != cur_month:
            cur_month, month_realized, month_start_eq = m, 0.0, equity
        if len(open_pos) >= max_conc:
            continue
        if any(p["symbol"] == tr.symbol for p in open_pos):
            continue
        risk_amt = risk_pct * equity
        if sum(p["risk_amt"] for p in open_pos) + risk_amt > \
                exposure_cap * equity + 1e-9:
            continue
        if kill_pct and month_realized <= -kill_pct * month_start_eq:
            continue
        p = dict(symbol=tr.symbol, direction=tr.direction,
                 entry_time=tr.entry_time, exit_time=tr.exit_time,
                 entry=tr.entry, risk_dist=tr.risk_dist,
                 cost_r=tr.cost_r, r_net=tr.r_net, risk_amt=risk_amt,
                 regime_trend=tr.regime_trend, regime_vol=tr.regime_vol)
        open_pos.append(p); taken.append(p)
    # month-end MTM equity
    mes = month_ends(start, end - pd.Timedelta(days=1))
    eq_curve, prev = [], capital
    for me in mes:
        me_ts = me.timestamp()
        eq = capital + sum(p["risk_amt"] * p["r_net"] for p in taken
                           if p["exit_time"] <= me)
        for p in taken:
            if p["entry_time"] <= me < p["exit_time"]:
                t, c = d1_close[p["symbol"]]
                pos = np.searchsorted(t, me_ts, side="right") - 1
                px = c[max(pos, 0)]
                eq += p["risk_amt"] * (p["direction"] * (px - p["entry"])
                                       / p["risk_dist"] - p["cost_r"])
        eq_curve.append(eq)
    eq_curve = np.array(eq_curve)
    rets = np.diff(np.concatenate([[capital], eq_curve])) / \
        np.concatenate([[capital], eq_curve[:-1]])
    peak = np.maximum.accumulate(np.concatenate([[capital], eq_curve]))
    dd = float(np.min(np.concatenate([[capital], eq_curve]) / peak - 1)) \
        if len(eq_curve) else 0.0
    monthly = pd.DataFrame(dict(month=[str(m.date())[:7] for m in mes],
                                equity=eq_curve, ret=rets))
    active = monthly[monthly.ret != 0]
    summ = dict(final=float(eq_curve[-1]) if len(eq_curve) else capital,
                total_ret=float(eq_curve[-1] / capital - 1) if len(eq_curve) else 0,
                months=int(len(monthly)),
                pos_months_all=float((monthly.ret > 0).mean()) if len(monthly) else np.nan,
                pos_months_active=float((active.ret > 0).mean()) if len(active) else np.nan,
                active_months=int(len(active)),
                median_month=float(np.median(rets)) if len(rets) else np.nan,
                worst_month=float(np.min(rets)) if len(rets) else np.nan,
                best_month=float(np.max(rets)) if len(rets) else np.nan,
                max_dd_monthly=dd, taken=int(len(taken)),
                skipped=int(len(df) - len(taken)))
    return summ, monthly, taken


