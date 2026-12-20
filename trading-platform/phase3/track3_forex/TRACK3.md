# Phase 3 Track 3 — Forex-only diagnosis + pre-registered regime filters (2026-12-13)

Demo/paper research only. No profit guarantee, nothing here is proven or a
real-money recommendation. RR >= 1:1, long+short, XAUUSD spot only.
**Charges NOT calculated** (user instruction): every R figure below is
**gross R**, so expectancies sit ~0.01-0.03R above the net-of-cost figures in
RESEARCH_REPORT.md. Paper tracker untouched (read-only). Work was done only
in `phase3/track3_forex/` on a frozen input snapshot (`inputs/`, copied at
start; parallel-track data refresh cannot affect these numbers). Engine logic
reused by copy (`inputs/engine_copy.py`), shared files unmodified.

## Plain verdict

- **Forex is not carrying these candidates; gold+crypto longs are.** OOS
  (2021+), forex is 52-57% of trades but contributes +4.6R of +50.9R total
  (W1 fixed_3r), -15.6R of +72.5R (D1 atr_trail) and -4.5R of +97.7R
  (D1 fixed_3r). Forex-only OOS portfolios at 0.5% risk: 10,170 / 9,166 /
  9,500 from 10,000, with 49.3% / 36.6% / 42.3% positive months and monthly
  DD -10.4% / -19.2% / -20.2%. Gold+crypto-only OOS portfolios: 12,565 /
  15,260 / 16,316, 56.3% / 57.7% / 59.2% positive months, DD -4.1% / -3.3% /
  -4.5%.
- **It is mostly beta/drift, not timing breadth.** OOS buy-and-hold: gold
  +91%, BTC +103%, ETH +128%, SOL +3,840%; forex median symbol -4.5%
  (only USDJPY +54.6% and USDCAD +11.9% up). Strategy longs are ~54% of OOS
  trades but produce essentially all of the total R; shorts are ~0 to
  negative in every candidate. Crucially, forex *longs* also fail OOS on D1
  (-0.056R atr_trail, +0.007R fixed_3r) while gold+crypto longs earn
  +0.52R to +1.42R — the same signal follows through where there is drift
  and whipsaws where there is not.
- **All 4 pre-registered filters are KILLED** under the verdict rule fixed in
  `PREREGISTRATION.md` before any Track-3 computation (file created
  2026-12-13 08:23 UTC, before the snapshot script and all results; not
  edited since, no amendments, no extra variants, no threshold retuning).
  Filters repeatedly help D1 fixed_3r OOS (+0.09R to +0.16R) but hurt the W1
  candidate (-0.07R to -0.21R) and are mixed on D1 atr_trail — that is
  candidate-specific luck, not a robust regime effect. No filter fixes
  forex across candidates.
- Nothing here changes the paper-tracker candidates or their kill criteria.
  If anything, it reinforces: judge the tracker on the pooled book, expect
  forex legs to be ~0, and do not add any of these filters.

## Method (exact)

- Candidates: `donchian20_w1 fixed_3r`, `donchian20_d1 atr_trail`,
  `donchian20_d1 fixed_3r` (RESEARCH_REPORT top-3 balanced), re-simulated
  from the snapshot with the copied engine (signal on closed bar, entry next
  open, 1.5xATR stop, lower-TF intrabar SL/TP resolution, one position per
  symbol, max hold W1 52 / D1 90 bars).
- **Replication check exact**: re-simulated base trades match the copied
  research trade files trade-for-trade — 362 / 1,920 / 1,838 trades, gross
  total R 108.07 / 238.26 / 214.98 identical (`results/replication_check.csv`).
  Only difference vs published numbers: gross vs net R.
- IS = entry < 2021-01-01 (all history from 2000; crypto from listing),
  OOS = entry >= 2021-01-01. Portfolio windows are narrower, as in the
  research grid: IS 2015-01..2020-12 (72 mo), OOS 2021-01..2026-11 (71 mo),
  fresh 10,000, 0.5% risk/trade (1% in CSVs), max 5 concurrent, one per
  symbol, 5% open-risk cap, month-end MTM, flat month = not positive.
  Subset portfolios (forex-only etc.) each start fresh at 10,000 with the
  same rules, so they take trades the pooled book skips on concurrency.
