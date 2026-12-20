"""Replay-safe chart-structure detection.

REPLAY RULE (applies to everything here): an object with pivot/anchor index
i is only *knowable* at its `knowable_idx` (close of that bar). A replay at
bar T may display/use only objects with knowable_idx <= T, and any statistic
(strength, touches, mitigation) must be computed from bars <= T. Functions
that take `asof` enforce this; event scanners emit events whose knowable_idx
is the bar that completes the definition. Truncation-invariance is unit
tested: detecting on bars[:T+1] yields the same objects knowable by T as
detecting on the full series and filtering.

Definitions (defaults; see INDICATORS.md for rationale/sensitivity):
- Swing high/low: fractal k=2 (5-bar). high[i] strictly greater than the k
  highs to its left and >= the k highs to its right (earliest bar of an
  equal-high plateau wins). Mirror for lows. Knowable at close i+k.
  Optional ATR prominence filter: (high[i]-min(low[i-k:i+k+1])) >=
  atr_mult*ATR14[i] (ATR causal at i; the window lows are known by i+k).
- S/R zones: confirmed swings in lookback clustered by price, tolerance
  tol_atr*ATR[asof]; >=min_touches touches separated by >=min_sep bars.
  Strength = sum over touches of 0.5**(age_bars/half_life).
- Trendlines: lines through 2 confirmed same-side swings, validated by
  extra swing touches within tol and zero close-violations beyond tol
  between first anchor and asof. Knowable at 2nd anchor's confirmation.
- BOS/CHoCH: close through most recent confirmed (alternating) swing
  high/low. BOS = with prevailing trend (or first), CHoCH = against it.
  Knowable at close of break bar.
- Liquidity sweep: wick beyond a confirmed swing (confirmed strictly
  before the bar) with close back inside. Knowable at close of sweep bar.
  Each swing can be swept once (first time).
- FVG: 3-bar gap low[i]>high[i-2] (bullish) / high[i]<low[i-2] (bearish),
  size >= min_atr*ATR[i]. Knowable at close i. Mitigation tracked asof.
- Order block: last opposite-close candle within `lookback` bars before a
  displacement close through its extreme with displacement >= disp_atr*ATR.
  Zone = full candle range. Knowable at close of displacement bar.
  These are conventions for drawing/testing, not evidence of institutional
  orders.
"""
import numpy as np
from indicators import atr as atr_fn


def _arrays(df):
    return (df.open.values.astype(float), df.high.values.astype(float),
            df.low.values.astype(float), df.close.values.astype(float))


# ---------------------------------------------------------------- swings
def find_swings(df, k=2, atr_mult=0.0, atr_period=14):
    """Return list of dicts {idx, confirm_idx, kind:'high'|'low', price}
    sorted by confirm_idx then idx. Only pivots with confirm_idx < len(df)
    are returned (unconfirmed tail pivots are NOT knowable)."""
    o, h, l, c = _arrays(df)
    n = len(df)
    a = atr_fn(h, l, c, atr_period) if atr_mult > 0 else None
    out = []
    for i in range(k, n - k):
        if np.all(h[i] > h[i - k:i]) and np.all(h[i] >= h[i + 1:i + k + 1]):
            if a is None or (not np.isnan(a[i]) and
                             h[i] - l[i - k:i + k + 1].min() >= atr_mult * a[i]):
                out.append(dict(idx=i, confirm_idx=i + k, kind="high",
                                price=float(h[i])))
        if np.all(l[i] < l[i - k:i]) and np.all(l[i] <= l[i + 1:i + k + 1]):
            if a is None or (not np.isnan(a[i]) and
                             h[i - k:i + k + 1].max() - l[i] >= atr_mult * a[i]):
                out.append(dict(idx=i, confirm_idx=i + k, kind="low",
                                price=float(l[i])))
    out.sort(key=lambda s: (s["confirm_idx"], s["idx"]))
    return out


def alternating(swings):
    """Collapse consecutive same-kind swings (in confirm order) keeping the
    most extreme; the kept swing retains its own confirm_idx (knowable
    only then). Returns list in confirm order."""
    out = []
    for s in swings:
        if out and out[-1]["kind"] == s["kind"]:
            prev = out[-1]
            more = (s["price"] > prev["price"]) if s["kind"] == "high" \
                else (s["price"] < prev["price"])
            if more:
                out[-1] = s
        else:
            out.append(s)
    return out


