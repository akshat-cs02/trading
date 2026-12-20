#!/usr/bin/env python3
"""Generate TABLE.md, YEARLY.md, REPORT.md, data/README.md from results."""
import glob
import os

import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
r = pd.read_csv(os.path.join(BASE, 'results_multi.csv'), parse_dates=['period_start', 'period_end'])
y = pd.read_csv(os.path.join(BASE, 'yearly.csv'))
ORDER = ['EURUSD', 'GBPUSD', 'USDJPY', 'USDCHF', 'AUDUSD', 'USDCAD', 'NZDUSD',
         'BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT', 'BNBUSDT', 'ADAUSDT', 'DOGEUSDT', 'XAUUSD']
oos = r[(r.window == 'OOS_2021+') & (r.config != 'buy_hold_D1')]
allw = r[r.window == 'ALL'].set_index(['symbol', 'config'])
isw = r[r.window == 'IS_<=2020'].set_index(['symbol', 'config'])
bh = r[r.config == 'buy_hold_D1'].set_index(['symbol', 'window'])


def money(v):
    return f"${v:,.0f}"


def best_rows(sym, n=3):
    g = oos[(oos.symbol == sym) & (oos.trades >= 10)]
    return g.sort_values('expectancy_r', ascending=False).head(n)


# ---------------- TABLE.md ----------------
lines = []
lines.append('# Multi-asset strategy comparison — $1000 per symbol per config')
lines.append('')
lines.append('Generated 2 Dec 2026. 536 configs/symbol (40 prior-exit + 288 original RR grid + 208 expanded RR), '
             '15 symbols. Sizing: risk 1% of current equity per trade, compounding. '
             'Ranking/highlight by OOS (2021+) expectancy R, min 10 OOS trades. '
             'Costs: forex/gold 0.02% RT (W1/D1/H4), 0.03% (H1/M15); crypto 0.20% RT all TFs. '
             'Full grid in `results_multi.csv`; methodology + honest verdict in `REPORT.md`.')
lines.append('')
lines.append('**Warning:** 536 configs x 15 symbols = 8,040 config-symbol combos. Best cells WILL look amazing by chance. '
             'Read the IS column and REPORT.md before believing any row.')
lines.append('')
lines.append('## 1. Best config per symbol (by OOS expectancy) — full-period $1000 table')
lines.append('')
lines.append('| Symbol | Best config (OOS-ranked) | TF | Trade period (ALL) | Trades | Win% | Initial | Profit $ | Final $ | Max DD | OOS trades/win/expR | OOS $1000-> | IS expR | Buy-hold ALL $1000-> | Buy-hold OOS $1000-> |')
lines.append('|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|')
for sym in ORDER:
    b = best_rows(sym, 1).iloc[0]
    a = allw.loc[(sym, b.config)]
    i = isw.loc[(sym, b.config)]
    period = f"{str(a.period_start)[:10]} -> {str(a.period_end)[:10]}"
    is_exp = 'n/a' if pd.isna(i.expectancy_r) else f"{i.expectancy_r:+.2f} ({int(i.trades)} tr)"
    lines.append(f"| {sym} | `{b.config}` | {b.timeframe} | {period} | {int(a.trades)} | {a.win_rate:.1f}% | $1,000 | "
                 f"{a.profit_usd:+,.0f} | {money(a.final_balance)} | {a.max_dd_pct:.1f}% | "
                 f"{int(b.trades)}/{b.win_rate:.1f}%/{b.expectancy_r:+.2f}R | {money(b.final_balance)} | {is_exp} | "
                 f"{money(bh.loc[(sym, 'ALL')].final_balance)} | {money(bh.loc[(sym, 'OOS_2021+')].final_balance)} |")
lines.append('')
lines.append('Notes: trade period = first entry -> last exit of that config (not full data range). '
             'Buy-hold = $1000 in daily closes over the symbol\'s full D1 range (ALL) / 2021+ (OOS), no costs; '
             'periods differ from strategy trade periods, especially M15/H1 configs. '
             'Prior-exit (position-state) configs have no hard stop: R uses a 1.5xATR reference risk, so expectancy R '
             'is not capped like RR configs and long trend trades can be tens of R.')
