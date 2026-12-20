"use strict";
/* Interaction tests with DOM stubs (no headless browser in this env):
   A) standalone template — axis drags, pinch, drawings, live-forming
      replay, Skip, mode switch, date jump, scrub, export/import.
   B) server app.js — same replay semantics over a stubbed /api.
   Run: node test_interactions.js */
const assert = require("assert");
const fs = require("fs");
const vm = require("vm");
const path = require("path");

const TP = __dirname;
const scaleMath = fs.readFileSync(path.join(TP, "platform/scale_math.js"), "utf8");
const overlaysJs = fs.readFileSync(path.join(TP, "platform/overlays.js"), "utf8");
const DAY = 86400;
const T0 = Date.UTC(2026, 0, 5) / 1000; // Monday

/* Synthetic exact series: D1 canonical = exact aggregate of its H1. */
function synthSeries() {
  const h1 = [], d1 = [];
  for (let d = 0; d < 300; d++) {
    let hi = -Infinity, lo = Infinity, o, c;
    for (let h = 0; h < 24; h++) {
      const base = 100 + d + h * 0.01;
      const bar = [T0 + d * DAY + h * 3600, base, base + 2, base - 2, base + 0.5, 10];
      h1.push(bar);
      if (h === 0) o = bar[1];
      hi = Math.max(hi, bar[2]); lo = Math.min(lo, bar[3]); c = bar[4];
    }
    d1.push([T0 + d * DAY, o, hi, lo, c, 240]);
  }
  const w1 = [];
  for (let w = 0; w < 43; w++) {
    const days = d1.slice(w * 7, w * 7 + 7);
    if (!days.length) break;
    w1.push([T0 + (w * 7 + 4) * DAY, days[0][1],
      Math.max(...days.map((b) => b[2])), Math.min(...days.map((b) => b[3])),
      days[days.length - 1][4], 1000]);
  }
  const m15 = [], m5 = [];
  for (let i = 0; i < 400; i++) {
    const base = 200 + i * 0.1;
    m15.push([T0 + i * 900, base, base + 1, base - 1, base + 0.25, 5]);
    for (let k = 0; k < 3; k++) {
      const b5 = base + k * 0.03;
      m5.push([T0 + i * 900 + k * 300, b5, b5 + 0.5, b5 - 0.5, b5 + 0.1, 2]);
    }
  }
  const h4 = [];
  for (let i = 0; i < 400; i++) {
    const base = 150 + i * 0.2;
    h4.push([T0 + i * 14400, base, base + 3, base - 3, base + 1, 50]);
  }
  return { D1: d1, H1: h1, W1: w1, H4: h4, M15: m15, M5: m5 };
}
const SYN = synthSeries();
const eq = (a,b,msg)=>assert.strictEqual(JSON.stringify(a),JSON.stringify(b),msg);

function makeEl(id) {
  return {
    id, children: [], style: {}, dataset: {}, offsetHeight: 40,
    textContent: "", innerHTML: "", value: "", className: "", hidden: false,
    classList: {
      _set: new Set(),
      toggle(name, force) { if (force) this._set.add(name); else this._set.delete(name); },
      add(name) { this._set.add(name); },
      contains(name) { return this._set.has(name); },
    },
    appendChild(c) { this.children.push(c); return c; },
    addEventListener() {},
    click() { if (this.onclick) this.onclick(); },
  };
}
function ctxStubFactory() {
  return new Proxy({}, {
    get(t, prop) {
      if (prop === "measureText") return () => ({ width: 60 });
      if (prop in t) return t[prop];
      return () => {};
    },
    set(t, prop, v) { t[prop] = v; return true; },
  });
}