# ------------------------------------------------------------------- S/R
def sr_levels(df, asof, k=2, atr_mult=0.0, lookback=500, tol_atr=0.25,
              min_touches=2, min_sep=5, half_life=250,
              swings=None, atr_arr=None):
    # swings/atr_arr: optional precomputed on the FULL series; filtering to
    # confirm_idx<=asof / causal ATR[asof] is identical to truncating
    # (truncation-invariance unit tested), just faster for rolling eval.
    """S/R zones knowable at close of bar `asof` (uses bars <= asof only).
    Swing highs and lows are clustered together (a level is a level; side
    is decided vs close[asof]). Returns list sorted by strength desc:
    {level, zone_low, zone_high, touches, strength, side, first_idx,
     last_touch_idx, age_bars, swing_idxs}"""
    sub = df.iloc[:asof + 1]
    o, h, l, c = _arrays(sub)
    a = atr_arr if atr_arr is not None else atr_fn(h, l, c, 14)
    if np.isnan(a[asof]) or a[asof] <= 0:
        return []
    tol = tol_atr * a[asof]
    pool = swings if swings is not None else find_swings(sub, k=k, atr_mult=atr_mult)
    swings = [s for s in pool
              if s["confirm_idx"] <= asof and s["idx"] >= asof - lookback + 1]
    swings.sort(key=lambda s: s["price"])
    clusters = []
    for s in swings:
        if clusters and abs(s["price"] - clusters[-1]["_med"]) <= tol:
            cl = clusters[-1]
            cl["members"].append(s)
            cl["_med"] = float(np.median([m["price"] for m in cl["members"]]))
        else:
            clusters.append(dict(members=[s], _med=s["price"]))
    out = []
    for cl in clusters:
        members = sorted(cl["members"], key=lambda s: s["idx"])
        # touches: greedy, separated by >= min_sep bars
        touches = []
        for m in members:
            if not touches or m["idx"] - touches[-1]["idx"] >= min_sep:
                touches.append(m)
        if len(touches) < min_touches:
            continue
        prices = np.array([m["price"] for m in touches])
        weights = np.array([0.5 ** ((asof - m["idx"]) / half_life)
                            for m in touches])
        level = float(np.average(prices, weights=weights))
        out.append(dict(
            level=level,
            zone_low=float(prices.min()), zone_high=float(prices.max()),
            touches=len(touches),
            strength=float(weights.sum()),
            side="support" if level < c[asof] else "resistance",
            first_idx=int(touches[0]["idx"]),
            last_touch_idx=int(touches[-1]["idx"]),
            age_bars=int(asof - touches[-1]["idx"]),
            swing_idxs=[int(m["idx"]) for m in touches],
            tol=float(tol), atr=float(a[asof])))
    out.sort(key=lambda z: -z["strength"])
    return out


# ------------------------------------------------------------- trendlines
def trendlines(df, asof, k=2, lookback=300, tol_atr=0.25, min_sep=10,
               max_slope_atr=0.20, top=3):
    """Validated trendlines knowable at `asof`. Support lines join swing
    lows, resistance lines swing highs. A candidate pair (i1,p1),(i2,p2),
    i2-i1>=min_sep, |slope|<=max_slope_atr*ATR[asof]/bar, is validated if
    (a) no close between i1..asof violates the line by > tol (below for
    support, above for resistance), and (b) touches = swing points of the
    same kind within tol of the line (anchors included), separated by
    >=5 bars. Score = touches + recency bonus. Returns top `top` per side,
    de-duplicated by slope/level-at-asof proximity.
    knowable_idx = confirm_idx of second anchor."""
    sub = df.iloc[:asof + 1]
    o, h, l, c = _arrays(sub)
    a = atr_fn(h, l, c, 14)
    if np.isnan(a[asof]) or a[asof] <= 0:
        return []
    tol = tol_atr * a[asof]
    swings = [s for s in find_swings(sub, k=k)
              if s["idx"] >= asof - lookback + 1]
    results = []
    for kind in ("low", "high"):
        pts = [s for s in swings if s["kind"] == kind]
        cands = []
        for x in range(len(pts)):
            for y in range(x + 1, len(pts)):
                s1, s2 = pts[x], pts[y]
                if s2["idx"] - s1["idx"] < min_sep:
                    continue
                slope = (s2["price"] - s1["price"]) / (s2["idx"] - s1["idx"])
                if abs(slope) > max_slope_atr * a[asof]:
                    continue
                idxs = np.arange(s1["idx"], asof + 1)
                line = s1["price"] + slope * (idxs - s1["idx"])
                viol = (c[idxs] < line - tol) if kind == "low" \
                    else (c[idxs] > line + tol)
                if viol.any():
                    continue
                touch_idxs = []
                for s in pts:
                    if s["idx"] < s1["idx"]:
                        continue
                    lv = s1["price"] + slope * (s["idx"] - s1["idx"])
                    if abs(s["price"] - lv) <= tol and \
                            (not touch_idxs or s["idx"] - touch_idxs[-1] >= 5):
                        touch_idxs.append(s["idx"])
                if len(touch_idxs) < 2:
                    continue
                level_asof = s1["price"] + slope * (asof - s1["idx"])
                score = len(touch_idxs) + 0.5 ** ((asof - touch_idxs[-1]) / 100)
                cands.append(dict(
                    side="support" if kind == "low" else "resistance",
                    i1=int(s1["idx"]), p1=float(s1["price"]),
                    i2=int(s2["idx"]), p2=float(s2["price"]),
                    slope_per_bar=float(slope),
                    slope_atr_per_bar=float(slope / a[asof]),
                    level_at_asof=float(level_asof),
                    touches=len(touch_idxs), touch_idxs=touch_idxs,
                    score=float(score),
                    knowable_idx=int(s2["confirm_idx"])))
        cands.sort(key=lambda d: -d["score"])
        kept = []
        for cand in cands:
            dup = any(abs(cand["level_at_asof"] - q["level_at_asof"]) <= tol
                      and abs(cand["slope_per_bar"] - q["slope_per_bar"])
                      <= 0.02 * a[asof] for q in kept)
            if not dup:
                kept.append(cand)
            if len(kept) >= top:
                break
        results.extend(kept)
    return results


