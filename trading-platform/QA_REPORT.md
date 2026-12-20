# QA Report — Platform audit, bug removal, intrabar live-forming replay, overlay integration (final, 2026-12-11)

Scope: `platform/` (app.js, standalone_template.html, index.html,
server.py, scale_math.js, overlays.js, style.css, README.md),
`build_standalone.py`, `test_interactions.js`, `test_scale_math.js`,
`test_overlays.js`, `test_platform.py`, plus final top-level
`INDICATORS.md` / `RESEARCH_REPORT.md` integration. Track A (platform QA +
replay) below; Phase B (`structure/`) integrated into both platform versions
and Phase C (`research/`) cross-referenced at final integration — see
"Overlay integration" section. No FinSight code executed/imported.
No live trading / real money / profit guarantees. Prices never altered;
XAUUSD spot only.

**Browser evidence limit:** no headless browser (Chromium/Firefox/Playwright)
exists in this environment — checked `which chromium/google-chrome/firefox`
and Python `playwright` import, all absent. All interaction evidence below is
DOM-stub event firing through the real handlers (both apps) + live local
server API checks. First visual check remains opening standalone in
Muse/phone.

## Replay design (user ask: live forming + Skip, same session, bottom bar)

Position = `(replayIdx, subCount, replayCompleted)`. The current candle is
the aggregate of **completed** lower-TF sub-bars revealed so far; revealing
sub-bar k means the replay clock reached that sub-bar's close. The completion
step shows the canonical bar exactly as stored. Future bars are never
rendered; auto-scale, last-price tag, legend, crosshair, status and drawings
use only up-to-clock data (`displayBar()` abstraction in both apps).

Bottom replay bar (both versions, ≥44–48px tap targets):
`⏮ bar | ‹ sub | [Live forming | Bar-by-bar] | ▶ Play | Skip ⏭ | sub › |
speed 0.5–20/s | scrub slider | clock + granularity label`

- **Live forming mode:** Play advances one sub-bar per tick; candle forms
  progressively. Sub-step buttons / ←/→ do the same manually.
- **Skip ⏭** (right next to Play): from any point — including mid-forming —
  completes the current candle instantly and lands directly on the **next
  candle completed** (canonical OHLC), no intrabar movement shown. Repeated
  Skip = bar-by-bar. Shift+→ and `S` also Skip.
- **Bar-by-bar mode:** Play advances one completed candle per tick.
  Switching Live ↔ Bar-by-bar preserves replay position/clock exactly
  (only Play granularity changes) — test-verified in both apps.
- Scrub slider lands on a completed bar. Date jump in replay lands just
  **before** the target bar so Play forms its candle (Skip lands on it
  completed); out-of-range dates clamp with a notice.
- Symbol/TF switch during replay preserves the replay clock (re-derived in
  the new series at its sub-bar resolution; standalone clamps to the
  embedded window). Manual price scale resets on switch (documented).
- Drawings made during replay carry a creation clock and appear from that
  clock; legacy drawings with an endpoint on a future or still-forming bar
  stay hidden until that bar completes. H-lines (no time) always show.

Shared pure math in `platform/scale_math.js`: `bucketFor`,
`subbarsInBucket`, `aggregateForming`, `clockFor`, `chooseSubbars`.
W1 is Friday-labelled (W-FRI): its D1 sub-bars are Sat..Fri timestamps
`(T-7d, T]`, clock ends Sat 00:00. Other TFs: sub-bars in `[T, T+duration)`.
A candidate whose data **starts mid-bucket** (embedded-window edge / series
start) is rejected in favour of a coarser candidate, else bar-by-bar — so a
forming candle's open is never silently wrong. Partial-end (sub-bar data
ends before bucket completes) is flagged in the label; completion snaps to
canonical.

## Replay granularity table

| Chart TF | Forms from | Server (full history) | Standalone (embedded) |
|---|---|---|---|
| W1 | D1 (~5–7 steps) | All history (D1 long) | D1 embedded 1500 (fx from 2021-12, XAU 2021-04, crypto 2022-11); older W1 bar-by-bar, labelled |
| D1 | H1 (≤24 steps) | fx/gold 2010+, crypto from listing; earlier D1 bar-by-bar | H1 embedded 2000 (fx from 2026-08-17, XAU 2026-08-11, crypto 2026-09-17); older D1 bar-by-bar, labelled |
| H4 | M15 (16), else H1 (4) | M15 2018+ (XAU 2018-06), H1 fallback 2010+ / listing | M15 embedded 2000 (fx/XAU from 2026-11-10/11, crypto 2026-11-19), then H1 embedded; older bar-by-bar |
| H1 | M15 (4), else M30 (2, fx/gold) | M15 2018+, M30 2010–2018 fx/gold; crypto pre-M15 none (listing ≈ M15 start) | M15 embedded as above; no M30 embedded; older bar-by-bar |
| M15 | M1 (15), else M5 (3) | fx/gold only: M1 ~2026-05→2026-11-27 (XAU merged →2026-12-02), M5 2024-02/03→same cutoffs; **crypto: no M1/M5 on disk → bar-by-bar, labelled** (no Binance fetch done) | M5 embedded 4000/symbol fx/gold (fx 2026-11-09→11-27, XAU 2026-11-11→12-02); M15 bars after M5 cutoff and all crypto M15 bar-by-bar, labelled |

