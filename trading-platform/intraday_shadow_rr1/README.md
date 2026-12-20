# Intraday micro paper-shadow RR1 — London opening-range breakout, TP 1:1

**Demo/paper only. No real money. Nothing proven, no profit guaranteed.**

Set up 2026-12-14 under the user's autonomous-work authorization and his
same-day delegation ("stop-loss, target, pair — sab tera; mujhe achha win
rate aur achha return chahiye"). The freestyle deep research
(`../freestyle/FREESTYLE_REPORT.md`) recommended London ORB RR1 as the
win-rate/return sweet spot, while the existing intraday paper-shadow
(`../intraday_shadow/`) runs RR3. This shadow runs **the exact same
entries** with TP 1R instead of 3R, so forward data settles win-rate vs
return on identical trades. It never modifies the RR3 shadow, the W1/D1
paper tracker, or the ML meta-shadow.

## Rules (pre-registered 2026-12-14, do not tweak mid-run)

Identical to `../intraday_shadow/README.md` except exit and sizing:

- Symbols: EURUSD, USDJPY, GBPUSD, AUDUSD, USDCAD, XAUUSD **spot only**,
  M15. Long and short.
- Opening range 07:00–08:00 UTC (12:30–13:30 IST). Signal: first M15
  close beyond range high/low ± 0.05×ATR14, signal window 08:00–16:00
  UTC, first signal per day per direction per symbol.
- Entry at next M15 bar open. Stop-loss 30 pips forex / $3 gold,
  **take-profit 1R (RR 1:1)**. Both-hit intrabar = SL first; gap through
  SL/TP fills at bar open. Forced exit at close of last bar starting
  before 21:00 UTC same day — flat overnight.
- Combined: first signal chronologically each day across the 6 symbols
  (max 1 trade/day); tie-break EUR>GBP>JPY>AUD>CAD>gold.
- Paper capital **$100**, **lot scales with equity** (user rule
  2026-12-14): lot = max(0.01, floor(equity/100) × 0.01) — $100→0.01,
  $200→0.02, $1000→0.10. $ P&L at 0.01 lot: EUR/GBP/AUD $0.10/pip,
  USDJPY/USDCAD converted at exit price, gold $1 per $1 move; scaled by
  lot factor.
- Charges/swap NOT calculated (user rule) — raw P&L. Ruin stop: realized
  equity < $20 ⇒ no new trades (same as RR3 shadow).
- **Fresh start Mon 2026-12-14** (same day as RR3 shadow, pre-registered
  before that day's outcome was recorded): only entry dates ≥ 2026-12-14
  count. Deterministic replay over canonical M15 + the RR3 shadow's
  refresh bars in `../intraday_shadow/data/`; rerunning with unchanged
  data rewrites identical outputs. No own refresh — run after the RR3
  shadow's `--refresh` so both see identical data.

## Backtest context (verified 2026-12-14, `--verify`)

Same entries as RR3 shadow, OOS 2021-01-01..2026-12-10, scaling lot:
**1,543 trades, win 51.85%, $100 → $254.73**, avg month +1.76%, 58.3%
months positive, worst month −27.3% (Mar 2026), max drawdown −46.2%.
2026 so far negative (−$22.14 at 0.01 lot). Freestyle's RR1 (slightly
different entry rule: no ATR buffer, signal window to 12:00 UTC)
reported win 51.72%, final $206.42 — same ballpark. RR3 on these entries:
win 43.88%, +$340.84 at fixed 0.01 lot. Selection-inflated numbers
(≥2,331 configs tried); forward return may be lower. The paper run
exists to see which exit survives forward data.

## Running

```bash
python3 intraday_shadow_rr1.py           # update (after RR3 --refresh)
python3 intraday_shadow_rr1.py --verify  # reproduce OOS numbers above
```

- Outputs: `state.json` (equity, trades, win%), `trades.csv` (incl. lot).
- Chained into the existing `paper-tracker-daily` cron (07:55 IST) as
  the fourth step, after the RR3 intraday shadow refresh. Report to the
  user only on a new closed trade (with $ P&L, lot, equity, and the RR3
  comparison when both closed the same entry) or a failure; no routine
  messages.
- Judge after 30–50 closed trades on expectancy, $/week, win rate vs the
  RR3 shadow on the same entries. If expectancy ≤ 0 after 50 trades, say
  so plainly and stop presenting it as a candidate.
