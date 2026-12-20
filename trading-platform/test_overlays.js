"use strict";
/* Pure overlay/indicator tests for platform/overlays.js (JS port of
   structure/indicators.py + structure_detect.py).
   Run: node test_overlays.js */
const assert = require("assert");
const path = require("path");
const O = require(path.join(__dirname, "platform/overlays.js"));

const near = (a, b, msg) =>
  assert(Math.abs(a - b) < 1e-9, `${msg}: ${a} != ${b}`);
const eq = (a, b, msg) =>
  assert.strictEqual(JSON.stringify(a), JSON.stringify(b), msg);

/* ---- hand-computed indicator values (same as structure/tests) ---- */
{
  const e = O.ema([1, 2, 3, 4, 5], 3);
  assert(isNaN(e[1]), "EMA warm-up NaN");
  eq(e.slice(2), [2, 3, 4], "EMA3 SMA-seeded");
  eq(O.sma([1, 2, 3, 4, 5], 3).slice(2), [2, 3, 4], "SMA3");
  const a = O.atr([10, 11, 10.5, 12], [9, 9.5, 9, 10], [9.5, 10.5, 10, 11], 2);
  assert(isNaN(a[1]), "ATR warm-up NaN");
  near(a[2], 1.5, "ATR seed"); near(a[3], 1.75, "ATR Wilder");
  eq(O.rsi([10, 11, 10, 11, 10], 2).slice(2), [50, 75, 37.5], "RSI Wilder");
  assert.strictEqual(O.rsi([...Array(20).keys()], 14)[19], 100, "RSI all-up = 100");
  const m = O.macd([1, 2, 3, 4, 5, 6], 2, 3, 2);
  eq(m.line.slice(2), [0.5, 0.5, 0.5, 0.5], "MACD line");
  eq(m.signal.slice(3), [0.5, 0.5, 0.5], "MACD signal");
  eq(m.hist.slice(3), [0, 0, 0], "MACD hist");
  const bb = O.bollinger([2, 4, 4, 4, 5, 5, 7, 9], 8, 2);
  near(bb.mid[7], 5, "BB mid"); near(bb.upper[7], 9, "BB upper (pop std)");
  near(bb.lower[7], 1, "BB lower (pop std)");
  const dc = O.donchian([1, 3, 2, 5], [0, -1, 1, 2], 3);
  assert(isNaN(dc.upper[2]), "Donchian excl-current warm-up");
  near(dc.upper[3], 3, "Donchian prior-3 upper (excl current 5)");
  near(dc.lower[3], -1, "Donchian prior-3 lower");
  console.log("INDICATOR HAND-VALUE TESTS PASS");
}

/* ---- synthetic wavy series ---- */
function wavy(n) {
  const bars = [];
  for (let i = 0; i < n; i++) {
    const c = 100 + Math.sin(i / 8) * 10;
    const o = i ? bars[i - 1][4] : c - 0.3;
    bars.push([1700000000 + i * 86400, o,
      Math.max(o, c) + 0.4, Math.min(o, c) - 0.4, c]);
  }
  return bars;
}
const bars = wavy(400);

/* ---- S/R sanity: repeated peaks ~110.4 / troughs ~89.6 ---- */
{
  const r = O.computeOverlays(bars, 399);
  assert(r.sr.length > 0, "S/R levels found");
  const res = r.sr.find((z) => Math.abs(z.level - 110.4) < 1.5);
  assert(res, "resistance near repeated peaks 110.4: " +
    JSON.stringify(r.sr.slice(0, 3).map((z) => z.level)));
  assert(res.touches >= 3, "resistance touches >= 3, got " + res.touches);
  assert(res.strength > 0 && res.zone_low <= res.level && res.level <= res.zone_high,
    "S/R zone/strength sane");
  const sup = r.sr.find((z) => Math.abs(z.level - 89.6) < 1.5);
  assert(sup && sup.touches >= 3, "support near repeated troughs 89.6");
  // sorted by strength desc
  for (let i = 1; i < r.sr.length; i++) {
    assert(r.sr[i - 1].strength >= r.sr[i].strength, "S/R sorted by strength");
  }
  console.log("S/R SYNTHETIC SANITY PASS",
    `(res ${res.level.toFixed(2)} x${res.touches}, sup ${sup.level.toFixed(2)} x${sup.touches})`);
}

