# Phase 3 Track 4 — platform data refresh + visual QA attempt (2026-12-13)

Demo/paper only. XAUUSD spot only (never GC=F). `paper_tracker/` untouched;
other phase3 tracks untouched. Refreshed Sun 2026-12-13 ~08:23–08:27 UTC
(13:53 IST) via `refresh_data.py` in this folder; source notes in
`../../data/SOURCE_NOTES_REFRESH_2026-12-13.md`.

## 1. Data refresh — done, both routes OK, no 429

Same public routes/conventions as before: ForexSB/Dukascopy native
M1/M5/M15/M30 for forex+gold (H1/H4 from M30, D1 from H1, W1 W-FRI from D1);
Binance USDT spot archive daily klines 2026-12-09..12 for crypto
(1d/1h/15m/5m/1m native, H4 from H1, W1 W-FRI; Dec 9 fetched only for
overlap validation). Output: 69 gap files
`../../data/{SYM}_{TF}_refresh_2026-12-13.csv` (6,854,810 bytes total,
121,894 rows + 5 corrected H4 bars below) — chart TFs W1/D1/H4/H1/M15 for
all 9 symbols, plus M30/M5/M1 sub-bars for forex/gold and M5/M1 for crypto
(extra beyond the ask, same fetch, so M15 live-forming replay is current
again in both versions). Loaders now merge **all** `*_refresh_*.csv` in
date order, dedupe keep-last: `validate_data.py`, `platform/server.py`,
`build_standalone.py` (M5 embed). Base/primary CSVs untouched.

### Exact cutoffs (UTC, bar-open; only complete bars kept)

| Symbols | W1 | D1 | H4 | H1 | M15 | M30 | M5 | M1 |
|---|---|---|---|---|---|---|---|---|
| EURUSD USDJPY GBPUSD AUDUSD USDCAD XAUUSD | 2026-12-11 | 2026-12-11 | 12-11 20:00 | 12-11 21:00 | 12-11 21:45 | 12-11 21:30 | 12-11 21:55 | 12-11 21:59 |
| BTC ETH SOL (USDT) | 2026-12-11 | 2026-12-12 | 12-12 20:00 | 12-12 23:00 | 12-12 23:45 | — | 12-12 23:55 | 12-12 23:59 |

Forex/gold = last complete session Fri 11 Dec (source tails exactly at
Fri close, all 6 symbols); crypto = complete Sat 12 Dec UTC day.
Canonical rows now e.g. EURUSD D1 12,114 / M15 200,992; XAUUSD D1 5,833 /
W1 1,175; BTC D1 3,405 / M15 326,302 / M5 978,889 / M1 280,800;
SOL M15 222,123 / M5 666,365. Full table: `validation.csv` here +
`../../validation.json`.

### Validation

- **Overlap vs previous canonical** (`refresh_overlap.json`): 79,826 /
  79,831 compared bars exact OHLC (forex/gold Nov-01→Dec-10 chart TFs +
  7-day sub-bar windows; crypto Dec-09). The 5 mismatches are one
  pre-existing partial bucket: forex H4 2026-11-27 12:00 (primary file
  downloaded 13:45 UTC that day; Dec-10 refresh started Dec 2, so it was
  never replaced). **Fixed:** corrected complete bar (canonical H1
  aggregation, verified exact vs fresh ForexSB M30 aggregation) prepended
  to each forex `*_H4_refresh_2026-12-13.csv`. ETH H4 volume float-sum
  epsilon on 2/6 overlap bars, OHLC exact.
- **Canonical invariants** (`validate_data.py`, log here): 45 series,
  **3,188,032 bars** (was 3,185,859), NaN 0, non-positive 0,
  high<max(open,close) 0, low>min(open,close) 0, high<low 0,
  non-monotonic 0, duplicates after merge 0 (dup_merged counts are the
  intentional keep-last replacements). Flat zero-range bars 1,254
  (unchanged, kept as-is).
- **H1→H4 aggregation**: exact for all 9 symbols now (forex 24,211–24,214
  buckets each; crypto exact; XAUUSD 22,570/22,571, the 1 = first partial
  bucket at series start, pre-existing).
- **Sub-bars** (`validate_subbars.py`, `subbar_validation.json`): 24 merged
  series, 7,175,610 bars, all invariant counts 0, non-monotonic 0.
  M5/M1→M15 aggregation in refresh era: **14,132/14,132 exact** (complete
  buckets only; a few forex M1 buckets have missing minutes and are
  excluded from the count, as before).

