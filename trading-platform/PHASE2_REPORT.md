# Phase 2 report — 2026-12-11 (autonomous deep work, user-authorized)

Demo/paper research only. No profit guarantee; selection-inflation caveat on
all top-candidate figures stands (182 configs screened, median OOS -0.091R).
XAUUSD spot only. No new configs/grids were run.

Charges note (user instruction, 2026-12-11): swap/funding/anya charges
calculate nahi kiye gaye — task 2 (cost sensitivity) user ne cancel kiya.
Purane results me jo spread/slippage cost pehle se tha wo conservative hai;
use badalne ke liye grid dobara nahi chalaya gaya.

## 1. Crypto M15 live-forming replay — done

Binance USDT spot archive (data.binance.vision), prices never altered:
- BTCUSDT M5: 978,025 bars, 2017-08-17 04:00 → 2026-12-09 23:55 UTC
- ETHUSDT M5: 978,025 bars, same range
- SOLUSDT M5: 665,501 bars, 2020-08-11 06:00 → 2026-12-09 23:55 UTC
- M1 recent window (server-only): 276,480 bars/symbol, 2026-06-01 → 2026-12-09

Validation: 0 NaN / non-positive / high-low invariant / duplicate /
non-monotonic errors in all 6 series. M5→M15 aggregation vs canonical M15
exact: BTC 99.9368% (325,795/326,001), ETH 99.8828% (325,619/326,001),
SOL 99.9811% (221,790/221,832); mismatches only in early era (BTC/ETH to
2018-03-04, SOL to 2021-12-25, early Binance archive inconsistency),
0 after; refresh seam 768/768 exact/symbol. M1→M15 100% exact (18,432/18,432
each). Gaps are Binance outages (BTC/ETH 33, SOL 10), kept as-is.

Wiring: server crypto M5/M1 sub-bar API now 200 (was 400); standalone embeds
crypto M5 4000/symbol (window 2026-11-26 02:40 → 2026-12-09 23:55 UTC).
Standalone 4,439,032 → 4,956,997 bytes (+11.7%).
Replay granularity now: server crypto M15 forms over full history
(2026-06+ from M1, 15 steps; before from M5, 3 steps; 13/13/3 partial
outage buckets 1–2 steps, labelled). Standalone crypto M15 live-forming
from 2026-11-26 02:45; embedded bars 2026-11-19 → 2026-11-26 02:30 remain
bar-by-bar (labelled). Fx/gold M15 after 2026-11-27 (XAU 2026-12-02) still
bar-by-bar labelled — untouched this phase.
Tests all pass: test_scale_math.js, test_overlays.js, test_interactions.js,
test_platform.py (updated for crypto M5/M1 + forming exactness).
Visual/browser check still pending (no headless browser here).

Files: fetch_crypto_subbars.py, check_crypto_subbars.py,
data/{BTC,ETH,SOL}USDT_{M5,M1}.csv, data/SOURCE_NOTES_CRYPTO_SUBBARS.md,
platform/server.py, build_standalone.py, test_platform.py,
platform/README.md, platform/standalone.html (rebuilt).

## 2. Swap/funding cost sensitivity — cancelled by user (see charges note)

## 3. True intramonth drawdown (daily-close MTM, OOS 2021-01..2026-11)

Method: engine.portfolio() on existing trades_*.csv (fresh 10,000, max 5
concurrent, one/symbol, 5% open-risk cap); daily MTM = month-end formula
applied daily. Verification exact: month-end rows reproduce existing
monthly files, max abs diff 1.3e-11 over 71 months; positive-month shares
match RESEARCH_REPORT (59.2% / 52.1% / 50.7% at 1%).

