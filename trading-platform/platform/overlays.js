"use strict";
/* Auto overlays + indicators shared by app.js (server version) and the
   standalone single-file build. Pure computation, no DOM — unit-testable
   in Node (see ../test_overlays.js).

   Faithful JS port of structure/indicators.py + structure/structure_detect.py
   (definitions + verdicts in ../INDICATORS.md). Same conventions:
   - EMA k=2/(n+1), SMA-seeded at idx n-1. ATR/RSI Wilder, seeded mean of
     first n values (TR/diffs over indices 1..n), first value at idx n.
   - Bollinger SMA20 +/- 2*population-std. Donchian-20 EXCLUDES current
     bar (prior-20 channel), so a close beyond it is a real breakout.
   - Swings fractal k=2, knowable at close idx+2. S/R: confirmed swings
     in last 500 bars clustered within 0.25*ATR[asof] of cluster median,
     >=2 touches >=5 bars apart, recency strength half-life 250 bars.
   - Trendlines: same-side swing pairs (lookback 300, >=10 bars apart,
     |slope| <= 0.20 ATR/bar), zero close-violations beyond 0.25 ATR
     between first anchor and asof, >=2 swing touches, top 3/side.
   - BOS/CHoCH, liquidity sweep, FVG (>=0.10 ATR), order block
     (displacement >=1.5 ATR) exactly as structure_detect.py.

   REPLAY SAFETY: computeOverlays(bars, asof, groups) slices bars to
   bars[0..asof] before computing anything, so objects/values at a replay
   cutoff are identical whether or not future bars exist in the input
   (truncation invariance, unit-tested). Callers pass display bars, i.e.
   the forming bar's aggregate-so-far OHLC as the current bar — never the
   canonical final bar. S/R, trendlines and FVG/OB status are as-of
   computations and are recomputed at every cutoff, never carried
   backward from a later asof.

   Simplification vs the Python track: computed on the loaded/embedded
   window only (server latest 3000 / jump 5000 bars; standalone embedded
   recent window), so indicator seeding starts at the window edge rather
   than full history. Warm-up NaNs and early-window EMA200 values differ
   from a full-history computation; S/R/trendline lookbacks (500/300)
   are inside the window except near its left edge. Session VWAP and
   relative volume are not ported (tick-volume proxy; see INDICATORS.md).
   These drawings are aids, not predictive signals: auto S/R showed no
   reliable bounce edge vs random levels, sweep-fade and FVG-retest were
   killed in testing (../INDICATORS.md). */