- Regime features use only data knowable at the signal bar close (definitions
  pre-registered): trend strength = direction-signed
  (D1 close - 200DMA)/ATR14 buckets counter <0 / aligned_weak 0-2 /
  aligned_strong >2; volatility = percentile rank of D1 ATR14/close in its
  trailing 252 D1 bars, buckets low <33 / mid 33-67 / high >67.

## Diagnosis 1 — expectancy by asset class and direction (gross R)

| Candidate | Period | All n / exp | Forex n / exp / totalR | Gold n / exp | Crypto n / exp | Long exp (n) | Short exp (n) |
|---|---|---|---|---|---|---|---|
| W1 fixed_3r | IS | 254 / +0.225 | 212 / +0.176 / +37.4 | 31 / +0.291 | 11 / +0.979 | +0.295 (137) | +0.143 (117) |
| W1 fixed_3r | OOS | 108 / +0.471 | 61 / +0.075 / +4.6 | 12 / +1.103 | 35 / +0.946 | +0.753 (67) | +0.012 (41) |
| D1 atr_trail | IS | 1266 / +0.131 | 1006 / +0.077 / +77.9 | 160 / +0.233 | 100 / +0.505 | +0.267 (648) | -0.012 (618) |
| D1 atr_trail | OOS | 654 / +0.111 | 346 / -0.045 / -15.6 | 59 / +0.471 | 249 / +0.242 | +0.224 (353) | -0.022 (301) |
| D1 fixed_3r | IS | 1222 / +0.096 | 959 / +0.039 / +37.7 | 160 / +0.130 | 103 / +0.571 | +0.209 (648) | -0.031 (574) |
| D1 fixed_3r | OOS | 616 / +0.159 | 320 / -0.014 / -4.5 | 59 / +0.524 | 237 / +0.301 | +0.317 (332) | -0.026 (284) |

Direction split inside classes, OOS: gold+crypto long exp +1.424R (W1, n=33)
/ +0.522R (atr_trail, n=171) / +0.620R (fixed_3r, n=168); gold+crypto short
exp -0.047 / -0.008 / -0.015R. Forex long exp +0.101 (n=34) / -0.056 (n=182)
/ +0.007R (n=164); forex short +0.042 / -0.033 / -0.036R. Longs are 51-56% of
forex OOS trades and 56-70% of gold+crypto OOS trades — direction mix differs
somewhat, but the bigger gap is payoff per long trade.

Win-rate vs payoff, OOS: forex win rate 34.4% / 36.7% / 25.6% vs gold+crypto
57.4% / 40.3% / 33.8%. With fixed_3r the average win is capped and similar
(forex +2.10R W1 / +2.83R D1 vs gold+crypto +2.46R / +2.97R), so the forex
shortfall there is follow-through probability, not payoff size. With
atr_trail (uncapped), forex average win is only +1.26R vs gold+crypto
+1.93R — forex trends do not run far enough for the trail to harvest a tail.
Top-5 trades are 15-30% of OOS total R in these candidates (bounded exits),
so this is not a one-trade story; it is breadth: gold/crypto symbol cells are
positive in 12/12 candidate-symbol OOS cells, forex in only 6/15.

## Diagnosis 2 — per-symbol (expR gross; IS / OOS, OOS n in brackets)

| Symbol | W1 fixed_3r | D1 atr_trail | D1 fixed_3r |
|---|---|---|---|
| EURUSD | +0.164 / +0.531 (11) | +0.121 / -0.065 (73) | +0.185 / -0.094 (66) |
| USDJPY | -0.296 / +0.529 (12) | +0.013 / +0.176 (68) | -0.075 / +0.154 (67) |
| GBPUSD | +0.267 / +0.055 (12) | +0.044 / -0.124 (73) | -0.078 / +0.096 (58) |
| AUDUSD | +0.506 / -0.332 (15) | +0.210 / -0.133 (63) | +0.198 / -0.063 (64) |
| USDCAD | +0.215 / -0.300 (11) | +0.003 / -0.078 (69) | -0.034 / -0.157 (65) |
| XAUUSD | +0.291 / +1.103 (12) | +0.233 / +0.471 (59) | +0.130 / +0.524 (59) |
| BTC | +1.000 / +0.854 (9) | +0.526 / +0.249 (84) | +0.396 / +0.097 (76) |
| ETH | +0.954 / +0.777 (13) | +0.536 / +0.289 (79) | +0.808 / +0.182 (85) |
| SOL | — / +1.178 (13) | -0.330 / +0.192 (86) | -0.493 / +0.637 (76) |

