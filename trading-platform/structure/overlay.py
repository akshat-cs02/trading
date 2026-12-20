"""Overlay JSON export the platform can consume later (schema:
OVERLAY_SCHEMA.json / INDICATORS.md). All objects carry knowable_idx and
knowable_time; a replay at bar T must show only knowable_idx <= T.
Indices are into the canonical series; times are UTC ISO strings.
"""
import json
import numpy as np
from indicators import ema, atr, rsi, macd, bollinger, donchian, session_vwap
from structure_detect import (find_swings, sr_levels, trendlines,
                              structure_events, fair_value_gaps, fvg_status,
                              order_blocks, ob_status)

SCHEMA_VERSION = "1.0"


def _t(df, i):
    return df.datetime_utc.iloc[int(i)].strftime("%Y-%m-%dT%H:%M:%SZ")


def _series(df, arr):
    return [None if (v is None or (isinstance(v, float) and np.isnan(v)))
            else round(float(v), 10) for v in arr]


def build_overlay(sym, tf, df, asof=None, window=500, k=2):
    """Overlay as of bar `asof` (default last bar), objects/indicator values
    restricted to the last `window` bars up to asof. Structure detection
    itself runs on bars <= asof only (replay-safe by construction)."""
    if asof is None:
        asof = len(df) - 1
    sub = df.iloc[:asof + 1].reset_index(drop=True)
    start = max(0, asof - window + 1)
    o, h, l, c, v = (sub.open.values, sub.high.values, sub.low.values,
                     sub.close.values, sub.volume.values)
    swings = [s for s in find_swings(sub, k=k) if s["idx"] >= start]
    events, sweeps = structure_events(sub, k=k)
    events = [e for e in events if e["idx"] >= start]
    sweeps = [s for s in sweeps if s["idx"] >= start]
    fvgs = []
    for f in fair_value_gaps(sub):
        if f["idx"] < start:
            continue
        status, first_touch = fvg_status(sub, f, asof)
        fvgs.append({**f, "status": status, "first_touch_idx": first_touch})
    obs = []
    for ob in order_blocks(sub):
        if ob["idx"] < start:
            continue
        obs.append({**ob, "status": ob_status(sub, ob, asof)})
    levels = sr_levels(sub, asof, k=k)
    lines = trendlines(sub, asof, k=k)
    ml, ms, mh = macd(c)
    bm, bu, bl = bollinger(c)
    du, dl = donchian(h, l, 20)
    ind = {
        "ema9": _series(sub, ema(c, 9)[start:]),
        "ema21": _series(sub, ema(c, 21)[start:]),
        "ema50": _series(sub, ema(c, 50)[start:]),
        "ema200": _series(sub, ema(c, 200)[start:]),
        "atr14": _series(sub, atr(h, l, c, 14)[start:]),
        "rsi14": _series(sub, rsi(c, 14)[start:]),
        "macd": _series(sub, ml[start:]),
        "macd_signal": _series(sub, ms[start:]),
        "macd_hist": _series(sub, mh[start:]),
        "bb_mid": _series(sub, bm[start:]),
        "bb_upper": _series(sub, bu[start:]),
        "bb_lower": _series(sub, bl[start:]),
        "donchian20_upper_prior": _series(sub, du[start:]),
        "donchian20_lower_prior": _series(sub, dl[start:]),
    }
    if tf in ("H4", "H1", "M15"):
        ind["session_vwap_utc_day"] = _series(
            sub, session_vwap(sub.datetime_utc, h, l, c, v)[start:])

    def stamp(obj, idx_key="idx"):
        obj = dict(obj)
        obj["time"] = _t(sub, obj[idx_key])
        obj["knowable_time"] = _t(sub, obj["knowable_idx"]) \
            if "knowable_idx" in obj else None
        return obj

    return {
        "schema_version": SCHEMA_VERSION,
        "symbol": sym, "timeframe": tf,
        "asof_idx": int(asof), "asof_time": _t(sub, asof),
        "window_start_idx": int(start),
        "window_start_time": _t(sub, start),
        "params": {"swing_k": k, "sr_lookback": 500, "sr_tol_atr": 0.25,
                   "trendline_lookback": 300, "fvg_min_atr": 0.10,
                   "ob_disp_atr": 1.5},
        "indicators": ind,  # aligned to bars window_start_idx..asof_idx
        "swings": [stamp({**s, "knowable_idx": s["confirm_idx"]})
                   for s in swings],
        "sr_levels": levels,
        "trendlines": [{**t, "time": _t(sub, t["i1"]),
                        "knowable_time": _t(sub, t["knowable_idx"])}
                       for t in lines],
        "structure_events": [stamp(e) for e in events],
        "liquidity_sweeps": [stamp(s) for s in sweeps],
        "fvg_zones": [stamp(f) for f in fvgs],
        "order_blocks": [stamp(ob) for ob in obs],
    }


def write_overlay(sym, tf, df, path, **kw):
    ov = build_overlay(sym, tf, df, **kw)
    with open(path, "w") as f:
        json.dump(ov, f, indent=1)
    return ov
