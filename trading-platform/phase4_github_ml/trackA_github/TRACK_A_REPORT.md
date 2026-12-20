# Track A — GitHub repo hunt + audit + clean reimplementation backtests (13 Dec 2026)

Demo/paper only. No profit guarantee. Charges/swap NOT calculated (user small-account instruction) —
but see cost-sensitivity section: for H1 strategies this omission is decisive, so it is quantified
separately without changing the headline gross numbers.
**Security: no third-party code was executed, imported, installed or built.** Four repos were
`git clone --depth 1` read-only into `repos_readonly/` and inspected as text only
(freqtrade-strategies, smart-money-concepts, jesse example-strategies, NostalgiaForInfinity).
All backtest logic below is my own clean Python (`backtest_trackA.py`). `gh` CLI is unauthenticated
on this VM, so stars/activity are from web search snapshots (Dec 2026, approximate).

## 1. Shortlist + audit (15 entries; full table in `audit_shortlist.csv`)

| Repo | ~Stars | Claim / role | Audit verdict |
|---|---:|---|---|
| freqtrade/freqtrade | 57.9k | Framework, no shipped profitable strategy | Tool, not edge. Hyperopt = overfit machine; docs admit backtest/live callback gap |
| iterativv/NostalgiaForInfinity | 3.57k | Backtests in commit comments; independent X8 test +298% (2021–26, 27 coins) | **REJECT for user rules**: `stoploss=-0.99` (no real stop), rebuy/grind = averaging-down, 3x futures leverage, 40–80 pair list + live blacklist updates = survivorship, X8 file ~70k lines hyper-tuned |
| freqtrade/freqtrade-strategies | official | Educational strategies, hyperopt params in files | Source of logics only. ROI small vs stoploss huge (RR<1), long-only, no pinned data/results |
| NASOSv5 (collections) | — | +61.1% 2022–24 (Freqle, 33 pairs, win 52.2%, DD −4.1%) | Unproven: 33-pair survivorship, custom/trailing stop intrabar approximation, OOS decay (+61→+36.7, 3/6 quarters positive) |
| E0V1E | — | +89% independent 2021–26 but −11.25% Freqle 2022–24; win 83–92% | **REJECT**: ~25% stop vs ~1–2% wins (RR≪1), LUNA/FTT excluded from pool, one episode all 10 seats filled −19.6% |
| jesse-ai/jesse | 8.9k | Framework; README example +1,699% BTC 2016–20 | Tool. BTC-bull cherry period, full-balance sizing |
| jesse-ai/example-strategies | — | Donchian ADA +552.7% 2019–21 (market +347.5%, 19 trades); RSI2 BTC **−43.3% in the repo itself** | Repo says "NOT ready-to-go profitable strategies". Long-only, full balance, tiny samples. Logics retested below |
| mementum/backtrader | 23.9k | Framework | Dormant (last push 2024-08) |
| kernc/backtesting.py | 9.2k | SMA10/20 on GOOG +718% example | Single-stock bull sample; optimizer grades its own full sample; default commission 0 |
| polakowo/vectorbt | 7.8k | Framework / sweeps | Sweep speed = overfit speed; vectorized fill assumptions |
| hummingbot/hummingbot | 21.7k | Market-making / grid / arbitrage | **REJECT for scope**: grid + inventory risk; historical profit often liquidity-mining rewards, not trading |
| Drakkar-Software/OctoBot | 7.0k | Grid / DCA / AI modes | **REJECT**: grid/DCA averaging; AI mode no reported success |
| joshyattridge/smart-money-concepts | 2.3k | ICT/SMC indicators (OB/FVG/BOS) | **LOOKAHEAD in code (read as text)**: `swing_highs_lows` uses `shift(-(swing_length//2))` — future candles decide past swings; `fvg` uses `shift(-1)`. Naive backtests on it are inflated. Consistent with our earlier ICT/SMC failures |
| AI4Finance FinRL-Trading (FinRL-X) | — | 5.98x 2018–25, Sharpe 0.93, DD −39%; paper +19.8% (6 mo) | US-equity stock selection; survivorship/selection bias unclear; FinRL contest winners often negative OOS. Not transferable proof |
| FreqAI example / DeepAlpha plugin | — | FreqAI example explicitly "not for production"; DeepAlpha Sharpe 5.98, +6.93% bull Q1-2024 | 2 regimes / ~2 months, futures, asymmetric barriers (RR<1 in bull config), label-leakage risk. ML unproven here |

