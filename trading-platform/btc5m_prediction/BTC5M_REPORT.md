# BTC 5-Minute Prediction Market — 'Sure Shot' Bot Test

Date: 15 Dec 2026. Data: Binance BTCUSDT M5, 17 Aug 2017 – 9 Dec 2026 (978,025 bars),
ETH/SOL M5 for lead-lag, BTC M1 Jun–Dec 2026 for intra-window analysis.
Label: next 5-minute close >= current close = Up (Polymarket tie rule), prediction at
each 5-minute boundary, contiguous bars only. ML: expanding walk-forward, train on prior
years only (1-day embargo), test year-by-year 2021–2026. No lookahead in features.
Note: ML training rows start Aug 2020 because SOL features are included.

## Plain verdict

**80% accuracy at the window start does not exist in this data. 100% sure shot is not
possible.** The best honest out-of-sample accuracy is ~52% trading every window and
~57% trading only the ~20 most confident windows per day. Even at absurdly selective
thresholds (1 trade every ~7 days) accuracy only reaches ~61–65% on tiny samples.
80% is not close — it is ~23 points away at usable coverage.

80%+ accuracy *does* appear if you enter **inside** the window after BTC has already
moved — but then the share price is no longer 50c, it is ~80–95c, and 80% accuracy at
an 80c entry loses money after fees. That is the whole trap of these markets: accuracy
is for sale, and the price is the accuracy.

## 1. Predicting at the window boundary (entry ~50c territory)

All-trades rules, OOS 2021–26, 624,451 windows (288/day):

| Rule | Accuracy |
|---|---:|
| RSI reversion (best) | 52.13% |
| Mean reversion ret96 (8h) | 50.88% |
| Always Up | 50.06% |
| Momentum ret1 | 48.69% |
| Momentum ret12 (1h) | 48.13% |
| RSI momentum | 47.87% |
| ETH lead | 48.88% |

BTC 5-minute direction is mildly **mean-reverting**, not momentum. RSI reversion by
year: 2018 52.2%, 2019 52.4%, 2020 52.8%, 2021 52.6%, 2022 53.0%, 2023 52.8%,
2024 51.6%, 2025 51.1%, 2026 51.6% — real but decaying.

Selective rules (only extreme setups), 2021–26:

| Condition | Trades/day | Accuracy |
|---|---:|---:|
| Fade 5m move >3 sigma | 4.7 | 55.7% |
| RSI <20 buy | 1.3 | 55.7% |
| Fade 6+ candle streak | 6.2 | 55.7% |
| Fade 15m move >2 sigma | 14.9 | 54.9% |
| Volume surge fade | 6.8 | 54.1% |

ML (logreg / HistGB / XGBoost, ~40 features: returns, RSI, EMA distances, volume,
streaks, range position, time-of-day, ETH/SOL lead-lag), walk-forward accuracy
all-trades: 2021 ~53%, 2022 ~52.7%, 2023 ~53%, 2024 ~51.8%, 2025 ~51.6%, 2026 ~51.9%.

### Accuracy vs coverage frontier (pooled OOS 2021–26, HistGB)

| Confidence threshold | Trades/day | Coverage | Accuracy |
|---:|---:|---:|---:|
| 0.50 (all) | 287.9 | 100% | 52.4% |
| 0.52 | 177.7 | 61.7% | 53.5% |
| 0.55 | 74.8 | 26.0% | 55.2% |
| 0.58 | 20.7 | 7.2% | 57.2% |
| 0.60 | 6.5 | 2.3% | 58.3% |
| 0.65 | 0.36 | 0.12% | 61.7% |
| 0.70 | 0.02 | 0.007% | 57.1% (n=42) |

XGBoost similar: 58.1% at 10/day, 60.8% at ~1/day, 64.6% at 0.11/day (n=246).
Calibration is honest: when the model says 55–60%, it is right 54.6% of the time;
when it says 65%+, right 61.8%. The model itself never believes 80%.

### Best config yearly (HistGB, threshold 0.58, ~20 trades/day)

| Year | Trades | Accuracy | Coverage |
|---:|---:|---:|---:|
| 2021 | 11,739 | 57.3% | 11.2% |
| 2022 | 7,995 | 57.3% | 7.6% |
| 2023 | 7,926 | 59.1% | 7.5% |
| 2024 | 8,786 | 55.4% | 8.3% |
| 2025 | 5,539 | 57.4% | 5.3% |
| 2026 | 2,841 | 55.6% | 2.9% |

