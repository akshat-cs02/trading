# Weekly fixed-3R target-feasibility audit — 2026-12-11

Demo/paper only. Audit of `donchian20_w1_fixed_3r` as coded (stop
1.5xATR14, TP 3R = 4.5xATR14 from entry). No rule was changed; this
checks how often a short's literal 3R target is unreachable because
weekly crypto ATR is a large fraction of price.

## Current indicative levels (pre-start signals, not taken)

From `CURRENT_SIGNALS.md` (W1 bar 2026-12-04):

- SOL SHORT: close 57.61, indicative TP **-1.04** (below zero,
  literally unreachable; exit would be stop or 52-bar timeout).
- ETH SHORT: close 1,414.43, indicative TP 157.51 (needs a -88.9% move).
- BTC SHORT: close 45,500, indicative TP 10,961.3 (needs a -75.9% move).
- GBPUSD SHORT: close 1.29838, indicative TP 1.22361 (normal, -5.8%).

## Backtest frequency (trades_donchian20_w1__fixed_3r.csv, 362 trades)

TP reconstructed as entry + direction x 3 x risk_dist.

- Shorts: 158 trades, avg +0.102R; exits: 102 SL, 33 TP, 21 timeout,
  2 gap-SL.
- Shorts with TP <= 0: 10 (ETH 6, SOL 3, BTC 1), avg -0.086R;
  5 SL, 5 timeout, 0 TP (by construction).
- Shorts needing a >50% drop to reach TP: 15, avg -0.309R;
  9 SL, 6 timeout.
- OOS (signal >= 2021-01-01): 108 trades, avg +0.463R. OOS shorts:
  41, avg +0.005R (25 SL, 12 timeout, only 4 TP). OOS shorts with
  TP <= 0: 7 (ETH 4, SOL 3), avg +0.055R via timeouts. OOS shorts
  needing >50% drop: 10, avg -0.137R.

## Plain read

The "fixed 3R" label is misleading for high-ATR weekly crypto shorts:
the target often cannot be hit, so those trades are really
stop-or-timeout trades. This does not invalidate the backtest — the
same logic produced the OOS numbers, and TP<=0 trades were roughly
flat (+0.055R OOS) — but the user should approve the paper tracker
knowing this. Options, user's call:

1. Start as-is (exactly comparable to the backtest; recommended for a
   clean paper test).
2. Start as-is plus shadow-log a variant that skips shorts whose TP
   needs a >50% drop, without changing the main tracker. The variant
   has no OOS stats of its own until it is backtested; do not quote
   the main candidate's numbers for it.
3. Do not start.

Timing note: the tracker is a deterministic replay from 2026-12-11,
so a later yes does not lose the first eligible signals (D1/W1 bars
dated 2026-12-11); they are recorded at their actual next-open prices
whenever the first run happens. There is no deadline pressure.