Caveats, plainly:
- M15 replay on the most recent bars (after 2026-11-27 forex /
  2026-12-02 gold) steps bar-by-bar in both versions because M1/M5 data
  ends there. The UI label says so per bar.
- D1 forming from H1 in the Kaggle splice era (forex before 2023-01-10,
  XAUUSD before 2026-02-27) aggregates a different source/day-boundary
  than canonical D1 (exact-match rate 0% in those years, 100% after
  splice for forex; XAU 85.3% in 2026, rising after 2026-02-27). The
  forming candle is still real H1 price action, but it can differ from
  the canonical D1 it snaps to on completion. W1←D1 exact 100% of
  compared bars (EURUSD 2398/2398, XAUUSD 1174/1174, BTC 486/486);
  H4←M15 and H1←M15 ≥99.9% exact.
- Standalone file grew 3.31 MB → 4,409,176 bytes (M5 embed
  6 symbols × 4000 bars), then → **4,439,032 bytes** with overlays.js inlined.
  `data_payload.json` 4,370,442 bytes (unchanged by integration).

## Bugs found and fixed

Lookahead / replay correctness:
1. **Standalone hover/tap legend leaked future bars** during replay
   (index clamped to series end, not replay cutoff); crosshair time tag
   same. Fixed: clamp to cutoff everywhere; legend shows FORMING/clock.
2. **Standalone symbol/TF switch during replay could crash** (replayIdx
   from a longer series indexed past a shorter one, e.g. M15→W1) and its
   legend could show a future bar. Fixed: clock-preserving reposition,
   clamped; tested.
3. **Server symbol/TF switch during replay jumped to the last bar**
   (future reveal). Fixed: window reload around replay clock.
4. **Auto-scale / last-price / status used full canonical bar** — in
   forming replay that leaks final high/low/close. Fixed via
   `displayBar()`; replay status shows only up-to-clock info.
5. **Drawings with future endpoints visible during replay.** Fixed:
   creation-clock + legacy-endpoint visibility rule (above).
6. **Panning could go into the future region** during replay. Fixed:
   `clampView`/`clampEnd` respect cutoff.
7. **Play at end silently restarted from bar 0.** Fixed: stays/stops.

Interaction / robustness:
8. **Date jump out of range**: server `anchor_index` could point past the
   returned window (date after last bar). Fixed server-side clamp +
   `anchor_out_of_range` flag; both UIs show a notice. Empty date now
   shows "Pick a date first" instead of silently doing nothing.
9. **Standalone corrupt localStorage drawings crashed draw()** (no
   sanitization). Fixed: `sanitizeDrawings` both apps (type/point-count/
   finite checks, colour validation, duplicate-id regeneration, label cap).
10. **Pinch release acted as a tap** in standalone (moved counter reset by
    second finger), placing/selecting drawings after pinch. Fixed:
    `pinchUsed` suppression; pinch also cancels pending drawing (both apps).
11. **Fetch races** on rapid symbol/TF/date switching (server app): stale
    response could overwrite newer chart. Fixed: load sequence guard.
12. **Import accepted drawings for another symbol/TF silently.** Fixed:
    mismatch warning in confirm dialog; export/import round-trip tested
    exact in both apps. Standalone gained export/import buttons.
13. **Empty-series guards**: replay/step/skip/play/wheel/pointer on empty
    data no longer crash (tested both apps); legend shows clock/no-data.
14. **Keyboard**: arrows/space/backspace now `preventDefault` (page scroll /
    browser-back), typing in inputs ignored (standalone lacked the guard).
15. **Standalone drawing x-position clamped future/past points to the
    last/first bar**; now extrapolates by time like the server app.
16. **Standalone clear-all had no confirm**; added. **SOL/ETH/BTC price
    decimals** in standalone now match server (2dp; was magnitude-based).