USDJPY is the only forex pair positive OOS in all three candidates (the
yen-downtrend leg; buy-hold +54.6% OOS). AUDUSD and USDCAD are negative OOS
in all three. W1 per-symbol OOS n is only 9-15 — those cells are noise-level
individually; the class aggregate is the signal. Full table incl. win%,
totalR, long/short per symbol: `results/per_symbol.csv`.

Forex decay by fold (expR, all forex symbols pooled): D1 atr_trail
+0.243 (2000-04) / +0.059 / +0.110 / +0.008 (2015-18) / -0.131 (2019-22) /
-0.025 (2023-26); D1 fixed_3r +0.087 / +0.187 / +0.063 / -0.118 / -0.215 /
+0.116; W1 fixed_3r +0.213 / +0.192 / +0.281 / +0.137 / +0.314 / **-0.280
(2023-26, n=41)**. So positive forex IS expectancy is mostly pre-2015; the
2015-2020 portfolio window already loses on forex D1 (below). Gold fold exp
rises into 2023-26 (+0.57 to +2.16R across candidates), crypto stays
+0.22 to +1.29R. The OOS gap is a continuation of a decade-long divergence,
not a 2021 regime break.

## Diagnosis 3 — portfolio by asset class (0.5% risk, fresh 10,000)

| Candidate | Subset | IS final / pos-mo / worst / DD | OOS final / pos-mo / worst / DD |
|---|---|---|---|
| W1 fixed_3r | all | 10,463 / 47.2% / -2.2% / -8.2% | 12,200 / 59.2% / -1.9% / -3.7% |
| W1 fixed_3r | forex | 10,047 / 47.2% / -2.0% / -6.5% | 10,170 / 49.3% / -2.9% / -10.4% |
| W1 fixed_3r | gold | 9,799 / 26.4% / -0.9% / -4.4% | 10,706 / 36.6% / -0.8% / -2.4% |
| W1 fixed_3r | crypto | 10,478 / 20.8% / -1.0% / -2.2% | 11,747 / 50.7% / -1.3% / -2.9% |
| W1 fixed_3r | gold+crypto | 10,263 / 30.6% / -0.9% / -4.7% | 12,565 / 56.3% / -1.6% / -4.1% |
| D1 atr_trail | all | 12,606 / 54.2% / -5.0% / -13.5% | 13,992 / 53.5% / -4.3% / -7.1% |
| D1 atr_trail | forex | 9,180 / 43.1% / -4.6% / -19.1% | 9,166 / 36.6% / -3.3% / -19.2% |
| D1 atr_trail | gold | 10,863 / 43.1% / -1.0% / -2.5% | 11,460 / 45.1% / -1.3% / -3.2% |
| D1 atr_trail | crypto | 12,542 / 29.2% / -2.0% / -3.3% | 13,318 / 47.9% / -2.9% / -4.4% |
| D1 atr_trail | gold+crypto | 13,611 / 50.0% / -2.2% / -3.5% | 15,260 / 57.7% / -3.0% / -3.3% |
| D1 fixed_3r | all | 10,480 / 48.6% / -5.1% / -18.9% | 13,259 / 53.5% / -5.1% / -9.9% |
| D1 fixed_3r | forex | 8,223 / 43.1% / -4.6% / -28.0% | 9,500 / 42.3% / -4.3% / -20.2% |
| D1 fixed_3r | gold | 10,289 / 44.4% / -1.3% / -4.8% | 11,738 / 49.3% / -1.8% / -5.7% |
| D1 fixed_3r | crypto | 13,054 / 31.9% / -2.0% / -2.8% | 13,924 / 53.5% / -3.2% / -5.8% |
| D1 fixed_3r | gold+crypto | 13,429 / 50.0% / -2.2% / -4.8% | 16,316 / 59.2% / -3.5% / -4.5% |

