"use strict";
/* Pure chart scale math shared by app.js (server version) and the
   standalone single-file build. No DOM access — unit-testable in Node
   (see ../test_scale_math.js). Familiar chart behaviour only. */
(function (root, factory) {
  const api = factory();
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.ScaleMath = api;
})(typeof self !== "undefined" ? self : this, function () {
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

  /* Dragging the right price axis vertically rescales the price range.
     Drag down (dy > 0) zooms out (range grows, candles get shorter);
     drag up zooms in (range shrinks, candles get taller). The price
     under the grab point (anchorPrice) stays at the same screen y. */
  function priceRangeForDrag(origMin, origMax, anchorPrice, dyPx) {
    const factor = clamp(Math.exp(dyPx * 0.005), 0.02, 50);
    return {
      min: anchorPrice - (anchorPrice - origMin) * factor,
      max: anchorPrice + (origMax - anchorPrice) * factor,
      factor,
    };
  }

  /* Vertical pan in manual scale mode: dragging content down by dyPx
     moves candles down, so the visible price window shifts up. */
  function panPriceRange(min, max, dyPx, plotH) {
    const shift = (dyPx / Math.max(1, plotH)) * (max - min);
    return { min: min + shift, max: max + shift };
  }

  /* Dragging the bottom time axis horizontally: drag right zooms in
     (fewer bars across, wider candles), drag left zooms out. */
  function timeCountForDrag(origCount, dxPx, minCount, maxCount) {
    return clamp(origCount * Math.exp(-dxPx * 0.005), minCount, maxCount);
  }

  /* Pinch: spreading fingers (curDist > startDist) zooms in. */
  function pinchCount(origCount, startDist, curDist, minCount, maxCount) {
    if (!(startDist > 0) || !(curDist > 0)) return origCount;
    return clamp((origCount * startDist) / curDist, minCount, maxCount);
  }

  function zoomCount(origCount, factor, minCount, maxCount) {
    return clamp(origCount * factor, minCount, maxCount);
  }

  /* "Nice" 1/2/2.5/5/10 tick step so axis labels stay readable and
     non-overlapping at any manual scale. */
  function niceTickStep(range, targetTicks) {
    if (!(range > 0) || !isFinite(range)) return 1;
    const raw = range / Math.max(1, targetTicks);
    const mag = Math.pow(10, Math.floor(Math.log10(raw)));
    for (const m of [1, 2, 2.5, 5, 10]) {
      if (m * mag >= raw) return m * mag;
    }
    return 10 * mag;
  }

  /* ---------- intrabar live-forming replay (pure, no DOM) ----------
     A replayed candle forms from COMPLETED lower-timeframe sub-bars:
     revealing sub-bar k means the replay clock has reached that
     sub-bar's close, and the forming OHLC is the aggregate of
     sub-bars 1..k only. Nothing from later sub-bars (or the canonical
     bar's final high/low/close) is used before the completion step,
     which then shows the canonical bar exactly as stored. */
  const TF_SECONDS = { W1: 604800, D1: 86400, H4: 14400, H1: 3600, M30: 1800, M15: 900, M5: 300, M1: 60 };
  /* Finest-first lower-TF candidates per chart TF. Availability is
     decided per bar from the data actually present (see
     chooseSubbars): e.g. M15 forms from M1 where M1 exists, else M5,
     else it steps bar-by-bar; H1 forms from M15, else M30 (forex/gold
     2010-2018), else bar-by-bar. */
  const LOWER_CANDIDATES = {
    W1: ["D1"], D1: ["H1"], H4: ["M15", "H1"], H1: ["M15", "M30"], M15: ["M1", "M5"],
  };

  /* Bucket of sub-bar timestamps that make up the canonical bar at
     barTime, as a half-open range [start, end), plus the replay-clock
     instants at bucket start/completion.
     W1 bars are Friday-labelled (W-FRI, label+closed right): the D1
     sub-bars are those timestamped (T-7d, T], i.e. Sat..Fri; the
     Friday D1 completes Sat 00:00, so clockEnd = T+1d and the clock
     starts at T-6d (when the previous week completed).
     All other TFs: sub-bars in [T, T+duration). */
  function bucketFor(tf, barTime) {
    const dur = TF_SECONDS[tf];
    if (!dur || !isFinite(barTime)) return null;
    if (tf === "W1") {
      return { start: barTime - dur + 1, end: barTime + 1,
               clockStart: barTime - dur + 86400, clockEnd: barTime + 86400 };
    }
    return { start: barTime, end: barTime + dur, clockStart: barTime, clockEnd: barTime + dur };
  }

  /* Sub-bars (sorted [epoch,o,h,l,c,v?]) whose timestamps fall in the
     bucket. Binary search; returns a slice (may be empty). */
  function subbarsInBucket(subBars, bucket) {
    if (!subBars || !subBars.length || !bucket) return [];
    let lo = 0, hi = subBars.length;
    while (lo < hi) { const m = (lo + hi) >> 1; if (subBars[m][0] < bucket.start) lo = m + 1; else hi = m; }
    const first = lo;
    hi = subBars.length;
    while (lo < hi) { const m = (lo + hi) >> 1; if (subBars[m][0] < bucket.end) lo = m + 1; else hi = m; }
    return subBars.slice(first, lo);
  }

  /* Forming OHLC from the first `count` sub-bars. count<=0 -> null
     (candle not yet visible). Volume sums sub-bar volume when present. */
  function aggregateForming(subBars, count, barTime) {
    const n = Math.min(count, subBars ? subBars.length : 0);
    if (!(n > 0)) return null;
    let hi = -Infinity, lo = Infinity, vol = 0;
    for (let i = 0; i < n; i++) {
      hi = Math.max(hi, subBars[i][2]); lo = Math.min(lo, subBars[i][3]);
      vol += subBars[i][5] || 0;
    }
    return [barTime, subBars[0][1], hi, lo, subBars[n - 1][4], vol];
  }

  /* Replay clock for a position: count sub-bars revealed (0 = bucket
     start, candle hidden), or the canonical completion instant. */
  function clockFor(bucket, subBars, count, lowerTf, completed) {
    if (completed) return bucket.clockEnd;
    if (!(count > 0) || !subBars || !subBars[count - 1]) return bucket.clockStart;
    return subBars[count - 1][0] + (TF_SECONDS[lowerTf] || 0);
  }

  /* Pick the finest candidate that can honestly form this bucket.
     candidates: [{tf, bars, seriesStart, seriesEnd}] finest-first,
     bars = full sorted series or a window covering the bucket;
     seriesStart/seriesEnd = first/last timestamp of the underlying
     series (or embedded window), used only to tell a genuine market
     closure (series existed, no sub-bars) from a data-window edge
     (series starts mid-bucket, so the forming open would be wrong).
     A candidate whose data starts mid-bucket is rejected in favour
     of a coarser one; if none qualifies, returns null and the caller
     steps bar-by-bar. `partialEnd` flags sub-bar data ending before
     the bucket completes (forming candle then snaps to canonical on
     the completion step). */
  function chooseSubbars(candidates, bucket) {
    for (const cand of candidates || []) {
      const subs = subbarsInBucket(cand.bars, bucket);
      if (!subs.length) continue;
      const lowerDur = TF_SECONDS[cand.tf] || 0;
      const startsMidBucket = subs[0][0] > bucket.start + lowerDur &&
        cand.seriesStart != null && cand.seriesStart > bucket.start;
      if (startsMidBucket) continue;
      const partialEnd = subs[subs.length - 1][0] + lowerDur < bucket.clockEnd &&
        cand.seriesEnd != null && cand.seriesEnd < bucket.end - lowerDur;
      return { tf: cand.tf, subbars: subs, partialEnd: !!partialEnd };
    }
    return null;
  }

  return {
    clamp,
    priceRangeForDrag,
    panPriceRange,
    timeCountForDrag,
    pinchCount,
    zoomCount,
    niceTickStep,
    TF_SECONDS,
    LOWER_CANDIDATES,
    bucketFor,
    subbarsInBucket,
    aggregateForming,
    clockFor,
    chooseSubbars,
  };
});