lines.append('')
lines.append('## 2. Top 3 configs per symbol by OOS expectancy (OOS window $1000)')
lines.append('')
lines.append('| Symbol | Rank | Config | TF | OOS trades | OOS win% | OOS expR | Initial | OOS profit $ | OOS final $ | OOS max DD | ALL final $ | IS expR |')
lines.append('|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
for sym in ORDER:
    for rank, (_, b) in enumerate(best_rows(sym, 3).iterrows(), 1):
        a = allw.loc[(sym, b.config)]
        i = isw.loc[(sym, b.config)]
        is_exp = 'n/a' if pd.isna(i.expectancy_r) else f"{i.expectancy_r:+.2f}"
        lines.append(f"| {sym} | {rank} | `{b.config}` | {b.timeframe} | {int(b.trades)} | {b.win_rate:.1f}% | "
                     f"{b.expectancy_r:+.3f} | $1,000 | {b.profit_usd:+,.0f} | {money(b.final_balance)} | "
                     f"{b.max_dd_pct:.1f}% | {money(a.final_balance)} | {is_exp} |")
lines.append('')
lines.append('## 3. Per-symbol summary')
lines.append('')
lines.append('| Symbol | Best config | ALL $1000-> | Buy-hold ALL $1000-> | OOS $1000-> (best) | Buy-hold OOS $1000-> | Verdict shorthand |')
lines.append('|---|---|---:|---:|---:|---:|---|')
verdict = {
    'EURUSD': 'OOS winner IS-negative, ALL losing: overfit/regime',
    'GBPUSD': 'OOS winner IS-negative, ALL losing: overfit/regime',
    'USDJPY': 'Trend long USDJPY worked IS+OOS (yen downtrend beta)',
    'USDCHF': 'OOS winner IS-negative, ALL losing: overfit/regime',
    'AUDUSD': 'OOS winner IS-negative, ALL losing: overfit/regime',
    'USDCAD': 'Mild IS~0/OOS+; some IS+OOS-consistent trend configs',
    'NZDUSD': 'OOS winner IS-negative, ALL losing: overfit/regime',
    'BTCUSDT': 'Trend RR positive IS+OOS but far below buy-hold',
    'ETHUSDT': 'Trend positive; below buy-hold',
    'SOLUSDT': 'Tiny sample (10 tr), no IS; buy-hold dwarfs it',
    'XRPUSDT': 'Trend positive IS+OOS; below buy-hold OOS',
    'BNBUSDT': 'Trend strongly positive; buy-hold dwarfs it',
    'ADAUSDT': 'Trend positive while buy-hold lost: DD control value',
    'DOGEUSDT': 'Trend strongly positive, -43% DD; buy-hold lower ALL',
    'XAUUSD': 'Trend positive IS+OOS; below buy-hold ALL',
}
for sym in ORDER:
    b = best_rows(sym, 1).iloc[0]
    a = allw.loc[(sym, b.config)]
    lines.append(f"| {sym} | `{b.config}` | {money(a.final_balance)} | {money(bh.loc[(sym, 'ALL')].final_balance)} | "
                 f"{money(b.final_balance)} | {money(bh.loc[(sym, 'OOS_2021+')].final_balance)} | {verdict[sym]} |")
lines.append('')
lines.append('Yearly breakdown for the best config per symbol: `YEARLY.md` / `yearly.csv`.')
open(os.path.join(BASE, 'TABLE.md'), 'w').write('\n'.join(lines) + '\n')

# ---------------- YEARLY.md ----------------
lines = ['# Yearly breakdown — best config per symbol (by OOS expectancy)', '',
         'ALL window, $1000 start, 1% risk/trade compounding. Profit assigned by exit year. '
         'Zero-trade years between first and last exit year included with balance carried forward.', '']
for sym in ORDER:
    g = y[y.symbol == sym]
    cfg = g.config.iloc[0]
    lines.append(f'## {sym} — `{cfg}`')
    lines.append('')
    lines.append('| Year | Trades | Profit $ | Year-end balance $ |')
    lines.append('|---:|---:|---:|---:|')
    for _, row in g.iterrows():
        lines.append(f"| {int(row.year)} | {int(row.trades)} | {row.profit_usd:+,.2f} | {row.year_end_balance:,.2f} |")
    lines.append('')
open(os.path.join(BASE, 'YEARLY.md'), 'w').write('\n'.join(lines) + '\n')

# ---------------- data/README.md ----------------
inv = []
for f in sorted(glob.glob(os.path.join(BASE, 'data', '*.csv'))):
    d = pd.read_csv(f, usecols=['datetime_utc', 'close'])
    inv.append((os.path.basename(f), len(d), str(d.datetime_utc.iloc[0])[:16], str(d.datetime_utc.iloc[-1])[:16], d.close.iloc[-1]))
lines = ['# Multi-asset data inventory', '',
         'Downloaded 2 Dec 2026 by `../download_data.py` + `../fill_crypto_nov.py`. All timestamps UTC, bar-open time. '
         'Columns: datetime_utc, open, high, low, close. Spot only; no futures anywhere.', '',
         '## Sources', '',
         '- **Forex intraday (M15/M30 native, H1/H4 aggregated from M30, UTC buckets):** ForexSB/Dukascopy history API '
         '(same pattern as spot-max gold). Top-5 pairs union-merged with existing `../../forexsb/` files (fresh wins on duplicates); '
         'USDCHF + NZDUSD newly downloaded. M15 capped at 200,000 bars by source (~2018-11 start).',
         '- **Forex daily long history:** Kaggle `stefansiegler/forex-daily-1980-2023` (MT5 daily OHLC) spliced with '
         'ForexSB H1-aggregated daily after 2023-01-10. Early flat-fixing era trimmed (series starts when trailing-250d flat-bar '
         'share first <10%). Overlap cross-check Kaggle vs ForexSB daily closes: median diff -0.004% to -0.012%, '
         'mean |diff| 0.047-0.115% per pair (see `../download.log`). W1 = W-FRI aggregation of D1, incomplete final week dropped.',
         '- **Crypto (USDT spot):** Binance public archive `data.binance.vision` monthly klines (1d/1h/15m native; H4 from H1, '
         'W1 W-FRI from D1). `api.binance.com` returned HTTP 451 from this VM. Monthly archive ended 2026-10; '
         '2026-11-01..2026-12-01 filled from daily archive by `fill_crypto_nov.py`. Last complete day 2026-12-01; partial 2 Dec skipped.',
         '- **Gold XAUUSD:** reused from `../../spot-max/` (not copied here): D1 2004-06-11->2026-12-02 spot, '
         'H1/H4 from 2010-02-16, M15 from 2018-06-13. See spot-max README.',
         '- **Not integrated:** Kaggle `amin233/forex-top-currency-pairs-20002020` M15 2000-2020 for 5 pairs '
         '(saved in `raw_kaggle/amin233.zip`): missing GBPUSD/NZDUSD, timezone unstated; consistent ForexSB intraday from ~2010 '
         'preferred over splicing inconsistent pre-2010 intraday for only 5 of 7 pairs.',
         '- Forex D1 final bar 2026-12-02 is a partial day (downloaded ~13:45 UTC). Crypto ends 2026-12-01 complete. '
         'W1 ends 2026-11-27 (last complete Fri-labelled week).', '',
         '## Files', '',
         '| File | Rows | Start (UTC) | End (UTC) | Last close |', '|---|---:|---|---|---:|']
for name, n, s, e, c in inv:
    lines.append(f'| {name} | {n:,} | {s} | {e} | {c:g} |')
lines.append('')
lines.append('Raw Kaggle zips in `raw_kaggle/` (stefan.zip used for forex D1; amin233.zip unused, see above).')
open(os.path.join(BASE, 'data', 'README.md'), 'w').write('\n'.join(lines) + '\n')

# ---------------- REPORT.md ----------------
o10 = oos[oos.trades >= 10]
breadth = {}
for asset, g in o10.groupby('asset'):
    breadth[asset] = (len(g), (g.expectancy_r > 0).mean(), g.expectancy_r.median(), g.final_balance.median())
isw_df = r[(r.window == 'IS_<=2020') & (r.config != 'buy_hold_D1')]
m = o10.merge(isw_df, on=['symbol', 'config'], suffixes=('_oos', '_is'))
both = m[m.trades_is >= 10]
both_share = {a: ((g.expectancy_r_oos > 0) & (g.expectancy_r_is > 0)).mean() for a, g in both.groupby('asset_oos')}
fam = o10.groupby('family').agg(n=('expectancy_r', 'size'), med=('expectancy_r', 'median'),
                                pos=('expectancy_r', lambda s: (s > 0).mean()))
fam = fam[fam.n >= 30].sort_values('med', ascending=False)
exit_med = o10.groupby(['asset', 'exit_type']).expectancy_r.median().unstack()
tf_med = o10.groupby(['asset', 'timeframe']).expectancy_r.median().unstack()

lines = []
lines.append('# Multi-asset strategy test — report (2 Dec 2026)')
lines.append('')
lines.append('All gold spot strategies (STRATEGY_REPORT.md + RR_REPORT.md families/exits) run on 7 forex majors, '
             '7 crypto majors (USDT), XAUUSD spot reference. $1000 initial per symbol per config.')
lines.append('')
lines.append('## Honest verdict first')
lines.append('')
lines.append(f"- **Forex: no proven edge.** Median OOS expectancy across {breadth['forex'][0]:,} configs (>=10 OOS trades) "
             f"is {breadth['forex'][2]:+.3f}R; only {breadth['forex'][1]:.0%} are OOS-positive and only "
             f"{both_share['forex']:.0%} are positive in both IS and OOS. For 5 of 7 pairs the OOS-best config was "
             "IS-negative and loses money over the full period — textbook overfit/regime luck. Exceptions are trend-following "
             "on USDJPY (yen downtrend beta, IS+OOS positive) and milder USDCAD trend configs.")
lines.append(f"- **Crypto: trend-following worked, mostly as bull beta + drawdown control.** Median OOS expectancy "
             f"{breadth['crypto'][2]:+.3f}R, {breadth['crypto'][1]:.0%} OOS-positive, {both_share['crypto']:.0%} positive IS+OOS. "
             "Best cells are uncapped trend exits (MA-cross/ATR-breakout/ADX) riding 2020-21 and 2023-24 bull legs. "
             "Buy-and-hold $1000 still dwarfs strategies on BTC/BNB/SOL/DOGE/XRP (e.g. BNB buy-hold ALL $360,229 vs best-config "
             "$2,828; SOL OOS buy-hold $39,352 vs $1,578). ADA is the reverse: buy-hold lost (ALL $612) while trend configs "
             "made money by sitting out bear legs — that is the real value shown here, with -38% to -45% strategy drawdowns.")
lines.append(f"- **Gold reference:** median OOS expectancy {breadth['gold'][2]:+.3f}R, {breadth['gold'][1]:.0%} OOS-positive, "
             f"{both_share['gold']:.0%} positive IS+OOS — the healthiest breadth, consistent with prior reports; still below buy-hold ALL.")
lines.append("- **Nothing here is proven or recommended for real money.** 8,040 config-symbol combos were tested; "
             "the best cell per symbol is selected after seeing OOS, so its OOS numbers are inflated by selection. "
             "Demo/paper only.")
lines.append('')
lines.append('## What ran (exact grid)')
lines.append('')
lines.append('- 536 configs/symbol: 40 prior-exit configs (all 18 families as in STRATEGY_REPORT) + 288 original RR grid '
             '(9 entries x 4 stops x 8 exits) + 208 expanded RR (remaining 26 entry definitions x 1.5xATR stop x 8 exits). '
             'Trimming: expanded families got only the 1.5xATR stop, not all 4 stop variants. No family dropped.')
lines.append('- Entries: MA-cross trend (incl. long/short 20/100), Donchian, ADX, ADX+MA, RSI/Bollinger/z-score/stochastic '
             'reversion, Bollinger squeeze, ATR breakout, ROC momentum, MACD, London range breakout (both directions), '
             'engulfing/pin-bar, VWAP deviation, H4 MTF pullback, weekly trend/momentum/RSI/Donchian/Bollinger/dip, dip-buy variants.')
lines.append('- Exits: prior-report exits (position-state / TP-SL) + RR fixed 1R-5R + ladders (50% @1R+BE+50% @2R; '
             'thirds 1/2/3R; fifths 1R->5R trailing).')
lines.append('- Direction: long-only as in prior reports, except daily MA20/100 long/short and London breakout both ways. '
             'For forex long-only = long base currency vs USD (e.g. long USDJPY = short yen).')
lines.append('- Execution: signal on bar close, entry next bar open, no lookahead, one position at a time, SL-first intrabar, '
             'gap through stop/target fills at open.')
lines.append('- Money: $1000 start, risk 1% of current equity/trade, compounding; P&L = equity x 1% x R_net. '
             'RR/TP-SL trades: R from actual stop distance. Position-state trades: reference risk 1.5xATR(14)/entry — '
             'no hard stop exists, so R is uncapped (best-config single trades reach +38R SOL, +94R BNB, +243R DOGE) '
             'and expectancy R is not directly comparable to capped RR configs. Equity floored at $0.')
lines.append('- Costs round-trip: forex/gold 0.02% W1/D1/H4, 0.03% H1/M15; crypto 0.20% all TFs (10x forex daily). '
             'No slippage/funding/swap modelled — forex swap and crypto spreads would hurt further, esp. M15/H1.')
lines.append('- Windows by entry date: IS <=2020, OOS 2021+, ALL, walk-forward 2011-14/2015-18/2019-22/2023-26 in CSV. '
             'Crypto IS is short (BTC/ETH/BNB ~3.4y, XRP/ADA ~2.7y, DOGE ~1.5y, SOL ~5 months) — IS/OOS split is weak there.')
lines.append('')
lines.append('## Data inventory (summary; full file list in data/README.md)')
lines.append('')
lines.append('| Asset | Symbols | D1 range | Intraday range | Source |')
lines.append('|---|---|---|---|---|')
lines.append('| Forex | EURUSD GBPUSD USDJPY USDCHF AUDUSD USDCAD NZDUSD | 1980/1987/1994/1995 -> 2026-12-02 (per pair) | '
             'H1/H4 2010-11 -> 2026-12-02; M15 2018-11 -> 2026-12-02 | Kaggle MT5 daily + ForexSB/Dukascopy splice; ForexSB intraday |')
lines.append('| Crypto | BTC ETH SOL XRP BNB ADA DOGE (USDT) | listing (2017-08 BTC/ETH ... 2020-08 SOL) -> 2026-12-01 | '
             'same range H1/H4/M15 | Binance public archive data.binance.vision |')
lines.append('| Gold | XAUUSD spot | 2004-06-11 -> 2026-12-02 | H1/H4 2010-02-16->; M15 2018-06-13-> | spot-max existing (Kaggle MT4 + ForexSB) |')
lines.append('')
lines.append('Spot only, no futures. Forex D1 last bar 2026-12-02 partial; crypto through complete 2026-12-01; W1 through 2026-11-27.')
lines.append('')
lines.append('## Breadth: median config, not best config')
lines.append('')
lines.append('| Asset | Configs >=10 OOS tr | OOS-positive share | Median OOS expR | Median OOS $1000-> | IS+OOS both positive |')
lines.append('|---|---:|---:|---:|---:|---:|')
for asset in ['forex', 'crypto', 'gold']:
    n, pos, med, medfin = breadth[asset]
    lines.append(f"| {asset} | {n:,} | {pos:.0%} | {med:+.3f} | {money(medfin)} | {both_share[asset]:.0%} |")
lines.append('')
lines.append('Per-symbol OOS-positive share: ' + ', '.join(
    f"{sym} {(o10[o10.symbol==sym].expectancy_r>0).mean():.0%}" for sym in ORDER) + '.')
lines.append('')
lines.append('## Median OOS expectancy R by exit type')
lines.append('')
lines.append('| Asset | ' + ' | '.join(exit_med.columns) + ' |')
lines.append('|---|' + '---:|' * len(exit_med.columns))
for asset in ['forex', 'crypto', 'gold']:
    lines.append(f"| {asset} | " + ' | '.join(f"{exit_med.loc[asset, c]:+.3f}" for c in exit_med.columns) + ' |')
lines.append('')
lines.append('Ladders again trail fixed RR at the median (same as gold RR report): partial+breakeven buys win rate, costs expectancy.')
lines.append('')
lines.append('## Median OOS expectancy R by timeframe')
lines.append('')
lines.append('| Asset | ' + ' | '.join(tf_med.columns) + ' |')
lines.append('|---|' + '---:|' * len(tf_med.columns))
for asset in ['forex', 'crypto', 'gold']:
    lines.append(f"| {asset} | " + ' | '.join(f"{tf_med.loc[asset, c]:+.3f}" for c in tf_med.columns) + ' |')
lines.append('')
lines.append('M15/H1 are the worst everywhere (costs + noise); W1/D1 trend is where any signal lives.')
lines.append('')
lines.append('## Median OOS expectancy R by family (all assets pooled, >=10 OOS trades)')
lines.append('')
lines.append('| Family | n | Median expR | Positive share |')
lines.append('|---|---:|---:|---:|')
for fam_name, row in fam.iterrows():
    lines.append(f"| {fam_name} | {int(row.n)} | {row.med:+.3f} | {row.pos:.0%} |")
lines.append('')
lines.append('Trend/breakout families (ATR breakout, MACD, MA-cross L/S, weekly trend, ROC, Donchian) sit at/above zero; '
             'reversion/intraday families (RSI, Bollinger fade, stochastic, VWAP, London, engulfing/pin) are negative at the median. '
             'London breakout and engulfing/pin: 0% OOS-positive at >=10 trades.')
lines.append('')
lines.append('## Caveats')
lines.append('')
lines.append('- **Multiple testing:** 536 configs x 15 symbols; best-by-OOS selection inflates every headline number. '
             'Median/breadth stats above are the honest read.')
lines.append('- **Bull-beta:** crypto/gold OOS contains strong bull legs; long-only trend expectancy there is partly market beta, '
             'and buy-hold usually made far more (with -80% to -96% drawdowns). Forex pairs have no drift, and the same families mostly fail.')
lines.append('- **Survivorship:** the 7 cryptos are today\'s majors; dead 2017-18 alts are absent, flattering crypto results.')
lines.append('- **Uncapped R:** position-state configs have no stop; a single +243R DOGE trade drives its best-config table. '
             'Live, gap/liquidity risk on such trades is real and unmodelled beyond costs.')
lines.append('- **Costs optimistic:** no slippage, swap/funding, spread widening; crypto 0.20% RT assumed flat.')
lines.append('- **Data splices:** forex D1 Kaggle->ForexSB splice 2023-01 (cross-check median diff <0.012%); '
             'gold D1 splice 2026-02; Binance USDT pairs (USDT depeg risk ignored).')
lines.append('- Small samples: several best configs have 10-17 OOS trades (SOL 10, AUDUSD 10, GBPUSD 12).')
lines.append('')
lines.append('## Files / reproducibility')
lines.append('')
lines.append('- `TABLE.md` headline tables; `YEARLY.md` + `yearly.csv` yearly breakdown; `results_multi.csv` '
             '(56,385 rows = 15 symbols x 537 incl. buy-hold x 7 windows); `best_config_trades.csv` trade-level audit for best configs.')
lines.append('- Scripts: `download_data.py`, `fill_crypto_nov.py`, `backtest.py`, `make_tables.py`. '
             'Engine validated against gold RR report (daily Donchian 1.5ATR fixed 5R: IS 55 tr/34.5%/+0.892R, OOS 19 tr/47.4%/+2.043R — exact match).')
lines.append('- Data: `data/` (70 CSVs + README). Existing `../forexsb/` and `../spot-max/` untouched.')
open(os.path.join(BASE, 'REPORT.md'), 'w').write('\n'.join(lines) + '\n')
print('TABLE.md YEARLY.md REPORT.md data/README.md written')
