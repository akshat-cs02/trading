# Scalping + 2-SL rule — poora data + monthly table (14 Dec 2026)

Raw calculation only (koi fees/brokerage/spread/swap nahi), $100 start,
lot equity ke saath scale (0.01 per $100), din me saari entries,
2 initial stop-loss ke baad us din koi naya trade nahi, same-day exit,
max 5 concurrent, margin 1:100 approx, equity <$20 = ruin stop.
Logic: EMA9 retest, 9>50>200 alignment, trailing stop +0.5R activate,
0.5R trail. Demo/paper only, kuch proven nahi.

## Data coverage — scalping 23 months kyun tha

| Data | Kitna hai | Wajah |
|---|---|---|
| Forex/gold M5 (ForexSB) | Mar 2024 – Dec 2026 (~2.7 saal, XAU Feb 2024 se) | ForexSB feed 200,000-bar cap deta hai |
| Forex/gold M15 | Nov 2018 – Nov 2026 (~8 saal, XAU Jun 2018 se) | wahi 200k cap, badi candle = zyada saal |
| Forex/gold H1 | 2010 – 2026 (16 saal) | 100k bars |
| Gold D1 spot | 2004 – 2026 | daily |
| Crypto M5 BTC/ETH | Aug 2017 – Dec 2026 | Binance |
| Crypto M5 SOL | Aug 2020 – Dec 2026 | Binance listing |

Purana forex/gold M5 laane ki koshish ki: histdata.com se 2018-2024 M1
yearly download try kiya, server ne khaali response diya (block/throttle),
data nahi mila. Dukascopy tick feed hourly files me hai — 6 symbols x
6 saal = ~3 lakh requests, practical nahi. Isliye M5 ki jagah M15 par
wahi logic 2019-2026 chalaya aur crypto M5 2018-2026.

## Plain verdict

**23 months wala result luck/regime tha. Lambe data par forex/gold
scalping + 2SL rule nahi chalta.**

- M5 poora data (Apr 2024 se, $100 start): account Mar 2026 me
  **ruin $19.86** (2,704 trades, win 60.6%). 2025 se start karne par
  $191.56 banta tha — start date hi result badal deti hai.
- Fixed 0.01 lot par M5 total +$52.84 hai lekin **gold akela +$90,
  saare forex pairs negative** (USDJPY -$15.16, USDCAD -$10.27,
  GBPUSD -$7.93, AUDUSD -$3.91, EURUSD +$0.11). 2024 -$38.72,
  2025 +$7.26, 2026 +$84.30 — ek saal, ek symbol.
- Scaling+margin path me gold ke trades margin block se kat gaye
  (651 ki jagah 292), isliye scaling run ruin hua.
- M15 wahi logic 2019-2026: **ruin Sep 2024, $19.14** (8,044 trades,
  win 60.0%). Fixed lot par total -$324.40, 2023/2024/2025/2026
  chaaro saal negative. Win rate 60% hone ke baad bhi paisa gaya —
  avg loss avg win se bada hai.
- Crypto M5 2018-2026: $100 -> **$191.94**, win 61.9%, 17,250 trades,
  67% months positive. Lekin BTC akela +$87.41, ETH +$4.72, SOL -$0.19;
  2025 -$48.03 aur 2026 -$19.39 — recent do saal negative.
- M15 par time-equivalent EMA 3/17/67 variant $2,864.95 dikha, lekin
  ye naya variant hai jo isi search me nikla (selection-inflated),
  worst month -$797.77 — bharosa karne layak nahi, sirf note hai.

## Pair-wise total — M5 forex/gold (Apr 2024 – ruin Mar 2026, scaling lot)

| pair | trades | win_pct | profit_usd |
|---|---|---|---|
| AUDUSD | 478 | 58.2 | -8.25 |
| EURUSD | 481 | 63.8 | 0.56 |
| GBPUSD | 468 | 61.3 | -0.45 |
| USDCAD | 484 | 60.7 | -8.27 |
| USDJPY | 501 | 59.9 | -9.29 |
| XAUUSD | 292 | 58.9 | -54.45 |

Total: 2,704 trades, win 60.6%, profit -$80.14, $100 -> $19.86 (ruin).