17. **Wheel over price axis** now scales price (anchored), both apps.
18. **Server**: thread-safe bar cache (RLock; XAUUSD W1→D1 recursion),
    fractional-second timestamps parse instead of dropping rows,
    `HEAD` support, broken-pipe tolerance, epoch-range sub-bar API with
    `series_first/last/truncated`, M30/M5/M1 sub-bar series for fx/gold
    (crypto correctly 400).
19. **Mobile layout**: replay controls moved out of the cramped left
    toolbar (server) / top bar (standalone) into a bottom bar with
    44–48px targets; header controls ≥40px on small screens; standalone
    resize accounts for replay-bar height. Standalone zoom-out cap
    600 → 2000 bars (full embedded window viewable).

Not changed (deliberate): manual scale resets on symbol/TF switch;
standalone embedded caps W1 800/D1 1500/H4,H1,M15 2000;
no crypto M1/M5 fetch (optional in task; archive fetch not attempted —
crypto M15 bar-by-bar is labelled, server + standalone).

## Tests (all pass, 2026-12-11)

- `node test_scale_math.js` — scale math + replay math: bucket ranges
  (D1/W1/H4), progressive forming OHLC uses only revealed sub-bars,
  clock semantics, candidate fallback M1→M5, mid-bucket-start rejection,
  market-closure late start accepted, partial-end flag.
  Output: `ALL SCALE MATH TESTS PASS` / `ALL REPLAY MATH TESTS PASS`.
- `node test_interactions.js` — DOM-stub harnesses for **both** apps:
  price/time-axis drags, manual pan, reset, wheel, pinch (+ no tap after
  pinch), drawing place + hit-test after rescale, live-forming step
  (forming ≠ canonical, future hidden, granularity label), **Skip from
  mid-forming lands on next bar completed with exact canonical OHLC**,
  **mode switch preserves clock/position exactly**, bar-mode Play = Skip
  per tick, live Play = sub-bar per tick, scrub, replay date jump
  (before-target), out-of-range notices, first-bar hidden state, future
  drawing hidden, export/import round-trip, sanitize, TF switch clock
  preservation, Shift+→ Skip, M15←M5 forming + Skip, empty-data guards,
  server symbol switch + manual-scale reset + empty symbol.
  Output: `ALL INTERACTION TESTS PASS` (standalone, M15/M5, empty,
  server-app sub-suites).
- `python3 test_platform.py` (server on :18766) — canonical counts
  (XAUUSD D1 5831, EURUSD D1 12112, BTC M15 326014), 6 CSV→API→payload
  spot checks exact (incl. hole-patch + refresh bars), forming aggregates
  exact vs canonical: XAUUSD D1 2026-12-09 from 23 H1, EURUSD W1
  2026-12-04 from 6 D1, EURUSD H1 2015-06-01 from 2 M30 (pre-M15 era),
  EURUSD M15 2026-11-20 from 3 M5; first-3-H1 forming differs from final
  (no lookahead); M30/M5/M1 availability + crypto M5 400; anchor clamp;
  standalone replay-UI markers; M5 payload last bar exact vs CSV.
  Output: `ALL SPOT CHECKS PASS` / `ALL EXTRA PLATFORM CHECKS PASS`.
- `node --check` app.js + scale_math.js; `py_compile` server/build/test.
- Standalone rebuilt via `build_standalone.py` (4,439,032 bytes final) and
  served 200 by the local server with embedded replay + overlay code
  verified by marker checks (incl. no unreplaced build placeholders).

## Overlay integration (Phase B → both platform versions, final)

Shared pure module `platform/overlays.js`: faithful JS port of
`structure/indicators.py` + `structure/structure_detect.py`, following the
`scale_math.js` pattern — loaded by `index.html` before `app.js`, served at
`/overlays.js` by `server.py`, inlined into standalone by
`build_standalone.py` (`__OVERLAYS__`). Verified object-for-object vs the
Python implementation on the embedded XAUUSD D1 window (401 swings, 28 S/R,
6 trendlines, 126 BOS/CHoCH, 58 sweeps, 283 FVG, 186 OB — identical incl.
top S/R level 4008.493873542706 / strength 4.508073598984793).

