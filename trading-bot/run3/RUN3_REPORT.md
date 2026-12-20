# Backtest Run 3 — 22 Nov 2026 (Sunday, market closed)

Out-of-sample test of the v3 rule on data it was never selected on: **2022–2023**.

## Data — the 2022 problem, solved and verified live
- Old-format FO Bhavcopy (`archives.nseindia.com/content/historical/DERIVATIVES/YYYY/MON/foDDMONYYYYbhav.csv.zip`)
  downloads fine for **2022 and 2023** (checked 03-Jan-2022, 30-Dec-2022, 02-Jan-2023, 01-Jun-2023 — all HTTP 200).
  Run 2's report only claimed 2022; 2023 works on the same pattern, so Run 3 covers both years.
- It has **no underlying-price column**. Spot now comes from the official daily index file
  `archives.nseindia.com/content/indices/ind_close_all_DDMMYYYY.csv`, field `Nifty 50` / `Closing Index Value`
  (checked: 03-Jan-2022 -> 17625.7, exact). Futures close was rejected as the spot proxy:
  03-Jan-2022 futures closed 17677.95, ~52 pts premium — that would shift the ATM strike by a full step.
- Coverage: **493 trading days, 03-Jan-2022 → 29-Dec-2023** (248 in 2022, 245 in 2023).
  The 26 missing weekdays are all genuine NSE holidays (26-Jan, 01-Mar, 18-Mar, 14/15-Apr, 03-May, 09-Aug,
  15-Aug, 31-Aug, 05-Oct, 26-Oct, 08-Nov 2022; 26-Jan, 07-Mar, 30-Mar, 04/07/14-Apr, 01-May, 29-Jun, 15-Aug,
  19-Sep, 02-Oct, 24-Oct, 14/27-Nov, 25-Dec 2023).
- Method identical to Run 2 (same feature names, same predict_v1/v2/v3 functions imported unchanged,
  Day T close OI -> Day T+1, no lookahead), so numbers are directly comparable.
- Code: `run3/run3_build_features.py` (threaded fetch, 6 workers). Features: `features_run3.csv`.
  Sample Jan-2022 run (`features_run3_sample_jan2022.csv`) verified first before the full pull.

## Two bugs caught while building (both fixed before the full run)
1. **Expiry string-sort bug (would have corrupted the whole run):** old-format expiries are `'06-Jan-2022'`.
   Plain `sorted()` picks `'03-Feb-2022'` over `'27-Jan-2022'`, so the "nearest expiry" was usually next month's
   chain. Fixed by parsing to dates and taking the min. Proof: after the fix, 10-Jan-2022 support/resistance
   went from the nonsense 16000/19000 to 17500/18500 (spot 18003.3); 27-Jan-2022 to 17000/17400 (spot 17110.15).
   Run 2 is NOT affected — UDiFF expiries are ISO (`2024-01-04`), where string sort is correct.
2. **Futures fields are 0.0 in the features file (known, harmless):** `fut_close`/`fut_oi_chg` match futures rows
   by the *options* expiry, but futures only expire monthly, so weekly-expiry days find no row. No rule
   (v1/v2/v3) uses these fields, so results are unaffected. Fix later by matching the nearest futures expiry
   separately; do not re-run the build just for this.

## Caveat found in the 2022 data (kept as-is for comparability)
On some 2022 days the max-OI strike sits 1500–2000 pts from spot — e.g. 28-Jan-2022: max PE OI at 15100
(OI 29.5 lakh, premium Rs 3.25) and max CE OI at 19000, while spot was 17101.95. That is real data, not a
parsing error (verified directly in the file): far-OTM strikes carried big OI in early 2022. The
support/resistance definition is the same one Run 1/Run 2 used, so it was left unchanged — but it means
the v3 `band >= 800` filter fires trivially on such days, because the band is wide for the wrong reason.
Same caution applies to BANKNIFTY on Monday (band 63000–66000).

## Results — 2022-2023, 492 evaluated days

| Version | Signals | Accuracy | CALL acc | PUT acc |
|---|---|---|---|---|
| v1 (total OI + PCR) | 250 | 48.4% | 51.7% (118) | 45.5% (132) |
| v2 (near-spot writing) | 243 | 50.2% | 51.4% (148) | 48.4% (95) |
| v3 (confluence + band>=800, CALL only) | 19 | 57.9% | 57.9% (19) | — |
| v3 + PCR>1 | 5 | 40.0% | 40.0% (5) | — |

## Imaandaar nateeja — v3 is regime-dependent, not a proven edge
- v3 on 2022–2023: **57.9% on only 19 signals** (11 wins). Better than Jan 2024–May 2025 (29.5%, 44 signals),
  worse than Jun 2025–Nov 2026 (61.1%, 36 signals). Three periods, three different answers: **29.5 / 57.9 / 61.1**.
- v3 combined across all ~1200 days (Run 1 + Run 2 + Run 3): **69 wins / 140 signals = 49.3%** — coin toss.
  (Run 1: 23/41, Run 2: 35/80, Run 3: 11/19.)
- v3+PCR>1 on 2022–2023 is meaningless: 5 signals, 40.0%.
- v1/v2 on 2022–2023 look "better" than on 2024–2026 (48.4% / 50.2% vs 37.8% / 38.1%) — but 50% is still
  coin toss, not an edge. No EOD rule in any run beats 50% convincingly on out-of-sample data.
- v3 also barely fires in this period: 15 of its 19 signals fall in Jan–May 2022, only 2 in all of 2023.
  A rule that fires ~once a month and is right ~half the time is not a signal base.

## Monday 23 Nov ke liye iska matlab — kuch nahi badla
- Monday stays exactly as planned: **recorder + discipline test first, signal accuracy second.**
  No EOD rule — v1, v2 or v3 — is a proven base for Monday's intraday signals. The live OI reading from 09:15
  is the only thing that can earn trust, one demo day at a time.
- Demo/paper only, koi real paisa nahi. The Monday 09:10 live start is still waiting for the user's yes —
  nothing was scheduled by this run.

## Agle steps (after Monday's live data starts coming in)
1. Walk-forward discipline: any new rule must be built on one period and tested on another it never saw.
   v3 failed exactly this test.
2. PUT ke naye rules, ya PUT ko sirf "CALL mat lo" filter ki tarah — PUT accuracy is below 50% in every run.
3. Strike-wise premium P&L (direction sahi hone pe bhi premium haar sakta hai — abhi bhi pending).
4. Fix the futures-fields matching in `run3_build_features.py` (nearest futures expiry, not options expiry)
   if futures OI is ever used as a feature.
