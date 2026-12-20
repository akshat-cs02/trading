# First eligible signals preview — bars dated 2026-12-11 (computed 2026-12-12)

PREVIEW ONLY. The paper tracker has NOT been started or scheduled and no
position has been taken or recorded; this is a read-only computation so the
start decision is informed. Tracker state files are untouched.

## Method / data check

- 2026-12-11 D1 bars fetched in memory only, same routes as the tracker's
  refresh: forex + XAUUSD spot from ForexSB/Dukascopy M30 aggregated to UTC
  D1 (44 M30 bars on the Friday bar for each of the 6 symbols); crypto from
  Binance public klines (data-api.binance.vision) because the 2026-12-11
  daily archive zip was not yet published (HTTP 404) at check time
  2026-12-12 ~01:15 UTC.
- Overlap validation exact: aggregated 2026-12-07..10 D1 bars reproduced
  stored OHLC exactly for all 6 forex/gold symbols; Binance 2026-12-10 bar
  reproduced stored OHLC exactly for BTC/ETH/SOL.
- Signals computed with the tracker's own `donchian_signals` /
  `current_signal_row` (first-cross Donchian-20, cooldown W1 2 / D1 5 per
  direction, ATR14 from engine). W1 bar dated 2026-12-11 derived by the
  tracker's W-FRI aggregation once the Friday D1 bar landed.
- Indicative stop/TP are at the signal-bar close; actual levels use the
  actual entry open (stop = entry -/+ 1.5xATR14, W1 TP = entry +/- 4.5xATR14).

## Result: exactly one eligible signal fired

| Symbol | Strategy | Bar | Close | Channel low/high | Signal | Indicative stop | Indicative TP |
|---|---|---|---|---|---|---|---|
| AUDUSD | donchian20_w1_fixed_3r | W1 2026-12-11 | 0.65219 | low 0.65536 | **SHORT** | 0.66983 | 0.59928 |

- AUDUSD weekly close 0.65219 first-crossed below the prior-20-week low
  0.65536 (-0.49% beyond). ATR14 0.01176 (1.80% of price), so the 3R target
  is about -8.1% away — reachable, unlike the crypto weekly shorts flagged
  on 11 Dec (SOL TP below zero). If the tracker is started as-is, entry is
  the next weekly bar open (Monday 2026-12-14 forex open), 0.5% risk on
  10,000 paper capital. The deterministic replay from 2026-12-11 catches
  this signal even if approval comes after Monday, at that same Monday open.
- No D1 (atr_trail) signal fired on 2026-12-11 for any of the 9 symbols.
- No other W1 signal fired. Near misses / already-beyond (no first cross,
  so no signal): USDCAD W1 close 1.43785 vs channel high 1.43843 (only
  +0.04% to a long breakout — next weekly close above fires it); EURUSD W1
  close 1.07825 already below channel low 1.07897 without a first cross;
  GBPUSD W1 close 1.29148 below channel low 1.29184, short already fired
  pre-start on 2026-12-04 (cooldown/first-cross rules block a repeat).
- USDJPY D1 long watch from 10 Dec (+0.07% away) did not fire: 11 Dec high
  161.707, close 161.357, channel high now 161.741 (+0.24% away).
- XAUUSD spot W1 close 3730.255, no signal (+25.9% to long breakout,
  8.1% above channel low). BTC 46,962.88 / ETH 1,449.66 / SOL 57.33 weekly
  closes, no new signal (their shorts fired pre-start, not taken).

## Caveats

Selection inflation stands (top candidates from 182 screened configs,
median OOS -0.091R); forex-only OOS for these candidates was ~0/negative
and shorts drag, so this AUDUSD short is a paper-test data point, not a
prediction or a recommendation. Demo/paper only, no real money. Starting
or scheduling the tracker still needs the user's explicit yes.