Stable-ish 55–59%, coverage shrinking as the edge decays. This is a statistical
mean-reversion edge on Binance closes — see the settlement warning below before
treating it as money.

## 2. Entering inside the window — where 80% 'sure shots' come from

M1 data Jun–Dec 2026, 55,296 windows. Enter after k minutes, follow the move so far:

| Enter after | Move already | Trades/day | Accuracy |
|---:|---:|---:|---:|
| 1 min | >=10 bps | 27.2 | 80.4% |
| 2 min | >=5 bps | 112.5 | 83.9% |
| 2 min | >=10 bps | 48.3 | 88.4% |
| 3 min | >=5 bps | 131.2 | 90.4% |
| 4 min | >=5 bps | 144.5 | 95.8% |
| 4 min | >=10 bps | 74.5 | 98.1% |

There is your 80–98% accuracy. It is not prediction — most of the window's move has
already happened. The market knows this too: the Up share will be priced near the
true probability (measured lag: half a Binance move priced in ~1.1s, 90% in ~3.5s).
You would pay ~85–95c for those 'sure shots'.

## 3. Prediction-market economics (the part that decides profit)

Polymarket BTC 5m (verified Dec 2026): new market every 5 minutes, 288/day; settles
on Chainlink BTC/USD 60-second TWAP at window start vs end, tie = Up; taker fee
= shares x 0.05 x p x (1-p) (1.25c/share at 50c), makers free; min order 5 shares.
Sources: rizon.markets, predbooks.com, sloppystakes.co (checked Dec 2026).

Breakeven accuracy by entry price, fee included:

| Entry price | Fee/share | Breakeven accuracy | EV of $10 stake at 80% accuracy |
|---:|---:|---:|---:|
| 50c | 1.25c | 51.25% | +$5.75 |
| 60c | 1.20c | 61.20% | +$3.13 |
| 70c | 1.05c | 71.05% | +$1.28 |
| 80c | 0.80c | 80.80% | -$0.10 |
| 85c | 0.64c | 85.64% | -$0.66 |
| 90c | 0.45c | 90.45% | -$1.16 |
| 95c | 0.24c | 95.24% | -$1.60 |

User's frame — '10 trades, 8 sahi, 2 galat, phir bhi profit' — is true **only if
entry is near 50c**. At 50c, 8/10 wins on $10 stakes = +$57.50. At 85c (where
80%-accurate setups actually trade), 8/10 = -$6.60. Accuracy without entry price
means nothing in these markets.

## 4. Monthly table (best config) — and why it is a fantasy upper bound

HistGB threshold 0.58, $100 start, fixed $10 stake/trade, **assuming every entry at
50c + fee**. Full 72-month table: monthly_best_fixed10.csv. Summary: final equity
$51,820, only 1 losing month (Nov 2024). Percentage sizing (2%/trade) gives an
astronomical number, which is exactly the proof the assumption is impossible: if
57%-accurate entries were really available at 50c, 20 times a day, the market would
be drained in weeks. In reality (a) the share price at window open already reflects
public information including mean-reversion drift, so confident-side shares cost
more than 50c; (b) settlement is Chainlink 60s TWAP, not Binance close — TWAP
smoothing removes much of the bid-ask-bounce mean reversion this edge feeds on;
(c) spread and the 1.25c taker fee come out of every trade. Real expected value is
unknown and plausibly negative; only live paper trading against real Polymarket
prices can measure it.

## 5. Recommendation

- Do not build a 'sure shot 80%' bot. It cannot exist at 50c entry; at high entry
  prices 80% accuracy loses.
- The only candidate worth a **paper** test: mean-reversion ML selective model
  (HistGB th>=0.58) recorded against **actual Polymarket share prices** at window
  open — log model probability, market price, and settlement for 4+ weeks, zero
  money. If model probability beats market price by >3c consistently after fees,
  there is something. Expectation: it will not, because the market price already
  contains the same information.
- The other real game in these markets is latency/market-making (pricing the move
  faster than others, earning maker rebates) — infrastructure competition against
  professional bots, not prediction. Not recommended.
- Demo/paper only. Nothing here is proven, no guarantee of any accuracy or profit.

Files: btc5m.py, intrawindow.py, fairprice.py, monthly.py, rules_yearly.csv,
selective_rules.csv, ml_frontier.csv, intrawindow_m1.csv, monthly_best_fixed10.csv.
