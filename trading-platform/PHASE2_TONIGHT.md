# Phase 2 — tonight (2026-12-11), authorized autonomous deep work

User authorization (2026-12-11): keep working autonomously, deep research,
tokens only on useful trading work, target heavy usage by tonight; no
unrelated/waste work. Phase 1 delivered 2026-12-11 16:39 IST: 19 platform
bugs fixed, live-forming replay + Skip, auto S/R/trendlines/ICT overlays,
182-config research (median OOS -0.091R, 22% OOS-positive, no reliably
month-end-positive strategy). User's visual/phone check of standalone is
still pending — do not block Phase 2 on it, do not re-ask repeatedly.

## Only gaps named in Phase 1 reports (no new fishing / no more config grids)

1. Crypto M15 live-forming replay (QA_REPORT.md limitation): BTC/ETH/SOL
   have no M1/M5 on disk, so M15 replay is bar-by-bar (labelled); fx/gold
   M15 after 2026-11-27 / XAUUSD 2026-12-02 also bar-by-bar.
   Work: fetch public Binance M5 (and M1 recent window if feasible) for
   BTC/ETH/SOL, validate OHLC invariants + aggregation M5->M15 exactness
   against canonical M15, wire into server + standalone embedded window,
   keep label honest where data ends. Prices never altered; XAUUSD spot only.
2. Cost realism (RESEARCH_REPORT.md caveat): swap/funding excluded, hurts
   long holds. Work: sensitivity only — apply plausible swap/funding drag
   ranges to top candidates (donchian20_w1 fixed_3r, donchian20_d1
   atr_trail, donchian20_d1 fixed_3r), report expectancy/month-end change.
   No re-ranking the whole grid, no new parameters.
3. Intramonth drawdown (RESEARCH_REPORT.md caveat): quoted DD is month-end
   curve, intramonth is worse. Work: daily mark-to-market equity for the
   same top candidates at 0.5% and 1% risk; report true max DD and worst
   intramonth dip vs month-end figures (W1 fixed_3r OOS month-end DD -8.7%
   at 1%).
4. Paper-trading tracker setup (RESEARCH_REPORT.md suggested next step):
   donchian20_w1 fixed_3r + donchian20_d1 atr_trail, 0.5% risk, max 5
   concurrent, one per symbol, long+short as coded, >=6 months, judge on
   positive-month share + worst month, not win rate. Pre-registered kill:
   3 consecutive months below OOS 10th-percentile month, or expectancy <0
   after 30 closed trades. Demo/paper only, no real money, no live run
   without explicit user yes.
   Data-end note (checked 2026-12-11): backtest trades ending
   2026-12-04 (W1) / 2026-12-09 (D1) with reason=timeout are forced closes
   at data end, not real exits — paper tracker starts fresh, does not
   inherit them. Latest D1 refresh bar is 2026-12-09 for all 9 symbols.

## Rules carried over
Month-end positive objective (never guaranteed), RR >= 1:1, long+short,
no small-target/big-SL, plain numbers, selection-inflation caveat on all
top-config figures. Do not re-ask about broker name (OI bot, NIFTY 15 Dec /
SENSEX 17 Dec expiries) or Valorant login in this update — both already
asked, silence is not a yes, keep ready.
