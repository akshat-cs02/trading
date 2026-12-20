# Phase 3 Track 3 — Pre-registration (written BEFORE any Track-3 computation)

Created: 2026-12-13 (file creation time is the timestamp of record; IST morning).
Status at writing: RESEARCH_REPORT.md, PHASE2_REPORT.md, INDICATORS.md read;
inputs copied to `inputs/`; NO Track-3 diagnosis or filter numbers computed yet.
This file will not be edited after results are seen. Any necessary change will
be logged as a separate amendment file, not an edit here.

Demo/paper research only. No profit guarantee. RR >= 1:1, long+short.
Charges NOT calculated (user instruction): all R figures in Track 3 are
**gross R** (engine `r_gross`), so they will sit slightly above the
RESEARCH_REPORT net-of-cost figures. Paper tracker is read-only, untouched.
XAUUSD spot only.

## Candidates (fixed, from RESEARCH_REPORT top-3 balanced)

1. `donchian20_w1 fixed_3r`
2. `donchian20_d1 atr_trail`
3. `donchian20_d1 fixed_3r`

Engine logic reused by copy (`inputs/engine_copy.py`); shared files unmodified.
Data snapshot copied into `inputs/` at start (parallel track may refresh the
shared data; Track 3 runs only on its snapshot).

## Fixed method (applies to diagnosis and filters)

- IS = entry_time < 2021-01-01; OOS = entry_time >= 2021-01-01.
- Walk-forward folds by entry year: 2000-04 / 2005-09 / 2010-14 / 2015-18 /
  2019-22 / 2023-26 (same as research grid).
- Portfolio: fresh 10,000, risk 0.5% of realized equity per trade, max 5
  concurrent, one position per symbol, 5% open-risk cap, month-end MTM at D1
  close, flat month = not positive. Windows: IS 2015-01..2020-12 (72 mo),
  OOS 2021-01..2026-11 (71 mo). (1% risk reported in CSVs only, secondary.)
- Asset classes: forex = EURUSD USDJPY GBPUSD AUDUSD USDCAD; gold = XAUUSD;
  crypto = BTC ETH SOL.
- Filters are applied at **signal level** and the config is fully
  re-simulated (a filtered-out signal frees the symbol for later signals).
  "Trades removed" = base trade count minus filtered trade count (net).
- All filter/regime inputs use only data knowable at the signal bar close
  (entry is next bar open). W1 bars are Friday-stamped (W-FRI, label right):
  a W1 bar stamped on or before the signal date is closed by signal close.

## Diagnosis regime definitions (descriptive, fixed in advance)

- Trend strength at signal: signed distance
  `dir * (D1_close - SMA200_D1) / ATR14_D1`, using the last D1 bar stamped
  on/before the signal date. Buckets: `counter` (< 0), `aligned_weak`
  (0 to 2), `aligned_strong` (> 2).
- Volatility at signal: percentile rank of D1 ATR14/close within its trailing
  252 D1 bars ending at that same D1 bar,
  `pct = 100 * mean(trailing252 <= current)`. Buckets: `low` (< 33),
  `mid` (33-67), `high` (> 67). Fewer than 252 D1 bars = `unknown`.
- Existing engine `regime_trend` / `regime_vol` labels are cross-checked in
  CSVs but the two definitions above are the primary diagnosis splits.

## Pre-registered filters (exactly 4; no others, no threshold variants)

### F1 HTF_ALIGN — weekly trend alignment (D1 candidates only)
- Rule: D1 long only if last closed W1 close > SMA20 of W1 closes (incl.
  that bar); D1 short only if last closed W1 close < SMA20. Equality or
  fewer than 20 W1 bars = no trade. Not applied to the W1 candidate
  (weekly alignment is near-tautological there).
- Hypothesis: D1 breakouts against the weekly trend are counter-trend noise,
  especially in ranging forex, and drag expectancy; alignment removes them.
- Known counter-evidence: the post-hoc D1-200DMA `trend_aligned_only`
  portfolio filter in RESEARCH_REPORT showed no consistent IS+OOS gain.
  F1 tests the slower weekly version once, at this exact definition.

### F2 ATR_PCT_BAND — volatility percentile band 20-80 (all 3 candidates)
- Rule: keep signal only if the D1 ATR-percentile defined above is in
  [20, 80]. Fewer than 252 D1 bars = no trade.
- Hypothesis: high-volatility entries carry ~0/negative expectancy
  (RESEARCH_REPORT regime table: high_vol ≈ 0 to negative IS and OOS) and
  the quietest entries are dead-range breakouts; the middle band carries
  the trend expectancy.
- Known counter-evidence: post-hoc `skip_high_vol` did not reliably improve
  portfolios (it also skips big trend continuations).

### F3 CHANNEL_WIDTH_MIN — Donchian channel width >= 4.0 x ATR (all 3)
- Rule: width = (max high - min low) of the prior 20 signal-TF bars
  (excluding the signal bar, i.e. the channel being broken), divided by
  ATR14 at the signal bar. Keep only if width >= 4.0.
- Hypothesis: a breakout from a channel already wide relative to current
  ATR is an established-structure displacement; a breakout from a narrow
  channel is within noise (1.5xATR stop is a large fraction of the channel).
- Known counter-evidence: INDICATORS.md Idea 1 found compressed-volatility
  D1 breaks better than expanded (mid-tercile best OOS, ex-gold ≈ 0) —
  which points the other way. F3 is therefore a genuine two-sided test:
  if it fails, it is killed; the sign will NOT be flipped after seeing
  results (a flipped version would be a new hypothesis needing fresh data).

### F4 ER20_MIN — trend efficiency >= 0.30 (all 3 candidates)
- Rule: Kaufman efficiency on the signal TF,
  `ER = |close[i] - close[i-20]| / sum_{j=i-19..i} |close[j] - close[j-1]|`.
  Keep only if ER >= 0.30.
- Hypothesis: directional efficiency marks persistent trend; choppy
  (low-ER) breakouts whipsaw. Note a Donchian breakout already implies some
  efficiency, so F4 may remove few trades — that itself is a result.

Forex-only exclusion is diagnosis, NOT a filter test, and is not in this list.

## Verdict rule (fixed in advance)

A filter is **KEEP-for-paper-watch** only if ALL of the following hold;
otherwise it is **KILLED** (not adopted, not retuned, no extra variants):

(a) OOS expectancy improves by >= +0.03R vs base in at least 2 applicable
    candidates, and no applicable candidate's OOS expectancy worsens by
    more than 0.02R.
(b) IS expectancy is not worse than base by more than 0.02R in any
    applicable candidate.
(c) OOS portfolio (0.5%, all 9 symbols): positive-month share drops by no
    more than 2.8pp (2 of 71 months) and worst month is not worse by more
    than 1.0pp, in any applicable candidate.
(d) OOS trades retained >= 50% of base in every applicable candidate.

Secondary interpretation, also fixed now: if a kept filter's forex-only OOS
expectancy is still <= 0, it does not solve the forex problem even if kept.

Even a KEEP is paper-watch only, never "proven": these hypotheses were
informed by aggregate findings from the same IS/OOS periods
(RESEARCH_REPORT / INDICATORS.md), so pre-registration here prevents
further fishing but does not make OOS untouched data.
