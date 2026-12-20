# Intraday micro paper-shadow — London opening-range breakout

**Demo/paper only. No real money. Nothing proven, no profit guaranteed.**

Set up 2026-12-13 under the user's autonomous-work authorization
("apne se karte raho saara kaam, mujhse mat pucha karo") and his intraday
frame: $100 capital, 0.01 lot, ~1 intraday trade/day, result in $/week.
This is the forward paper test the micro100 report named as the next step
("Paper par pehle 30–50 trades dekhna hi sahi next step hai") for the best
credible intraday config. It runs beside — and never modifies — the
W1/D1 paper tracker and the ML meta-shadow.

## Rules (pre-registered, do not tweak mid-run)

Exact replica of Track B config `or_london_m15_fix30_rr3`,
`combined_first1_liq` (`../micro100/trackB_backtest/TRACKB.md`):

- Symbols: EURUSD, USDJPY, GBPUSD, AUDUSD, USDCAD, XAUUSD **spot only**,
  M15. Long and short.
- Opening range 07:00–08:00 UTC. Signal: first M15 close beyond
  range high/low ± 0.05×ATR14 (ewm α=1/14), signal window 08:00–16:00 UTC,
  first signal per day per direction per symbol.
- Entry at next M15 bar open. Stop-loss 30 pips forex / $3 gold,
  take-profit 3R (RR 1:3, target always ≥ stop). Both-hit intrabar =
  SL first; gap through SL/TP fills at bar open. Forced exit at close of
  last bar starting before 21:00 UTC same day — flat overnight.
- Combined: **first signal chronologically each day** across the 6 symbols
  (max 1 trade/day); simultaneous signals tie-broken by liquidity
  EUR>GBP>JPY>AUD>CAD>gold.
- Paper capital **$100**, fixed **0.01 lot**. $ P&L: EUR/GBP/AUD $0.10/pip,
  USDJPY/USDCAD converted at exit price, gold $1 per $1 move.
- Charges/swap NOT calculated (user rule for small accounts) — gross P&L,
  real fills would be worse. Ruin stop: realized equity < $20 ⇒ no new
  trades (same as backtest).
- **Fresh start Mon 2026-12-14:** only entry dates ≥ 2026-12-14 count.
  Deterministic replay over canonical M15 + own refresh bars in `data/`;
  rerunning with unchanged data rewrites identical outputs.

## Backtest context (why this config, plainly)

Track B OOS 2021→2026-12-10: +$1.10/week average ($0.22/day), win 43.9%,
29.3% of weeks ≥ +$5, worst week −$15, max drawdown $91 on $100 start,
2026 negative so far. IS 2019–20 +$1.03/week. This is the best credible
intraday config found — and it is still ~1/5 of the $5–6/week target,
selection-biased from 240 configs, gross of spread. The paper run exists
to see whether even this survives forward data.

## Running

```bash
python3 intraday_shadow.py --refresh   # fetch complete M15 days, then update
python3 intraday_shadow.py             # update from data on disk
python3 intraday_shadow.py --verify    # reproduce Track B OOS numbers
```

- `--refresh` fetches complete M15 days (date < today UTC) for the 6
  symbols from ForexSB/Dukascopy (same route as the paper tracker);
  overlap bars must reproduce existing OHLC exactly or nothing is
  written; HTTP 429 aborts with no writes. Canonical data is never
  modified.
- `--verify` checked 2026-12-13: OOS trades=1543, pnl=+$340.84,
  win=43.88%, final=$440.84 — exact match with Track B.
- Outputs: `state.json` (equity, trades, win%), `trades.csv`.
- Chained into the existing `paper-tracker-daily` cron (07:55 IST):
  each morning it records the previous day's intraday paper trade.
  Report to the user only on a new closed trade (with $ P&L and equity)
  or a refresh failure; no routine messages.
- Judge after 30–50 closed trades on expectancy and $/week. If
  expectancy is ≤ 0 after 50 trades, say so plainly and stop presenting
  it as a candidate.