## 2. Standalone rebuild + tests — all pass

- `build_standalone.py`: `platform/standalone.html` **4,957,942 bytes**
  (was 4,956,997, +945), `data_payload.json` 4,889,352 bytes. Embedded
  cutoffs verified per symbol/TF (DOM audit below).
- `node test_scale_math.js` — ALL SCALE MATH / REPLAY MATH TESTS PASS.
- `node test_overlays.js` — ALL OVERLAY TESTS PASS (7 sub-suites).
- `node test_interactions.js` — ALL INTERACTION TESTS PASS (standalone,
  M15/M5 forming, empty-data, standalone overlay, server overlay,
  server app).
- `python3 test_platform.py` (server :18766, counts/cutoffs updated for
  this refresh + 5 new-bar spot checks) — ALL SPOT CHECKS PASS,
  ALL EXTRA PLATFORM CHECKS PASS. New-bar examples exact CSV→API→payload:
  XAUUSD D1 2026-12-11 O3665.645 H3740.035 L3641.201 C3730.255;
  BTC D1 2026-12-12 O46962.88 H48287.99 L46941.81 C47625.38;
  EURUSD W1 2026-12-11 C1.07825. Sub-bar totals via API: EURUSD
  M30 200,496 / M5 202,976 / M1 214,867; BTCUSDT M5 978,889 / M1 280,800.
- `cd structure && python3 -m unittest discover -s tests` — 17 tests OK.
- `node --check` app.js/scale_math.js/overlays.js; `py_compile`
  server/build/validate/test — OK.
Logs: `js_tests.log`, `test_platform.log`, `structure_tests.log`,
`build_run.log` in this folder.

## 3. Visual QA — no usable headless browser; DOM audit instead

Checked: `chromium/chromium-browser/google-chrome/firefox/wkhtmltoimage/
cutycapt/phantomjs` not on PATH; Python playwright/selenium/pyppeteer
absent; no puppeteer; no ms-playwright cache. One binary exists,
`/opt/meta-chromium/chrome` (Muse Browser 158), but headless startup is
blocked: `ERROR:chrome/app/chrome_main_delegate.cc: Hatch WebGL domain
policy is required for browser startup` — no screenshot produced, and
that policy was not bypassed. **So desktop/mobile screenshots were not
possible here; first visual check remains opening standalone in
Muse/phone** (unchanged from QA_REPORT/PHASE2).

DOM/CSS-level audit instead (`dom_audit.py`, log here): **46/46 pass** —
all standalone element IDs present (top bar, tools, legend, canvas,
ovPanel, replayBar), replay-bar DOM order
`⏮ bar | ‹ sub | Live forming | Bar-by-bar | ▶ Play | Skip ⏭ | sub › |
speed | scrub` with Skip immediately after Play, viewport meta,
no external resources, no unreplaced placeholders, tap targets
(replay 48px, tools 44×44, overlay toggles 44px, symbol select 44px),
top/replay bars flex-wrap for mobile, canvas touch-action none, resize
accounts for top/replay/overlay/hint heights; server index ovBar/ovToggle
present, replay 44px (48px ≤640px), mobile media query present;
embedded cutoffs exact (forex M15 2026-12-11 21:45, crypto M15
2026-12-12 23:45, XAUUSD M5 12-11 21:55, BTC M5 12-12 23:55).
No visual bugs could be confirmed or fixed without rendering; no layout
code was changed this track (data + loaders + tests + README only).

## Files changed/added

- Added: `data/*_refresh_2026-12-13.csv` (69), `data/SOURCE_NOTES_REFRESH_2026-12-13.md`,
  Binance raw zips Dec 10–12 in `data/binance_raw/` (cache convention).
- Modified: `validate_data.py`, `platform/server.py`,
  `build_standalone.py` (refresh-glob merging), `test_platform.py`
  (new counts/cutoffs/spot checks), `platform/README.md` (cutoffs +
  update section), `validation.json`/`validation.csv` (regenerated),
  `platform/standalone.html`, `platform/data_payload.json` (rebuilt).
- This folder: TRACK4.md, refresh_data.py, refresh_overlap.json,
  refresh_run.log, validate_subbars.py, subbar_validation.{json,log},
  validation.{json,csv} (copies), validate_run.log, build_run.log,
  js_tests.log, test_platform.log, structure_tests.log,
  dom_audit.py, dom_audit.log, server.log.
