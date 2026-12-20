# Paper-trading tracker — donchian20 W1 fixed_3r + D1 atr_trail

**Demo/paper only. No real money, no live run, no cron/schedule.**
Setup 2026-12-11 per `../RESEARCH_REPORT.md` "Suggested demo/paper next
step" and `../PHASE2_TONIGHT.md` track 4. Nothing here is proven and no
profit is guaranteed (caveats at the bottom — read them before quoting
any number).

## Rules (pre-registered, do not tweak mid-run)

- Symbols: EURUSD, USDJPY, GBPUSD, AUDUSD, USDCAD, XAUUSD (**spot only,
  never GC=F**), BTC, ETH, SOL.
- Strategies, exactly as coded in `../research/engine.py`:
  - `donchian20_w1_fixed_3r` — W1 close first-crosses the prior-20-bar
    high (long) / low (short); previous close not already beyond the
    prior channel; cooldown 2 W1 bars per direction. Stop
    1.5×ATR14(signal bar) from entry, take-profit 3R, max hold 52 W1
    bars (timeout at close).
  - `donchian20_d1_atr_trail` — same signal on D1, cooldown 5 D1 bars.
    Initial stop 1.5×ATR14, then trail 2.5×ATR14(signal) behind the
    extreme, updated at bar close, effective next bar; no fixed TP;
    max hold 90 D1 bars.
  - Long and short as coded. RR ≥ 1 always (3R fixed / uncapped trail;
    never small target + big stop).
- Entry at the next bar open after the signal bar (W1: open of the
  first D1 bar after the signal Friday, which is the next W1 bar's
  open). Stop/TP are set from the actual entry open.
- Shared paper capital **10,000**, **0.5% risk per trade** of realized
  equity at entry, **max 5 concurrent** positions, **one position per
  symbol across both strategies**, 5% open-risk exposure cap (never
  binds at 0.5%×5, kept for parity with the backtest portfolio).
- **Tie-break:** entries on the same date are processed W1 strategy
  first, then D1, then symbol A–Z. Entries happen at the open before
  that date's exits, so a position exiting intraday still blocks a
  same-symbol entry at that open. Blocked signals are logged in
  `signals_log.csv` (`skipped_symbol_busy` / `skipped_max_concurrent`)
  and are not retried.
- **Fresh start 2026-12-11:** only signals on bars dated ≥ 2026-12-11
  are eligible. Backtest positions and timeout closes at data end
  (W1 2026-12-04, D1 2026-12-09 canonical) are **not** inherited; the
  tracker starts flat with 10,000. Pre-start signals still count for
  the cooldown, as the engine dedupes them. Signals on the last closed
  bar before the start (see `CURRENT_SIGNALS.md`) are context only.
- Costs as in `engine.cost_frac`, deducted in R at exit: forex 0.02%
  round-trip (W1/D1), gold +0.01pp (0.03%), crypto 0.20%.
  **Swap/funding is NOT calculated** (user instruction 2026-12-11,
  small accounts) — long holds therefore look better than a real
  account would; do not compare raw paper equity to a broker account.
- Month-end equity is mark-to-market at D1 close (open positions
  valued net of their round-trip cost), same convention as the
  backtest portfolio. Dec-2026 is a partial start month
  (`full_month=false` in `monthly.csv`) and does not count toward the
  kill criteria or the judging window.

### Operational deviations from the backtest engine (stated, conservative)

- W1 positions are monitored on D1 bars for stop/TP touches (the
  engine checked W1 bars and resolved ambiguous bars on the D1 path).
  A D1 bar touching both stop and TP exits at the stop (SL-first; the
  tracker keeps no lower-timeframe data). Gaps fill at the D1 open.
  D1 atr_trail management is bar-for-bar as in the engine.
- W1 bars after the canonical tail are derived from merged D1 by the
  W-FRI aggregation that reproduces canonical W1 exactly over the
  last 52 weeks for all 9 symbols (checked 2026-12-11); a week is used
  only once its Friday D1 bar is present (complete bars only).
- Manual runs record entries/exits after the bar completes, at the
  actual open/stop/TP prices. No price is chosen with hindsight, but
  this is still paper accounting, not executable fills.

## Kill criteria (pre-registered, checked every run)

Stop the paper run and report if either fires (`state.json` →
`kill_criteria`, also printed):

1. **3 consecutive full calendar months** each with return below the
   OOS 10th-percentile month: **−2.0874%**.
2. **Expectancy < 0** (mean `r_net` of closed trades) **after ≥30
   closed trades**.