/* ================= A) standalone template ================= */
function runStandalone(data) {
  const tpl = fs.readFileSync(path.join(TP, "platform/standalone_template.html"), "utf8");
  const scripts = [...tpl.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
  assert.strictEqual(scripts.length, 2, "template has scale-math + app script blocks");
  const handlers = {};
  const canvas = makeEl("cv");
  canvas.width = 0; canvas.height = 0;
  canvas.getContext = () => ctxStubFactory();
  canvas.setPointerCapture = () => {};
  canvas.addEventListener = (name, fn) => { handlers[name] = fn; };
  const elements = { cv: canvas };
  const toolBtns = ["pan", "trend", "hline", "zone"].map((t) => {
    const b = makeEl("tool-" + t); b.dataset.tool = t; return b;
  });
  const store = {};
  const timers = {};
  let timerSeq = 0;
  const sandbox = {
    console, Date, Math, JSON, URLSearchParams,
    setInterval: (cb, ms) => { timers[++timerSeq] = cb; return timerSeq; },
    clearInterval: (id) => { delete timers[id]; },
    setTimeout, devicePixelRatio: 1, innerWidth: 900, innerHeight: 700,
    localStorage: {
      getItem: (k) => (k in store ? store[k] : null),
      setItem: (k, v) => { store[k] = String(v); },
    },
    confirm: () => true, alert: () => {},
    Blob: class { constructor(parts) { this.parts = parts; } },
    URL: { createObjectURL: () => "blob:x", revokeObjectURL: () => {} },
    document: {
      getElementById: (id) => elements[id] || (elements[id] = makeEl(id)),
      createElement: () => makeEl(""),
      querySelectorAll: (sel) => (sel === ".tool" ? toolBtns : []),
      addEventListener: (name, fn) => { handlers["doc:" + name] = fn; },
    },
    addEventListener: (name, fn) => { handlers["win:" + name] = fn; },
  };
  sandbox.window = sandbox; sandbox.self = sandbox;
  // pre-seed element state the HTML would carry
  elements.replayBar = makeEl("replayBar"); elements.replayBar.hidden = true;
  elements.ovPanel = makeEl("ovPanel"); elements.ovPanel.hidden = true;
  elements.speed = makeEl("speed"); elements.speed.value = "5";
  elements.scrub = makeEl("scrub");
  elements.jumpDate = makeEl("jumpDate");
  vm.createContext(sandbox);
  const appScript = scripts[1].replace("__DATA__", JSON.stringify(data)).replace("__META__", "{}");
  const hooks = `;globalThis.__test={
    get manualScale(){return manualScale}, get view(){return view},
    get drawings(){return drawings}, get replayOn(){return replayOn},
    get replayIdx(){return replayIdx}, get subCount(){return subCount},
    get replayCompleted(){return replayCompleted}, get replayMode(){return replayMode},
    get selected(){return selected}, get bars(){return bars},
    get notice(){return notice}, get tf(){return tf},
    displayBar, replayClock, granularityLabel, drawingVisible,
    serializeDrawings, parseImportedDrawings, sanitizeDrawings, geom, cutoffIdx,
    get ov(){return ov}, overlayData, indicatorLegend};`;
  vm.runInContext(scripts[0].replace("__SCALE_MATH__", scaleMath).replace("__OVERLAYS__", overlaysJs), sandbox);
  vm.runInContext(appScript + hooks, sandbox);
  const fire = (name, ev) => handlers[name](Object.assign(
    { pointerId: 1, pointerType: "mouse", preventDefault() {} }, ev));
  return { T: sandbox.__test, elements, toolBtns, fire, handlers, timers, store, sandbox };
}

{
  const data = { XAUUSD: { D1: SYN.D1.map((b) => b.slice(0, 5)), W1: SYN.W1.map((b) => b.slice(0, 5)),
    H4: SYN.H4.map((b) => b.slice(0, 5)), H1: SYN.H1.map((b) => b.slice(0, 5)),
    M15: SYN.M15.map((b) => b.slice(0, 5)), M5: SYN.M5.map((b) => b.slice(0, 5)) } };
  const { T, elements, toolBtns, fire, handlers, timers } = runStandalone(data);

  const g0 = T.geom();
  assert.strictEqual(Math.round(g0.pw), 784, "plot width");
  assert.strictEqual(T.manualScale, null, "starts in auto scale");
  const autoRange = g0.hi - g0.lo;

  // price-axis drag down -> manual, range grows; dblclick resets
  fire("pointerdown", { offsetX: 820, offsetY: 200 });
  fire("pointermove", { offsetX: 820, offsetY: 300 });
  fire("pointerup", { offsetX: 820, offsetY: 300 });
  assert(T.manualScale, "price-axis drag sets manual scale");
  assert(Math.abs((T.manualScale.max - T.manualScale.min) / autoRange - Math.exp(0.5)) < 1e-9);
  assert.strictEqual(elements.autofit.textContent, "Manual");
  fire("dblclick", { offsetX: 820, offsetY: 200 });
  assert.strictEqual(T.manualScale, null, "dblclick axis resets auto-fit");

  // time-axis drag + wheel + pinch zoom
  const count0 = T.view.count;
  fire("pointerdown", { offsetX: 400, offsetY: 610 });
  fire("pointermove", { offsetX: 500, offsetY: 610 });
  fire("pointerup", { offsetX: 500, offsetY: 610 });
  assert(T.view.count < count0, "time-axis drag right zooms in");
  const count1 = T.view.count;
  fire("wheel", { offsetX: 400, offsetY: 300, deltaY: -100 });
  assert(T.view.count < count1, "wheel up zooms in");
  const count2 = T.view.count;
  fire("pointerdown", { pointerId: 1, pointerType: "touch", offsetX: 300, offsetY: 300 });
  fire("pointerdown", { pointerId: 2, pointerType: "touch", offsetX: 400, offsetY: 300 });
  fire("pointermove", { pointerId: 2, pointerType: "touch", offsetX: 500, offsetY: 300 });
  assert(T.view.count < count2, "pinch spread zooms in");
  fire("pointerup", { pointerId: 2, pointerType: "touch", offsetX: 500, offsetY: 300 });
  fire("pointerup", { pointerId: 1, pointerType: "touch", offsetX: 300, offsetY: 300 });
  assert.strictEqual(T.drawings.length, 0, "pinch release is not a tap (no drawing)");

  // drawing placement + hit-test after rescaling
  toolBtns[2].onclick(); // hline
  fire("pointerdown", { offsetX: 400, offsetY: 250 });
  fire("pointerup", { offsetX: 400, offsetY: 250 });
  assert.strictEqual(T.drawings.length, 1, "hline placed by tap");
  const hlinePrice = T.drawings[0].p;
  fire("pointerdown", { offsetX: 820, offsetY: 300 });
  fire("pointermove", { offsetX: 820, offsetY: 200 }); // zoom price in
  fire("pointerup", { offsetX: 820, offsetY: 200 });
  toolBtns[0].onclick();
  const yNow = T.geom().y(hlinePrice);
  fire("pointerdown", { offsetX: 400, offsetY: yNow });
  fire("pointerup", { offsetX: 400, offsetY: yNow });
  assert.strictEqual(T.selected, 0, "hline hit-test works after price rescale");
  elements.autofit.onclick();

  // --- live-forming replay ---
  elements.replay.onclick();
  assert.strictEqual(T.replayOn, true);
  assert.strictEqual(elements.replayBar.hidden, false, "bottom replay bar shown");
  assert.strictEqual(T.replayIdx, 100, "replay starts 200 bars back, completed");
  assert.strictEqual(T.replayCompleted, true);
  // step sub: next candle starts forming from first H1
  elements.stepf.onclick();
  assert.strictEqual(T.replayIdx, 101);
  assert.strictEqual(T.subCount, 1);
  assert.strictEqual(T.replayCompleted, false);
  const forming1 = T.displayBar(101);
  eq(forming1.slice(0, 5), SYN.H1[101 * 24].slice(0, 5).map((v, i) => i === 0 ? SYN.D1[101][0] : v),
    "forming candle = first H1 aggregate");
  assert.notStrictEqual(JSON.stringify(forming1.slice(1, 5)),
    JSON.stringify(SYN.D1[101].slice(1, 5)),
    "forming candle is not the completed canonical bar");
  assert.strictEqual(T.displayBar(102), null, "future bar hidden");
  assert(T.granularityLabel().includes("H1 sub-bars 1/24"), T.granularityLabel());
  // a few more sub-steps, then SKIP mid-forming -> next bar completed exactly
  elements.stepf.onclick(); elements.stepf.onclick();
  assert.strictEqual(T.subCount, 3);
  const clockMid = T.replayClock();
  assert.strictEqual(clockMid, SYN.D1[101][0] + 3 * 3600, "clock = 3rd H1 close");
  // mode switch preserves clock/position exactly
  elements.modeBar.onclick();
  assert.strictEqual(T.replayMode, "bar");
  assert.strictEqual(T.replayClock(), clockMid, "mode switch preserves clock");
  assert.strictEqual(T.replayIdx, 101); assert.strictEqual(T.subCount, 3);
  elements.modeLive.onclick();
  assert.strictEqual(T.replayClock(), clockMid, "switch back preserves clock");
  // hover far right must not leak future OHLC into legend
  fire("pointermove", { offsetX: 780, offsetY: 100 });
  const legend = elements.legend.innerHTML;
  assert(legend.includes("FORMING"), "legend shows forming state: " + legend);
  assert(!legend.includes(SYN.D1[110][4].toFixed(2)), "legend has no future close");
  // SKIP from mid-forming
  elements.skip.onclick();
  assert.strictEqual(T.replayIdx, 102, "Skip lands on next bar");
  assert.strictEqual(T.replayCompleted, true, "Skip lands completed");
  eq(T.displayBar(102).slice(0, 5), SYN.D1[102].slice(0, 5),
    "Skip bar OHLC = canonical exactly");
  // Skip again = bar-by-bar
  elements.skip.onclick();
  assert.strictEqual(T.replayIdx, 103); assert.strictEqual(T.replayCompleted, true);
  // step back sub from completed -> full aggregate, then decrement
  elements.stepb.onclick();
  assert.strictEqual(T.replayCompleted, false); assert.strictEqual(T.subCount, 24);
  elements.stepb.onclick();
  assert.strictEqual(T.subCount, 23);
  // play in bar mode advances completed bars; live mode advances sub-bars
  elements.modeBar.onclick();
  elements.play.onclick();
  const tickBar = Object.values(timers)[0];
  tickBar();
  assert.strictEqual(T.replayIdx, 104); assert.strictEqual(T.replayCompleted, true,
    "bar-mode Play = Skip per tick");
  elements.play.onclick(); // pause
  elements.modeLive.onclick();
  elements.play.onclick();
  const tickLive = Object.values(timers)[0];
  tickLive();
  assert.strictEqual(T.replayIdx, 105); assert.strictEqual(T.subCount, 1,
    "live Play forms next candle sub-bar by sub-bar");
  elements.play.onclick();
  // scrub to completed bar
  elements.scrub.value = "50";
  elements.scrub.oninput({ target: elements.scrub });
  assert.strictEqual(T.replayIdx, 50); assert.strictEqual(T.replayCompleted, true);
  // date jump in replay positions before target, Play forms it
  const d150 = new Date(SYN.D1[150][0] * 1000).toISOString().slice(0, 10);
  elements.jumpDate.value = d150;
  elements.jumpBtn.onclick();
  assert.strictEqual(T.replayIdx, 149, "replay date jump lands before target");
  elements.stepf.onclick();
  assert.strictEqual(T.replayIdx, 150); assert.strictEqual(T.subCount, 1);
  // date jump out of range (after) clamps + notice
  elements.jumpDate.value = "2999-01-01";
  elements.jumpBtn.onclick();
  assert(T.notice.includes("after the last"), "out-of-range notice: " + T.notice);
  assert.strictEqual(T.replayIdx, 298);
  // date jump before first embedded bar
  elements.jumpDate.value = "1990-01-01";
  elements.jumpBtn.onclick();
  assert(T.notice.includes("before the first"), T.notice);
  assert.strictEqual(T.replayIdx, 0); assert.strictEqual(T.cutoffIdx(), -1,
    "first bar hidden until first sub-bar revealed");
  elements.stepf.onclick();
  assert.strictEqual(T.subCount, 1); assert.strictEqual(T.cutoffIdx(), 0);
  // legacy future drawing hidden in replay; created-in-replay visible
  const legacy = { type: "trend", t1: SYN.D1[0][0], p1: 100, t2: SYN.D1[200][0], p2: 300, cc: null };
  assert.strictEqual(T.drawingVisible(legacy), false, "future-endpoint drawing hidden");
  const mine = { type: "trend", t1: SYN.D1[0][0], p1: 100, t2: SYN.D1[0][0], p2: 101, cc: T.replayClock() };
  assert.strictEqual(T.drawingVisible(mine), true, "drawing made at clock visible");
  // export/import round-trip + sanitize
  const round = T.parseImportedDrawings(T.serializeDrawings());
  eq(round.drawings, JSON.parse(JSON.stringify(T.drawings)),
    "export/import round-trip exact");
  assert.strictEqual(round.symbol, "XAUUSD"); assert.strictEqual(round.tf, "D1");
  assert.strictEqual(T.sanitizeDrawings([null, { type: "hline", p: "x" },
    { type: "trend", t1: 1, p1: 2 }, { type: "hline", p: 42 }]).length, 1,
    "corrupt drawings dropped");
  // TF switch during replay preserves clock to new TF sub-bar resolution
  elements.scrub.value = "100";
  elements.scrub.oninput({ target: elements.scrub });
  elements.stepf.onclick(); elements.stepf.onclick(); elements.stepf.onclick();
  const clockD1 = T.replayClock();
  const tfBtns = elements.tfs.children;
  tfBtns[0].onclick(); // W1
  assert.strictEqual(T.tf, "W1");
  assert(T.replayClock() <= clockD1 && T.replayClock() > clockD1 - DAY,
    "TF switch preserves clock within D1 sub-bar resolution");
  tfBtns[1].onclick(); // back to D1
  assert.strictEqual(T.tf, "D1");
  // keyboard: shift+right = Skip, right = sub step
  const idxBefore = T.replayIdx;
  handlers["doc:keydown"]({ key: "ArrowRight", shiftKey: true, target: {}, preventDefault() {} });
  assert.strictEqual(T.replayIdx, idxBefore + 1, "Shift+→ Skip");
  assert.strictEqual(T.replayCompleted, true);
  elements.replay.onclick(); // exit replay
  assert.strictEqual(T.replayOn, false);
  console.log("STANDALONE INTERACTION TESTS PASS");
}

/* standalone M15 forms from embedded M5; Skip lands next completed */
{
  const data = { XAUUSD: { D1: SYN.D1.map((b) => b.slice(0, 5)), W1: [], H4: [],
    H1: [], M15: SYN.M15.map((b) => b.slice(0, 5)), M5: SYN.M5.map((b) => b.slice(0, 5)) } };
  const { T, elements } = runStandalone(data);
  elements.tfs.children[4].onclick(); // M15
  assert.strictEqual(T.tf, "M15");
  elements.replay.onclick();
  elements.stepf.onclick();
  assert(T.granularityLabel().includes("M5 sub-bars 1/3"), T.granularityLabel());
  assert.strictEqual(T.replayCompleted, false);
  const idx = T.replayIdx;
  elements.skip.onclick();
  assert.strictEqual(T.replayIdx, idx + 1);
  eq(T.displayBar(idx + 1).slice(0, 5), SYN.M15[idx + 1].slice(0, 5),
    "M15 Skip OHLC canonical exact");
  console.log("STANDALONE M15/M5 FORMING TEST PASS");
}

/* standalone empty-data guard */
{
  const empty = { XAUUSD: { D1: [], W1: [], H4: [], H1: [], M15: [] } };
  const { T, elements, fire } = runStandalone(empty);
  elements.replay.onclick();
  elements.stepf.onclick(); elements.skip.onclick(); elements.play.onclick();
  fire("pointerdown", { offsetX: 100, offsetY: 100 });
  fire("wheel", { offsetX: 100, offsetY: 100, deltaY: -100 });
  assert.strictEqual(T.bars.length, 0, "empty series: no crash");
  console.log("STANDALONE EMPTY-DATA TEST PASS");
}

/* standalone overlays: toggles render, replay cutoff safety, legend */
{
  const Overlays = require(path.join(TP, "platform/overlays.js"));
  const wavy = [];
  for (let i = 0; i < 400; i++) {
    const c = 100 + i * 0.05 + Math.sin(i / 9) * 6 + Math.sin(i / 23) * 4;
    const o = i ? wavy[i - 1][4] : c - 0.3;
    wavy.push([T0 + i * DAY, o, Math.max(o, c) + 0.8, Math.min(o, c) - 0.8, c]);
  }
  const data = { XAUUSD: { D1: wavy, W1: [], H4: [], H1: [], M15: [], M5: [] } };
  const { T, elements } = runStandalone(data);
  // panel toggle + all overlay toggles on (render each time, no error)
  assert.strictEqual(elements.ovPanel.hidden, true);
  elements.ovBtn.onclick();
  assert.strictEqual(elements.ovPanel.hidden, false, "fx panel opens");
  const ovBtns = elements.ovPanel.children.filter((b) => b.dataset && b.dataset.ov);
  assert.strictEqual(ovBtns.length, 10, "10 overlay toggles");
  for (const b of ovBtns) if (!T.ov[b.dataset.ov]) b.onclick();
  for (const k of Object.keys(T.ov)) assert.strictEqual(T.ov[k], true, k + " on");
  let ovd = T.overlayData();
  assert.strictEqual(ovd.asof, 399);
  assert(ovd.sr.length > 0, "auto S/R levels on wavy data");
  assert(ovd.events.length > 0, "BOS/CHoCH events on wavy data");
  assert(isFinite(ovd.ema[200][399]) && isFinite(ovd.rsi[399]), "EMA200/RSI finite");
  assert(elements.legend.innerHTML.includes("ATR14"), "legend ATR: " + elements.legend.innerHTML);
  assert(elements.legend.innerHTML.includes("RSI14"), "legend RSI");
  // replay: overlays recomputed as-of cutoff, nothing knowable after it
  elements.replay.onclick();
  elements.scrub.value = "200";
  elements.scrub.oninput({ target: elements.scrub });
  ovd = T.overlayData();
  assert.strictEqual(ovd.asof, 200, "overlay asof = replay cutoff");
  for (const list of [ovd.sr, ovd.trendlines, ovd.events, ovd.sweeps, ovd.fvgs, ovd.obs]) {
    for (const obj of list) {
      assert(obj.knowable_idx <= 200, "knowable_idx <= cutoff: " + JSON.stringify(obj));
    }
  }
  // identical to computing on truncated bars alone (no future influence)
  const trunc = Overlays.computeOverlays(wavy.slice(0, 201), 200, T.ov);
  eq(JSON.parse(JSON.stringify(ovd.sr)), JSON.parse(JSON.stringify(trunc.sr)),
    "S/R at cutoff identical with/without future bars");
  eq(JSON.parse(JSON.stringify(ovd.events)), JSON.parse(JSON.stringify(trunc.events)),
    "events at cutoff identical with/without future bars");
  assert.strictEqual(ovd.ema[50][200], trunc.ema[50][200], "EMA at cutoff truncation-invariant");
  // Skip advances cutoff and overlays follow
  elements.skip.onclick();
  assert.strictEqual(T.overlayData().asof, 201, "Skip -> overlay asof 201");
  // toggling everything off still renders; ATR legend remains
  for (const b of ovBtns) if (T.ov[b.dataset.ov]) b.onclick();
  assert(elements.legend.innerHTML.includes("ATR14"), "ATR legend with overlays off");
  console.log("STANDALONE OVERLAY TESTS PASS");
}

/* ================= B) server app.js ================= */
async function runServerApp() {
  const appSrc = fs.readFileSync(path.join(TP, "platform/app.js"), "utf8");
  const handlers = {};
  const canvas = makeEl("chart");
  canvas.width = 0; canvas.height = 0;
  canvas.getContext = () => ctxStubFactory();
  canvas.setPointerCapture = () => {};
  canvas.getBoundingClientRect = () => ({ width: 900, height: 600, left: 0, top: 0 });
  canvas.addEventListener = (name, fn) => { handlers[name] = fn; };
  const elements = { chart: canvas };
  const toolBtns = ["cursor", "hline", "trend", "rect"].map((t) => {
    const b = makeEl("tool-" + t); b.dataset.tool = t; return b;
  });
  const store = {}; const timers = {}; let timerSeq = 0;
  const seriesFor = (sym, tf) => (sym === "EMPTY" ? [] : (SYN[tf] || []));
  async function fakeFetch(url) {
    const u = new URL(url, "http://x");
    if (u.pathname === "/api/symbols") {
      return { ok: true, json: async () => ({ symbols: [
        { symbol: "XAUUSD", timeframes: [] }, { symbol: "EURUSD", timeframes: [] },
        { symbol: "EMPTY", timeframes: [] }] }) };
    }
    const sym = u.searchParams.get("symbol"), tf = u.searchParams.get("tf");
    const all = seriesFor(sym, tf);
    if (!all.length && sym !== "EMPTY") return { ok: false, status: 400, json: async () => ({}) };
    let startIdx = 0, endIdx = all.length, anchor = null, anchorOut = null;
    if (u.searchParams.has("from")) {
      const from = +u.searchParams.get("from"), to = +u.searchParams.get("to");
      startIdx = all.findIndex((b) => b[0] >= from);
      if (startIdx < 0) startIdx = all.length;
      endIdx = all.findIndex((b) => b[0] >= to);
      if (endIdx < 0) endIdx = all.length;
    } else if (u.searchParams.has("start")) {
      const ts = Date.parse(u.searchParams.get("start") + "T00:00:00Z") / 1000;
      anchor = all.findIndex((b) => b[0] >= ts);
      if (anchor < 0) { anchorOut = "after"; anchor = all.length - 1; }
      else if (ts < (all[0] || [Infinity])[0]) anchorOut = "before";
      const before = +u.searchParams.get("before") || 0;
      const limit = +u.searchParams.get("limit") || 2000;
      startIdx = Math.max(0, anchor - before);
      endIdx = Math.min(all.length, startIdx + limit);
      anchor = anchor - startIdx;
    } else {
      const limit = +u.searchParams.get("limit") || 2000;
      startIdx = Math.max(0, all.length - limit);
    }
    return { ok: true, json: async () => ({
      symbol: sym, tf, total: all.length, start_index: startIdx,
      end_index: endIdx, anchor_index: anchor, anchor_out_of_range: anchorOut,
      truncated: false,
      series_first: all.length ? all[0][0] : null,
      series_last: all.length ? all[all.length - 1][0] : null,
      count: endIdx - startIdx, bars: all.slice(startIdx, endIdx),
    }) };
  }
  const sandbox = {
    console, Date, Math, JSON, URL, URLSearchParams, setTimeout,
    setInterval: (cb) => { timers[++timerSeq] = cb; return timerSeq; },
    clearInterval: (id) => { delete timers[id]; },
    devicePixelRatio: 1,
    fetch: fakeFetch,
    localStorage: {
      getItem: (k) => (k in store ? store[k] : null),
      setItem: (k, v) => { store[k] = String(v); },
    },
    confirm: () => true, alert: () => {},
    Blob: class { constructor(parts) { this.parts = parts; } },
    document: {
      getElementById: (id) => elements[id] || (elements[id] = makeEl(id)),
      createElement: () => makeEl(""),
      querySelectorAll: (sel) => {
        if (sel === "#tools .tool") return toolBtns;
        if (sel === "#tfButtons button") return elements.tfButtons.children;
        return [];
      },
      addEventListener: (name, fn) => { handlers["doc:" + name] = fn; },
    },
    addEventListener: (name, fn) => { handlers["win:" + name] = fn; },
  };
  sandbox.window = sandbox; sandbox.self = sandbox;
  sandbox.URL.createObjectURL = () => "blob:x";
  sandbox.URL.revokeObjectURL = () => {};
  elements.speed = makeEl("speed"); elements.speed.value = "5";
  elements.drawColor = makeEl("drawColor"); elements.drawColor.value = "#f5c542";
  elements.drawLabel = makeEl("drawLabel"); elements.drawLabel.value = "";
  elements.replayControls = makeEl("replayControls"); elements.replayControls.hidden = true;
  elements.ovBar = makeEl("ovBar"); elements.ovBar.hidden = true;
  elements.jumpDate = makeEl("jumpDate");
  vm.createContext(sandbox);
  vm.runInContext(scaleMath, sandbox);
  vm.runInContext(overlaysJs, sandbox);
  const hooks = `;globalThis.__test={state,displayBar,replayClock,granularityLabel,
    drawingVisible,serializeDrawings,parseImportedDrawings,sanitizeDrawings,
    skipBar,stepSub,setReplayMode,jumpToDate,switchTo,cutoff,overlayData,indicatorLegend,render};`;
  vm.runInContext(appSrc + hooks, sandbox);
  const flush = async () => { for (let i = 0; i < 10; i++) await new Promise((r) => setTimeout(r, 0)); };
  await flush();
  const T = sandbox.__test;
  const fire = (name, ev) => handlers[name](Object.assign(
    { pointerId: 1, pointerType: "mouse", clientX: 0, clientY: 0, preventDefault() {} }, ev));
  return { T, elements, toolBtns, fire, handlers, timers, flush };
}

(async () => {
  const { T, elements, fire, timers, flush } = await runServerApp();
  assert.strictEqual(T.state.symbol, "XAUUSD");
  assert.strictEqual(T.state.bars.length, 300, "server app loaded D1 window");

  // enter replay, jump to date -> before target, form it, Skip mid-forming
  await elements.replayToggle.onclick();
  assert.strictEqual(T.state.replayOn, true);
  const d150 = new Date(SYN.D1[150][0] * 1000).toISOString().slice(0, 10);
  elements.jumpDate.value = d150;
  await T.jumpToDate(d150);
  // window starts 600 before anchor clamped to 0, so indices align with SYN
  assert.strictEqual(T.state.replayIdx, 149, "replay jump before target");
  await T.stepSub(1);
  assert.strictEqual(T.state.replayIdx, 150);
  assert.strictEqual(T.state.subCount, 1);
  assert(T.granularityLabel().includes("H1 sub-bars 1/24"), T.granularityLabel());
  assert.strictEqual(T.displayBar(151), null, "future hidden");
  await T.stepSub(1); await T.stepSub(1);
  const clockMid = T.replayClock();
  assert.strictEqual(clockMid, SYN.D1[150][0] + 3 * 3600);
  T.setReplayMode("bar");
  assert.strictEqual(T.replayClock(), clockMid, "mode switch preserves clock (server)");
  assert.strictEqual(T.state.subCount, 3);
  T.setReplayMode("live");
  assert.strictEqual(T.replayClock(), clockMid);
  // hover future: legend must not show future close
  fire("pointermove", { clientX: 800, clientY: 100 });
  assert(!elements.legend.innerHTML.includes(SYN.D1[160][4].toFixed(2)),
    "legend no future leak: " + elements.legend.innerHTML);
  // Skip mid-forming -> next completed exact
  await elements.skipBtn.onclick();
  assert.strictEqual(T.state.replayIdx, 151);
  assert.strictEqual(T.state.replayCompleted, true);
  eq(T.displayBar(151).slice(0, 5), SYN.D1[151].slice(0, 5),
    "Skip OHLC canonical exact (server)");
  // bar-mode Play tick = Skip
  T.setReplayMode("bar");
  elements.playPause.onclick();
  const tick = Object.values(timers)[0];
  tick(); await flush();
  assert.strictEqual(T.state.replayIdx, 152);
  assert.strictEqual(T.state.replayCompleted, true);
  elements.playPause.onclick();
  T.setReplayMode("live");
  // scrub
  elements.replaySlider.value = "60";
  await elements.replaySlider.oninput({ target: elements.replaySlider });
  assert.strictEqual(T.state.replayIdx, 60);
  // TF switch during replay preserves clock (D1 -> H4: clock to M15 res)
  await T.stepSub(1); await T.stepSub(1);
  const clockBeforeTf = T.replayClock();
  await T.switchTo("XAUUSD", "H4");
  assert.strictEqual(T.state.tf, "H4");
  assert(Math.abs(T.replayClock() - clockBeforeTf) <= 14400,
    `TF switch clock preserved-ish ${clockBeforeTf} -> ${T.replayClock()}`);
  // symbol switch during replay keeps replay on + clock
  const clockBeforeSym = T.replayClock();
  await T.switchTo("EURUSD", "H4");
  assert.strictEqual(T.state.symbol, "EURUSD");
  assert.strictEqual(T.state.replayOn, true);
  assert(Math.abs(T.replayClock() - clockBeforeSym) <= 14400, "symbol switch clock kept");
  // manual scale resets on switch, button updated
  T.state.manualScale = { min: 1, max: 2 };
  await T.switchTo("EURUSD", "D1");
  assert.strictEqual(T.state.manualScale, null, "manual scale reset on TF switch");
  // date jump out of range
  await T.jumpToDate("2999-01-01");
  assert(T.state.notice.includes("after the last"), T.state.notice);
  // drawings: future legacy hidden, round-trip, sanitize
  const legacy = { id: "x", type: "trend", created_clock: null,
    points: [{ t: SYN.D1[0][0], p: 100 }, { t: SYN.D1[299][0], p: 400 }] };
  assert.strictEqual(T.drawingVisible(legacy), false);
  T.state.drawings = [{ id: "a", type: "hline", points: [{ t: 0, p: 123.5 }],
    color: "#f5c542", label: "S/R", created_clock: null }];
  const round = T.parseImportedDrawings(T.serializeDrawings());
  eq(round.drawings, T.state.drawings, "server export/import round-trip");
  assert.strictEqual(round.symbol, "EURUSD");
  assert.strictEqual(T.sanitizeDrawings([{ type: "trend", points: [{ t: 1, p: 2 }] },
    { type: "hline", points: [{ t: 1, p: 2 }], color: "red" }]).length, 1,
    "sanitize drops 1-point trend, fixes colour");
  // overlays: fx bar toggles render in replay, asof = cutoff, legend values
  elements.ovToggle.onclick();
  assert.strictEqual(elements.ovBar.hidden, false, "fx bar opens (server)");
  const ovBtns = elements.ovBar.children.filter((b) => b.dataset && b.dataset.ov);
  assert.strictEqual(ovBtns.length, 10, "10 overlay toggles (server)");
  for (const b of ovBtns) if (!T.state.ov[b.dataset.ov]) b.onclick();
  for (const k of Object.keys(T.state.ov)) assert.strictEqual(T.state.ov[k], true, k + " on (server)");
  T.render();
  const ovd = T.overlayData();
  assert.strictEqual(ovd.asof, T.cutoff(), "overlay asof = replay cutoff (server)");
  for (const list of [ovd.sr, ovd.trendlines, ovd.events, ovd.sweeps, ovd.fvgs, ovd.obs]) {
    for (const obj of list) assert(obj.knowable_idx <= T.cutoff(), "knowable <= cutoff (server)");
  }
  assert(isFinite(ovd.atr[ovd.asof]), "ATR finite (server)");
  assert(elements.legend.innerHTML.includes("ATR14"), "legend ATR (server): " + elements.legend.innerHTML);
  assert(elements.legend.innerHTML.includes("EMA9"), "legend EMA (server)");
  for (const b of ovBtns) if (T.state.ov[b.dataset.ov]) b.onclick();
  T.render();
  console.log("SERVER OVERLAY TESTS PASS");
  // empty symbol: no crash through replay controls
  await T.switchTo("EMPTY", "D1");
  assert.strictEqual(T.state.bars.length, 0);
  await T.stepSub(1); await T.skipBar();
  elements.playPause.onclick();
  console.log("SERVER APP INTERACTION TESTS PASS");
  console.log("ALL INTERACTION TESTS PASS");
})().catch((e) => { console.error(e); process.exit(1); });
