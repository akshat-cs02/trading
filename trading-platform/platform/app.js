"use strict";
/* Local candlestick backtesting platform — vanilla JS + canvas, no CDN. */

const $ = (id) => document.getElementById(id);
const canvas = $("chart"), ctx = canvas.getContext("2d");
const AXIS_W = 80, TIME_H = 24;
const TF_SECONDS = { W1: 604800, D1: 86400, H4: 14400, H1: 3600, M15: 900 };
const LOAD_LIMIT = 3000;

const state = {
  symbol: "XAUUSD", tf: "D1", chartType: "candle",
  bars: [], total: 0, startIndex: 0,       // bars: [epoch,o,h,l,c,v]
  viewStart: 0, viewCount: 150,            // fractional index of left edge; bars across plot
  tool: "cursor", drawings: [], selectedId: null, pending: null, // pending first point
  mouse: null, hoverIdx: null,
  replayOn: false, replayIdx: 0, playing: false, playTimer: null,
  replayMode: "live", // "live" = sub-bar forming play; "bar" = bar-by-bar play
  subCount: 0, replayCompleted: true, subInfo: null, subInfoIdx: -1,
  subCache: {}, subUnavailable: {}, loadSeq: 0, notice: "",
  priceMin: 0, priceMax: 1,
  manualScale: null, // {min,max} when user dragged price axis; null = auto-fit
  // Auto overlays/indicators (overlays.js). Drawing aids, not signals:
  // auto S/R showed no reliable bounce edge vs random; sweep-fade and
  // FVG-retest were killed in testing (../INDICATORS.md).
  ov: { ema: true, bollinger: false, donchian: false, rsi: false,
        macd: false, sr: true, trendlines: false, structure: false,
        fvg: false, ob: false },
  ovCache: { key: null, data: null },
};
const OV_DEFS = [
  ["ema", "EMA 9/21/50/200"], ["bollinger", "Bollinger 20,2"],
  ["donchian", "Donchian 20"], ["rsi", "RSI 14"], ["macd", "MACD"],
  ["sr", "Auto S/R"], ["trendlines", "Auto trendlines"],
  ["structure", "BOS/CHoCH + sweeps"], ["fvg", "FVG zones"],
  ["ob", "Order blocks"],
];
let symbolsMeta = [];

function decimals(sym) {
  if (sym === "USDJPY") return 3;
  if (sym === "XAUUSD" || sym.endsWith("USDT")) return 2;
  return 5;
}
const fmtP = (p) => p.toFixed(decimals(state.symbol));
function fmtTime(epoch) {
  const d = new Date(epoch * 1000);
  const pad = (n) => String(n).padStart(2, "0");
  const date = `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())}`;
  return (state.tf === "D1" || state.tf === "W1")
    ? date : `${date} ${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())} UTC`;
}
/* Rightmost visible bar index. In replay the current bar is visible
   only once at least one sub-bar is revealed (or it is completed);
   future bars are never rendered, scaled to, or shown in the legend. */
