"use strict";
/* Unit tests for platform/scale_math.js — run: node test_scale_math.js */
const assert = require("assert");
const SM = require("./platform/scale_math.js");

const near = (a, b, eps = 1e-9) => Math.abs(a - b) <= eps * Math.max(1, Math.abs(b));

// 1) Price-axis drag down zooms out: range grows by exp(dy*0.005), anchor fixed.
{
  const r = SM.priceRangeForDrag(100, 200, 150, 100);
  assert(near(r.factor, Math.exp(0.5), 1e-12), "drag factor");
  assert(near(r.max - r.min, 100 * Math.exp(0.5)), "range grows on drag down");
  // anchor price stays at same relative position (same screen y)
  assert(near((150 - r.min) / (r.max - r.min), 0.5), "anchor stays put");
  assert(r.min < 100 && r.max > 200, "candles get shorter (zoom out)");
}
// 2) Price-axis drag up zooms in: range shrinks, candles taller.
{
  const r = SM.priceRangeForDrag(100, 200, 180, -100);
  assert(near(r.max - r.min, 100 * Math.exp(-0.5)), "range shrinks on drag up");
  assert(near((180 - r.min) / (r.max - r.min), 0.8), "off-centre anchor stays put");
  assert(r.min > 100 && r.max < 200, "candles get taller (zoom in)");
}
// 3) Zero drag = identity; extreme drags are clamped, never inverted/NaN.
{
  const r0 = SM.priceRangeForDrag(100, 200, 150, 0);
  assert(r0.min === 100 && r0.max === 200, "zero drag identity");
  for (const dy of [-100000, 100000]) {
    const r = SM.priceRangeForDrag(100, 200, 150, dy);
    assert(isFinite(r.min) && isFinite(r.max) && r.max > r.min, "clamped drag sane");
  }
}
// 4) Manual -> reset restores auto-fit range (state model used by both apps).
{
  const auto = { min: 100, max: 200 };
  let manualScale = null;
  const drag = SM.priceRangeForDrag(auto.min, auto.max, 150, 120);
  manualScale = { min: drag.min, max: drag.max };
  assert(manualScale.max - manualScale.min > auto.max - auto.min, "manual set by drag");
  manualScale = null; // double-tap axis / Auto button
  const effective = manualScale || auto;
  assert(effective.min === 100 && effective.max === 200, "reset restores auto-fit");
}
// 5) Vertical pan in manual mode shifts window, range unchanged.
{
  const r = SM.panPriceRange(100, 200, 50, 500); // drag down 50px of 500px plot
  assert(near(r.min, 110) && near(r.max, 210), "pan down shifts window up by 10% of range");
  assert(near(r.max - r.min, 100), "pan keeps range");
}
// 6) Time-axis drag: right zooms in (fewer bars), left zooms out; clamped.
{
  assert(SM.timeCountForDrag(120, 100, 10, 600) < 120, "drag right = wider candles");
  assert(near(SM.timeCountForDrag(120, 100, 10, 600), 120 * Math.exp(-0.5)), "time drag factor");
  assert(SM.timeCountForDrag(120, -100, 10, 600) > 120, "drag left = narrower candles");
  assert(SM.timeCountForDrag(120, 100000, 10, 600) === 10, "time zoom clamped at min");
  assert(SM.timeCountForDrag(120, -100000, 10, 600) === 600, "time zoom clamped at max");
  assert(SM.timeCountForDrag(120, 0, 10, 600) === 120, "zero time drag identity");
}
// 7) Pinch: spread zooms in, squeeze zooms out, degenerate distances safe.
{
  assert(near(SM.pinchCount(120, 100, 200, 10, 600), 60), "pinch spread halves count");
  assert(near(SM.pinchCount(120, 200, 100, 10, 600), 240), "pinch squeeze doubles count");
  assert(SM.pinchCount(120, 0, 100, 10, 600) === 120, "zero start distance safe");
  assert(SM.pinchCount(120, 100, 0, 10, 600) === 120, "zero current distance safe");
}
// 8) Wheel/button zoom count.
{
  assert(near(SM.zoomCount(120, 1.15, 10, 3000), 138), "wheel out");
  assert(SM.zoomCount(120, 0.0001, 10, 3000) === 10, "zoom clamped");
}
// 9) Nice ticks: step is 1/2/2.5/5/10 x power of ten, labels won't overlap.
for (const range of [0.0013, 0.047, 1.9, 37, 812, 45000]) {
  const step = SM.niceTickStep(range, 8);
  const mantissa = step / Math.pow(10, Math.floor(Math.log10(step)));
  assert([1, 2, 2.5, 5, 10].some((m) => near(mantissa, m, 1e-9)), `nice step for ${range}`);
  assert(range / step <= 8.0001, `tick count bounded for ${range}`);
  assert(range / step >= 3.2, `tick count not too sparse for ${range}`);
}
assert(SM.niceTickStep(0, 8) === 1 && SM.niceTickStep(NaN, 8) === 1, "degenerate range safe");

console.log("ALL SCALE MATH TESTS PASS");

