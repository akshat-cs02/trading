# Local Candlestick Backtesting Platform

A fully local charting / bar-by-bar replay tool for your own historical data.
No paid TradingView, no external CDN — vanilla JS + canvas frontend, Python
standard-library-only server. Nothing is published anywhere; it binds to
localhost by default.

## Run

```bash
cd ~/workspace/trading-platform/platform
python3 server.py            # default http://127.0.0.1:8765/
# optional: python3 server.py --port 9000 --host 127.0.0.1
```

Then open <http://127.0.0.1:8765/> in a browser. Stop with Ctrl+C.
No packages to install (Python 3 stdlib only; Node not required).

## Data (read-only, never modified)

| Symbols | Source |
|---|---|
| EURUSD, USDJPY, GBPUSD, AUDUSD, USDCAD, BTCUSDT, ETHUSDT, SOLUSDT | `~/workspace/forex-gold/multi-asset/data/{SYMBOL}_{TF}.csv` |
| XAUUSD (gold **spot** only, never futures) | `~/workspace/forex-gold/spot-max/XAUUSD_D1_long.csv`, `XAUUSD_W1_from_D1.csv`, `XAUUSD_H4.csv`, `XAUUSD_H1.csv`, `XAUUSD_M15.csv` |

Timeframes: W1, D1, H4, H1, M15. CSV format (verified):
`datetime_utc,open,high,low,close,volume`. All times shown are UTC.

## API

- `GET /api/symbols` — symbols with per-timeframe bar counts, date ranges, file paths.
- `GET /api/bars?symbol=XAUUSD&tf=D1&limit=2000` — latest `limit` bars
  (default 2000, hard cap 10000). Bars are `[epoch_utc, open, high, low, close, volume]`.
  Response includes `total`, `start_index`, `end_index`, `count`.
  - `&end=<index|YYYY-MM-DD>` — window of `limit` bars ending at that index/date (exclusive).
  - `&start=<index|YYYY-MM-DD>&before=<n>` — window starting `before` bars ahead of
    that index/date (used by date-jump / replay); response adds `anchor_index`
    (position of the requested start inside the returned window) and
    `anchor_out_of_range` (`"before"`/`"after"`/null, anchor clamped).
  - `&from=<epoch>&to=<epoch>` — bars with timestamps in `[from, to)`
    (intrabar replay sub-bar windows); response adds `series_first`,
    `series_last`, `truncated`.
- Lower timeframes `M30`/`M5`/`M1` are served as replay sub-bars — not
  chart timeframes. Forex/gold (ForexSB/merged files): M30 from 2010,
  M5 from 2024-02/03, M1 ~2026-05..11 (200k-bar source cap; forex ends
  2026-11-27, XAUUSD merged 2026-12-02). Crypto (Binance USDT spot
  archive, `../data/{BTC,ETH,SOL}USDT_{M5,M1}.csv`, fetched 2026-12-11
  by `../fetch_crypto_subbars.py`): M5 full history from listing
  (BTC/ETH 2017-08-17, SOL 2020-08-11) to 2026-12-09 23:55 UTC, M1
  recent window 2026-06-01..2026-12-09 23:59 UTC; no crypto M30.
  So server crypto M15 forms live across full history (M1 steps
  2026-06+, else M5 3 steps); outside sub-bar coverage it steps
  bar-by-bar, labelled.

## Features

- Symbol + timeframe selectors; candlestick chart with bar-chart toggle.
- TradingView-familiar chart interactions (both server and standalone versions):
  - **Right price-axis drag** (mouse or touch): drag the price tags/axis
    vertically to scale the price range — candles get taller/shorter and
    tags respread, anchored at the grabbed price. This switches to manual
    scale (axis shows `MANUAL`, Auto button shows manual state);
    double-click/double-tap the price axis or press the Auto button to
    return to auto-fit. In manual mode, dragging the chart vertically pans
    the price range.
  - **Bottom time-axis drag**: drag horizontally to zoom candle width
    in/out. Mouse wheel zooms anchored at the cursor; pinch zooms around
    the pinch midpoint with two-finger pan; one-finger/mouse drag pans.
  - Crosshair with price tag on the right axis + time tag on the bottom
    axis; last-price dashed line with green/red tag; nice 1/2/2.5/5/10
    price ticks at any scale. +/− buttons and keyboard (`+`/`-` zoom,
    arrows pan, `A` auto-fit). Drawings stay anchored to time/price at
    any scale; replay works in manual scale too.