/* ---- truncation invariance: cutoff T identical with/without future ---- */
for (const T of [60, 150, 200, 317, 399]) {
  const full = O.computeOverlays(bars, T);
  const trunc = O.computeOverlays(bars.slice(0, T + 1), T);
  eq(full, trunc, `computeOverlays truncation-invariant at T=${T}`);
  for (const list of [full.sr, full.trendlines, full.events, full.sweeps,
                      full.fvgs, full.obs]) {
    for (const obj of list) {
      assert(obj.knowable_idx <= T, `knowable_idx <= ${T}`);
    }
  }
  for (const s of full.swings) assert(s.confirm_idx <= T, "swing confirmed by T");
  assert.strictEqual(full.ema[50].length, T + 1, "indicator arrays aligned to cutoff");
}
console.log("TRUNCATION-INVARIANCE TESTS PASS");

/* ---- forming bar: current bar is aggregate-so-far, not canonical ---- */
{
  const T = 200;
  const forming = bars.slice(0, T + 1).map((b) => b.slice());
  forming[T] = [bars[T][0], bars[T][1], bars[T][1] + 0.1,
                bars[T][1] - 0.1, bars[T][1] + 0.05]; // early sub-bar aggregate
  const rf = O.computeOverlays(forming, T);
  const rc = O.computeOverlays(bars, T);
  assert.notStrictEqual(rf.ema[9][T], rc.ema[9][T],
    "forming close feeds indicators, canonical close does not leak");
  eq(rf, O.computeOverlays(forming.slice(0, T + 1), T),
    "forming computation truncation-invariant");
  console.log("FORMING-BAR TEST PASS");
}

/* ---- FVG/OB status is as-of: open at formation, evolves later ---- */
{
  const end = O.computeOverlays(bars, 399);
  const filled = end.fvgs.find((f) => f.status === "filled" && f.idx > 30);
  assert(filled, "some FVG eventually filled");
  const atForm = O.computeOverlays(bars, filled.idx);
  const same = atForm.fvgs.find((f) => f.idx === filled.idx);
  assert(same && same.status === "open",
    "FVG status open as-of formation (not carried backward)");
  console.log("FVG STATUS AS-OF TEST PASS");
}

/* ---- trendlines: zero close-violations as-of cutoff ---- */
{
  const r = O.computeOverlays(bars, 399);
  assert(r.trendlines.length > 0 && r.trendlines.length <= 6,
    "trendlines top-3/side");
  for (const t of r.trendlines) {
    const tol = 0.25 * r.atr[399];
    for (let i = t.i1; i <= 399; i++) {
      const line = t.p1 + t.slope_per_bar * (i - t.i1);
      if (t.side === "support") assert(bars[i][4] >= line - tol - 1e-9, "support TL unviolated");
      else assert(bars[i][4] <= line + tol + 1e-9, "resistance TL unviolated");
    }
    assert(t.touches >= 2, "trendline touches >= 2");
  }
  console.log("TRENDLINE VALIDATION TEST PASS");
}

/* ---- groups subset + empty/short guards ---- */
{
  const only = O.computeOverlays(bars, 399, { ema: true });
  assert(only.ema && !only.rsi && only.sr.length === 0 && only.fvgs.length === 0,
    "groups subset computes only requested");
  assert(isFinite(only.atr[399]), "ATR always computed");
  assert.strictEqual(O.computeOverlays([], -1).asof, -1, "empty guard");
  assert.strictEqual(O.computeOverlays(bars, -1).asof, -1, "cutoff -1 guard");
  const short = O.computeOverlays(bars.slice(0, 10), 9);
  assert(short.sr.length === 0 && isNaN(short.ema[200][9]), "short series warm-up");
  console.log("GROUPS/GUARD TESTS PASS");
}

console.log("ALL OVERLAY TESTS PASS");
