# Multi-asset strategy test — report (2 Dec 2026)

All gold spot strategies (STRATEGY_REPORT.md + RR_REPORT.md families/exits) run on 7 forex majors, 7 crypto majors (USDT), XAUUSD spot reference. $1000 initial per symbol per config.

## Honest verdict first

- **Forex: no proven edge.** Median OOS expectancy across 2,847 configs (>=10 OOS trades) is -0.151R; only 27% are OOS-positive and only 10% are positive in both IS and OOS. For 5 of 7 pairs the OOS-best config was IS-negative and loses money over the full period — textbook overfit/regime luck. Exceptions are trend-following on USDJPY (yen downtrend beta, IS+OOS positive) and milder USDCAD trend configs.
- **Crypto: trend-following worked, mostly as bull beta + drawdown control.** Median OOS expectancy -0.120R, 32% OOS-positive, 20% positive IS+OOS. Best cells are uncapped trend exits (MA-cross/ATR-breakout/ADX) riding 2020-21 and 2023-24 bull legs. Buy-and-hold $1000 still dwarfs strategies on BTC/BNB/SOL/DOGE/XRP (e.g. BNB buy-hold ALL $360,229 vs best-config $2,828; SOL OOS buy-hold $39,352 vs $1,578). ADA is the reverse: buy-hold lost (ALL $612) while trend configs made money by sitting out bear legs — that is the real value shown here, with -38% to -45% strategy drawdowns.
- **Gold reference:** median OOS expectancy +0.063R, 56% OOS-positive, 50% positive IS+OOS — the healthiest breadth, consistent with prior reports; still below buy-hold ALL.
- **Nothing here is proven or recommended for real money.** 8,040 config-symbol combos were tested; the best cell per symbol is selected after seeing OOS, so its OOS numbers are inflated by selection. Demo/paper only.

## What ran (exact grid)

- 536 configs/symbol: 40 prior-exit configs (all 18 families as in STRATEGY_REPORT) + 288 original RR grid (9 entries x 4 stops x 8 exits) + 208 expanded RR (remaining 26 entry definitions x 1.5xATR stop x 8 exits). Trimming: expanded families got only the 1.5xATR stop, not all 4 stop variants. No family dropped.
- Entries: MA-cross trend (incl. long/short 20/100), Donchian, ADX, ADX+MA, RSI/Bollinger/z-score/stochastic reversion, Bollinger squeeze, ATR breakout, ROC momentum, MACD, London range breakout (both directions), engulfing/pin-bar, VWAP deviation, H4 MTF pullback, weekly trend/momentum/RSI/Donchian/Bollinger/dip, dip-buy variants.
- Exits: prior-report exits (position-state / TP-SL) + RR fixed 1R-5R + ladders (50% @1R+BE+50% @2R; thirds 1/2/3R; fifths 1R->5R trailing).
- Direction: long-only as in prior reports, except daily MA20/100 long/short and London breakout both ways. For forex long-only = long base currency vs USD (e.g. long USDJPY = short yen).
- Execution: signal on bar close, entry next bar open, no lookahead, one position at a time, SL-first intrabar, gap through stop/target fills at open.
- Money: $1000 start, risk 1% of current equity/trade, compounding; P&L = equity x 1% x R_net. RR/TP-SL trades: R from actual stop distance. Position-state trades: reference risk 1.5xATR(14)/entry — no hard stop exists, so R is uncapped (best-config single trades reach +38R SOL, +94R BNB, +243R DOGE) and expectancy R is not directly comparable to capped RR configs. Equity floored at $0.
- Costs round-trip: forex/gold 0.02% W1/D1/H4, 0.03% H1/M15; crypto 0.20% all TFs (10x forex daily). No slippage/funding/swap modelled — forex swap and crypto spreads would hurt further, esp. M15/H1.
- Windows by entry date: IS <=2020, OOS 2021+, ALL, walk-forward 2011-14/2015-18/2019-22/2023-26 in CSV. Crypto IS is short (BTC/ETH/BNB ~3.4y, XRP/ADA ~2.7y, DOGE ~1.5y, SOL ~5 months) — IS/OOS split is weak there.

## Data inventory (summary; full file list in data/README.md)

| Asset | Symbols | D1 range | Intraday range | Source |
|---|---|---|---|---|
| Forex | EURUSD GBPUSD USDJPY USDCHF AUDUSD USDCAD NZDUSD | 1980/1987/1994/1995 -> 2026-12-02 (per pair) | H1/H4 2010-11 -> 2026-12-02; M15 2018-11 -> 2026-12-02 | Kaggle MT5 daily + ForexSB/Dukascopy splice; ForexSB intraday |
| Crypto | BTC ETH SOL XRP BNB ADA DOGE (USDT) | listing (2017-08 BTC/ETH ... 2020-08 SOL) -> 2026-12-01 | same range H1/H4/M15 | Binance public archive data.binance.vision |
| Gold | XAUUSD spot | 2004-06-11 -> 2026-12-02 | H1/H4 2010-02-16->; M15 2018-06-13-> | spot-max existing (Kaggle MT4 + ForexSB) |

Spot only, no futures. Forex D1 last bar 2026-12-02 partial; crypto through complete 2026-12-01; W1 through 2026-11-27.

## Breadth: median config, not best config

| Asset | Configs >=10 OOS tr | OOS-positive share | Median OOS expR | Median OOS $1000-> | IS+OOS both positive |
|---|---:|---:|---:|---:|---:|
| forex | 2,847 | 27% | -0.151 | $939 | 10% |
| crypto | 2,885 | 32% | -0.120 | $952 | 20% |
| gold | 390 | 56% | +0.063 | $1,026 | 50% |