- Crosshair with OHLC + time + % change + volume legend; last-close line.
- Date jump (loads a 5000-bar window around that date) and "Latest" reload.
- Drawing tools:
  - **H-Line** — horizontal support/resistance (1 click, shows price).
  - **Trendline** — 2 clicks.
  - **Zone** — semi-transparent rectangle for FVG / order blocks (2 clicks).
  - Colour picker + optional label (e.g. `FVG`, `OB`, `S/R`) applied to new drawings.
  - Cursor tool: click a drawing to select, drag to move it, `Del` / "Delete
    selected" removes it; "Clear all" wipes the current symbol+tf.
  - Drawings persist per symbol+timeframe in browser `localStorage`, and can be
    exported/imported as JSON (download/upload buttons). Import replaces the
    current symbol+tf set (asks first).
- **Live-forming replay + Skip (bottom control bar, easy-tap buttons)**:
  "▶ Replay" hides future bars. Two options side by side in one session:
  - **Live forming** mode: Play advances sub-bar by sub-bar and the current
    candle forms like a live market candle, aggregated only from completed
    lower-timeframe sub-bars up to the replay clock (W1←D1, D1←H1, H4←M15
    else H1, H1←M15 else M30, M15←M1 else M5 where that data exists).
    The completion step shows the canonical bar exactly as stored.
  - **Skip ⏭** button right next to Play: completes the current candle
    instantly and lands directly on the next candle completed — no
    intrabar movement. Repeated Skip = bar-by-bar.
  - **Bar-by-bar** mode toggle: Play advances one completed candle per
    tick. Switching Live/Bar-by-bar never moves the replay position/clock.
  - Also in the bottom bar: sub-bar step ‹/› (←/→), back-one-bar
    (Shift+←, Shift+→ = Skip, `S` = Skip), play/pause (Space),
    0.5–20 steps/sec speed, scrub slider (lands on a completed bar),
    replay clock + forming granularity label (honest per bar: e.g.
    "forming via H1 sub-bars 7/24" or "no M1/M5 sub-bar data for this
    bar — bar-by-bar").
  - To replay from a specific date: turn Replay on, pick the date, press
    Go — position lands just before that date so Play forms its candle
    (Skip lands on it completed). Out-of-range dates clamp with a notice.
  - No lookahead: future bars, the forming bar's final high/low/close,
    auto-scale, legend, crosshair and drawings all use only data up to
    the replay clock. Drawings made during replay appear from their
    creation clock; older drawings with an endpoint on a future (or
    still-forming) bar stay hidden until that bar completes.
  - Symbol/timeframe switch during replay preserves the replay clock
    (re-derived in the new series at its sub-bar resolution).
- **Auto overlays + indicators ("ƒx Indicators" button, both versions)**:
  toggle bar (40–44px tap targets, choices saved in browser) with
  EMA 9/21/50/200 (default on), Bollinger 20,2, Donchian 20 (prior-bar
  channel, excl. current bar), RSI 14 and MACD 12/26/9 (sub-panel strip at
  the plot bottom + legend values), auto S/R zones (default on; top-8 by
  recency strength with `S/R price ×touches str` labels), auto trendlines
  (validated, zero close-violations), BOS/CHoCH + liquidity-sweep markers,
  FVG zones and order-block zones (alpha by open/touched/filled-or-
  invalidated status). ATR14 is always in the legend. Definitions are the
  exact ones in `../INDICATORS.md`, computed by shared pure module
  `overlays.js` (served to the server app, inlined into standalone).
  - **Replay-safe:** overlays/indicators use only bars up to the replay
    clock/cutoff, with the forming candle's aggregate-so-far as the
    current bar; S/R, trendlines and FVG/OB status are recomputed at
    every replay step, never carried backward from the future.
    Truncation-invariance is unit-tested (`../test_overlays.js`).
  - **Honest verdict:** these are drawing aids, not signals. Auto S/R
    showed no reliable bounce edge vs random levels (D1 OOS +2.2pp,
    H4 +0.3pp, sign flips across parameters), sweep-fade and FVG-retest
    were killed in testing (`../INDICATORS.md`) — the toggle bar says so.
- Dark theme; bottom replay bar and header controls are phone-tap sized
  (≥44–48px) in both versions.

## Limitations

- Each load fetches a window (latest 3000 bars, or 5000 around a jumped date),
  not the full history — M15/H1 series have up to ~200k bars. Use date jump to
  reach older periods; panning beyond the loaded window shows empty space.
- No automated strategy execution / P&L engine — this is a visual
  charting + manual replay platform with auto drawing aids/indicators.
  (Strategy research: `../RESEARCH_REPORT.md`; demo/paper only, nothing
  proven, no profit guarantee.)
- Overlays/indicators are computed on the loaded window (server latest
  3000 / date-jump 5000 bars; standalone embedded recent window:
  W1 800 / D1 1500 / H4,H1,M15 2000), so indicator seeding starts at the
  window edge — early-window values (esp. EMA200) differ from a
  full-history computation. Session VWAP / relative volume are not
  included (tick-volume proxy on forex/gold). RSI/MACD strip overlays
  the bottom of the plot while on. Display caps: top-8 S/R, last-8 FVG,
  last-6 order blocks, last-15 BOS/CHoCH, last-10 sweeps.
- Visual browser test still pending: no headless browser in the build
  environment, so canvas rendering/phone layout are DOM-stub tested
  only — first open in Muse/phone is the visual check.
- Standalone is a recent-window file (caps above); older bars and
  forming-replay sub-bars outside the embedded windows fall back to
  bar-by-bar (labelled). Crypto M15 embeds M5 4000/symbol
  (2026-11-26 02:40..2026-12-09 23:55 UTC, same cap as forex/gold),
  so standalone crypto M15 forms live over its embedded M5 window;
  embedded M15 bars before that window step bar-by-bar, labelled.
  Server crypto M15 forms across full history.
- Drawings are stored in the browser's localStorage (per browser/profile);
  export JSON to back them up or move them.
- Price scale auto-fits visible bars by default; manual linear scale via
  price-axis drag (no log scale). Manual scale resets on symbol/timeframe
  change.
- Data is only as fresh as the CSVs on disk (canonical through Fri
  2026-12-11 forex/gold, Sat 2026-12-12 crypto, after the 2026-12-13
  refresh; M30/M5/M1 sub-bars current to the same cutoffs); the server
  does not fetch live data. M15 replay outside M5/M1 coverage steps
  bar-by-bar, labelled in the UI.
- D1 forming from H1 in the Kaggle splice era (forex before 2023-01-10,
  XAUUSD before 2026-02-27) aggregates a different source/day-boundary
  than the canonical D1, so the forming candle can differ slightly from
  the completed canonical bar it snaps to on the completion step.
  W1←D1 and intraday aggregates match canonical exactly in spot checks.
- Single-user local tool: no auth — keep it bound to 127.0.0.1.

## Update 2026-12-10 — canonical data + standalone single-file app

- Server now serves canonical merged series: primary CSV + `../data/*_refresh_2026-12-10.csv`
  (dedupe keep-last), XAUUSD merged intraday files, XAUUSD D1 hole patched (see `../VALIDATION_REPORT.md`).
  Cutoffs: forex/gold D1 2026-12-09, H4 12-10 08:00 UTC, H1 13:00, M15 13:45, W1 12-04;
  crypto D1 12-09, H4 12-09 20:00, H1 23:00, M15 23:45, W1 12-04. All times UTC.
- `standalone.html` (3.3 MB, no external dependencies): same chart in ONE file with embedded
  exact OHLC bars (most recent W1 800 / D1 1500 / H4,H1,M15 2000 per symbol). This is the file
  to present in Muse as an artifact/space or open directly in a phone browser — it needs no server.
  `data_payload.json` holds the same embedded data + meta for artifact builders.
  Rebuild after data refresh: `python3 ../validate_data.py && python3 ../build_standalone.py`.
- Layout (both versions): top symbol selector + timeframe buttons, left drawing toolbar
  (cursor/pan, trendline, horizontal S/R line, rectangle/zone, delete, clear), big candlestick
  chart, symbol+OHLC legend overlay top-left, price scale right, time scale bottom, crosshair,
  zoom/pan (pinch/wheel/drag), bar-by-bar replay. Phone-friendly touch targets.
- Tests: `node --check` on both JS bundles; server endpoints + CSV->API->payload spot checks
  (`../test_platform.py`, all exact matches); drawing/symbol/TF-switch unit test with DOM stubs.
  Not visually browser-tested in this environment — first open in Muse/phone is the visual check.

## Update 2026-12-10 (later) — axis-drag scaling + touch interactions

- Shared pure scale math in `scale_math.js` (served by the local server and
  inlined into `standalone.html` by `../build_standalone.py`): price-axis
  drag range scaling anchored at grabbed price, manual vertical pan,
  time-axis drag zoom, pinch zoom, nice tick steps.
- Both versions: Pointer Events for mouse+touch (one-finger pan, pinch
  zoom around midpoint + two-finger pan, `touch-action: none` so the page
  does not fight the chart), price/time axis drags with resize cursors,
  crosshair axis tags, green/red last-price line+tag, Auto/Manual
  indication + reset (button, double-click/double-tap axis, `A` key),
  +/− zoom buttons, keyboard zoom/pan. Standalone also gained hover
  crosshair and trendline/zone hit-testing for selection.
- Tests: `node ../test_scale_math.js` (drag factor/anchor, reset to
  auto-fit, time-axis zoom, pinch, nice ticks) and
  `node ../test_interactions.js` (DOM-stub event firing through the
  standalone handlers: axis drags, manual pan, reset, wheel, pinch,
  drawing placement, replay step) — both pass. Standalone rebuilt
  (3,307,082 bytes); CSV->API->payload spot checks still exact.
  Still not visually browser-tested in this environment.

## Update 2026-12-11 — QA pass + intrabar live-forming replay + Skip

- Bottom replay bar in both versions: Live forming / Bar-by-bar mode
  toggle, Play/Pause, prominent **Skip ⏭** (mid-forming → next candle
  completed, canonical OHLC, no intrabar movement), sub-bar steps,
  back-one-bar, speed 0.5–20/s, scrub slider, replay clock + honest
  granularity label. Mode switch preserves position/clock exactly
  (test-verified); Skip from mid-forming verified to land on the next
  bar with exact canonical OHLC in both versions.
- Shared pure replay math in `scale_math.js` (`bucketFor`,
  `subbarsInBucket`, `aggregateForming`, `clockFor`, `chooseSubbars`):
  W1 bucket = D1 Sat..Fri for the Friday-labelled week; other TFs =
  sub-bars in `[T, T+duration)`. A candidate whose data starts
  mid-bucket (embedded-window edge) is rejected so the forming open is
  never wrong — that bar steps bar-by-bar and the UI says so.
- Standalone now also embeds M5 sub-bars (4000/symbol, forex/gold only)
  so M15 candles form live there; file is 4,409,176 bytes. Embedded
  windows still differ per TF (e.g. H1 embedded from 2026-08, D1 from
  2021/22), so older standalone bars fall back to bar-by-bar with the
  label shown; the server version forms across full history.
- QA fixes (see `../QA_REPORT.md` for the full list): replay lookahead
  leaks in standalone hover/tap legend + crosshair, symbol/TF switch
  during replay crashing standalone / jumping to the end on server,
  date-jump anchor out of range, corrupt localStorage drawings
  crashing standalone, pinch-release acting as a tap, fetch races on
  rapid switching, import symbol/TF mismatch warning, empty-series
  guards, keyboard preventDefault, wheel-on-price-axis scaling.
- Tests: `node ../test_scale_math.js`, `node ../test_interactions.js`
  (DOM-stub harnesses for BOTH standalone and server app),
  `python3 ../test_platform.py` with the server running (spot checks +
  forming-aggregate exactness + sub-bar API + standalone markers).
  No headless browser is available in this environment — visual check
  is still the first open in Muse/phone.

## Update 2026-12-11 (later) — auto overlays + indicators integrated

- Phase B structure/indicators integrated into BOTH versions via shared
  `overlays.js` (faithful port of `../structure/indicators.py` +
  `structure_detect.py`, verified object-for-object vs Python on XAUUSD
  D1 embedded window): EMA/Bollinger/Donchian lines, RSI/MACD sub-panel,
  auto S/R zones + trendlines, BOS/CHoCH + sweep markers, FVG/OB zones,
  ATR/EMA/RSI/MACD legend. Defaults: EMA + Auto S/R on, rest off.
- Replay-safe recompute at every cutoff (forming aggregate as current
  bar, no future bars); cache keyed by symbol/TF/window/cutoff/forming
  OHLC/toggles. Tests: `../test_overlays.js` (hand values, S/R sanity,
  truncation invariance), overlay blocks in `../test_interactions.js`
  (both apps), markers in `../test_platform.py` — all pass, plus
  `../test_scale_math.js` and structure tests (17).
- Standalone rebuilt: 4,439,032 bytes. Final reports at top level:
  `../QA_REPORT.md`, `../INDICATORS.md`, `../RESEARCH_REPORT.md`.
  Still not visually browser-tested — first open is the visual check.

## Update 2026-12-11 (Phase 2) — crypto M15 live-forming replay

- Binance USDT spot archive M5 (full history) + M1 (2026-06-01..
  2026-12-09) fetched for BTC/ETH/SOL (`../fetch_crypto_subbars.py`,
  raw zips cached in `../data/binance_raw/`, CSVs in `../data/`;
  validation `../check_crypto_subbars.py`, notes
  `../data/SOURCE_NOTES_CRYPTO_SUBBARS.md`). Server serves crypto
  M5/M1 sub-bars (M30 still 400); standalone embeds crypto M5
  4000/symbol like forex/gold. Standalone rebuilt: 4,956,997 bytes
  (was 4,439,032; +517,965). Replay semantics unchanged: live-forming
  + Skip both, mode switch preserves clock, no future leak — the
  frontend candidate logic (M15←M1 else M5) was already generic.
- M5->M15 aggregation vs canonical M15: BTC 99.9368% exact
  (325,795/326,001 complete buckets), ETH 99.8828%
  (325,619/326,001), SOL 99.9811% (221,790/221,832); all mismatches
  are early-era (BTC/ETH 2017-08..2018-03, SOL 2020-08..2021-12),
  refresh-seam era 768/768 exact per symbol, M1->M15 18,432/18,432
  exact per symbol. Prices never altered to force a match; the
  completion step always shows the canonical bar.

## Update 2026-12-13 (Phase 3 Track 4) — data refresh to Fri/Sat close

- Gap refresh `../data/*_refresh_2026-12-13.csv` (69 files, notes in
  `../data/SOURCE_NOTES_REFRESH_2026-12-13.md`, report
  `../phase3/track4_platform/TRACK4.md`): forex/gold (ForexSB/Dukascopy,
  XAUUSD spot only) through Fri 2026-12-11 close — W1/D1 12-11,
  H4 20:00, H1 21:00, M15 21:45, M30 21:30, M5 21:55, M1 21:59 UTC;
  crypto (Binance USDT spot archive) through complete Sat 2026-12-12 —
  D1 12-12, H4 20:00, H1 23:00, M15 23:45, M5 23:55, M1 23:59,
  W1 12-11 UTC. M30/M5/M1 sub-bars refreshed too, so M15 live-forming
  replay is current in both versions again.
- Loaders merge all `*_refresh_*.csv` in date order, dedupe keep-last
  (`../validate_data.py`, `server.py`, `../build_standalone.py` M5).
  One pre-existing partial forex H4 bar (2026-11-27 12:00) corrected.
- Canonical validation: 45 series, 3,188,032 bars, 0 NaN/non-positive/
  high-low invariant/non-monotonic errors. Overlap vs previous
  canonical: 79,826/79,831 exact OHLC (5 = that partial H4 bucket).
- Standalone rebuilt: 4,957,942 bytes. All tests pass
  (scale-math, overlays, interactions, test_platform, structure 17).
  Visual check still pending: no usable headless browser here
  (only the Muse Chromium binary, headless startup blocked by its
  WebGL domain policy) — DOM/CSS audit 46/46 instead; first open in
  Muse/phone remains the visual check.
