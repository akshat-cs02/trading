// JS port of the core causal indicators + swing/FVG detection.
// Same conventions as indicators.py / structure_detect.py (see INDICATORS.md).
// Bars: [{o,h,l,c,v}...] or parallel arrays. NaN = warm-up.
// Replay rule: swing at i is knowable only at close i+k; FVG at close i.
"use strict";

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

function atr(h, l, c, n = 14) {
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

function rsi(c, n = 14) {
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

function findSwings(h, l, k = 2) {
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

function fairValueGaps(h, l, c, minAtr = 0.10) {
  const a = atr(h, l, c, 14);
  const out = [];
  for (let i = 2; i < h.length; i++) {
    if (isNaN(a[i]) || a[i] <= 0) continue;
    if (l[i] > h[i - 2] && l[i] - h[i - 2] >= minAtr * a[i]) {
      out.push({ idx: i, kind: "bullish", zone_low: h[i - 2], zone_high: l[i],
                 size_atr: (l[i] - h[i - 2]) / a[i], knowable_idx: i });
    } else if (h[i] < l[i - 2] && l[i - 2] - h[i] >= minAtr * a[i]) {
      out.push({ idx: i, kind: "bearish", zone_low: h[i], zone_high: l[i - 2],
                 size_atr: (l[i - 2] - h[i]) / a[i], knowable_idx: i });
    }
  }
  return out;
}

if (typeof module !== "undefined") {
  module.exports = { sma, ema, trueRange, atr, rsi, findSwings, fairValueGaps };
}