Per-symbol OOS-positive share: EURUSD 7%, GBPUSD 26%, USDJPY 58%, USDCHF 29%, AUDUSD 22%, USDCAD 36%, NZDUSD 9%, BTCUSDT 31%, ETHUSDT 40%, SOLUSDT 42%, XRPUSDT 24%, BNBUSDT 39%, ADAUSDT 18%, DOGEUSDT 28%, XAUUSD 56%.

## Median OOS expectancy R by exit type

| Asset | fixed_1r | fixed_2r | fixed_3r | fixed_4r | fixed_5r | ladder_1_2 | ladder_1_2_3 | ladder_1_to_5 | prior |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| forex | -0.084 | -0.127 | -0.137 | -0.167 | -0.160 | -0.158 | -0.200 | -0.244 | -0.092 |
| crypto | -0.093 | -0.095 | -0.067 | -0.060 | -0.025 | -0.158 | -0.203 | -0.242 | +0.034 |
| gold | +0.012 | +0.091 | +0.195 | +0.337 | +0.252 | -0.033 | -0.050 | -0.058 | +0.168 |

Ladders again trail fixed RR at the median (same as gold RR report): partial+breakeven buys win rate, costs expectancy.

## Median OOS expectancy R by timeframe

| Asset | D1 | H1 | H4 | M15 | W1 |
|---|---:|---:|---:|---:|---:|
| forex | -0.126 | -0.194 | -0.071 | -0.362 | -0.008 |
| crypto | -0.052 | -0.209 | -0.126 | -0.366 | +0.035 |
| gold | +0.255 | -0.066 | -0.101 | -0.156 | +0.649 |

M15/H1 are the worst everywhere (costs + noise); W1/D1 trend is where any signal lives.

## Median OOS expectancy R by family (all assets pooled, >=10 OOS trades)

| Family | n | Median expR | Positive share |
|---|---:|---:|---:|
| ATR breakout | 135 | +0.097 | 63% |
| MACD | 135 | +0.074 | 65% |
| MA crossover trend (L/S) | 135 | +0.037 | 53% |
| Weekly trend (price vs MA) | 538 | +0.034 | 52% |
| ROC momentum | 135 | +0.031 | 55% |
| ADX+MA trend filter | 135 | +0.017 | 52% |
| Weekly momentum | 35 | +0.014 | 54% |
| Donchian breakout | 630 | +0.014 | 52% |
| High-WR dip buy TP/SL | 60 | -0.044 | 30% |
| 3-down dip-buy | 120 | -0.078 | 32% |
| MTF trend+pullback | 495 | -0.131 | 24% |
| VWAP-deviation intraday | 135 | -0.156 | 7% |
| Stochastic reversion | 558 | -0.161 | 28% |
| Bollinger fade | 270 | -0.175 | 17% |
| Dip-buy in uptrend | 960 | -0.175 | 18% |
| Z-score reversion | 126 | -0.182 | 26% |
| Bollinger squeeze breakout | 41 | -0.193 | 37% |
| London-session range breakout | 135 | -0.194 | 0% |
| MA crossover trend | 405 | -0.194 | 25% |
| RSI mean-reversion | 765 | -0.203 | 19% |
| Engulfing/pin-bar at extremes | 135 | -0.215 | 0% |

Trend/breakout families (ATR breakout, MACD, MA-cross L/S, weekly trend, ROC, Donchian) sit at/above zero; reversion/intraday families (RSI, Bollinger fade, stochastic, VWAP, London, engulfing/pin) are negative at the median. London breakout and engulfing/pin: 0% OOS-positive at >=10 trades.

## Caveats

- **Multiple testing:** 536 configs x 15 symbols; best-by-OOS selection inflates every headline number. Median/breadth stats above are the honest read.
- **Bull-beta:** crypto/gold OOS contains strong bull legs; long-only trend expectancy there is partly market beta, and buy-hold usually made far more (with -80% to -96% drawdowns). Forex pairs have no drift, and the same families mostly fail.
- **Survivorship:** the 7 cryptos are today's majors; dead 2017-18 alts are absent, flattering crypto results.
- **Uncapped R:** position-state configs have no stop; a single +243R DOGE trade drives its best-config table. Live, gap/liquidity risk on such trades is real and unmodelled beyond costs.
- **Costs optimistic:** no slippage, swap/funding, spread widening; crypto 0.20% RT assumed flat.
- **Data splices:** forex D1 Kaggle->ForexSB splice 2023-01 (cross-check median diff <0.012%); gold D1 splice 2026-02; Binance USDT pairs (USDT depeg risk ignored).
- Small samples: several best configs have 10-17 OOS trades (SOL 10, AUDUSD 10, GBPUSD 12).

## Files / reproducibility

- `TABLE.md` headline tables; `YEARLY.md` + `yearly.csv` yearly breakdown; `results_multi.csv` (56,385 rows = 15 symbols x 537 incl. buy-hold x 7 windows); `best_config_trades.csv` trade-level audit for best configs.
- Scripts: `download_data.py`, `fill_crypto_nov.py`, `backtest.py`, `make_tables.py`. Engine validated against gold RR report (daily Donchian 1.5ATR fixed 5R: IS 55 tr/34.5%/+0.892R, OOS 19 tr/47.4%/+2.043R — exact match).
- Data: `data/` (70 CSVs + README). Existing `../forexsb/` and `../spot-max/` untouched.