/* ---------- intrabar forming replay math ---------- */
{
  const D = 86400, T0 = Date.UTC(2026, 0, 5) / 1000; // Monday 2026-01-05
  // D1 bucket = that UTC day; H1 sub-bars aggregate progressively.
  const bk = SM.bucketFor("D1", T0);
  assert.strictEqual(bk.start, T0); assert.strictEqual(bk.end, T0 + D);
  assert.strictEqual(bk.clockStart, T0); assert.strictEqual(bk.clockEnd, T0 + D);
  const h1 = [];
  for (let h = 0; h < 24; h++) h1.push([T0 + h * 3600, 100 + h, 101 + h, 99 + h, 100.5 + h, 10]);
  h1.push([T0 + D, 999, 999, 999, 999, 10]); // next day must not leak in
  const subs = SM.subbarsInBucket(h1, bk);
  assert.strictEqual(subs.length, 24, "D1 bucket holds 24 H1, next day excluded");
  assert.strictEqual(SM.aggregateForming(subs, 0, T0), null, "0 sub-bars = candle hidden");
  const f1 = SM.aggregateForming(subs, 1, T0);
  assert.deepStrictEqual(f1, [T0, 100, 101, 99, 100.5, 10], "forming after 1 sub-bar");
  const f3 = SM.aggregateForming(subs, 3, T0);
  assert.deepStrictEqual(f3, [T0, 100, 103, 99, 102.5, 30],
    "forming OHLC uses only revealed sub-bars (no future high/close)");
  assert.strictEqual(SM.clockFor(bk, subs, 3, "H1", false), T0 + 3 * 3600,
    "clock = close of last revealed sub-bar");
  assert.strictEqual(SM.clockFor(bk, subs, 0, "H1", false), T0, "clock at bucket start");
  assert.strictEqual(SM.clockFor(bk, subs, 24, "H1", true), T0 + D, "completion clock");

  // W1 Friday label: D1 sub-bars Sat..Fri (T-6d..T), clock ends Sat.
  const fri = T0 + 4 * D; // Friday 2026-01-09
  const wbk = SM.bucketFor("W1", fri);
  assert.strictEqual(wbk.clockStart, fri - 6 * D);
  assert.strictEqual(wbk.clockEnd, fri + D);
  const d1 = [];
  for (let d = -8; d <= 2; d++) d1.push([fri + d * D, 10 + d, 11 + d, 9 + d, 10.5 + d, 1]);
  const wsubs = SM.subbarsInBucket(d1, wbk);
  assert.deepStrictEqual(wsubs.map((b) => b[0]),
    [-6, -5, -4, -3, -2, -1, 0].map((d) => fri + d * D),
    "W1 bucket = D1 Sat..Fri, previous Friday excluded");
  assert.strictEqual(SM.clockFor(wbk, wsubs, wsubs.length, "D1", false), fri + D,
    "Friday D1 completes Sat 00:00");

  // H4/H1/M15 buckets and candidate chains.
  assert.deepStrictEqual(SM.LOWER_CANDIDATES,
    { W1: ["D1"], D1: ["H1"], H4: ["M15", "H1"], H1: ["M15", "M30"], M15: ["M1", "M5"] });
  const h4bk = SM.bucketFor("H4", T0);
  assert.strictEqual(h4bk.end - h4bk.start, 14400);
  const m15 = [];
  for (let i = 0; i < 16; i++) m15.push([T0 + i * 900, 50, 51, 49, 50.5, 1]);
  assert.strictEqual(SM.subbarsInBucket(m15, h4bk).length, 16, "H4 = 16xM15");

  // chooseSubbars: finest available wins; window-edge partial rejected.
  const m15bk = SM.bucketFor("M15", T0);
  const m5 = [0, 1, 2].map((i) => [T0 + i * 300, 10, 11, 9, 10.5, 1]);
  let chosen = SM.chooseSubbars([
    { tf: "M1", bars: [], seriesStart: null, seriesEnd: null },
    { tf: "M5", bars: m5, seriesStart: T0 - 99999, seriesEnd: T0 + 99999 },
  ], m15bk);
  assert.strictEqual(chosen.tf, "M5", "M15 falls back M1 -> M5");
  assert.strictEqual(chosen.subbars.length, 3);
  // M1 series starts mid-bucket (open would be wrong) -> reject to M5.
  const m1partial = [[T0 + 600, 10, 11, 9, 10.5, 1]];
  chosen = SM.chooseSubbars([
    { tf: "M1", bars: m1partial, seriesStart: T0 + 600, seriesEnd: T0 + 99999 },
    { tf: "M5", bars: m5, seriesStart: T0 - 99999, seriesEnd: T0 + 99999 },
  ], m15bk);
  assert.strictEqual(chosen.tf, "M5", "mid-bucket-start candidate rejected");
  // No candidate data at all -> null (bar-by-bar).
  assert.strictEqual(SM.chooseSubbars([
    { tf: "M1", bars: [], seriesStart: null, seriesEnd: null },
    { tf: "M5", bars: [], seriesStart: null, seriesEnd: null },
  ], m15bk), null, "no sub-bars = bar-by-bar fallback");
  // Market closure (series existed, first sub-bar late) is accepted.
  const lateH1 = [[T0 + 21 * 3600, 10, 11, 9, 10.5, 1], [T0 + 22 * 3600, 10.5, 11, 10, 10.8, 1]];
  chosen = SM.chooseSubbars([
    { tf: "H1", bars: lateH1, seriesStart: T0 - 999999, seriesEnd: T0 + 999999 },
  ], bk);
  assert.strictEqual(chosen.subbars.length, 2, "Sunday-stub style late start accepted");
  // Embedded-window edge: series starts mid-day -> rejected (bar-by-bar).
  assert.strictEqual(SM.chooseSubbars([
    { tf: "H1", bars: lateH1, seriesStart: T0 + 21 * 3600, seriesEnd: T0 + 999999 },
  ], bk), null, "embedded window starting mid-bucket rejected");
  // Partial end flagged when sub-bar data ends before bucket completes.
  chosen = SM.chooseSubbars([
    { tf: "M5", bars: m5.slice(0, 2), seriesStart: T0 - 99999, seriesEnd: T0 + 300 },
  ], m15bk);
  assert.strictEqual(chosen.partialEnd, true, "partial-end flagged");
}
console.log("ALL REPLAY MATH TESTS PASS");
