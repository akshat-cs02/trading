import pandas as pd, numpy as np, os
OUT=os.path.dirname(os.path.abspath(__file__))
df=pd.read_csv(os.path.join(OUT,"all_configs.csv"))
rules=pd.read_csv(os.path.join(OUT,"rule_variants.csv"))
tt=pd.read_csv(os.path.join(OUT,"top_trades.csv"))
s=df[df.scope=="symbol"].copy(); cf=df[df.scope=="combined_first1"].copy()
def f(x,d=3): return f"{x:.{d}f}"
def tbl(sub, cols):
    hdr="| "+" | ".join(c[0] for c in cols)+" |"
    sep="|"+"|".join("---" for _ in cols)+"|"
    lines=[hdr,sep]
    for _,r in sub.iterrows():
        lines.append("| "+" | ".join(c[1](r) for c in cols)+" |")
    return "\n".join(lines)
top_cf=cf.sort_values("oos_avg_day",ascending=False).head(12)
top_s=s.sort_values("oos_avg_day",ascending=False).head(12)
both_cf=cf[(cf.is_avg_day>0)&(cf.oos_avg_day>0)].assign(mn=lambda x:x[["is_avg_day","oos_avg_day"]].min(axis=1)).sort_values("mn",ascending=False).head(8)
both_s=s[(s.is_avg_day>0)&(s.oos_avg_day>0)].assign(mn=lambda x:x[["is_avg_day","oos_avg_day"]].min(axis=1)).sort_values("mn",ascending=False).head(8)
fam=cf.groupby("family").oos_avg_day.agg(["count","median","max"]).sort_values("median",ascending=False)
symg=s.groupby("symbol").agg(n=("oos_avg_day","count"),med=("oos_avg_day","median"),mx=("oos_avg_day","max"),
                             pos=("oos_avg_day",lambda x:(x>0).mean()*100))
gold8=s[s.family.str.startswith("8_")].sort_values("oos_avg_day",ascending=False)
best=cf.sort_values("oos_avg_day",ascending=False).iloc[0]
best_is_oos=both_cf.iloc[0]
best_sym=top_s.iloc[0]
rule_piv=rules[rules.in_top10==True].pivot_table(index="config",columns="variant",values="oos_avg_day")
rule_tpd=rules[rules.in_top10==True].pivot_table(index="config",columns="variant",values="oos_trades_per_day")
# symbol pnl share for top combined
share_lines=[]
for cfg,g in tt[tt.scope=="combined_first1"].groupby("config"):
    o=g[pd.to_datetime(g.date)>="2021-01-01"]
    share_lines.append(f"- `{cfg}` OOS P&L by symbol: "+", ".join(
        f"{k} ${v:.0f} ({(o.symbol==k).sum()} trades)" for k,v in o.groupby("symbol").pnl.sum().sort_values(ascending=False).items()))


def piv_md(p):
    cols=list(p.columns)
    lines=["| config | "+" | ".join(cols)+" |","|---|"+"|".join("---" for _ in cols)+"|"]
    for i,r in p.iterrows():
        lines.append(f"| `{i}` | "+" | ".join(f"{r[c]:.3f}" if abs(r[c])<10 else f"{r[c]:.2f}" for c in cols)+" |")
    return "\n".join(lines)