Pattern: frameworks are real and maintained; **profit claims live in strategy files, and almost all
of them buy win rate with a huge/absent stop, averaging-down, long-only crypto bull beta, or a
survivor pair list.** None ships a pinned data+config+result bundle that reproduces as-is.

## 2. Clean reimplementations (5 logics) — adaptations documented

Common engine (own code): signal on bar close → entry next bar open; stop = 2×ATR14 at signal bar;
long+short mirrored where original was long-only; one position/symbol; portfolio max 5 concurrent;
capital 10,000; risk 0.5% and 1%/trade; IS = entry <2021, OOS = entry ≥2021; monthly return by exit
month over the full 72 OOS months (idle months count as not positive); intrabar stop-before-TP;
gap through stop exits at open. Data: validated primary series per DATA_MANIFEST + refresh files
merged keep-last; XAUUSD spot only, D1 Sep–Oct 2025 hole patched from ForexSB D1 per manifest.

| Logic (source) | Original | Adaptations (every change) |
|---|---|---|
| `turtle_d1` (Jesse TurtleRules S1) | 20d breakout, 10d exit, 2ATR stop, **pyramiding up to 4 units**, 1% unit risk | Pyramiding removed (adding to position; single unit), D1, long+short (original already both), no TP cap (open-ended channel exit) |
| `supertrend_h1` (freqtrade-strategies Supertrend) | Triple Supertrend buy (m/p 4/8, 7/9, 1/8), sell triple (1/16, 3/18, 6/18), ROI cap 8.7%→0, stoploss −26.5%, trailing stop, long-only, 1h, hyperopt 2021+ | Mirrored short; ROI cap/trailing/−26.5% stop replaced by 2ATR stop + open-ended signal exit (RR rule); entry only on transition into all-up/all-down. **This changes payoff shape materially — result is our variant, not the original** |
| `bbandrsi_h1` (BbandRsi) | RSI14<30 & close<BB20 lower, exit RSI>70, ROI 10%, stoploss −25% (RR 0.4), long-only, 1h | Mirrored short; stop 2ATR, TP 2R (RR 1:2), RSI exit kept, 240-bar timeout |
| `rsi2_d1` (Jesse Connors RSI2) | SMA200 filter, RSI2≤10 long / ≥90 short, exit SMA5 cross, full balance, no stop | 2ATR stop, TP 2R, 20-bar timeout, risk-% sizing. Note: TP rarely reached (max R 1.2) — SMA5 exit caps winners, so effective RR<1 in practice |
| `clucdip_h1` (ClucMay72018, NFI/E0V1E dip family proxy) | close<EMA50 & close<0.985×BB lower, exit BB mid, ROI 1%, stoploss −5% (RR 0.2), long-only, 5m | Mirrored short (spike-fade), H1 instead of 5m, stop 2ATR, TP 2R, BB-mid exit kept, **no averaging-down** |

## 3. Results (gross, no charges) — `results_summary.csv`, `results_folds_persymbol.csv`, `monthly_returns.csv`, `trades_all.csv`

OOS 2021+ (72 months), 0.5% risk [1% in brackets]:

| Strategy | Trades (accepted) | Win% | Expectancy R | Final equity | Max DD | Pos months | Worst month | Avg month |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| turtle_d1 | 357 | 37.3 | **+0.223** | 14,513 [20,093] | −12.3% [−23.2%] | 44.4% | −2.94% | +0.55% |
| supertrend_h1 | 3,047 | 23.1 | **+0.173** | 98,367 [517,194] | **−46.2%** [−71.9%] | 58.3% | **−15.72%** | +3.65% |
| bbandrsi_h1 | 6,698 | 33.0 | −0.025 | 3,686 | −74.4% | 47.2% | −27.79% | −1.16% |
| rsi2_d1 | 736 | 61.8 | −0.006 | 9,766 | −8.8% | 51.4% | −3.21% | −0.03% |
| clucdip_h1 | 1,400 | 44.1 | −0.151 | 3,413 | −66.7% | 25.0% | −7.92% | −1.47% |

IS (pre-2021) expectancy: turtle +0.175R, supertrend +0.125R, bbandrsi −0.079R, rsi2 +0.052R, clucdip −0.146R.
Walk-forward folds (0.5% risk, expectancy R): turtle −0.10 / +0.66 / +0.26 / +0.32 / +0.14
(2015–17/18–20/21–22/23–24/25–26); supertrend +0.13/+0.31/+0.15/+0.25/+0.24 (all folds positive);
bbandrsi negative in 4/5 folds; rsi2 ≈0 in all folds; clucdip negative in all folds.

### Why the two "winners" are not what they look like
- **Supertrend H1**: 803 trades/year (all symbols, pre-portfolio-cap), median risk distance only
  0.45% of price. A typical 0.1% round-trip cost = **0.22R/trade > its 0.17R expectancy** — net
  negative under normal crypto fees, and forex spread+slippage on H1 eats most of it too.
  Top-10 trades = 47% of total R (max +70R, 33-day hold); capping wins at 10R drops expectancy
  to +0.03R. DD −46% at 0.5% risk and worst month −15.7% fail the month-end objective outright.
  Forex-only expectancy +0.027R; the money is crypto (+0.33R) long-biased (+0.28R long vs +0.05R short).
  Hyperopt params were tuned on 2021+ crypto — our "OOS" overlaps their tuning window.
- **Turtle D1**: expectancy +0.223R beats the weekly Donchian candidate's +0.471R? No — it is
  **half** of it, with worse positive-months (44.4% vs 59.2%). Top-10 trades exceed total R
  (ex-top-10 expectancy −0.024R); forex-only −0.057R, crypto +0.64R — again crypto long beta
  (long +0.43R, short −0.05R). It is the same Donchian family we already have, daily instead of weekly.
- **Mean-reversion/dip family dies cleanly**: BbandRsi, ClucDip negative IS and OOS in nearly every
  fold once RR≥1 and no averaging are enforced. Their published win rates need the huge stop.
  RSI2 is a coin toss OOS (−0.006R) despite 61.8% win rate — small wins, full-size losses.
  ClucDip barely triggers on forex H1 (2 OOS trades) — the 0.985×BB condition is a crypto-volatility artifact.

## 4. Verdict vs current candidates
Current: W1 Donchian20 fixed 3R OOS +0.471R, 59.2% pos months (1% risk); combined pair 53.5% pos
months gross at 0.5%. **Nothing from GitHub beats them on the user's criteria** (expectancy +
positive months + worst month + DD together). Supertrend variant beats them only on gross avg
month, by taking 10–40x more trades with −46% DD and a cost profile that erases the edge.
Turtle is a weaker cousin of what we already run. Dip-buy/mean-reversion/ML/ICT claims do not
survive contact with our data under RR≥1, long+short, no-averaging rules.

Recommendation: no change to paper tracker. If anything is worth a future demo slot, it is a
**daily** Donchian/Turtle variant as a diversifier — but it overlaps the existing daily ATR-trail
candidate and is crypto-beta driven, so expected gain is low. Do not adopt NFI/E0V1E/grid/DCA
in any form under current risk rules.