(function (root, factory) {
  const api = factory();
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.Overlays = api;
})(typeof self !== "undefined" ? self : this, function () {

  /* ---------------- indicators (indicators.py) ---------------- */
  function sma(x, n) {
    const out = new Array(x.length).fill(NaN);
    let s = 0;
    for (let i = 0; i < x.length; i++) {
      s += x[i];
      if (i >= n) s -= x[i - n];
      if (i >= n - 1) out[i] = s / n;
    }
    return out;
  }

  function ema(x, n) {
    const out = new Array(x.length).fill(NaN);
    if (x.length < n) return out;
    const k = 2 / (n + 1);
    let seed = 0;
    for (let i = 0; i < n; i++) seed += x[i];
    out[n - 1] = seed / n;
    for (let i = n; i < x.length; i++) out[i] = x[i] * k + out[i - 1] * (1 - k);
    return out;
  }

  function trueRange(h, l, c) {
    const tr = h.map((_, i) => h[i] - l[i]);
    for (let i = 1; i < c.length; i++) {
      tr[i] = Math.max(h[i] - l[i], Math.abs(h[i] - c[i - 1]), Math.abs(l[i] - c[i - 1]));
    }
    return tr;
  }

  function atr(h, l, c, n) {
    n = n || 14;
    const tr = trueRange(h, l, c);
    const out = new Array(tr.length).fill(NaN);
    if (tr.length > n) {
      let s = 0;
      for (let i = 1; i <= n; i++) s += tr[i];
      out[n] = s / n;
      for (let i = n + 1; i < tr.length; i++) out[i] = (out[i - 1] * (n - 1) + tr[i]) / n;
    }
    return out;
  }

  function rsi(c, n) {
    n = n || 14;
    const out = new Array(c.length).fill(NaN);
    if (c.length <= n) return out;
    let ag = 0, al = 0;
    for (let i = 1; i <= n; i++) {
      const d = c[i] - c[i - 1];
      ag += Math.max(d, 0); al += Math.max(-d, 0);
    }
    ag /= n; al /= n;
    out[n] = al === 0 ? 100 : 100 - 100 / (1 + ag / al);
    for (let i = n + 1; i < c.length; i++) {
      const d = c[i] - c[i - 1];
      ag = (ag * (n - 1) + Math.max(d, 0)) / n;
      al = (al * (n - 1) + Math.max(-d, 0)) / n;
      out[i] = al === 0 ? 100 : 100 - 100 / (1 + ag / al);
    }
    return out;
  }

  function macd(c, fast, slow, signal) {
    fast = fast || 12; slow = slow || 26; signal = signal || 9;
    const ef = ema(c, fast), es = ema(c, slow);
    const line = c.map((_, i) => ef[i] - es[i]);
    const sig = new Array(c.length).fill(NaN);
    const valid = [];
    for (let i = 0; i < line.length; i++) if (!isNaN(line[i])) valid.push(i);
    if (valid.length >= signal) {
      const seg = ema(valid.map((i) => line[i]), signal);
      valid.forEach((idx, j) => { sig[idx] = seg[j]; });
    }
    return { line, signal: sig, hist: line.map((v, i) => v - sig[i]) };
  }

  function bollinger(c, n, mult) {
    n = n || 20; mult = mult == null ? 2 : mult;
    const mid = sma(c, n);
    const upper = new Array(c.length).fill(NaN);
    const lower = new Array(c.length).fill(NaN);
    let s = 0, s2 = 0;
    for (let i = 0; i < c.length; i++) {
      s += c[i]; s2 += c[i] * c[i];
      if (i >= n) { s -= c[i - n]; s2 -= c[i - n] * c[i - n]; }
      if (i >= n - 1) {
        const mean = s / n;
        const sd = Math.sqrt(Math.max(s2 / n - mean * mean, 0));
        upper[i] = mean + mult * sd;
        lower[i] = mean - mult * sd;
      }
    }
    return { mid, upper, lower };
  }

  /* Prior-n channel excl. current bar (default in indicators.py). */
  function donchian(h, l, n) {
    n = n || 20;
    const upper = new Array(h.length).fill(NaN);
    const lower = new Array(h.length).fill(NaN);
    for (let i = n; i < h.length; i++) {
      let up = -Infinity, lo = Infinity;
      for (let j = i - n; j < i; j++) {
        if (h[j] > up) up = h[j];
        if (l[j] < lo) lo = l[j];
      }
      upper[i] = up; lower[i] = lo;
    }
    return { upper, lower };
  }

  /* ---------------- structure (structure_detect.py) ---------------- */
  function findSwings(h, l, k) {
    k = k == null ? 2 : k;
    const out = [];
    for (let i = k; i < h.length - k; i++) {
      let isHigh = true, isLow = true;
      for (let j = i - k; j < i; j++) {
        if (!(h[i] > h[j])) isHigh = false;
        if (!(l[i] < l[j])) isLow = false;
      }
      for (let j = i + 1; j <= i + k; j++) {
        if (!(h[i] >= h[j])) isHigh = false;
        if (!(l[i] <= l[j])) isLow = false;
      }
      if (isHigh) out.push({ idx: i, confirm_idx: i + k, kind: "high", price: h[i] });
      if (isLow) out.push({ idx: i, confirm_idx: i + k, kind: "low", price: l[i] });
    }
    out.sort((a, b) => a.confirm_idx - b.confirm_idx || a.idx - b.idx);
    return out;
  }

  function alternating(swings) {
    const out = [];
    for (const s of swings) {
      if (out.length && out[out.length - 1].kind === s.kind) {
        const prev = out[out.length - 1];
        const more = s.kind === "high" ? s.price > prev.price : s.price < prev.price;
        if (more) out[out.length - 1] = s;
      } else out.push(s);
    }
    return out;
  }

  function median(vals) {
    const v = vals.slice().sort((a, b) => a - b);
    const m = v.length >> 1;
    return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
  }

  /* S/R zones knowable at close of bar `asof` (bars already truncated). */
  function srLevels(h, l, c, asof, atrArr, swings) {
    const lookback = 500, tolAtr = 0.25, minTouches = 2, minSep = 5, halfLife = 250;
    if (isNaN(atrArr[asof]) || atrArr[asof] <= 0) return [];
    const tol = tolAtr * atrArr[asof];
    const pool = swings.filter((s) =>
      s.confirm_idx <= asof && s.idx >= asof - lookback + 1);
    pool.sort((a, b) => a.price - b.price);
    const clusters = [];
    for (const s of pool) {
      const last = clusters[clusters.length - 1];
      if (last && Math.abs(s.price - last._med) <= tol) {
        last.members.push(s);
        last._med = median(last.members.map((m) => m.price));
      } else {
        clusters.push({ members: [s], _med: s.price });
      }
    }
    const out = [];
    for (const cl of clusters) {
      const members = cl.members.slice().sort((a, b) => a.idx - b.idx);
      const touches = [];
      for (const m of members) {
        if (!touches.length || m.idx - touches[touches.length - 1].idx >= minSep) {
          touches.push(m);
        }
      }
      if (touches.length < minTouches) continue;
      let wsum = 0, level = 0, zlo = Infinity, zhi = -Infinity;
      for (const m of touches) {
        const w = Math.pow(0.5, (asof - m.idx) / halfLife);
        wsum += w; level += w * m.price;
        zlo = Math.min(zlo, m.price); zhi = Math.max(zhi, m.price);
      }
      level /= wsum;
      out.push({
        level, zone_low: zlo, zone_high: zhi,
        touches: touches.length, strength: wsum,
        side: level < c[asof] ? "support" : "resistance",
        first_idx: touches[0].idx,
        last_touch_idx: touches[touches.length - 1].idx,
        age_bars: asof - touches[touches.length - 1].idx,
        swing_idxs: touches.map((m) => m.idx),
        tol, atr: atrArr[asof], knowable_idx: asof,
      });
    }
    out.sort((a, b) => b.strength - a.strength);
    return out;
  }

  function trendlines(h, l, c, asof, atrArr, swings) {
    const lookback = 300, tolAtr = 0.25, minSep = 10, maxSlopeAtr = 0.20, top = 3;
    if (isNaN(atrArr[asof]) || atrArr[asof] <= 0) return [];
    const tol = tolAtr * atrArr[asof];
    const pool = swings.filter((s) => s.idx >= asof - lookback + 1);
    const results = [];
    for (const kind of ["low", "high"]) {
      const pts = pool.filter((s) => s.kind === kind);
      const cands = [];
      for (let x = 0; x < pts.length; x++) {
        for (let y = x + 1; y < pts.length; y++) {
          const s1 = pts[x], s2 = pts[y];
          if (s2.idx - s1.idx < minSep) continue;
          const slope = (s2.price - s1.price) / (s2.idx - s1.idx);
          if (Math.abs(slope) > maxSlopeAtr * atrArr[asof]) continue;
          let violated = false;
          for (let i = s1.idx; i <= asof; i++) {
            const line = s1.price + slope * (i - s1.idx);
            if (kind === "low" ? c[i] < line - tol : c[i] > line + tol) {
              violated = true; break;
            }
          }
          if (violated) continue;
          const touchIdxs = [];
          for (const s of pts) {
            if (s.idx < s1.idx) continue;
            const lv = s1.price + slope * (s.idx - s1.idx);
            if (Math.abs(s.price - lv) <= tol &&
                (!touchIdxs.length || s.idx - touchIdxs[touchIdxs.length - 1] >= 5)) {
              touchIdxs.push(s.idx);
            }
          }
          if (touchIdxs.length < 2) continue;
          const levelAsof = s1.price + slope * (asof - s1.idx);
          const score = touchIdxs.length +
            Math.pow(0.5, (asof - touchIdxs[touchIdxs.length - 1]) / 100);
          cands.push({
            side: kind === "low" ? "support" : "resistance",
            i1: s1.idx, p1: s1.price, i2: s2.idx, p2: s2.price,
            slope_per_bar: slope, slope_atr_per_bar: slope / atrArr[asof],
            level_at_asof: levelAsof, touches: touchIdxs.length,
            touch_idxs: touchIdxs, score, knowable_idx: s2.confirm_idx,
          });
        }
      }
      cands.sort((a, b) => b.score - a.score);
      const kept = [];
      for (const cand of cands) {
        const dup = kept.some((q) =>
          Math.abs(cand.level_at_asof - q.level_at_asof) <= tol &&
          Math.abs(cand.slope_per_bar - q.slope_per_bar) <= 0.02 * atrArr[asof]);
        if (!dup) kept.push(cand);
        if (kept.length >= top) break;
      }
      results.push(...kept);
    }
    return results;
  }

  function structureEvents(o, h, l, c, atrArr, swings) {
    const alt = alternating(swings);
    const byConfirm = new Map();
    for (const s of alt) {
      if (!byConfirm.has(s.confirm_idx)) byConfirm.set(s.confirm_idx, []);
      byConfirm.get(s.confirm_idx).push(s);
    }
    const events = [], sweeps = [];
    let trend = null;
    const prot = { high: null, low: null };
    for (let i = 0; i < c.length; i++) {
      for (const kind of ["high", "low"]) {
        const p = prot[kind];
        if (!p || p.swept || p.broken) continue;
        const depthAtr = (d) =>
          (!isNaN(atrArr[i]) && atrArr[i] > 0) ? d / atrArr[i] : null;
        if (kind === "high" && h[i] > p.price && c[i] < p.price) {
          sweeps.push({ idx: i, type: "sweep_high", level: p.price,
            swing_idx: p.idx, depth: h[i] - p.price,
            depth_atr: depthAtr(h[i] - p.price), knowable_idx: i });
          p.swept = true;
        }
        if (kind === "low" && l[i] < p.price && c[i] > p.price) {
          sweeps.push({ idx: i, type: "sweep_low", level: p.price,
            swing_idx: p.idx, depth: p.price - l[i],
            depth_atr: depthAtr(p.price - l[i]), knowable_idx: i });
          p.swept = true;
        }
      }
      for (const s of byConfirm.get(i) || []) {
        prot[s.kind] = Object.assign({}, s, { broken: false, swept: false });
      }
      let up = prot.high && !prot.high.broken && c[i] > prot.high.price;
      let dn = prot.low && !prot.low.broken && c[i] < prot.low.price;
      if (up && dn) { if (c[i] >= o[i]) dn = false; else up = false; }
      if (up) {
        events.push({ idx: i, type: trend === "down" ? "CHoCH_up" : "BOS_up",
          level: prot.high.price, swing_idx: prot.high.idx, knowable_idx: i });
        prot.high.broken = true; trend = "up";
      }
      if (dn) {
        events.push({ idx: i, type: trend === "up" ? "CHoCH_down" : "BOS_down",
          level: prot.low.price, swing_idx: prot.low.idx, knowable_idx: i });
        prot.low.broken = true; trend = "down";
      }
    }
    return { events, sweeps };
  }

  function fairValueGaps(h, l, atrArr) {
    const minAtr = 0.10, out = [];
    for (let i = 2; i < h.length; i++) {
      if (isNaN(atrArr[i]) || atrArr[i] <= 0) continue;
      if (l[i] > h[i - 2] && l[i] - h[i - 2] >= minAtr * atrArr[i]) {
        out.push({ idx: i, kind: "bullish", zone_low: h[i - 2], zone_high: l[i],
          size_atr: (l[i] - h[i - 2]) / atrArr[i], knowable_idx: i });
      } else if (h[i] < l[i - 2] && l[i - 2] - h[i] >= minAtr * atrArr[i]) {
        out.push({ idx: i, kind: "bearish", zone_low: h[i], zone_high: l[i - 2],
          size_atr: (l[i - 2] - h[i]) / atrArr[i], knowable_idx: i });
      }
    }
    return out;
  }

  function fvgStatus(h, l, fvg, asof) {
    let status = "open", firstTouch = null;
    const end = Math.min(asof, h.length - 1);
    for (let i = fvg.idx + 1; i <= end; i++) {
      if (fvg.kind === "bullish") {
        if (l[i] <= fvg.zone_high && firstTouch === null) {
          firstTouch = i; status = "touched";
        }
        if (l[i] <= fvg.zone_low) return { status: "filled", first_touch_idx: firstTouch };
      } else {
        if (h[i] >= fvg.zone_low && firstTouch === null) {
          firstTouch = i; status = "touched";
        }
        if (h[i] >= fvg.zone_high) return { status: "filled", first_touch_idx: firstTouch };
      }
    }
    return { status, first_touch_idx: firstTouch };
  }

  function orderBlocks(o, h, l, c, atrArr) {
    const lookback = 3, dispAtr = 1.5, out = [], seen = new Set();
    for (let d = 1; d < c.length; d++) {
      for (const kind of ["bullish", "bearish"]) {
        let jFound = null;
        for (let j = d - 1; j > Math.max(-1, d - 1 - lookback); j--) {
          if (kind === "bullish" && c[j] < o[j]) { jFound = j; break; }
          if (kind === "bearish" && c[j] > o[j]) { jFound = j; break; }
        }
        if (jFound === null || isNaN(atrArr[jFound]) || atrArr[jFound] <= 0) continue;
        const j = jFound, key = kind + ":" + j;
        if (kind === "bullish" && c[d] > h[j] &&
            c[d] - l[j] >= dispAtr * atrArr[j] && c[d] > o[d] && !seen.has(key)) {
          seen.add(key);
          out.push({ idx: j, kind, zone_low: l[j], zone_high: h[j],
            displacement_idx: d, knowable_idx: d });
        }
        if (kind === "bearish" && c[d] < l[j] &&
            h[j] - c[d] >= dispAtr * atrArr[j] && c[d] < o[d] && !seen.has(key)) {
          seen.add(key);
          out.push({ idx: j, kind, zone_low: l[j], zone_high: h[j],
            displacement_idx: d, knowable_idx: d });
        }
      }
    }
    return out;
  }

  function obStatus(h, l, c, ob, asof) {
    let status = "open";
    const end = Math.min(asof, c.length - 1);
    for (let i = ob.displacement_idx + 1; i <= end; i++) {
      if (ob.kind === "bullish") {
        if (c[i] < ob.zone_low) return "invalidated";
        if (l[i] <= ob.zone_high) status = "touched";
      } else {
        if (c[i] > ob.zone_high) return "invalidated";
        if (h[i] >= ob.zone_low) status = "touched";
      }
    }
    return status;
  }

  /* ---------------- entry point ----------------
     bars: [[epoch,o,h,l,c,...], ...] display bars (forming aggregate
     as the last/current bar). asof: cutoff index; bars beyond asof are
     ignored entirely. groups: {ema,bollinger,donchian,rsi,macd,sr,
     trendlines,structure,fvg,ob} booleans; omitted = all on. ATR is
     always computed (legend + structure tolerances). */
  const GROUP_KEYS = ["ema", "bollinger", "donchian", "rsi", "macd",
    "sr", "trendlines", "structure", "fvg", "ob"];

  function computeOverlays(bars, asof, groups) {
    const g = {};
    for (const k of GROUP_KEYS) g[k] = !groups || !!groups[k];
    const empty = { asof: -1, atr: [], ema: null, bollinger: null,
      donchian: null, rsi: null, macd: null, sr: [], trendlines: [],
      events: [], sweeps: [], fvgs: [], obs: [], swings: [] };
    if (!bars || !bars.length || asof == null || asof < 0) return empty;
    const cut = Math.min(asof, bars.length - 1);
    const slice = bars.slice(0, cut + 1);
    const o = slice.map((b) => b[1]), h = slice.map((b) => b[2]);
    const l = slice.map((b) => b[3]), c = slice.map((b) => b[4]);
    const atrArr = atr(h, l, c, 14);
    const needSwings = g.sr || g.trendlines || g.structure;
    const swings = needSwings ? findSwings(h, l, 2) : [];
    const out = { asof: cut, atr: atrArr, ema: null, bollinger: null,
      donchian: null, rsi: null, macd: null, sr: [], trendlines: [],
      events: [], sweeps: [], fvgs: [], obs: [], swings };
    if (g.ema) {
      out.ema = { 9: ema(c, 9), 21: ema(c, 21), 50: ema(c, 50), 200: ema(c, 200) };
    }
    if (g.bollinger) out.bollinger = bollinger(c, 20, 2);
    if (g.donchian) out.donchian = donchian(h, l, 20);
    if (g.rsi) out.rsi = rsi(c, 14);
    if (g.macd) out.macd = macd(c, 12, 26, 9);
    if (g.sr) out.sr = srLevels(h, l, c, cut, atrArr, swings);
    if (g.trendlines) out.trendlines = trendlines(h, l, c, cut, atrArr, swings);
    if (g.structure) {
      const se = structureEvents(o, h, l, c, atrArr, swings);
      out.events = se.events; out.sweeps = se.sweeps;
    }
    if (g.fvg) {
      out.fvgs = fairValueGaps(h, l, atrArr).map((f) =>
        Object.assign({}, f, fvgStatus(h, l, f, cut)));
    }
    if (g.ob) {
      out.obs = orderBlocks(o, h, l, c, atrArr).map((ob) =>
        Object.assign({}, ob, { status: obStatus(h, l, c, ob, cut) }));
    }
    return out;
  }

  return { sma, ema, trueRange, atr, rsi, macd, bollinger, donchian,
    findSwings, alternating, srLevels, trendlines, structureEvents,
    fairValueGaps, fvgStatus, orderBlocks, obStatus,
    computeOverlays, GROUP_KEYS };
});