md=f"""# Track D — Intraday micro-account deep test ($100, 0.01 lot)

**Verdict plainly: $1/day ($5–6/week) intraday par NAHI mila — best tradable
combined config OOS sirf ${f(best.oos_avg_day)}/day hai, aur wo bhi IS-negative
aur selection-biased hai. Sabse credible (IS+OOS dono positive) combined config
${f(best_is_oos.oos_avg_day)}/day OOS / ${f(best_is_oos.is_avg_day)}/day IS hai —
target ka ~1/5. Median config paisa dubota hai. Demo/paper only, kuch proven nahi.**

## Frame & conventions (exact)

- $100 capital, fixed 0.01 lot, INTRADAY only, same-day exit, flat by 21:00 UTC
  (exit at close of last bar starting <21:00), ~1 trade/day target frame.
- Charges/swap NOT calculated (user rule). RR >= 1 always. Long+short.
  No martingale/grid/averaging-down. Paper tracker / meta-shadow untouched.
- Symbols: EURUSD USDJPY GBPUSD AUDUSD USDCAD XAUUSD **spot** (canonical loader
  `research/engine.py:load_canonical`). M15 from 2019-01-01 (data 2018-11+),
  H1 families from 2011-01-01 (data 2010-11+). End 2026-12-09 (last full day).
- IS <= 2020-12-31 (M15 IS = 2019–2020 only, ~2y — weak; H1 IS = 2011–2020;
  `is1920_avg_day` column in CSV for like-for-like), OOS 2021-01-01→2026-12-09
  (1,545 trading days), yearly OOS in CSV (`y2021..y2026_avg_day`, 2026 partial).
- Signal on completed bar, entry next bar open. Stop-entry variants labelled
  `stopentry`: fill at breakout level, or at bar open if it opens beyond the
  level (gap); entry-bar extremes counted conservatively (both-hit = SL).
- SL/TP intrabar both-hit = SL first. Gap through SL/TP fills at bar open.
- $ P&L 0.01 lot: EUR/GBP/AUD $0.10/pip; USDJPY 10/price $/pip; USDCAD
  0.1/price $/pip (conversion at entry price); gold $1 per $1 move (1 oz).
- Baseline max 1 trade/day/symbol (first signal, non-overlapping).
- Denominator for avg $/day = **all trading days** in period (Mon–Fri dates with
  enough bars; per-symbol for symbol rows, union for combined), including
  no-trade days. Weeks = ISO weeks with >=3 trading days.
- Equity = $100 + cumulative realised P&L at fixed 0.01 lot (can go negative in
  the table = account would have been stopped/ruined in reality; margin not modelled).
  Max DD $ = peak-to-trough of daily realised equity. OOS equity restarts at $100
  on 2021-01-01; IS equity restarts at $100 at IS start.

## Volume / VWAP reliability

Forex volume is tick-count-like (median M15 ~1.0–1.9k, but extreme outliers,
e.g. USDJPY max 16.1M) — usable only as a capped weight (capped at 50,000/bar here).
**Gold volume is constant ~15 per M15 bar / ~60 per H1 bar (a minutes counter,
not volume)** — gold "VWAP" here is effectively TWAP. Session VWAP from 07:00 UTC,
typical price, capped tick volume. VWAP families were mediocre anyway (below).

## Grid (documented)

101 parameter configs × symbols = **561 symbol evaluations** + 92 configs × 4
combined variants = 368 combined evaluations (929 rows in `all_configs.csv`).
SL modes: `fixed20/30/50` = 20/30/50 pips forex, $2/$3/$5 gold;
`opp_cap5` = opposite range edge, capped $5, floor $0.80;
`struct_cap5` = beyond pullback/retest structure, capped $5, floor $0.80;
`atr1.5/atr2` = 1.5×/2× ATR14 of signal bar, clipped $0.50–$6.
RR in {{1, 1.5, 2, 3}} (1.5/3 only on selected structure configs).
Range-width filters: narrow = Asian/London width <=30 pips forex / <=$6 gold;
wide = >=50 pips / >=$10 gold.

1. **Asian range** 00:00–07:00 UTC, breakout close 07:00–10:00:
   filter{{none,narrow,wide}} × SL{{opp_cap5,fixed30,atr1.5}} × RR{{1,2}} (18)
   + RR{{1.5,3}} none/opp_cap5 + stop-entry SL{{opp_cap5,fixed30}} × RR{{1,2}} (4).
2. **London range** 07:00–12:00, breakout 12:00–16:00:
   filter{{none,narrow,wide}} × SL{{opp_cap5,fixed30}} × RR{{1,2}} (12) + RR{{1.5,3}}.
3. **Opening range** first H1: OR07 range 07:00–08:00 break 08:00–12:00;
   OR12 range 12:00–13:00 break 13:00–17:00; each SL{{opp_cap5,fixed30}} × RR{{1,2}}.
4. **VWAP** reclaim (cross back through session VWAP + EMA20/50 trend) and
   VWAP pullback/rejection, 08:00–16:00: SL{{struct_cap5,fixed30,atr1.5}} × RR{{1,2}} each.
5. **EMA20/50 trend pullback** M15 and H1, 07:00–17:00: SL{{struct_cap5,fixed30}} × RR{{1,2}}.
6. **Donchian intraday** M15/H1 × N{{10,20}} close-breakout 07:00–17:00:
   fixed30 × RR{{1,2}} all; + atr2 × RR{{1,2}} for M15.
7. **Prev-day high/low breakout** close 07:00–17:00 (prev full trading day):
   SL{{fixed20,fixed30,fixed50}} × RR{{1,2}} + stop-entry fixed30 × RR{{1,2}}.
8. **Gold NY momentum**: 07:00→12:00 move >= $3/$6 enter 12:00 in direction;
   12:00–13:00 range (min width $2/$4) break 13:00–16:00; fixed30 ($3) × RR{{1,2}}
   (+ one fixed50 RR2). Gold only.
9. **S/R breakout-retest**: prev-day H/L + Asian H/L levels, break then retest
   within 8 M15 bars with rejection close: SL{{struct_cap5,fixed30}} × RR{{1,2}}
   + struct RR{{1.5,3}}.

Rule variants (top-10 combined configs + 8 pre-chosen family representatives,
`rule_variants.csv`): max1/day/symbol pooled, max2/day/symbol pooled,
max2 + stop-day (+$2 / −$3) pooled, combined first-chronological 1/day,
combined first-2/day, combined strongest-signal/ATR 1/day (**oracle timing
upper bound — strongest of the day is only known after the fact, not directly
tradable**), combined all-symbols (<=6/day reference).

## Headline numbers (OOS 2021+, ranked by avg $/day)

### Combined first-chronological 1 trade/day across 6 symbols (the ~1/day frame)

{tbl(top_cf, [("config",lambda r:f"`{r.config}`"),("IS $/d",lambda r:f(r.is_avg_day)),("OOS $/d",lambda r:f(r.oos_avg_day)),("tr/d",lambda r:f(r.oos_trades_per_day,2)),("win%",lambda r:f(r.oos_win_pct,1)),("exp $/tr",lambda r:f(r.oos_expectancy)),("avg win/loss $",lambda r:f"{f(r.oos_avg_win,2)}/{f(r.oos_avg_loss,2)}"),("OOS $/wk avg/med",lambda r:f"{f(r.oos_avg_week,2)}/{f(r.oos_median_week,2)}"),("%d>=+$1",lambda r:f(r.oos_pct_days_ge1,1)),("%d>0",lambda r:f(r.oos_pct_days_pos,1)),("%wk>=$5",lambda r:f(r.oos_pct_weeks_ge5,1)),("worst d/wk $",lambda r:f"{f(r.oos_worst_day,2)}/{f(r.oos_worst_week,2)}"),("final eq $",lambda r:f(r.oos_final_eq,0)),("min eq $",lambda r:f(r.oos_min_eq,0)),("maxDD $",lambda r:f(r.oos_max_dd,0))])}

### Best per-symbol rows (max 1/day in that symbol)

{tbl(top_s, [("sym",lambda r:r.symbol),("config",lambda r:f"`{r.config}`"),("IS $/d",lambda r:f(r.is_avg_day)),("OOS $/d",lambda r:f(r.oos_avg_day)),("tr/d",lambda r:f(r.oos_trades_per_day,2)),("win%",lambda r:f(r.oos_win_pct,1)),("exp $/tr",lambda r:f(r.oos_expectancy)),("OOS $/wk",lambda r:f(r.oos_avg_week,2)),("%wk>=$5",lambda r:f(r.oos_pct_weeks_ge5,1)),("worst d/wk $",lambda r:f"{f(r.oos_worst_day,2)}/{f(r.oos_worst_week,2)}"),("final/min eq $",lambda r:f"{f(r.oos_final_eq,0)}/{f(r.oos_min_eq,0)}"),("maxDD $",lambda r:f(r.oos_max_dd,0))])}

### IS+OOS both positive — most credible subset

Combined (13 of 92 configs IS+OOS positive; ranked by min(IS,OOS)):

{tbl(both_cf, [("config",lambda r:f"`{r.config}`"),("IS $/d",lambda r:f(r.is_avg_day)),("OOS $/d",lambda r:f(r.oos_avg_day)),("tr/d",lambda r:f(r.oos_trades_per_day,2)),("win%",lambda r:f(r.oos_win_pct,1)),("OOS $/wk",lambda r:f(r.oos_avg_week,2)),("%wk>=$5",lambda r:f(r.oos_pct_weeks_ge5,1)),("maxDD $",lambda r:f(r.oos_max_dd,0)),("min eq $",lambda r:f(r.oos_min_eq,0))])}

Per-symbol (144 of 561 rows IS+OOS positive):

{tbl(both_s, [("sym",lambda r:r.symbol),("config",lambda r:f"`{r.config}`"),("IS $/d",lambda r:f(r.is_avg_day)),("OOS $/d",lambda r:f(r.oos_avg_day)),("tr/d",lambda r:f(r.oos_trades_per_day,2)),("win%",lambda r:f(r.oos_win_pct,1)),("maxDD $",lambda r:f(r.oos_max_dd,0))])}

## Yearly OOS avg $/day (top combined + top symbol)

{tbl(pd.concat([top_cf.head(5),top_s.head(3)]), [("scope/sym",lambda r:r.scope if r.scope!="symbol" else r.symbol),("config",lambda r:f"`{r.config}`")]+[(str(y),lambda r,y=y:f(r[f"y{y}_avg_day"],2)) for y in range(2021,2027)])}

2026 is partial (to 9 Dec) and is negative for most top combined configs —
recent regime is worse, not better.

## Family & symbol summary (OOS avg $/day)

Combined-first1 by family (median is the honest centre; max is selection-biased):

| family | configs | median | max |
|---|---|---|---|
""" + "\n".join(f"| {i} | {int(r['count'])} | {r['median']:.3f} | {r['max']:.3f} |" for i,r in fam.iterrows()) + f"""

Per-symbol rows:

| symbol | rows | median | max | % rows OOS>0 |
|---|---|---|---|---|
""" + "\n".join(f"| {i} | {int(r['n'])} | {r['med']:.3f} | {r['mx']:.3f} | {r['pos']:.0f}% |" for i,r in symg.iterrows()) + f"""

- **USDJPY** is the only broadly positive symbol (88% of configs OOS>0) — that is
  largely yen-downtrend/breakout regime beta 2021+, not proof of a universal edge.
  EURUSD median slightly positive; AUDUSD/USDCAD/GBPUSD medians negative.
- **Gold intraday at fixed $2–5 SL is mostly a bleed** (median −$0.18/day, only
  8% of rows OOS>0): $3 SL is tiny vs 2025–26 gold M15 volatility, so trades get
  stopped by noise. The one big gold row (London-range opp_cap5 RR3, $0.28/day)
  is driven by 2025 (+$1.33/day that year; 2021/2023/2026 ~flat/negative) with
  maxDD −$137 and min equity $15 — regime luck, not a $100-account strategy.
- **Gold NY momentum (family 8) failed outright**: all 9 configs OOS negative
  (best {f(gold8.iloc[0].oos_avg_day)}/day, worst {f(gold8.iloc[-1].oos_avg_day)}/day).
- OR12 (NY opening range) and prev-day stop-entry are systematically negative
  combined. OR07 (London opening range) is the only family with positive median
  combined. VWAP/EMA-H1/Donchian-H1 medians negative.

## Rule variants (OOS avg $/day, top-10 combined configs)

""" + piv_md(rule_piv) + """

Trades/day for the same (pooled variants trade every symbol — not the 1/day frame):

""" + piv_md(rule_tpd) + f"""

- Taking **all 6 symbols** (pooled max1) is usually much worse than first-1/day:
  the first-chronological filter is doing real work (earliest breakout of the day
  across symbols), but it was also selected ex-post among variants — treat as
  hypothesis, not proof. Strongest/ATR oracle selection is worse than first-1
  (and not tradable as defined). Combined first-2/day slightly raises $/day for
  the top config (${f(df[df.scope=='combined_first2'].oos_avg_day.max())}/day max)
  at ~2 trades/day and roughly double the drawdown.
- Max2/day/symbol and stop-day +$2/−$3 barely matter for range families (only
  1 signal/day/symbol exists); for EMA-M15 max2 improves pooled −0.18→−0.04/day
  and stop-day gives part of it back (−0.14). No rule variant gets near $1/day.

## Ruin / drawdown reality on $100

- Symbol rows OOS: {(s.oos_final_eq<50).mean()*100:.0f}% end below $50,
  {(s.oos_min_eq<50).mean()*100:.0f}% dip below $50 at some point (starting $100 in 2021).
- Combined-first1: {(cf.oos_final_eq<50).mean()*100:.0f}% end below $50,
  {(cf.oos_min_eq<50).mean()*100:.0f}% dip below $50. Median combined config
  {f(cf.oos_avg_day.median())}/day; only {(cf.oos_avg_day>0).sum()}/92 OOS positive.
- Even the top combined configs have maxDD −$74 to −$161 on a $100 account
  (SL $3–5/trade = 3–5% risk/trade). They survived OOS only because early gains
  built a buffer (min equity still ~$88–94 for the top two). Starting at a peak,
  the same DD wipes the account. Fixed 0.01 lot cannot scale risk down further.

Top combined P&L concentration (OOS):
""" + "\n".join(share_lines) + f"""

## Selection bias & caveats

- 929 evaluations, highly correlated; top rows are inflated by selection.
  IS for M15 is only 2019–2020. Several top OOS configs are IS-negative
  (e.g. the #1 combined prev-day fixed50 RR2: IS {f(best.is_avg_day)}/day).
- No spread/slippage/commission (per user rule for small accounts) — real fills
  would be worse, especially M15 breakout entries and gold.
- Stop-entry intrabar path is approximated conservatively (both-hit=SL, entry-bar
  extremes counted); close-entry is exact at bar granularity.
- USDJPY positivity is regime-dependent; 2026 YTD is negative for most leaders.

## Bottom line vs target

Target avg $1/day = $5–6/week: **not reached by any intraday config** — best
combined ${f(best.oos_avg_day)}/day (${f(best.oos_avg_week,2)}/week, {f(best.oos_pct_weeks_ge5,0)}% of weeks >=$5,
IS-negative), best IS+OOS-positive combined ${f(best_is_oos.oos_avg_day)}/day
(${f(best_is_oos.oos_avg_week,2)}/week), best single-symbol ${f(best_sym.oos_avg_day)}/day
({best_sym.symbol} `{best_sym.config}`, maxDD ${f(best_sym.oos_max_dd,0)}).
Realistic intraday expectation from this grid is roughly **$0.00–0.18/day with
drawdowns comparable to the whole $100** — demo/paper candidates at most:
OR07 fixed30 RR2 combined-first1 and USDJPY Asian-range opp_cap5 variants.
Nothing here is proven; do not run real money on it.

Files: `all_configs.csv` (929 rows, IS/OOS/yearly full metrics),
`rule_variants.csv`, `top_trades.csv` (top-5 symbol + top-3 combined trades),
`trackD.py` (reproducible; ~5 min runtime).
"""
open(os.path.join(OUT,"TRACKD.md"),"w").write(md)
print("written",len(md))