Derivation of −2.0874%: no combined monthly file for this exact pair
exists in `../research/results/` (the ensemble files there are
d1 swing_trail + w1 fixed_3r), and the per-strategy monthly files are
1% risk, not the tracker's 0.5%. The combined series was therefore
reconstructed from `trades_donchian20_w1__fixed_3r.csv` +
`trades_donchian20_d1__atr_trail.csv` with `engine.portfolio`
accounting (shared 10,000 fresh 2021-01-01, entries 2021-01..2026-11,
71 months, max 5 concurrent, one per symbol, month-end MTM) at 0.5%
risk with the tracker's entry tie-break above. Result: 411 taken
trades, final 12,758, 52.1% positive months, median month +0.06%,
worst month −3.27%, **10th-percentile month −2.0874%**. Reproduce with
`python3 derive_kill_threshold.py` (writes
`combined_oos_monthly_reconstructed.csv`). Context, single-strategy
1%-risk monthly files: w1 fixed_3r q10 −2.11%, d1 atr_trail q10
−3.70%. Entry-order sensitivity of the combined q10 is small
(−2.09% to −2.11% under alternative tie orders) even though final
equity is order-sensitive, as the research report warns.

## Judging

Run **≥6 full months** (first full month Jan-2027) and judge on
**positive-month share + worst month** against the OOS distribution
above, plus expectancy and drawdown — **not win rate** (trend configs
win ~38–44% OOS with a median trade around −0.5R to −1.0R; profits are
tail events). The month-end-positive objective (10,000 → ≥10,001) is
the user's yardstick, never a guarantee: even the best candidates
failed ~40%+ of OOS months.

## How to run (manual only)

```bash
cd ~/workspace/trading-platform/paper_tracker
python3 paper_tracker.py --refresh   # fetch new complete D1 bars, then update
python3 paper_tracker.py             # update from data already on disk
python3 paper_tracker.py --dry-run   # compute + print, write nothing
python3 paper_tracker.py --verify    # cross-check signal math vs engine
```

- `--refresh` fetches complete D1 bars (dates < today UTC) into
  `data/{SYM}_D1_paper_refresh.csv`: forex + XAUUSD spot from
  ForexSB/Dukascopy M30 aggregated to UTC D1 (overlap days must
  reproduce existing OHLC exactly or the refresh aborts), crypto from
  Binance public archive daily klines. Existing own bars are never
  revised; HTTP 429 aborts with no writes. See `data/SOURCE_NOTES.md`.
  Canonical data, `../platform/` and `../research/results/` are never
  modified.
- The tracker is a deterministic replay from 2026-12-11 over all
  available data: rerunning with unchanged data rewrites
  byte-identical outputs (no run timestamps stored).
- Outputs: `state.json` (capital/positions/pending/kill status),
  `trades.csv` (closed + open), `monthly.csv`, `signals_log.csv`,
  `CURRENT_SIGNALS.md` (last-bar channel/ATR/signal state per
  symbol × strategy).
- Suggested cadence if the user approves running it: once after each
  week closes (W1 signal check) and optionally daily for D1; log a
  platform replay screenshot at each signal, as the research report
  suggests. **No schedule is set up** — starting/scheduling needs the
  user's explicit yes.

## Data cutoff at setup

Canonical D1 ends 2026-12-09 and W1 2026-12-04 for all 9 symbols.
Refresh at setup (2026-12-11) added the complete **2026-12-10 D1 bar
for all 9 symbols** into `data/` (sources + validation in
`data/SOURCE_NOTES.md`), so the tracker cutoff is **D1 2026-12-10,
W1 2026-12-04** (the week labelled 2026-12-11 was incomplete at
setup). First eligible signals: D1 bar 2026-12-11 and W1 bar
2026-12-11, entries at the following opens.

## Caveats

- **Selection inflation:** these are the most balanced candidates from
  182 screened configs on top of ~8,000 prior config-symbol tests;
  their OOS numbers (w1 fixed_3r OOS exp +0.463R, 59.2% positive
  months at 1%; d1 atr_trail +0.088R, 52.1%) are inflated by
  selection. Median config OOS expectancy was −0.091R; only 22% of
  configs were OOS-positive.
- The money in backtests is mostly crypto+gold long beta; forex-only
  OOS expectancy for both candidates is ≤ +0.07R and usually negative,
  and shorts drag. OOS 2021–26 is one regime sample.
- No swap/funding/borrow, no partial fills, no liquidation modelling;
  month-end drawdown understates intramonth drawdown; W1 samples are
  small (~10–19 OOS trades/symbol).
- Paper fills at bar opens/stops are accounting conventions, not
  executable prices, especially around gaps and in crypto.
- **No profit guarantee.** Anyone promising ≥10,001 every month on
  10,000 from these markets is selling something (research report).
  Demo/paper only until the ≥6-month judging window and kill criteria
  say otherwise — and even then, real money is a separate user decision.
