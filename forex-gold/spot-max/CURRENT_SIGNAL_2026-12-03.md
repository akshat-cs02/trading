# Gold spot — current signal state (checked 3 Dec 2026, 06:40 IST)

Data: XAUUSD spot daily through 1 Dec 2026 completed bar, plus 2 Dec
partial bar (840 of ~1380 minutes, last print 3659.985) from
`XAUUSD_D1_long.csv`; weekly through week ending 27 Nov 2026 from
`XAUUSD_W1_from_D1.csv`. Spot only, no futures.

Top long-only candidates from the 2 Dec backtests are all OFF:

- Daily Donchian 20-day breakout (best RR config: 1.5xATR SL, fixed 1:5):
  trigger = prior-20-day high 4148.58; last print 3659.985 is 13.35%
  below it. No breakout signal.
- Weekly trend (price vs 20-week MA): last completed weekly close
  3653.935 vs 20wMA 4140.82, i.e. 11.76% below. Trend filter OFF.
- Daily stochastic reversion (needs stochastic <20 AND close > 200DMA):
  stochastic 42.2 and close 3659.985 vs 200DMA 4252.19 (13.93% below).
  Both conditions fail.

Conclusion: no paper trade to start today on these candidates; the
backtest winners are trend/breakout systems and gold is currently in a
downtrend regime. Watch level only: a daily close above ~4148.58
(recomputed each day as the prior-20-day high rolls) would be the
Donchian trigger. Demo/paper only; nothing here is proven for real money.