Note the positive-month shares for single-class subsets are depressed by
flat months (gold/crypto IS especially: few trades, flat = not positive).
The economically meaningful contrast is final equity + DD: forex-only D1
books lose money in both windows with -19% to -28% monthly DD at only 0.5%
risk, while gold+crypto books gain in both windows with DD <= 4.8%. The
pooled book's month-end profile is the gold+crypto book diluted by forex
noise. No-crypto (forex+gold) OOS finals: 10,787 / 10,892 / 10,692 — gold
alone roughly offsets forex losses; crypto is the main OOS engine.

## Diagnosis 4 — regime splits (entry-known; expR gross)

Trend strength (D1 candidates; W1 is 92-94% aligned_strong by construction —
a weekly breakout is almost always >2 D1-ATRs from the 200DMA, so the bucket
has no discrimination there):

| Candidate / period | Class | counter (share) | aligned_weak | aligned_strong |
|---|---|---|---|---|
| atr_trail IS | forex | -0.083 (34.7%) | +0.216 | +0.145 |
| atr_trail IS | gold+crypto | +0.176 (32.3%) | +0.227 | +0.559 |
| atr_trail OOS | forex | -0.027 (35.8%) | -0.118 | -0.035 |
| atr_trail OOS | gold+crypto | +0.067 (37.0%) | +0.184 | +0.466 |
| fixed_3r IS | forex | -0.226 (30.6%) | +0.340 | +0.110 |
| fixed_3r IS | gold+crypto | -0.044 (28.5%) | +0.294 | +0.554 |
| fixed_3r OOS | forex | **+0.199** (33.4%) | -0.273 | -0.081 |
| fixed_3r OOS | gold+crypto | -0.041 (34.1%) | +0.379 | +0.563 |

Regime *mix* is nearly identical across classes (counter-trend share
33-37% OOS in both). Payoff *within* regime is what differs: aligned_strong
gold+crypto earns +0.47/+0.56R OOS, aligned_strong forex earns
-0.04/-0.08R. And the IS pattern "counter-trend forex trades lose" flips
OOS for fixed_3r (+0.199R, n=107 — the only positive forex D1 bucket OOS).
Any alignment filter fitted on IS therefore removes the wrong forex trades
OOS — exactly what F1 does below.

Volatility (ATR percentile terciles): mix is also similar (high-vol share
OOS: forex 34-36% D1 / 47.5% W1, gold+crypto 28-29% D1 / 31.9% W1).
Within-bucket OOS exp: atr_trail forex low/mid/high = -0.145 / +0.064 /
-0.005R vs gold+crypto +0.560 / +0.282 / -0.125R; fixed_3r forex
-0.105 / -0.169 / **+0.204R** vs gold+crypto +0.402 / +0.476 / +0.038R;
W1 forex +0.205 / -0.004 / +0.047R vs gold+crypto +0.517 / +1.750 /
+0.340R. IS, low-vol was the good bucket everywhere (forex D1 low
+0.121/+0.025R, high -0.018/-0.024R); OOS that ordering survives only in
gold+crypto. There is no volatility bucket in which forex D1 is reliably
positive across both exits and both periods. Full splits incl. engine
regime_trend/regime_vol labels: `results/regime_splits.csv`.

## Diagnosis 5 — beta vs timing, in numbers

- Buy-and-hold, portfolio windows (start close to window-end close):
  IS 2015-2020 gold +59.5%, forex median -5.7% (EURUSD +1.0%, USDJPY -13.9%,
  GBPUSD -12.3%, AUDUSD -5.7%, USDCAD +9.9%); crypto from listing BTC +575%,
  ETH +144%, SOL -54% (listing starts 2017/2020, not 2015 — labelled as such
  in the CSV). OOS 2021-2026-11: gold +91.2%, BTC +103.2%, ETH +128.5%,
  SOL +3,839.5%; forex EURUSD -10.9%, USDJPY +54.6%, GBPUSD -4.5%,
  AUDUSD -14.1%, USDCAD +11.9% (median -4.5%, mean +7.4% only because of
  USDJPY).