Features (both versions, "ƒx Indicators" toggle bar, 40–44px targets,
persisted in localStorage): EMA 9/21/50/200 (default on), Bollinger 20,2,
Donchian 20 (prior-bar channel), RSI 14 + MACD (sub-panel strip at plot
bottom + legend), auto S/R zones top-8 with strength labels (default on;
k=2 swings, 500-bar lookback, 0.25 ATR tol, ≥2 touches ≥5 bars apart,
recency half-life 250), auto trendlines (swing pairs, touch validation,
zero close-violations), BOS/CHoCH + liquidity-sweep markers, FVG zones,
order-block zones (status alpha). ATR14 always in legend; EMA/RSI/MACD
legend values when enabled. Price scale stays candle-based (lines clipped).
The toggle bar prints the Phase B verdicts (drawing aids, not signals;
S/R bounce edge vs random none reliable; sweep-fade + FVG-retest killed).

Replay safety: computed only from display bars `0..cutoff`, forming
aggregate-so-far as current bar; `computeOverlays` slices to `asof`
defensively. S/R/trendlines/FVG+OB status recomputed at every cutoff,
never carried backward. Cache key symbol|TF|window|cutoff|forming-OHLC|
toggles (pan/zoom/hover reuse; replay steps recompute; only enabled
groups computed — all-on ~35–64ms per 1500–2000-bar window in Node,
defaults a few ms).

Simplifications (documented in README/INDICATORS.md): computed on
loaded/embedded window only (indicator seeding at window edge; EMA200
early-window differs from full history); session VWAP / relative volume
not ported; display caps top-8 S/R, last-8 FVG, last-6 OB, last-15
events, last-10 sweeps; RSI/MACD strip covers candles behind it.

Final verification (all pass, 2026-12-11):
- `node test_scale_math.js` — ALL SCALE MATH / REPLAY MATH TESTS PASS.
- `node test_overlays.js` (new) — hand values (EMA/ATR/RSI/MACD/BB/
  Donchian), S/R synthetic sanity (res 110.39 ×8, sup 89.61 ×8),
  truncation invariance T=60/150/200/317/399, forming-bar, FVG status
  as-of, trendline zero-violation, groups/guards. ALL OVERLAY TESTS PASS.
- `node test_interactions.js` — standalone + M15/M5 + empty + **standalone
  overlay** (fx panel, all 10 toggles render, S/R+events present, legend
  ATR/RSI, replay asof=cutoff, every knowable_idx ≤ cutoff, S/R+events
  identical vs truncated compute, Skip advances as-of) + **server overlay**
  (same toggle/cutoff/legend checks) + server app. ALL INTERACTION TESTS PASS.
- `python3 test_platform.py` (server :18766) — canonical counts, 6 CSV→API→
  payload spot checks exact, forming aggregates exact, `/overlays.js` 200,
  standalone replay+overlay markers, no unreplaced placeholders, index
  loads overlays.js before app.js. ALL SPOT / EXTRA PLATFORM CHECKS PASS.
- `cd structure && python3 -m unittest discover -s tests` — 17 tests OK.
- Headline numbers re-verified against CSVs (not copied blind): 182 configs,
  median OOS −0.091R, 22.0% OOS-positive; donchian20_w1 fixed_3r OOS
  +0.463R/108 trades, portfolio 15,006, 59.2% pos months, worst −3.6%,
  DD −8.7%; donchian20_d1 atr_trail +0.088R/654, folds 6/6, 52.1%, worst
  −8.6%; donchian20_d1 fixed_3r +0.136R/616. S/R Δ D1 OOS +2.2pp, H4 OOS
  +0.3pp; sweep-fade D1 OOS −0.192R; FVG retest D1 OOS −0.006R / H4 −0.136R.
  **One mismatch found and fixed:** S/R sensitivity Δ range was stated
  −2.4pp..+2.0pp; recomputed from `structure/results/sr_sensitivity.csv`
  it is −5.8pp..+2.0pp (k=5/tol=0.40 OOS −5.84pp) — corrected in
  top-level `INDICATORS.md` and noted in `RESEARCH_REPORT.md`.

## Known limitations

- No visual/browser test possible here (see top). Canvas rendering
  (incl. new overlay zones/markers/RSI-MACD strip), real touch behaviour
  and phone layout need the first-open check.
- Overlay/indicator values are window-seeded (loaded/embedded bars only),
  not full-history; auto S/R/trendlines/FVG/OB are drawing aids with no
  reliable predictive edge (INDICATORS.md) — never signals.
- Standalone forming coverage is recent-window only (table above);
  server version is the full-history one.
- Crypto M15 and post-cutoff fx/gold M15 replay are bar-by-bar (labelled).
- D1 splice-era forming vs canonical mismatch (above).
- Replay sub-bar fetch on server loads a ~200-bar window per position;
  scrubbing far refetches (localhost, fine). No prefetch beyond window.
- Drawings remain per-browser localStorage; export JSON to move them.