## Month-wise total — M5 forex/gold (saare pairs mila kar)

| month | trades | win_pct | starting_capital | profit_usd | ending_capital |
|---|---|---|---|---|---|
| 2024-04 | 102 | 54.9 | 100.0 | -2.09 | 97.91 |
| 2024-05 | 140 | 63.6 | 97.91 | -4.61 | 93.3 |
| 2024-06 | 106 | 60.4 | 93.3 | -10.91 | 82.39 |
| 2024-07 | 150 | 68.0 | 82.39 | 9.45 | 91.84 |
| 2024-08 | 142 | 66.2 | 91.84 | -2.28 | 89.57 |
| 2024-09 | 123 | 64.2 | 89.57 | -3.49 | 86.08 |
| 2024-10 | 114 | 57.0 | 86.08 | -6.33 | 79.74 |
| 2024-11 | 115 | 60.9 | 79.74 | -1.22 | 78.52 |
| 2024-12 | 96 | 53.1 | 78.52 | -17.24 | 61.28 |
| 2025-01 | 104 | 51.9 | 61.28 | -3.64 | 57.63 |
| 2025-02 | 111 | 57.7 | 57.63 | -0.95 | 56.69 |
| 2025-03 | 119 | 63.9 | 56.69 | 7.27 | 63.96 |
| 2025-04 | 116 | 60.3 | 63.96 | -14.63 | 49.33 |
| 2025-05 | 120 | 63.3 | 49.33 | -8.92 | 40.41 |
| 2025-06 | 103 | 56.3 | 40.41 | -11.66 | 28.75 |
| 2025-07 | 114 | 57.9 | 28.75 | -4.53 | 24.22 |
| 2025-08 | 109 | 61.5 | 24.22 | 5.81 | 30.03 |
| 2025-09 | 123 | 63.4 | 30.03 | -1.13 | 28.9 |
| 2025-10 | 122 | 60.7 | 28.9 | -3.54 | 25.36 |
| 2025-11 | 114 | 64.9 | 25.36 | 2.61 | 27.97 |
| 2025-12 | 114 | 61.4 | 27.97 | 1.26 | 29.23 |
| 2026-01 | 109 | 61.5 | 29.23 | -1.49 | 27.75 |
| 2026-02 | 96 | 56.2 | 27.75 | -3.07 | 24.68 |
| 2026-03 | 42 | 47.6 | 24.68 | -4.82 | 19.86 |

## Pair-wise total — M15 forex/gold (Jan 2019 – ruin Sep 2024)

| pair | trades | win_pct | profit_usd |
|---|---|---|---|
| AUDUSD | 1352 | 61.5 | -24.96 |
| EURUSD | 1237 | 60.3 | 10.56 |
| GBPUSD | 1322 | 58.7 | -38.98 |
| USDCAD | 1395 | 56.5 | -99.13 |
| USDJPY | 1366 | 61.7 | 9.34 |
| XAUUSD | 1372 | 61.4 | 62.31 |

Total: 8,044 trades, win 60.0%, $100 -> $19.14 (ruin).

## Pair-wise total — Crypto M5 (Jan 2018 – Nov 2026)

| pair | trades | win_pct | profit_usd |
|---|---|---|---|
| BTCUSDT | 6650 | 62.9 | 87.41 |
| ETHUSDT | 6531 | 61.8 | 4.72 |
| SOLUSDT | 4069 | 60.6 | -0.19 |

Total: 17,250 trades, win 61.9%, $100 -> $191.94.

## Poori pair x month tables (CSV)

- `monthly_table_m5.csv` — Pair | Month | Trades | Win% | Starting
  Capital | Profit $ | Ending Capital (har pair har month + ALL row;
  capital columns shared portfolio ke hain, pair profit us pair ka
  contribution hai)
- `monthly_table_m15.csv`, `monthly_table_crypto.csv` — wahi format
- `pair_totals_m5.csv`, `pair_totals_m15.csv`, `pair_totals_crypto.csv`

Verify: 2025-01 se start karne par purana result exact reproduce hua
(2,691 trades, win 60.9%, $191.56) — code sahi hai, farq sirf start
date ka hai. Script: `extend_long.py`.