- The strategy captures a small, risk-controlled slice of that drift via
  longs (gold+crypto long exp +0.52 to +1.42R OOS) and pays ~0 on shorts —
  consistent with trend-following as a *beta-harvesting with drawdown
  control* device in drifting markets, not with a timing edge that transfers
  to driftless forex. Where drift exists in forex (USDJPY OOS), the same
  signal works (+0.15 to +0.53R); where it does not (AUDUSD, USDCAD, EURUSD
  D1), it does not. That symbol-level pattern is the cleanest evidence.
- Regime mix and direction mix explain little of the class gap (shares
  within a few pp); within-regime, within-direction payoff explains almost
  all of it. A filter that only reweights regimes/directions therefore has
  little to work with in forex — the pre-registered tests confirm this.

## Pre-registered filter results

Rules and verdict criteria: `PREREGISTRATION.md` (written before any
computation; 4 filters exactly, signal-level application + full
re-simulation, gross R). KEEP required ALL of: (a) OOS exp +>=0.03R vs base
in >=2 applicable candidates and none worse by >0.02R; (b) IS exp not worse
by >0.02R anywhere; (c) OOS portfolio positive-month share drop <=2.8pp and
worst month not worse by >1.0pp anywhere; (d) OOS trades retained >=50%.

### F1 HTF_ALIGN (D1 long only if W1 close > 20wMA, short only if <) — KILLED
- atr_trail: IS exp +0.131 -> +0.160R (n 1266->929), OOS +0.111 -> +0.112R
  (654->465, 189 removed); forex OOS exp -0.045 -> **-0.098R**.
- fixed_3r: IS +0.096 -> +0.149R (1222->958), OOS +0.159 -> +0.172R
  (616->459, 157 removed); forex OOS exp -0.014 -> **-0.136R**.
- OOS portfolio 0.5%: pos-mo 53.5% -> 56.3% / 54.9%, worst -4.3% -> -3.7% /
  -5.1% -> -4.9% (passes c), folds all positive both candidates. But (a)
  fails: OOS improvement is +0.001/+0.013R, below the +0.03R bar in both.
  Weekly alignment is an IS effect that does not survive OOS, and it makes
  forex specifically worse (removes the counter-trend forex trades that
  paid OOS, Diagnosis 4). Killed; do not add to the tracker.

### F2 ATR_PCT_BAND (keep D1 ATR percentile 20-80) — KILLED
- W1: IS +0.225 -> +0.590R (254->145) but OOS +0.471 -> +0.316R (108->70,
  delta -0.155R); forex OOS +0.075 -> -0.294R; pos-mo 59.2% -> 53.5%.
- atr_trail: IS +0.131 -> +0.155R, OOS +0.111 -> +0.134R (654->374);
  forex OOS -0.045 -> -0.057R; pos-mo unchanged 53.5%.
- fixed_3r: IS +0.096 -> +0.143R, OOS +0.159 -> +0.252R (616->360);
  forex OOS -0.014 -> +0.046R; pos-mo 53.5% -> 59.2%.
- (a) and (c) fail on the W1 candidate. The huge W1 IS gain flipping to an
  OOS loss is the classic regime-luck signature. Killed.

### F3 CHANNEL_WIDTH_MIN (Donchian width >= 4.0xATR) — KILLED
- W1: IS +0.225 -> +0.323R, OOS +0.471 -> +0.257R (delta -0.215R);
  forex OOS -> -0.285R; pos-mo 59.2% -> 50.7%.
- atr_trail: IS +0.131 -> +0.157R, OOS +0.111 -> +0.071R (delta -0.040R);
  forex OOS -> -0.112R; pos-mo 53.5% -> 47.9%.
- fixed_3r: IS +0.096 -> +0.126R, OOS +0.159 -> +0.289R (delta +0.131R);
  forex OOS -> +0.156R; pos-mo -> 57.7%, forex-only OOS portfolio
  9,500 -> 11,396.
- (a) and (c) fail (2 of 3 candidates worsen OOS). The fixed_3r-only
  improvement, against atr_trail/W1 deterioration on the same signals, is
  exit-specific selection noise until proven on fresh data. Per
  pre-registration the sign is not flipped and the threshold is not retuned.
  Killed.