| Candidate | Risk | Final | Pos-mo | Month-end DD | Daily DD (peak→trough) | Worst intramonth dip |
|---|---:|---:|---:|---:|---|---:|
| donchian20_w1 fixed_3r | 0.5% | 12,159 | 59.2% | -3.8% | **-4.7%** (2024-04-16→2024-11-11) | -2.3% (2023-02) |
| donchian20_w1 fixed_3r | 1% | 15,006 | 59.2% | -8.7% | **-10.1%** (2022-10-15→2023-10-02) | -4.5% (2022-11) |
| donchian20_d1 atr_trail | 0.5% | 13,185 | 52.1% | -7.8% | **-10.7%** (2023-01-16→2023-06-08) | -5.5% (2021-09) |
| donchian20_d1 atr_trail | 1% | 15,140 | 52.1% | -13.6% | **-19.1%** (2021-09-06→2022-09-19) | -10.5% (2021-09) |
| donchian20_d1 fixed_3r | 0.5% | 12,562 | 53.5% | -10.7% | **-13.5%** (2021-02-19→2022-09-12) | -6.1% (2026-04) |
| donchian20_d1 fixed_3r | 1% | 14,826 | 50.7% | -21.4% | **-23.2%** (2021-02-19→2023-05-21) | -12.2% (2026-04) |

Plain read: daily DD is materially worse than month-end DD everywhere
(worst gap atr_trail 1%: -19.1% vs -13.6%). W1 fixed_3r stays shallowest.
IS (2015-2020) daily DD as bad or worse: W1 -9.0%/-15.1%, atr_trail
-15.2%/-26.5%, D1 fixed_3r -22.6%/-32.8% (0.5%/1%). Daily-close MTM misses
intraday extremes, so D1 figures are a lower bound; W1 marked daily via D1
closes on Friday bar stamps, approximate (see phase2/INTRAMONTH_DD.md).

Files: phase2/INTRAMONTH_DD.md, phase2/intramonth_dd.py,
phase2/intramonth_dd_summary.csv, phase2/intramonth_dd_verification.csv,
12 phase2/daily_equity_*.csv.

## 4. Paper-trading tracker — setup done, NOT started/scheduled

Location: paper_tracker/ (README.md, paper_tracker.py, CURRENT_SIGNALS.md,
state.json, trades.csv, monthly.csv, signals_log.csv,
derive_kill_threshold.py, data/ refresh copies + SOURCE_NOTES.md).
Rules: donchian20_w1 fixed_3r + donchian20_d1 atr_trail as coded in
research/engine.py, shared 10,000, 0.5% risk, max 5 concurrent, one
position/symbol (tie-break W1 before D1, then symbol A–Z), long+short,
fresh start 2026-12-11 — backtest timeout closes (2026-12-04 W1 /
2026-12-09 D1) not inherited, 0 open/pending/closed. Data refreshed one
complete bar into own copies: cutoff D1 2026-12-10 all 9 symbols
(Dec 8/9 aggregation reproduced canonical exactly first), W1 2026-12-04.
Kill criteria pre-registered: 3 consecutive full months below -2.09%
(reconstructed combined OOS q10 at 0.5% risk: 71 months, final 12,758,
52.1% positive, worst -3.27%), or expectancy <0 after ≥30 closed trades.
Judge ≥6 full months on positive-month share + worst month, not win rate.
Script verified: signals match engine.sig_donchian exactly (18 series),
idempotent reruns, dry runs create no fake trades. Starting/scheduling
actual runs still needs the user's explicit yes — nothing is running.

Current signals (all pre-start, NOT taken; full table CURRENT_SIGNALS.md):
- W1 2026-12-04 SHORT fired: GBPUSD 1.29838, BTC 45,500, ETH 1,414.43,
  SOL 57.61 (literal 3R TP ≤0, effectively unreachable). None: EURUSD,
  USDJPY, AUDUSD, USDCAD, XAUUSD 3,792.97 (+23.8% to long breakout).
- D1 2026-12-10 SHORT fired: EURUSD 1.07614, GBPUSD 1.29068, AUDUSD
  0.64919; LONG fired: USDCAD 1.44065. None: USDJPY 161.569 (+0.07% to
  long breakout, closest watch), XAUUSD 3,665.52, BTC 46,920, ETH
  1,449.36, SOL 57.99.
- First eligible signals: bars dated 2026-12-11, entries at following opens.

## Caveats

Selection inflation stands; top candidates are mostly crypto+gold long
beta, forex-only OOS ≈0/negative; ~40%+ of months still non-positive even
for the best candidate; daily DD is a lower bound; paper fills ≠ executable;
standalone visual/phone check still pending. Demo/paper only.