# ------------------------------------------------- BOS/CHoCH + sweeps
def structure_events(df, k=2, atr_mult=0.0):
    """Scan bars in order. Returns (events, sweeps).
    events: {idx, type:'BOS_up'|'BOS_down'|'CHoCH_up'|'CHoCH_down',
             level, swing_idx, knowable_idx=idx}
    sweeps: {idx, type:'sweep_high'|'sweep_low', level, swing_idx,
             depth, depth_atr, knowable_idx=idx}
    Protected swing = most recent confirmed alternating swing of that kind,
    not yet broken/swept. A swing confirmed at bar i is eligible for a
    break on bar i's close, but a sweep requires confirm_idx < i (the level
    must have been knowable before the bar started). If one bar closes
    through both levels, only the direction of the bar (close vs open) is
    emitted — intrabar order is unknowable from OHLC."""
    o, h, l, c = _arrays(df)
    a = atr_fn(h, l, c, 14)
    swings = alternating(find_swings(df, k=k, atr_mult=atr_mult))
    by_confirm = {}
    for s in swings:
        by_confirm.setdefault(s["confirm_idx"], []).append(s)
    events, sweeps = [], []
    trend = None
    prot = {"high": None, "low": None}   # dict swing + broken/swept flags
    for i in range(len(df)):
        # sweeps first: level must pre-date this bar
        for kind in ("high", "low"):
            p = prot[kind]
            if p is None or p["swept"] or p["broken"]:
                continue
            if kind == "high" and h[i] > p["price"] and c[i] < p["price"]:
                sweeps.append(dict(idx=i, type="sweep_high", level=p["price"],
                                   swing_idx=p["idx"],
                                   depth=float(h[i] - p["price"]),
                                   depth_atr=float((h[i] - p["price"]) / a[i])
                                   if not np.isnan(a[i]) and a[i] > 0 else None,
                                   knowable_idx=i))
                p["swept"] = True
            if kind == "low" and l[i] < p["price"] and c[i] > p["price"]:
                sweeps.append(dict(idx=i, type="sweep_low", level=p["price"],
                                   swing_idx=p["idx"],
                                   depth=float(p["price"] - l[i]),
                                   depth_atr=float((p["price"] - l[i]) / a[i])
                                   if not np.isnan(a[i]) and a[i] > 0 else None,
                                   knowable_idx=i))
                p["swept"] = True
        # register swings confirmed at this close
        for s in by_confirm.get(i, []):
            prot[s["kind"]] = dict(s, broken=False, swept=False)
        # breaks on this close
        up = prot["high"] is not None and not prot["high"]["broken"] \
            and c[i] > prot["high"]["price"]
        dn = prot["low"] is not None and not prot["low"]["broken"] \
            and c[i] < prot["low"]["price"]
        if up and dn:
            if c[i] >= o[i]:
                dn = False
            else:
                up = False
        if up:
            typ = "CHoCH_up" if trend == "down" else "BOS_up"
            events.append(dict(idx=i, type=typ, level=prot["high"]["price"],
                               swing_idx=prot["high"]["idx"], knowable_idx=i))
            prot["high"]["broken"] = True
            trend = "up"
        if dn:
            typ = "CHoCH_down" if trend == "up" else "BOS_down"
            events.append(dict(idx=i, type=typ, level=prot["low"]["price"],
                               swing_idx=prot["low"]["idx"], knowable_idx=i))
            prot["low"]["broken"] = True
            trend = "down"
    return events, sweeps