### F4 ER20_MIN (Kaufman efficiency >= 0.30) — KILLED
- W1: IS +0.225 -> +0.239R, OOS +0.471 -> +0.402R (delta -0.069R);
  forex OOS -> -0.051R; pos-mo 59.2% -> 53.5%.
- atr_trail: IS +0.131 -> +0.103R (delta -0.028R, fails b), OOS
  +0.111 -> +0.161R; forex OOS -> -0.122R; pos-mo -> 56.3%.
- fixed_3r: IS +0.096 -> +0.112R, OOS +0.159 -> +0.315R (delta +0.157R,
  best single cell); forex OOS -> +0.112R; pos-mo -> 57.7%, OOS final
  13,259 -> 16,088 at 0.5%.
- (a), (b), (c) fail. Same pattern as F3: strong on D1 fixed_3r, negative
  on W1, forex-negative on atr_trail. Killed as a general filter. (If a
  future phase wants to test ER on D1 fixed_3r alone, that is a new
  hypothesis and needs genuinely fresh/paper data — the paper tracker is
  the honest venue, not another pass over 2021-26.)

Walk-forward folds for every filter x candidate are in
`results/filter_folds.csv` (e.g. F4 fixed_3r folds +0.193/+0.008/+0.153/
+0.060/+0.213/+0.353 vs base +0.067/+0.215/+0.062/-0.016/+0.083/+0.232 —
better in 5/6 folds there, but F4 atr_trail has a negative 2005-09 fold and
F2 has negative 2019-22 folds on both D1 candidates; no filter is fold-clean
across candidates). Trades removed, retained %, class/direction exp, and
forex-only filtered portfolios: `results/filter_summary.csv`,
`results/portfolio_by_class.csv`, verdict arithmetic:
`results/filter_verdicts.csv`.

## Caveats

- Gross R throughout (charges not calculated per instruction). Net of the
  old spread-cost model, forex OOS exp would be ~0.02-0.03R lower still —
  the forex verdict does not depend on costs; if anything gross flatters it.
  Swap/funding also excluded, as before.
- Pre-registration prevents fishing within Track 3, but hypotheses were
  informed by RESEARCH_REPORT/INDICATORS aggregates from the same IS/OOS
  periods. OOS here is not untouched data; even a KEEP would have been
  paper-watch only. All four were killed anyway.
- Multiple testing context stands: 182 research configs + prior grids; the
  three candidates are selected cells. D1 fixed_3r filter gains (+0.09 to
  +0.16R OOS) are exactly the size selection produces; breadth across
  candidates was the pre-registered guard and they failed it.
- W1 samples are small (OOS n=108 pooled, 9-15/symbol); W1 filter deltas of
  -0.07 to -0.21R rest on ~70 retained trades. That cuts both ways: W1
  cannot prove a filter bad alone, but the rule required no candidate to
  worsen materially, and D1 atr_trail independently failed F3/F1-forex.
- Crypto IS is short (BTC/ETH 2017+, SOL 2020+); IS class comparisons mix
  different eras. Portfolio subset finals are path-dependent (concurrency
  taken/skipped) — quote to ~2 significant figures.
- Month-end DD understates intramonth DD (Phase 2: daily DD materially
  worse). Flat months count as not positive, depressing subset pos-mo.

## Files

- `PREREGISTRATION.md` — hypotheses, exact thresholds, verdict rule
  (pre-results, unedited).
- `track3.py` — full pipeline (snapshot load, features, re-simulation,
  diagnosis, filters, verdicts). Reproduce: `cd phase3/track3_forex &&
  python3 track3.py` (~25 s).
- `inputs/` — frozen snapshot: `engine_copy.py`, 3 research trade files,
  `data/{SYM}_{W1,D1,H1}.csv` (27 series, canonical as of 2026-12-13 copy;
  D1/W1 last bars 2026-12-09 / 2026-12-04).
- `results/replication_check.csv`, `per_symbol.csv`, `class_direction.csv`,
  `regime_splits.csv`, `portfolio_by_class.csv` (base+filtered, subsets,
  0.5%/1%), `buyhold_by_symbol.csv`, `buyhold_by_class.csv`,
  `filter_summary.csv`, `filter_folds.csv`, `filter_verdicts.csv`,
  `diagnosis_trades_*.csv` (base trades + entry-known features),
  `filtered_trades.csv`.
