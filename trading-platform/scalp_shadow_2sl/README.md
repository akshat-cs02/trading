# M5 scalping paper-shadow — all entries + user's 2-SL day-stop

**Demo/paper only. No real money. Nothing proven, no profit guaranteed.**

Set up 2026-12-14 under the user's autonomous-work authorization, after
his same-day rule ("din me jitni entries milein saari lo, lekin 2
stop-loss hit ho jayein to us din ke baad ek bhi trade nahi") was
backtested in `../multi_entry/MULTI_ENTRY_REPORT.md`. That rule ruined
the London-breakout, ICT and mix configs, but on M5 scalping it was the
only improvement found: win 60.9%, avg +3.71%/month, $100 → $192
(2025–Nov 2026, raw), ~5.4 trades/day. This shadow forward-tests
exactly that variant. It never modifies the W1/D1 paper tracker, the ML
meta-shadow, or the RR3/RR1 intraday shadows.

## Rules (pre-registered 2026-12-14, do not tweak mid-run)

- Symbols: EURUSD, USDJPY, GBPUSD, AUDUSD, USDCAD, XAUUSD **spot only**,
  M5. Long and short.
- Entry: EMA9 retest in full 9>50>200 alignment (long) / 9<50<200
  (short), signal window 07:00–20:30 UTC, min 18 bars between signals
  per symbol, entry at next M5 bar open. Initial stop beyond EMA9
  (0.25×ATR14); trailing stop activates at +0.5R and trails 0.5R behind
  the peak. Forced exit at close of last bar starting before 21:00 UTC
  same day — flat overnight.
- **User rule:** take every entry; once **2 initial stop-losses** have
  hit that day, no new entries that day. Open trades close normally.
  Trailing-stop exits do not count as stop-losses.
- One position per symbol, max 5 concurrent, margin check 1:100 approx
  (open margin ≤ realized equity). Ruin stop: equity < $20 ⇒ no new
  trades.
- Paper capital **$100**, **lot scales with equity** (user rule
  2026-12-14): lot = max(0.01, floor(equity/100) × 0.01).
- Charges/swap NOT calculated (user rule) — raw P&L, $1 = $1.
- **Fresh start Tue 2026-12-15** (first full day after setup; nothing
  counted retroactively): only entry dates ≥ 2026-12-15 count.
  Deterministic replay over ForexSB M5 base + 2026-12-13 refresh + own
  refresh bars in `./data/`.

## Backtest context (verified 2026-12-14, `--verify`)

Reproduces multi_entry variant c_2sl exactly: 2025-01–2026-11,
**2,691 trades, win 60.8%, $100 → $191.56, 496 trigger days**
(report rounds to 60.9% / $192). Caveats from the report: OOS is only
23 months (M5 data starts 2024), 2026 supplied most of the profit,
worst month −18.7%, max drawdown −43.5%, numbers selection-inflated
(≥2,331 configs tried). The 2-SL rule here is really a daily circuit
breaker (~5.4 trades/day vs ~27 uncapped), not magic.

## Running

```bash
python3 scalp_shadow_2sl.py --refresh  # fetch complete M5 days, update
python3 scalp_shadow_2sl.py            # update from data on disk
python3 scalp_shadow_2sl.py --verify   # reproduce backtest numbers
```

- Outputs: `state.json` (equity, trades, win%, trigger days),
  `trades.csv`.
- Chained into the existing `paper-tracker-daily` cron (~07:55 IST) as
  the fifth step. Report to the user only when new scalp trades closed
  since the last run (that day's count, $ P&L, equity, running win%)
  or on failure; no routine messages.
- Judge after 100+ closed trades (~1 month at ~5/day) on expectancy,
  $/week and win rate. If expectancy ≤ 0 after 100 trades, say so
  plainly and stop presenting it as a candidate.