# ------------------------------------------------------------------- FVG
def fair_value_gaps(df, min_atr=0.10):
    """Bullish: low[i] > high[i-2], zone [high[i-2], low[i]].
    Bearish: high[i] < low[i-2], zone [high[i], low[i-2]].
    Knowable at close i. Mitigation is NOT baked in (depends on asof);
    use fvg_status()."""
    o, h, l, c = _arrays(df)
    a = atr_fn(h, l, c, 14)
    out = []
    for i in range(2, len(df)):
        if np.isnan(a[i]) or a[i] <= 0:
            continue
        if l[i] > h[i - 2] and (l[i] - h[i - 2]) >= min_atr * a[i]:
            out.append(dict(idx=i, kind="bullish", zone_low=float(h[i - 2]),
                            zone_high=float(l[i]),
                            size_atr=float((l[i] - h[i - 2]) / a[i]),
                            knowable_idx=i))
        elif h[i] < l[i - 2] and (l[i - 2] - h[i]) >= min_atr * a[i]:
            out.append(dict(idx=i, kind="bearish", zone_low=float(h[i]),
                            zone_high=float(l[i - 2]),
                            size_atr=float((l[i - 2] - h[i]) / a[i]),
                            knowable_idx=i))
    return out


def fvg_status(df, fvg, asof):
    """'open' | 'touched' (price entered zone) | 'filled' (price traded
    through whole zone) using bars (fvg.idx, asof]. Also first-touch idx."""
    o, h, l, c = _arrays(df)
    status, first_touch = "open", None
    for i in range(fvg["idx"] + 1, min(asof, len(df) - 1) + 1):
        if fvg["kind"] == "bullish":
            if l[i] <= fvg["zone_high"] and first_touch is None:
                first_touch = i; status = "touched"
            if l[i] <= fvg["zone_low"]:
                return "filled", first_touch
        else:
            if h[i] >= fvg["zone_low"] and first_touch is None:
                first_touch = i; status = "touched"
            if h[i] >= fvg["zone_high"]:
                return "filled", first_touch
    return status, first_touch


# ------------------------------------------------------------ order blocks
def order_blocks(df, lookback=3, disp_atr=1.5):
    """Bullish OB: last bearish candle j (close<open) within `lookback`
    bars before displacement bar d where close[d] > high[j] and
    close[d]-low[j] >= disp_atr*ATR[j]. Zone [low[j], high[j]].
    Knowable at close d. Bearish mirror. One OB per displacement bar
    (the last opposite candle); duplicate zones from consecutive
    displacement bars are de-duplicated by candle idx."""
    o, h, l, c = _arrays(df)
    a = atr_fn(h, l, c, 14)
    out, seen = [], set()
    for d in range(1, len(df)):
        for kind in ("bullish", "bearish"):
            j_found = None
            for j in range(d - 1, max(-1, d - 1 - lookback), -1):
                if kind == "bullish" and c[j] < o[j]:
                    j_found = j; break
                if kind == "bearish" and c[j] > o[j]:
                    j_found = j; break
            if j_found is None or np.isnan(a[j_found]) or a[j_found] <= 0:
                continue
            j = j_found
            if kind == "bullish" and c[d] > h[j] and \
                    c[d] - l[j] >= disp_atr * a[j] and c[d] > o[d]:
                if ("bullish", j) not in seen:
                    seen.add(("bullish", j))
                    out.append(dict(idx=j, kind="bullish",
                                    zone_low=float(l[j]), zone_high=float(h[j]),
                                    displacement_idx=d, knowable_idx=d))
            if kind == "bearish" and c[d] < l[j] and \
                    h[j] - c[d] >= disp_atr * a[j] and c[d] < o[d]:
                if ("bearish", j) not in seen:
                    seen.add(("bearish", j))
                    out.append(dict(idx=j, kind="bearish",
                                    zone_low=float(l[j]), zone_high=float(h[j]),
                                    displacement_idx=d, knowable_idx=d))
    return out


def ob_status(df, ob, asof):
    """'open' | 'touched' | 'invalidated' (close through far side of zone)
    using bars (displacement_idx, asof]."""
    o, h, l, c = _arrays(df)
    status = "open"
    for i in range(ob["displacement_idx"] + 1, min(asof, len(df) - 1) + 1):
        if ob["kind"] == "bullish":
            if c[i] < ob["zone_low"]:
                return "invalidated"
            if l[i] <= ob["zone_high"]:
                status = "touched"
        else:
            if c[i] > ob["zone_high"]:
                return "invalidated"
            if h[i] >= ob["zone_low"]:
                status = "touched"
    return status