const cutoff = () => {
  if (!state.replayOn) return state.bars.length - 1;
  return (state.replayCompleted || state.subCount > 0)
    ? state.replayIdx : state.replayIdx - 1;
};
function displayBar(i) {
  if (!state.bars[i]) return null;
  if (!state.replayOn || i < state.replayIdx) return state.bars[i];
  if (i > state.replayIdx) return null;
  if (state.replayCompleted) return state.bars[i];
  return ScaleMath.aggregateForming(
    state.subInfo ? state.subInfo.subbars : [], state.subCount, state.bars[i][0]);
}
function replayBucket(i) {
  return state.bars[i] ? ScaleMath.bucketFor(state.tf, state.bars[i][0]) : null;
}
function replayClock() {
  if (!state.replayOn || !state.bars[state.replayIdx]) return null;
  return ScaleMath.clockFor(replayBucket(state.replayIdx),
    state.subInfo ? state.subInfo.subbars : [], state.subCount,
    state.subInfo ? state.subInfo.tf : null, state.replayCompleted);
}
function granularityLabel() {
  if (!state.bars[state.replayIdx]) return "";
  if (state.subInfo) {
    const n = state.subInfo.subbars.length;
    return `forming via ${state.subInfo.tf} sub-bars ${Math.min(state.subCount, n)}/${n}` +
      (state.subInfo.partialEnd ? " (sub-bar data ends early; completion = canonical bar)" : "");
  }
  const cands = (ScaleMath.LOWER_CANDIDATES[state.tf] || []).join("/");
  return `no ${cands} sub-bar data for this bar — bar-by-bar`;
}
function fmtClock(epoch) {
  const d = new Date(epoch * 1000);
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())} ` +
    `${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())} UTC`;
}

/* ---------- data ---------- */
async function fetchBars(params) {
  const qs = new URLSearchParams({ symbol: state.symbol, tf: state.tf, ...params });
  const res = await fetch(`/api/bars?${qs}`);
  if (!res.ok) throw new Error(`bars request failed: ${res.status}`);
  return res.json();
}

async function loadLatest() {
  stopPlay();
  const seq = ++state.loadSeq;
  const data = await fetchBars({ limit: LOAD_LIMIT });
  if (seq !== state.loadSeq) return; // superseded by a newer switch/jump
  applyData(data);
  state.viewCount = Math.min(150, state.bars.length || 150);
  if (state.replayOn && state.bars.length) {
    // Explicit "Latest": replay jumps to the last completed bar.
    await setReplayPosition(state.bars.length - 1, { completed: true });
  }
  state.viewStart = Math.max(0, cutoff() - state.viewCount + 10);
  render();
}

function applyData(data) {
  state.bars = data.bars;
  state.total = data.total;
  state.startIndex = data.start_index;
  state.hoverIdx = null;
  state.subInfo = null; state.subInfoIdx = -1;
  const slider = $("replaySlider");
  slider.max = Math.max(0, state.bars.length - 1);
  updateStatus();
}

async function jumpToDate(dateStr) {
  if (!dateStr) { state.notice = "Pick a date first."; updateStatus(); return; }
  stopPlay();
  const seq = ++state.loadSeq;
  const data = await fetchBars({ start: dateStr, before: 600, limit: 5000 });
  if (seq !== state.loadSeq) return;
  applyData(data);
  const anchor = Math.max(0, Math.min(state.bars.length - 1,
    data.anchor_index == null ? 0 : data.anchor_index));
  state.notice = data.anchor_out_of_range === "after"
    ? `${dateStr} is after the last ${state.symbol} ${state.tf} bar — showing the last bar.`
    : data.anchor_out_of_range === "before"
      ? `${dateStr} is before the first ${state.symbol} ${state.tf} bar — showing the first bar.`
      : "";
  state.viewCount = Math.min(150, state.bars.length || 150);
  if (state.replayOn && state.bars.length) {
    // Position just BEFORE the target bar (completed), so Play forms
    // the target candle live from its sub-bars. Skip lands on it done.
    if (anchor > 0) await setReplayPosition(anchor - 1, { completed: true });
    else await setReplayPosition(0, { completed: false, subCount: 0 });
    state.viewStart = Math.max(0, cutoff() - state.viewCount + 10);
  } else {
    state.viewStart = Math.max(0, anchor - Math.floor(state.viewCount / 2));
  }
  updateStatus();
  render();
}

/* Load a window around an epoch (replay clock preserved across
   symbol/TF switch) and position replay at that clock. */
async function loadAroundClock(clock) {
  const seq = ++state.loadSeq;
  const dateStr = fmtClock(clock).slice(0, 10);
  const data = await fetchBars({ start: dateStr, before: 900, limit: 5000 });
  if (seq !== state.loadSeq) return;
  applyData(data);
  state.viewCount = Math.min(150, state.bars.length || 150);
  if (!state.bars.length) { render(); return; }
  let idx = state.bars.findIndex((b) => {
    const bk = ScaleMath.bucketFor(state.tf, b[0]);
    return bk && bk.clockEnd > clock;
  });
  if (idx < 0) idx = state.bars.length - 1;
  const bk = replayBucket(idx);
  if (clock >= bk.clockEnd) {
    await setReplayPosition(idx, { completed: true });
  } else {
    await setReplayPosition(idx, { completed: false, subCount: 0 });
    if (state.subInfo) {
      const dur = ScaleMath.TF_SECONDS[state.subInfo.tf];
      state.subCount = state.subInfo.subbars
        .filter((b) => b[0] + dur <= clock).length;
      if (state.subCount >= state.subInfo.subbars.length && state.subCount > 0) {
        state.replayCompleted = true;
      }
      syncReplayUI();
    }
  }
  state.viewStart = Math.max(0, cutoff() - state.viewCount + 10);
  render();
}

/* ---------- drawings persistence ---------- */
const lsKey = () => `drawings:${state.symbol}:${state.tf}`;
function saveDrawings() {
  try { localStorage.setItem(lsKey(), JSON.stringify(state.drawings)); } catch (e) { /* full/blocked */ }
  updateStatus();
}
function loadDrawings() {
  state.selectedId = null; state.pending = null;
  try {
    const raw = localStorage.getItem(lsKey());
    state.drawings = raw ? sanitizeDrawings(JSON.parse(raw)) : [];
  } catch (e) { state.drawings = []; }
}
function sanitizeDrawings(list) {
  if (!Array.isArray(list)) return [];
  const seen = new Set();
  const out = [];
  for (const d of list) {
    if (!d || !["hline", "trend", "rect"].includes(d.type)) continue;
    const need = d.type === "hline" ? 1 : 2;
    if (!Array.isArray(d.points) || d.points.length < need) continue;
    const points = d.points.slice(0, need);
    if (!points.every((p) => p && Number.isFinite(p.t) && Number.isFinite(p.p))) continue;
    let id = typeof d.id === "string" && d.id ? d.id : Math.random().toString(36).slice(2);
    while (seen.has(id)) id = Math.random().toString(36).slice(2);
    seen.add(id);
    out.push({
      id, type: d.type, points,
      color: /^#[0-9a-f]{6}$/i.test(d.color || "") ? d.color : "#f5c542",
      label: typeof d.label === "string" ? d.label.slice(0, 60) : "",
      created_clock: Number.isFinite(d.created_clock) ? d.created_clock : null,
    });
  }
  return out;
}
function serializeDrawings() {
  return JSON.stringify(
    { symbol: state.symbol, tf: state.tf, drawings: state.drawings }, null, 2);
}
function parseImportedDrawings(text) {
  const parsed = JSON.parse(text);
  const list = Array.isArray(parsed) ? parsed : parsed.drawings;
  return {
    symbol: Array.isArray(parsed) ? null : (parsed.symbol || null),
    tf: Array.isArray(parsed) ? null : (parsed.tf || null),
    drawings: sanitizeDrawings(list),
  };
}
/* No-lookahead drawing visibility in replay: drawings created during
   replay appear once the clock reaches their creation time; legacy
   drawings (no creation clock) with an endpoint on a future bar — or
   on the still-forming bar, whose final price was unknowable — stay
   hidden until that bar completes. H-lines carry no time. */
function drawingVisible(d) {
  if (!state.replayOn) return true;
  if (d.created_clock != null) return d.created_clock <= replayClock();
  if (d.type === "hline") return true;
  const maxIdx = Math.max(...d.points.map((p) => timeToIndex(p.t)));
  if (maxIdx < state.replayIdx - 0.001) return true;
  return state.replayCompleted && maxIdx <= state.replayIdx + 0.001;
}

/* ---------- geometry ---------- */
function plotSize() {
  const r = canvas.getBoundingClientRect();
  return { w: Math.max(50, r.width - AXIS_W), h: Math.max(50, r.height - TIME_H), W: r.width, H: r.height };
}
const barStep = () => plotSize().w / state.viewCount;
const xOf = (i) => (i - state.viewStart + 0.5) * barStep();
const idxOfX = (x) => state.viewStart + x / barStep() - 0.5;
const yOf = (p) => {
  const { h } = plotSize();
  return h - ((p - state.priceMin) / (state.priceMax - state.priceMin)) * h;
};
const priceOfY = (y) => {
  const { h } = plotSize();
  return state.priceMin + ((h - y) / h) * (state.priceMax - state.priceMin);
};

function timeToIndex(t) {
  const b = state.bars;
  if (!b.length) return 0;
  if (t <= b[0][0]) return (t - b[0][0]) / TF_SECONDS[state.tf];
  if (t >= b[b.length - 1][0]) return (b.length - 1) + (t - b[b.length - 1][0]) / TF_SECONDS[state.tf];
  let lo = 0, hi = b.length - 1;
  while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (b[mid][0] <= t) lo = mid; else hi = mid; }
  const span = b[hi][0] - b[lo][0];
  return lo + (span ? (t - b[lo][0]) / span : 0);
}
function indexToTime(i) {
  const b = state.bars;
  if (!b.length) return 0;
  if (i <= 0) return b[0][0] + i * TF_SECONDS[state.tf];
  if (i >= b.length - 1) return b[b.length - 1][0] + (i - (b.length - 1)) * TF_SECONDS[state.tf];
  const lo = Math.floor(i), frac = i - lo;
  return b[lo][0] + frac * (b[lo + 1][0] - b[lo][0]);
}
const pointXY = (pt) => ({ x: xOf(timeToIndex(pt.t)), y: yOf(pt.p) });

function setAutoScale() {
  state.manualScale = null;
  updateScaleButton();
  render();
}
function updateScaleButton() {
  const b = $("autoFit");
  if (!b) return;
  const manual = !!state.manualScale;
  b.textContent = manual ? "Manual scale — tap for Auto" : "Auto scale";
  b.classList.toggle("active", !manual);
  b.title = manual
    ? "Price scale is manual (axis dragged). Click to auto-fit. Double-click price axis also resets."
    : "Price scale auto-fits visible bars. Drag the right price axis to scale manually.";
}

function computePriceScale() {
  if (state.manualScale) {
    state.priceMin = state.manualScale.min;
    state.priceMax = state.manualScale.max;
    return;
  }
  const end = Math.min(cutoff(), Math.ceil(state.viewStart + state.viewCount));
  const start = Math.max(0, Math.floor(state.viewStart));
  let lo = Infinity, hi = -Infinity;
  for (let i = start; i <= end && i < state.bars.length; i++) {
    const b = displayBar(i);
    if (!b) continue;
    lo = Math.min(lo, b[3]); hi = Math.max(hi, b[2]);
  }
  if (!isFinite(lo)) { lo = 0; hi = 1; }
  if (hi === lo) { hi += 1; lo -= 1; }
  const pad = (hi - lo) * 0.08;
  state.priceMin = lo - pad; state.priceMax = hi + pad;
}

/* ---------- auto overlays + indicators (overlays.js) ----------
   Replay safety: computed ONLY from display bars 0..cutoff(), with the
   forming bar's aggregate-so-far as the current bar. Future bars are
   never passed in (computeOverlays also slices to asof defensively),
   and S/R / trendlines / FVG+OB status are recomputed at every cutoff
   step — never carried backward. Cached by symbol|tf|window|cutoff|
   forming-OHLC|toggles, so pan/zoom/hover reuse, replay steps recompute. */
function overlayData() {
  const cut = cutoff();
  if (cut < 0 || !state.bars.length || typeof Overlays === "undefined") return null;
  const cur = displayBar(cut);
  if (!cur) return null;
  const key = [state.symbol, state.tf, state.bars.length, state.bars[0][0],
    cut, cur.slice(0, 5).join(","), JSON.stringify(state.ov)].join("|");
  if (state.ovCache.key === key) return state.ovCache.data;
  const disp = [];
  for (let i = 0; i <= cut; i++) disp.push(displayBar(i));
  const data = Overlays.computeOverlays(disp, cut, state.ov);
  state.ovCache = { key, data };
  return data;
}
function indicatorLegend(idx) {
  const ov = overlayData();
  if (!ov || idx == null || idx < 0 || idx > ov.asof) return "";
  const parts = [];
  const atrV = ov.atr[idx];
  if (isFinite(atrV)) parts.push(`ATR14 ${fmtP(atrV)}`);
  if (state.ov.ema && ov.ema) {
    for (const p of [9, 21, 50, 200]) {
      if (isFinite(ov.ema[p][idx])) parts.push(`EMA${p} ${fmtP(ov.ema[p][idx])}`);
    }
  }
  if (state.ov.rsi && ov.rsi && isFinite(ov.rsi[idx])) {
    parts.push(`RSI14 ${ov.rsi[idx].toFixed(1)}`);
  }
  if (state.ov.macd && ov.macd && isFinite(ov.macd.line[idx])) {
    parts.push(`MACD ${fmtP(ov.macd.line[idx])}` +
      (isFinite(ov.macd.signal[idx]) ? `/${fmtP(ov.macd.signal[idx])}` : ""));
  }
  return parts.length ? ` &nbsp;|&nbsp; ${parts.join(" · ")}` : "";
}
function drawOvSeries(values, firstIdx, cut, color, width, dash) {
  ctx.strokeStyle = color; ctx.lineWidth = width || 1.2;
  ctx.setLineDash(dash || []);
  ctx.beginPath();
  let started = false;
  const end = Math.min(cut, Math.ceil(state.viewStart + state.viewCount));
  for (let i = Math.max(0, firstIdx); i <= end; i++) {
    const v = values[i];
    if (!isFinite(v)) { started = false; continue; }
    if (!started) { ctx.moveTo(xOf(i), yOf(v)); started = true; }
    else ctx.lineTo(xOf(i), yOf(v));
  }
  ctx.stroke(); ctx.setLineDash([]);
}
function drawOverlays(w, h, firstIdx, cut) {
  const ov = overlayData();
  if (!ov) return;
  ctx.save();
  ctx.beginPath(); ctx.rect(0, 0, w, h); ctx.clip();
  ctx.font = "11px ui-monospace, Consolas, monospace";
  const rightX = Math.min(w, xOf(cut) + barStep() / 2);
  // FVG / order-block zones (most recent; status recomputed as-of cutoff)
  if (state.ov.fvg) {
    for (const f of ov.fvgs.slice(-8)) {
      const col = f.kind === "bullish" ? "38,166,154" : "239,83,80";
      const a = f.status === "open" ? 0.16 : f.status === "touched" ? 0.09 : 0.04;
      ctx.fillStyle = `rgba(${col},${a})`;
      ctx.fillRect(xOf(f.idx), yOf(f.zone_high), rightX - xOf(f.idx),
        Math.max(1, yOf(f.zone_low) - yOf(f.zone_high)));
      ctx.fillStyle = `rgba(${col},0.95)`; ctx.textAlign = "left"; ctx.textBaseline = "top";
      ctx.fillText(`FVG${f.status !== "open" ? " " + f.status : ""}`,
        xOf(f.idx) + 3, yOf(f.zone_high) + 2);
    }
  }
  if (state.ov.ob) {
    for (const ob of ov.obs.slice(-6)) {
      const col = ob.kind === "bullish" ? "41,98,255" : "255,152,0";
      const a = ob.status === "open" ? 0.15 : ob.status === "touched" ? 0.09 : 0.04;
      ctx.fillStyle = `rgba(${col},${a})`;
      ctx.fillRect(xOf(ob.idx), yOf(ob.zone_high), rightX - xOf(ob.idx),
        Math.max(1, yOf(ob.zone_low) - yOf(ob.zone_high)));
      ctx.fillStyle = `rgba(${col},0.95)`; ctx.textAlign = "left"; ctx.textBaseline = "bottom";
      ctx.fillText(`OB${ob.status !== "open" ? " " + ob.status : ""}`,
        xOf(ob.idx) + 3, yOf(ob.zone_low) - 2);
    }
  }
  // Auto S/R zones (top 8 by recency strength; drawing aid, not predictive)
  if (state.ov.sr) {
    for (const z of ov.sr.slice(0, 8)) {
      const col = z.side === "support" ? "38,166,154" : "239,83,80";
      ctx.fillStyle = `rgba(${col},0.07)`;
      ctx.fillRect(xOf(z.first_idx), yOf(z.zone_high), rightX - xOf(z.first_idx),
        Math.max(1, yOf(z.zone_low) - yOf(z.zone_high)));
      ctx.strokeStyle = `rgba(${col},0.75)`; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(xOf(z.first_idx), yOf(z.level));
      ctx.lineTo(rightX, yOf(z.level)); ctx.stroke();
      ctx.fillStyle = `rgba(${col},0.95)`; ctx.textAlign = "right"; ctx.textBaseline = "bottom";
      ctx.fillText(`${z.side === "support" ? "S" : "R"} ${fmtP(z.level)} ×${z.touches} str ${z.strength.toFixed(1)}`,
        rightX - 3, yOf(z.level) - 2);
    }
  }
  // Indicator lines (clipped; price scale stays candle-based)
  if (state.ov.bollinger && ov.bollinger) {
    drawOvSeries(ov.bollinger.upper, firstIdx, cut, "rgba(120,123,134,0.8)", 1, [5, 4]);
    drawOvSeries(ov.bollinger.lower, firstIdx, cut, "rgba(120,123,134,0.8)", 1, [5, 4]);
    drawOvSeries(ov.bollinger.mid, firstIdx, cut, "rgba(120,123,134,0.55)", 1, [2, 3]);
  }
  if (state.ov.donchian && ov.donchian) {
    drawOvSeries(ov.donchian.upper, firstIdx, cut, "rgba(38,166,154,0.85)", 1.2, [6, 3]);
    drawOvSeries(ov.donchian.lower, firstIdx, cut, "rgba(255,152,0,0.85)", 1.2, [6, 3]);
  }
  if (state.ov.ema && ov.ema) {
    const cols = { 9: "#f5c542", 21: "#2962ff", 50: "#ab47bc", 200: "#d1d4dc" };
    for (const p of [9, 21, 50, 200]) drawOvSeries(ov.ema[p], firstIdx, cut, cols[p], 1.2);
  }
  // Auto trendlines (validated: zero close-violations as-of cutoff)
  if (state.ov.trendlines) {
    for (const t of ov.trendlines) {
      const col = t.side === "support" ? "#26a69a" : "#ef5350";
      ctx.strokeStyle = col; ctx.lineWidth = 1.4;
      ctx.beginPath(); ctx.moveTo(xOf(t.i1), yOf(t.p1));
      ctx.lineTo(xOf(cut), yOf(t.level_at_asof)); ctx.stroke();
      ctx.fillStyle = col; ctx.textAlign = "left"; ctx.textBaseline = "bottom";
      ctx.fillText(`TL ×${t.touches}`, xOf(t.i2) + 3, yOf(t.p2) - 2);
    }
  }
  // BOS/CHoCH + liquidity-sweep markers (most recent)
  if (state.ov.structure) {
    ctx.textAlign = "center";
    for (const e of ov.events.slice(-15)) {
      const up = e.type.endsWith("_up");
      const col = up ? "#26a69a" : "#ef5350";
      ctx.strokeStyle = col; ctx.globalAlpha = 0.6; ctx.setLineDash([3, 3]); ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(xOf(e.swing_idx), yOf(e.level));
      ctx.lineTo(xOf(e.idx), yOf(e.level)); ctx.stroke();
      ctx.setLineDash([]); ctx.globalAlpha = 1;
      ctx.fillStyle = col; ctx.textBaseline = up ? "bottom" : "top";
      ctx.fillText(e.type.replace("_up", " ↑").replace("_down", " ↓"),
        xOf(e.idx), yOf(e.level) + (up ? -3 : 3));
    }
    for (const s of ov.sweeps.slice(-10)) {
      const bar = displayBar(s.idx);
      if (!bar) continue;
      const hi = s.type === "sweep_high";
      ctx.fillStyle = "#f5c542"; ctx.textBaseline = hi ? "bottom" : "top";
      ctx.fillText("Sweep", xOf(s.idx), yOf(hi ? bar[2] : bar[3]) + (hi ? -3 : 3));
    }
  }
  // RSI / MACD sub-panel (overlay strip at plot bottom; layout unchanged)
  if (state.ov.rsi || state.ov.macd) drawOvPanel(ov, w, h, firstIdx, cut);
  ctx.restore();
}
function drawOvPanel(ov, w, h, firstIdx, cut) {
  const rows = (state.ov.rsi ? 1 : 0) + (state.ov.macd ? 1 : 0);
  const panelH = Math.min(h * 0.38, rows * 62);
  const rowH = panelH / rows, y0 = h - panelH;
  ctx.fillStyle = "rgba(19,23,34,0.88)"; ctx.fillRect(0, y0, w, panelH);
  ctx.strokeStyle = "#2a2e39"; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(0, y0); ctx.lineTo(w, y0); ctx.stroke();
  const end = Math.min(cut, Math.ceil(state.viewStart + state.viewCount));
  const plotRow = (values, top, lo, hi, color, width) => {
    ctx.strokeStyle = color; ctx.lineWidth = width || 1.2; ctx.beginPath();
    let started = false;
    for (let i = Math.max(0, firstIdx); i <= end; i++) {
      const v = values[i];
      if (!isFinite(v)) { started = false; continue; }
      const y = top + rowH - ((v - lo) / (hi - lo)) * (rowH - 14) - 2;
      if (!started) { ctx.moveTo(xOf(i), y); started = true; }
      else ctx.lineTo(xOf(i), y);
    }
    ctx.stroke();
  };
  let row = 0;
  ctx.textAlign = "left"; ctx.textBaseline = "top";
  if (state.ov.rsi && ov.rsi) {
    const top = y0 + row * rowH;
    for (const lv of [30, 70]) {
      const y = top + rowH - (lv / 100) * (rowH - 14) - 2;
      ctx.strokeStyle = "rgba(120,123,134,0.5)"; ctx.setLineDash([3, 3]);
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke(); ctx.setLineDash([]);
    }
    plotRow(ov.rsi, top, 0, 100, "#ab47bc", 1.4);
    ctx.fillStyle = "#ab47bc";
    ctx.fillText(`RSI14 ${isFinite(ov.rsi[cut]) ? ov.rsi[cut].toFixed(1) : "—"}`, 6, top + 3);
    row++;
  }
  if (state.ov.macd && ov.macd) {
    const top = y0 + row * rowH;
    let lo = Infinity, hi = -Infinity;
    for (let i = Math.max(0, firstIdx); i <= end; i++) {
      for (const v of [ov.macd.line[i], ov.macd.signal[i], ov.macd.hist[i]]) {
        if (isFinite(v)) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
      }
    }
    if (!isFinite(lo)) { lo = -1; hi = 1; }
    if (hi === lo) { hi += 1; lo -= 1; }
    const yZero = top + rowH - ((0 - lo) / (hi - lo)) * (rowH - 14) - 2;
    ctx.strokeStyle = "rgba(120,123,134,0.5)";
    ctx.beginPath(); ctx.moveTo(0, yZero); ctx.lineTo(w, yZero); ctx.stroke();
    const bw = Math.max(1, barStep() * 0.6);
    for (let i = Math.max(0, firstIdx); i <= end; i++) {
      const v = ov.macd.hist[i];
      if (!isFinite(v)) continue;
      const y = top + rowH - ((v - lo) / (hi - lo)) * (rowH - 14) - 2;
      ctx.fillStyle = v >= 0 ? "rgba(38,166,154,0.7)" : "rgba(239,83,80,0.7)";
      ctx.fillRect(xOf(i) - bw / 2, Math.min(y, yZero), bw, Math.max(1, Math.abs(yZero - y)));
    }
    plotRow(ov.macd.line, top, lo, hi, "#2962ff", 1.4);
    plotRow(ov.macd.signal, top, lo, hi, "#ff9800", 1.2);
    ctx.fillStyle = "#2962ff";
    ctx.fillText(`MACD ${isFinite(ov.macd.line[cut]) ? fmtP(ov.macd.line[cut]) : "—"}`, 6, top + 3);
  }
}
function buildOvToggles() {
  const bar = $("ovBar");
  if (!bar || bar.children.length) return;
  for (const [keyName, label] of OV_DEFS) {
    const b = document.createElement("button");
    b.textContent = label; b.dataset.ov = keyName;
    b.classList.toggle("active", !!state.ov[keyName]);
    b.title = "Toggle " + label + " (computed up to replay cutoff only)";
    b.onclick = () => {
      state.ov[keyName] = !state.ov[keyName];
      b.classList.toggle("active", state.ov[keyName]);
      try { localStorage.setItem("ovToggles", JSON.stringify(state.ov)); } catch (e) { /* noop */ }
      render();
    };
    bar.appendChild(b);
  }
  const note = document.createElement("span");
  note.className = "ovNote";
  note.textContent = "Auto S/R / trendlines / FVG / OB are drawing aids, not signals " +
    "(S/R bounce edge vs random: none reliable; sweep-fade + FVG-retest killed — INDICATORS.md). " +
    "Replay-safe: recomputed up to the replay clock only.";
  bar.appendChild(note);
}
function loadOvToggles() {
  try {
    const saved = JSON.parse(localStorage.getItem("ovToggles") || "null");
    if (saved) for (const [k] of OV_DEFS) {
      if (typeof saved[k] === "boolean") state.ov[k] = saved[k];
    }
  } catch (e) { /* defaults */ }
}

/* ---------- rendering ---------- */
function hexToRgba(hex, a) {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex || "");
  if (!m) return `rgba(245,197,66,${a})`;
  const n = parseInt(m[1], 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
}

function render() {
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  if (canvas.width !== Math.round(rect.width * dpr) || canvas.height !== Math.round(rect.height * dpr)) {
    canvas.width = Math.round(rect.width * dpr);
    canvas.height = Math.round(rect.height * dpr);
  }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const { w, h, W, H } = plotSize();
  ctx.fillStyle = "#131722"; ctx.fillRect(0, 0, W, H);
  if (!state.bars.length) { updateLegend(null); return; }
  computePriceScale();
  const step = barStep(), cut = cutoff();

  // price grid + axis
  ctx.font = "11px ui-monospace, Consolas, monospace";
  const range = state.priceMax - state.priceMin;
  const targetTicks = Math.max(4, Math.min(12, Math.floor(h / 48)));
  const gridStep = ScaleMath.niceTickStep(range, targetTicks);
  ctx.textAlign = "left"; ctx.textBaseline = "middle";
  for (let p = Math.ceil(state.priceMin / gridStep) * gridStep; p <= state.priceMax; p += gridStep) {
    const y = yOf(p);
    ctx.strokeStyle = "#1e222d"; ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
    ctx.fillStyle = "#787b86"; ctx.fillText(fmtP(p), w + 6, y);
  }
  // time axis
  ctx.textAlign = "center";
  const labelEvery = Math.max(1, Math.ceil(state.viewCount / 7));
  const firstIdx = Math.max(0, Math.floor(state.viewStart));
  for (let i = firstIdx; i <= cut && i < state.viewStart + state.viewCount; i++) {
    if ((i - firstIdx) % labelEvery !== 0) continue;
    ctx.strokeStyle = "#1a1e2a";
    ctx.beginPath(); ctx.moveTo(xOf(i), 0); ctx.lineTo(xOf(i), h); ctx.stroke();
    ctx.fillStyle = "#787b86";
    ctx.fillText(fmtTime(state.bars[i][0]).slice(0, state.tf === "M15" || state.tf === "H1" ? 16 : 10), xOf(i), h + 12);
  }

  // bars
  const bodyW = Math.max(1, Math.min(step * 0.7, 24));
  for (let i = firstIdx; i <= cut && i < state.viewStart + state.viewCount + 1; i++) {
    const disp = displayBar(i);
    if (!disp) continue;
    const [, o, hi, lo, c] = disp;
    const x = xOf(i), up = c >= o, col = up ? "#26a69a" : "#ef5350";
    ctx.strokeStyle = col; ctx.fillStyle = col; ctx.lineWidth = 1;
    if (state.chartType === "bar") {
      ctx.beginPath();
      ctx.moveTo(x, yOf(hi)); ctx.lineTo(x, yOf(lo));
      ctx.moveTo(x - bodyW / 2, yOf(o)); ctx.lineTo(x, yOf(o));
      ctx.moveTo(x, yOf(c)); ctx.lineTo(x + bodyW / 2, yOf(c));
      ctx.stroke();
    } else {
      ctx.beginPath(); ctx.moveTo(x, yOf(hi)); ctx.lineTo(x, yOf(lo)); ctx.stroke();
      const yTop = yOf(Math.max(o, c)), yBot = yOf(Math.min(o, c));
      ctx.fillRect(x - bodyW / 2, yTop, bodyW, Math.max(1, yBot - yTop));
    }
  }
  drawOverlays(w, h, firstIdx, cut);
  // scale mode indicator on the price axis
  ctx.fillStyle = state.manualScale ? "#f5c542" : "#787b86";
  ctx.textAlign = "left"; ctx.textBaseline = "top";
  ctx.fillText(state.manualScale ? "MANUAL" : "AUTO", w + 6, 4);
  ctx.textBaseline = "middle";
  // last visible close line + tag (green/red by bar direction)
  if (cut >= 0 && displayBar(cut)) {
    const o = displayBar(cut)[1], c = displayBar(cut)[4], y = yOf(c);
    const col = c >= o ? "#26a69a" : "#ef5350";
    if (y >= 0 && y <= h) {
      ctx.strokeStyle = col; ctx.globalAlpha = 0.55; ctx.setLineDash([4, 4]);
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
      ctx.setLineDash([]); ctx.globalAlpha = 1;
      ctx.fillStyle = col; ctx.fillRect(w, y - 9, AXIS_W, 18);
      ctx.fillStyle = "#fff"; ctx.textAlign = "left"; ctx.fillText(fmtP(c), w + 6, y);
    }
  }

  drawDrawings(w, h);

  // pending drawing preview
  if (state.pending && state.mouse) {
    const a = pointXY(state.pending);
    ctx.strokeStyle = $("drawColor").value; ctx.setLineDash([5, 4]); ctx.lineWidth = 1.5;
    if (state.tool === "rect") {
      ctx.fillStyle = hexToRgba($("drawColor").value, 0.15);
      ctx.fillRect(a.x, a.y, state.mouse.x - a.x, state.mouse.y - a.y);
      ctx.strokeRect(a.x, a.y, state.mouse.x - a.x, state.mouse.y - a.y);
    } else {
      ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(state.mouse.x, state.mouse.y); ctx.stroke();
    }
    ctx.setLineDash([]);
  }

  // crosshair
  if (state.mouse && state.mouse.x <= w && state.mouse.y <= h) {
    const { x, y } = state.mouse;
    ctx.strokeStyle = "rgba(120,123,134,0.7)"; ctx.setLineDash([4, 4]); ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = "#363c4e"; ctx.fillRect(w, y - 9, AXIS_W, 18);
    ctx.fillStyle = "#fff"; ctx.textAlign = "left"; ctx.fillText(fmtP(priceOfY(y)), w + 6, y);
    const idx = Math.round(idxOfX(x));
    if (idx >= 0 && idx <= cut) {
      const label = fmtTime(state.bars[idx][0]);
      ctx.fillStyle = "#363c4e";
      const tw = ctx.measureText(label).width + 12;
      ctx.fillRect(Math.min(Math.max(0, x - tw / 2), w - tw), h, tw, TIME_H);
      ctx.fillStyle = "#fff"; ctx.textAlign = "center"; ctx.fillText(label, Math.min(Math.max(tw / 2, x), w - tw / 2), h + 12);
    }
  }
  updateLegend(state.hoverIdx != null && state.hoverIdx <= cut ? state.hoverIdx : cut);
}

function drawDrawings(w, h) {
  ctx.save();
  ctx.beginPath(); ctx.rect(0, 0, w, h); ctx.clip();
  for (const d of state.drawings) {
    if (!drawingVisible(d)) continue;
    const sel = d.id === state.selectedId;
    ctx.strokeStyle = d.color; ctx.lineWidth = sel ? 2.5 : 1.5;
    const pts = d.points.map(pointXY);
    if (d.type === "hline") {
      ctx.beginPath(); ctx.moveTo(0, pts[0].y); ctx.lineTo(w, pts[0].y); ctx.stroke();
      ctx.fillStyle = d.color; ctx.textAlign = "left"; ctx.textBaseline = "bottom";
      ctx.fillText(`${d.label ? d.label + " " : ""}${fmtP(d.points[0].p)}`, 6, pts[0].y - 2);
    } else if (d.type === "trend" && pts.length === 2) {
      ctx.beginPath(); ctx.moveTo(pts[0].x, pts[0].y); ctx.lineTo(pts[1].x, pts[1].y); ctx.stroke();
      if (d.label) { ctx.fillStyle = d.color; ctx.textAlign = "left"; ctx.fillText(d.label, pts[0].x + 4, pts[0].y - 4); }
    } else if (d.type === "rect" && pts.length === 2) {
      const x = Math.min(pts[0].x, pts[1].x), y = Math.min(pts[0].y, pts[1].y);
      const rw = Math.abs(pts[1].x - pts[0].x), rh = Math.abs(pts[1].y - pts[0].y);
      ctx.fillStyle = hexToRgba(d.color, sel ? 0.28 : 0.16);
      ctx.fillRect(x, y, rw, rh); ctx.strokeRect(x, y, rw, rh);
      if (d.label) { ctx.fillStyle = d.color; ctx.textAlign = "left"; ctx.textBaseline = "top"; ctx.fillText(d.label, x + 4, y + 3); }
    }
    if (sel) {
      ctx.fillStyle = "#fff";
      for (const p of pts) { ctx.beginPath(); ctx.arc(p.x, p.y, 4, 0, Math.PI * 2); ctx.fill(); }
    }
  }
  ctx.restore();
}

function updateLegend(idx) {
  const el = $("legend");
  if (idx == null || !displayBar(idx)) {
    el.textContent = state.replayOn && state.bars[state.replayIdx]
      ? `${state.symbol} ${state.tf} · REPLAY clock ${fmtClock(replayClock())} · ${granularityLabel()}`
      : "No data";
    return;
  }
  const [t, o, hi, lo, c, v] = displayBar(idx);
  const chg = o ? ((c - o) / o) * 100 : 0;
  const cls = c >= o ? "up" : "down";
  el.innerHTML =
    `<strong>${state.symbol} ${state.tf}</strong> ${fmtTime(t)} &nbsp;` +
    `O <span class="${cls}">${fmtP(o)}</span> H <span class="${cls}">${fmtP(hi)}</span> ` +
    `L <span class="${cls}">${fmtP(lo)}</span> C <span class="${cls}">${fmtP(c)}</span> ` +
    `<span class="${cls}">${chg >= 0 ? "+" : ""}${chg.toFixed(2)}%</span> Vol ${Math.round(v).toLocaleString()}` +
    indicatorLegend(idx) +
    (state.replayOn
      ? ` &nbsp;|&nbsp; REPLAY ${state.replayCompleted ? "completed" : "FORMING"} ` +
        `bar ${state.replayIdx + 1}/${state.bars.length} · clock ${fmtClock(replayClock())} · ${granularityLabel()}`
      : "");
}

function updateStatus() {
  const b = state.bars;
  const notice = state.notice ? state.notice + " " : "";
  if (state.replayOn && b[state.replayIdx]) {
    // Replay status shows only up-to-clock information.
    $("status").textContent = notice +
      `REPLAY ${state.symbol} ${state.tf} (${state.replayMode === "live" ? "live forming" : "bar-by-bar"}): ` +
      `clock ${fmtClock(replayClock())}, bar ${state.replayIdx + 1}/${b.length} loaded, ` +
      `${granularityLabel()}. Future bars hidden. Times UTC.`;
  } else {
    const range = b.length ? `${fmtTime(b[0][0])} → ${fmtTime(b[b.length - 1][0])}` : "—";
    $("status").textContent = notice +
      `${state.symbol} ${state.tf}: ${b.length.toLocaleString()} bars loaded of ${state.total.toLocaleString()} total ` +
      `(global index ${state.startIndex}–${state.startIndex + Math.max(0, b.length - 1)}), ${range}. ` +
      `${state.drawings.length} drawing(s) for this symbol/tf (saved in browser). Times UTC.`;
  }
  syncReplayUI();
}
function syncReplayUI() {
  const b = state.bars;
  if (state.replayOn && b[state.replayIdx]) {
    $("replaySlider").value = state.replayIdx;
    $("replayInfo").textContent =
      `${state.replayIdx + 1}/${b.length} · clock ${fmtClock(replayClock())} · ${granularityLabel()}`;
  }
}

/* ---------- hit testing ---------- */
function distToSegment(px, py, a, b) {
  const dx = b.x - a.x, dy = b.y - a.y;
  const len2 = dx * dx + dy * dy || 1;
  let t = ((px - a.x) * dx + (py - a.y) * dy) / len2;
  t = Math.max(0, Math.min(1, t));
  return Math.hypot(px - (a.x + t * dx), py - (a.y + t * dy));
}
function hitDrawing(x, y) {
  const { w } = plotSize();
  for (let i = state.drawings.length - 1; i >= 0; i--) {
    const d = state.drawings[i];
    if (!drawingVisible(d)) continue;
    const pts = d.points.map(pointXY);
    if (d.type === "hline" && Math.abs(y - pts[0].y) <= 6 && x <= w) return d;
    if (d.type === "trend" && pts.length === 2 && distToSegment(x, y, pts[0], pts[1]) <= 6) return d;
    if (d.type === "rect" && pts.length === 2) {
      const x1 = Math.min(pts[0].x, pts[1].x), x2 = Math.max(pts[0].x, pts[1].x);
      const y1 = Math.min(pts[0].y, pts[1].y), y2 = Math.max(pts[0].y, pts[1].y);
      if (x >= x1 && x <= x2 && y >= y1 && y <= y2) return d;
    }
  }
  return null;
}

/* ---------- pointer interaction (mouse + touch) ---------- */
let drag = null; // {kind:'pan'|'move'|'priceScale'|'timeScale', ...}
const pointers = new Map(); // pointerId -> {x,y}
let pinch = null; // {startDist, origCount, midX, midY, origViewStart, origManual}
function mousePos(e) {
  const r = canvas.getBoundingClientRect();
  return { x: e.clientX - r.left, y: e.clientY - r.top };
}
function dataPoint(pos) {
  return { t: Math.round(indexToTime(idxOfX(pos.x))), p: priceOfY(pos.y) };
}
function regionOf(pos) {
  const { w, h } = plotSize();
  if (pos.x > w && pos.y <= h) return "priceAxis";
  if (pos.y > h && pos.x <= w) return "timeAxis";
  if (pos.x <= w && pos.y <= h) return "plot";
  return "corner";
}

canvas.addEventListener("pointerdown", (e) => {
  const pos = mousePos(e);
  try { canvas.setPointerCapture(e.pointerId); } catch (err) { /* noop */ }
  pointers.set(e.pointerId, pos);
  if (pointers.size === 2) {
    const [a, b] = [...pointers.values()];
    pinch = {
      startDist: Math.hypot(a.x - b.x, a.y - b.y),
      origCount: state.viewCount,
      midX: (a.x + b.x) / 2, midY: (a.y + b.y) / 2,
      origViewStart: state.viewStart,
      origManual: state.manualScale ? { ...state.manualScale } : null,
    };
    drag = null; state.pending = null;
    return;
  }
  if (pointers.size > 2) return;
  const region = regionOf(pos);
  if (region === "priceAxis") {
    // Drag right price tags/axis vertically: candles taller/shorter.
    drag = { kind: "priceScale", startY: pos.y,
             origMin: state.priceMin, origMax: state.priceMax,
             anchorPrice: priceOfY(pos.y) };
    return;
  }
  if (region === "timeAxis") {
    drag = { kind: "timeScale", startX: pos.x, origCount: state.viewCount,
             anchorIdx: idxOfX(pos.x) };
    return;
  }
  if (region !== "plot") return;
  if (state.tool === "hline") { addDrawing("hline", [dataPoint(pos)]); return; }
  if (state.tool === "trend" || state.tool === "rect") {
    if (!state.pending) { state.pending = dataPoint(pos); render(); }
    else { addDrawing(state.tool, [state.pending, dataPoint(pos)]); state.pending = null; }
    return;
  }
  const hit = hitDrawing(pos.x, pos.y);
  if (hit) {
    state.selectedId = hit.id;
    drag = { kind: "move", start: dataPoint(pos), drawing: hit,
             origPoints: hit.points.map((p) => ({ ...p })) };
  } else {
    state.selectedId = null;
    drag = { kind: "pan", startX: pos.x, startY: pos.y,
             origViewStart: state.viewStart,
             origManual: state.manualScale ? { ...state.manualScale } : null };
  }
  render();
});

canvas.addEventListener("pointermove", (e) => {
  const pos = mousePos(e);
  if (pointers.has(e.pointerId)) pointers.set(e.pointerId, pos);
  state.mouse = pos;
  const idx = Math.round(idxOfX(pos.x));
  state.hoverIdx = idx >= 0 && idx <= cutoff() ? idx : null;
  if (!drag && !pinch) {
    const region = regionOf(pos);
    canvas.style.cursor = region === "priceAxis" ? "ns-resize"
      : region === "timeAxis" ? "ew-resize" : "crosshair";
  }
  if (pinch && pointers.size >= 2) {
    const [a, b] = [...pointers.values()];
    const dist = Math.hypot(a.x - b.x, a.y - b.y);
    const midX = (a.x + b.x) / 2, midY = (a.y + b.y) / 2;
    state.viewCount = ScaleMath.pinchCount(pinch.origCount, pinch.startDist, dist, 10, 3000);
    // anchor: bar under the original midpoint stays under the moving midpoint
    const anchorIdx = pinch.origViewStart + pinch.midX / (plotSize().w / pinch.origCount) - 0.5;
    state.viewStart = clampView(anchorIdx - (midX / barStep() - 0.5));
    if (pinch.origManual) {
      state.manualScale = ScaleMath.panPriceRange(
        pinch.origManual.min, pinch.origManual.max, midY - pinch.midY, plotSize().h);
    }
    render();
    return;
  }
  if (!drag) { render(); return; }
  if (drag.kind === "priceScale") {
    const r = ScaleMath.priceRangeForDrag(
      drag.origMin, drag.origMax, drag.anchorPrice, pos.y - drag.startY);
    state.manualScale = { min: r.min, max: r.max };
    updateScaleButton();
  } else if (drag.kind === "timeScale") {
    state.viewCount = ScaleMath.timeCountForDrag(
      drag.origCount, pos.x - drag.startX, 10, 3000);
    state.viewStart = clampView(drag.anchorIdx - (drag.startX / barStep() - 0.5));
  } else if (drag.kind === "pan") {
    state.viewStart = clampView(drag.origViewStart - (pos.x - drag.startX) / barStep());
    if (drag.origManual) {
      state.manualScale = ScaleMath.panPriceRange(
        drag.origManual.min, drag.origManual.max, pos.y - drag.startY, plotSize().h);
    }
  } else if (drag.kind === "move") {
    const now = dataPoint(pos);
    const dt = now.t - drag.start.t, dp = now.p - drag.start.p;
    drag.drawing.points = drag.origPoints.map((p) => ({
      t: drag.drawing.type === "hline" ? p.t : p.t + dt, p: p.p + dp,
    }));
  }
  render();
});

function endPointer(e) {
  pointers.delete(e.pointerId);
  if (pointers.size < 2) pinch = null;
  if (pointers.size === 0) {
    if (drag && drag.kind === "move") saveDrawings();
    drag = null;
  }
}
canvas.addEventListener("pointerup", endPointer);
canvas.addEventListener("pointercancel", endPointer);
canvas.addEventListener("pointerleave", (e) => {
  if (e.pointerType === "mouse" && pointers.size === 0) {
    state.mouse = null; state.hoverIdx = null; render();
  }
});
canvas.addEventListener("dblclick", (e) => {
  const pos = mousePos(e);
  if (regionOf(pos) === "priceAxis") setAutoScale();
});

canvas.addEventListener("wheel", (e) => {
  e.preventDefault();
  const pos = mousePos(e);
  if (regionOf(pos) === "priceAxis") {
    const r = ScaleMath.priceRangeForDrag(
      state.priceMin, state.priceMax, priceOfY(pos.y), e.deltaY * 0.2);
    state.manualScale = { min: r.min, max: r.max };
    updateScaleButton(); render();
    return;
  }
  zoomAt(pos.x, e.deltaY > 0 ? 1.15 : 1 / 1.15);
}, { passive: false });

function clampView(vs) {
  const lastVisible = state.replayOn ? cutoff() : state.bars.length - 1;
  const maxStart = Math.max(0, lastVisible - 4);
  return Math.max(-state.viewCount * 0.5, Math.min(maxStart, vs));
}
function zoomAt(x, factor) {
  const anchorIdx = idxOfX(x);
  state.viewCount = ScaleMath.zoomCount(state.viewCount, factor, 10, 3000);
  state.viewStart = clampView(anchorIdx - (x / barStep() - 0.5));
  render();
}

function addDrawing(type, points) {
  const d = {
    id: Math.random().toString(36).slice(2),
    type, points, color: $("drawColor").value, label: $("drawLabel").value.trim(),
    created_clock: state.replayOn ? replayClock() : null,
  };
  state.drawings.push(d);
  state.selectedId = d.id;
  saveDrawings(); render();
}

/* ---------- replay: live-forming + Skip (bar-by-bar) ----------
   Position = (replayIdx, subCount, replayCompleted). The current
   candle aggregates only revealed sub-bars; the completion step
   shows the canonical bar. Skip jumps straight to the NEXT bar
   completed, with no intrabar movement in between. Live/bar-by-bar
   mode only changes what Play advances — switching modes never
   moves the replay clock. */
async function fetchSubWindow(lowerTf, from, to) {
  const key = `${state.symbol}|${lowerTf}`;
  if (state.subUnavailable[key]) return null;
  const cached = state.subCache[key];
  if (cached && cached.from <= from && cached.to >= to) return cached;
  const qFrom = cached ? Math.min(from, cached.from) : from;
  const qTo = cached ? Math.max(to, cached.to) : to;
  const qs = new URLSearchParams({
    symbol: state.symbol, tf: lowerTf, from: qFrom, to: qTo, limit: 10000,
  });
  const res = await fetch(`/api/bars?${qs}`);
  if (!res.ok) { state.subUnavailable[key] = true; return null; }
  const data = await res.json();
  const entry = {
    bars: data.bars, from: qFrom, to: qTo,
    seriesStart: data.series_first, seriesEnd: data.series_last,
    truncated: data.truncated,
  };
  state.subCache[key] = entry;
  return entry;
}

/* Resolve sub-bars for bar idx (finest candidate that honestly forms
   it), fetching a ~200-bar window so Play does not fetch per step. */
async function ensureSubInfo(idx) {
  if (state.subInfoIdx === idx && state.subInfo !== undefined && state._subFor === `${state.symbol}|${state.tf}`) {
    return state.subInfo;
  }
  const bucket = replayBucket(idx);
  if (!bucket) { state.subInfo = null; state.subInfoIdx = idx; return null; }
  const aheadIdx = Math.min(state.bars.length - 1, idx + 199);
  const aheadBucket = replayBucket(aheadIdx);
  const from = bucket.start, to = aheadBucket ? aheadBucket.end : bucket.end;
  let chosen = null;
  for (const lowerTf of ScaleMath.LOWER_CANDIDATES[state.tf] || []) {
    const entry = await fetchSubWindow(lowerTf, from, to);
    if (!entry) continue;
    chosen = ScaleMath.chooseSubbars([{
      tf: lowerTf, bars: entry.bars,
      seriesStart: entry.seriesStart, seriesEnd: entry.seriesEnd,
    }], bucket);
    if (chosen) break;
  }
  state.subInfo = chosen;
  state.subInfoIdx = idx;
  state._subFor = `${state.symbol}|${state.tf}`;
  return chosen;
}

async function setReplayPosition(idx, opts = {}) {
  if (!state.bars.length) return;
  state.replayIdx = Math.max(0, Math.min(state.bars.length - 1, idx));
  state.replayCompleted = !!opts.completed;
  state.subCount = opts.subCount || 0;
  state.hoverIdx = null;
  await ensureSubInfo(state.replayIdx);
  if (state.replayCompleted && state.subInfo) {
    state.subCount = state.subInfo.subbars.length;
  }
  if (state.replayIdx > state.viewStart + state.viewCount - 5) {
    state.viewStart = clampView(state.replayIdx - state.viewCount + 10);
  } else if (state.replayIdx < state.viewStart) {
    state.viewStart = clampView(state.replayIdx - 10);
  }
  updateStatus();
}

async function stepSub(dir) {
  if (!state.bars.length) return;
  await ensureSubInfo(state.replayIdx);
  const n = state.subInfo ? state.subInfo.subbars.length : 0;
  if (dir > 0) {
    if (state.replayCompleted) {
      if (state.replayIdx >= state.bars.length - 1) { stopPlay(); return; }
      await setReplayPosition(state.replayIdx + 1, { completed: false, subCount: 0 });
      const nn = state.subInfo ? state.subInfo.subbars.length : 0;
      if (nn > 0) state.subCount = 1;
      else state.replayCompleted = true; // no sub-bars: appears completed
    } else if (state.subCount < n) {
      state.subCount += 1;
    } else {
      state.replayCompleted = true; // completion tick: canonical bar
    }
  } else {
    if (state.replayCompleted && n > 0) {
      state.replayCompleted = false; state.subCount = n;
    } else if (!state.replayCompleted && state.subCount > 1) {
      state.subCount -= 1;
    } else if (state.replayIdx > 0) {
      await setReplayPosition(state.replayIdx - 1, { completed: true });
      render(); return;
    } else {
      state.subCount = 0; state.replayCompleted = false;
    }
  }
  updateStatus(); render();
}

/* Skip: complete the current candle instantly and land directly on
   the NEXT candle completed (canonical OHLC), no intrabar movement.
   Repeated Skip = bar-by-bar. At the last bar it stays put. */
async function skipBar() {
  if (!state.bars.length) return;
  if (state.replayIdx >= state.bars.length - 1) {
    if (!state.replayCompleted) {
      state.replayCompleted = true;
      if (state.subInfo) state.subCount = state.subInfo.subbars.length;
      updateStatus(); render();
    }
    stopPlay();
    return;
  }
  await setReplayPosition(state.replayIdx + 1, { completed: true });
  render();
}
async function stepBackBar() {
  if (!state.bars.length || state.replayIdx <= 0) return;
  await setReplayPosition(state.replayIdx - 1, { completed: true });
  render();
}

function stopPlay() {
  state.playing = false;
  if (state.playTimer) clearInterval(state.playTimer);
  state.playTimer = null;
  $("playPause").textContent = "▶ Play";
}
function startPlayTimer() {
  if (state.playTimer) clearInterval(state.playTimer);
  const interval = 1000 / parseFloat($("speed").value);
  state.playTimer = setInterval(() => {
    if (state.replayCompleted && state.replayIdx >= state.bars.length - 1) {
      stopPlay(); render(); return;
    }
    const advance = state.replayMode === "bar" ? skipBar : () => stepSub(1);
    advance().catch(err);
  }, interval);
}
function togglePlay() {
  if (!state.bars.length) return;
  if (state.playing) { stopPlay(); return; }
  if (state.replayCompleted && state.replayIdx >= state.bars.length - 1) return;
  state.playing = true;
  $("playPause").textContent = "⏸ Pause";
  startPlayTimer();
}
function setReplayMode(mode) {
  // Mode switch preserves replay position/clock exactly; only the
  // Play advance granularity changes.
  state.replayMode = mode;
  $("modeLive").classList.toggle("active", mode === "live");
  $("modeBar").classList.toggle("active", mode === "bar");
  if (state.playing) startPlayTimer();
  updateStatus(); render();
}

/* ---------- UI wiring ---------- */
async function init() {
  const res = await fetch("/api/symbols");
  const data = await res.json();
  symbolsMeta = data.symbols;
  const sel = $("symbol");
  for (const s of symbolsMeta) {
    const opt = document.createElement("option");
    opt.value = s.symbol; opt.textContent = s.symbol;
    sel.appendChild(opt);
  }
  sel.value = state.symbol;
  const tfWrap = $("tfButtons");
  for (const tf of ["M15", "H1", "H4", "D1", "W1"]) {
    const b = document.createElement("button");
    b.textContent = tf; b.dataset.tf = tf;
    if (tf === state.tf) b.classList.add("active");
    b.onclick = () => switchTo(state.symbol, tf);
    tfWrap.appendChild(b);
  }
  sel.onchange = () => switchTo(sel.value, state.tf);
  loadOvToggles();
  buildOvToggles();
  loadDrawings();
  await loadLatest();
}

async function switchTo(symbol, tf) {
  stopPlay();
  const clock = state.replayOn ? replayClock() : null;
  const symbolChanged = symbol !== state.symbol;
  state.symbol = symbol; state.tf = tf;
  state.manualScale = null; updateScaleButton();
  state.pending = null; state.notice = "";
  if (symbolChanged) { state.subCache = {}; state.subUnavailable = {}; }
  state.subInfo = null; state.subInfoIdx = -1;
  $("symbol").value = symbol;
  document.querySelectorAll("#tfButtons button").forEach((b) =>
    b.classList.toggle("active", b.dataset.tf === tf));
  loadDrawings();
  if (clock != null) await loadAroundClock(clock);
  else await loadLatest();
}

document.querySelectorAll("#tools .tool").forEach((b) => {
  b.onclick = () => {
    state.tool = b.dataset.tool; state.pending = null;
    document.querySelectorAll("#tools .tool").forEach((x) =>
      x.classList.toggle("active", x === b));
    render();
  };
});
$("ovToggle").onclick = () => {
  const bar = $("ovBar");
  bar.hidden = !bar.hidden;
  $("ovToggle").classList.toggle("active", !bar.hidden);
  render();
};
$("chartType").onclick = () => {
  state.chartType = state.chartType === "candle" ? "bar" : "candle";
  $("chartType").textContent = state.chartType === "candle" ? "Candles" : "Bars";
  render();
};
$("zoomIn").onclick = () => zoomAt(plotSize().w / 2, 1 / 1.3);
$("zoomOut").onclick = () => zoomAt(plotSize().w / 2, 1.3);
$("autoFit").onclick = setAutoScale;
$("resetView").onclick = () => {
  state.manualScale = null; updateScaleButton();
  state.viewCount = Math.min(150, state.bars.length || 150);
  state.viewStart = Math.max(0, cutoff() - state.viewCount + 10);
  render();
};
$("jumpBtn").onclick = () => jumpToDate($("jumpDate").value).catch(err);
$("latestBtn").onclick = () => loadLatest().catch(err);
$("deleteSel").onclick = deleteSelected;
$("clearAll").onclick = () => {
  if (!state.drawings.length || confirm(`Delete all ${state.drawings.length} drawings for ${state.symbol} ${state.tf}?`)) {
    state.drawings = []; state.selectedId = null; saveDrawings(); render();
  }
};
function deleteSelected() {
  if (!state.selectedId) return;
  state.drawings = state.drawings.filter((d) => d.id !== state.selectedId);
  state.selectedId = null; saveDrawings(); render();
}
$("exportBtn").onclick = () => {
  const payload = serializeDrawings();
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([payload], { type: "application/json" }));
  a.download = `drawings_${state.symbol}_${state.tf}.json`;
  a.click();
  URL.revokeObjectURL(a.href);
};
$("importBtn").onclick = () => $("importFile").click();
$("importFile").onchange = async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  try {
    const { symbol: fileSym, tf: fileTf, drawings: clean } =
      parseImportedDrawings(await file.text());
    if (!clean.length) { alert("No valid drawings in that file."); return; }
    const mismatch = (fileSym && fileSym !== state.symbol) || (fileTf && fileTf !== state.tf)
      ? ` WARNING: file is for ${fileSym || "?"} ${fileTf || "?"}, current chart is ${state.symbol} ${state.tf}.`
      : "";
    if (!confirm(`Replace current ${state.symbol} ${state.tf} drawings with ${clean.length} imported drawing(s)?${mismatch}`)) return;
    state.drawings = clean; state.selectedId = null;
    saveDrawings(); render();
  } catch (err2) { alert(`Import failed: ${err2.message}`); }
  e.target.value = "";
};

$("replayToggle").onclick = async () => {
  state.replayOn = !state.replayOn;
  $("replayControls").hidden = !state.replayOn;
  $("replayToggle").classList.toggle("active", state.replayOn);
  $("replayToggle").textContent = state.replayOn ? "⏹ Exit replay" : "▶ Replay";
  if (state.replayOn && state.bars.length) {
    const startAt = Math.min(state.bars.length - 1,
      Math.max(0, Math.floor(state.viewStart + state.viewCount - 10)));
    await setReplayPosition(startAt, { completed: true });
  } else stopPlay();
  updateStatus(); render();
};
$("stepFwd").onclick = () => stepSub(1).catch(err);
$("stepBack").onclick = () => stepSub(-1).catch(err);
$("skipBtn").onclick = () => skipBar().catch(err);
$("stepFwdBar").onclick = () => skipBar().catch(err);
$("stepBackBar").onclick = () => stepBackBar().catch(err);
$("modeLive").onclick = () => setReplayMode("live");
$("modeBar").onclick = () => setReplayMode("bar");
$("playPause").onclick = togglePlay;
$("speed").onchange = () => { if (state.playing) startPlayTimer(); };
$("replaySlider").oninput = async (e) => {
  stopPlay();
  await setReplayPosition(parseInt(e.target.value, 10), { completed: true });
  render();
};

document.addEventListener("keydown", (e) => {
  const tag = (e.target.tagName || "").toLowerCase();
  if (tag === "input" || tag === "select" || tag === "textarea" ||
      e.target.isContentEditable) return;
  if (e.key === "Delete" || e.key === "Backspace") { e.preventDefault(); deleteSelected(); }
  else if (e.key === "Escape") { state.pending = null; state.selectedId = null; render(); }
  else if (e.key === "+" || e.key === "=") zoomAt(plotSize().w / 2, 1 / 1.3);
  else if (e.key === "-" || e.key === "_") zoomAt(plotSize().w / 2, 1.3);
  else if (e.key === "a" || e.key === "A") setAutoScale();
  else if (!state.replayOn && e.key === "ArrowRight") { e.preventDefault();
    state.viewStart = clampView(state.viewStart + Math.max(1, state.viewCount * 0.1)); render();
  } else if (!state.replayOn && e.key === "ArrowLeft") { e.preventDefault();
    state.viewStart = clampView(state.viewStart - Math.max(1, state.viewCount * 0.1)); render();
  } else if (!state.replayOn && e.key === "ArrowUp" && state.manualScale) {
    state.manualScale = ScaleMath.panPriceRange(
      state.manualScale.min, state.manualScale.max, plotSize().h * 0.1, plotSize().h); render();
  } else if (!state.replayOn && e.key === "ArrowDown" && state.manualScale) {
    state.manualScale = ScaleMath.panPriceRange(
      state.manualScale.min, state.manualScale.max, -plotSize().h * 0.1, plotSize().h); render();
  }
  else if (state.replayOn && e.key === "ArrowRight" && e.shiftKey) { e.preventDefault(); skipBar().catch(err); }
  else if (state.replayOn && e.key === "ArrowLeft" && e.shiftKey) { e.preventDefault(); stepBackBar().catch(err); }
  else if (state.replayOn && e.key === "ArrowRight") { e.preventDefault(); stepSub(1).catch(err); }
  else if (state.replayOn && e.key === "ArrowLeft") { e.preventDefault(); stepSub(-1).catch(err); }
  else if (state.replayOn && (e.key === "s" || e.key === "S")) skipBar().catch(err);
  else if (state.replayOn && e.key === " ") { e.preventDefault(); togglePlay(); }
});
window.addEventListener("resize", render);
function err(e) { $("legend").textContent = `Error: ${e.message}`; }

init().catch(err);
