import pandas as pd, numpy as np, trackB as B, os
OUT=os.path.dirname(os.path.abspath(__file__))
df=pd.read_csv(os.path.join(OUT,"results_all_configs.csv"))

def md_df(t):
    cols=[str(c) for c in t.columns]
    lines=["| "+" | ".join(cols)+" |","| "+" | ".join(["---"]*len(cols))+" |"]
    for _,r in t.iterrows():
        lines.append("| "+" | ".join(str(v) for v in r.values)+" |")
    return "\n".join(lines)
def md_table(sub, cols, rename=None):
    t=sub[cols].copy()
    if rename: t=t.rename(columns=rename)
    return md_df(t)

COLS=["config","is_avg_per_week","oos_avg_per_week","oos_avg_per_day","oos_pct_days_ge1",
 "oos_pct_weeks_ge5","oos_pct_weeks_pos","oos_median_week","oos_worst_day","oos_worst_week",
 "oos_max_dd_usd","oos_trades_per_day","oos_win_pct","oos_avg_win","oos_avg_loss",
 "oos_expectancy","oos_final_equity","oos_ruin"]
REN={"config":"config","is_avg_per_week":"IS $/wk","oos_avg_per_week":"OOS $/wk",
 "oos_avg_per_day":"OOS $/day","oos_pct_days_ge1":"%days>=+$1","oos_pct_weeks_ge5":"%wk>=+$5",
 "oos_pct_weeks_pos":"%wk>0","oos_median_week":"med wk $","oos_worst_day":"worst day $",
 "oos_worst_week":"worst wk $","oos_max_dd_usd":"maxDD $","oos_trades_per_day":"tr/day",
 "oos_win_pct":"win%","oos_avg_win":"avg win $","oos_avg_loss":"avg loss $",
 "oos_expectancy":"exp $/tr","oos_final_equity":"final $","oos_ruin":"ruin"}

def top(rule,n=10,is_pos=False):
    sub=df[(df.scope=="COMBINED")&(df.rule==rule)]
    if is_pos: sub=sub[sub.is_avg_per_week>0]
    return sub.sort_values("oos_avg_per_week",ascending=False).head(n)

# ---- trades for top5 combined (first1_liq) + top5 per-symbol (max1) ----
def trades_for(cid, scope, rule):
    raw,tf=B.rerun_config(cid)
    if scope=="COMBINED":
        allraw=[t for v in raw.values() for t in v]
        kw=dict(max_per_day=1,per_symbol_day=False,max_conc=3,tie="liq")
    else:
        allraw=raw[scope]; kw=dict(max_per_day=1,per_symbol_day=True,max_conc=1)
    frames=[]
    for w,win in B.WINDOWS(tf).items():
        taken,ruin=B.apply_rules(allraw,win,**kw)
        if not taken: continue
        f=pd.DataFrame(taken); f["window"]=w; f["config"]=cid; f["scope"]=scope; f["rule"]=rule
        frames.append(f)
    return pd.concat(frames) if frames else pd.DataFrame()

frames=[]
for cid in top("combined_first1_liq",5).config:
    frames.append(trades_for(cid,"COMBINED","combined_first1_liq"))
ps=df[df.rule=="max1_day_sym"].sort_values("oos_avg_per_week",ascending=False).head(5)
for _,r in ps.iterrows():
    frames.append(trades_for(r.config,r.scope,"max1_day_sym"))
tr=pd.concat(frames)
tr["signal_dt"]=pd.to_datetime(tr.signal_time,unit="s")
tr["entry_dt"]=pd.to_datetime(tr.entry_time,unit="s")
tr["exit_dt"]=pd.to_datetime(tr.exit_time,unit="s")
tr=tr[["config","scope","rule","window","symbol","signal_dt","entry_dt","exit_dt","direction",
       "entry","exit","sl","tp","pnl","risk_usd","reason","both_hit","strength","bars_held","equity_before"]]
tr.to_csv(os.path.join(OUT,"top5_trades.csv"),index=False)

# ---- yearly walk-forward (fixed params, by exit year) for key configs ----
def yearly(cid):
    raw,tf=B.rerun_config(cid); allraw=[t for v in raw.values() for t in v]
    rows=[]
    for w,win in B.WINDOWS(tf).items():
        taken,ruin=B.apply_rules(allraw,win,max_per_day=1,per_symbol_day=False,max_conc=3,tie="liq")
        if not taken: continue
        f=pd.DataFrame(taken); f["year"]=pd.to_datetime(f.exit_time,unit="s").dt.year; f["window"]=w
        g=f.groupby(["window","year"]).agg(trades=("pnl","size"),pnl=("pnl","sum"),
            win_pct=("pnl",lambda x:round((x>0).mean()*100,1))).reset_index()
        g["config"]=cid; rows.append(g)
    return pd.concat(rows)

key_configs=["gold_ny_mom_h1_atr1.5_rr2","or_london_m15_fix30_rr3","or_london_m15_fix50_rr1.5",
             "ema_pull_h1_atr1.5_rr2"]
yr=pd.concat([yearly(c) for c in key_configs])
yr["pnl"]=yr.pnl.round(2)

# ---- step-up ----
def stepup(cid):
    raw,tf=B.rerun_config(cid); allraw=[t for v in raw.values() for t in v]
    rows=[]
    for w,win in B.WINDOWS(tf).items():
        for step in [False,True]:
            t,ruin=B.apply_rules(allraw,win,max_per_day=1,per_symbol_day=False,max_conc=3,tie="liq",lot_stepup=step)
            s=B.stats(t,tf,w,ruin)
            rows.append(dict(config=cid,window=w,variant="stepup" if step else "fixed0.01",
                trades=s["n_trades"],avg_per_week=s["avg_per_week"],final=s["final_equity"],
                ruin=ruin,worst_day=s["worst_day"],max_dd=s["max_dd_usd"],
                max_lot=round(0.01*max([x["lot_mult"] for x in t],default=1),2)))
    return pd.DataFrame(rows)
su=pd.concat([stepup("gold_ny_mom_h1_atr1.5_rr2"),stepup("or_london_m15_fix30_rr3")])

# ---- aggregates ----
fam=df[(df.scope=="COMBINED")&(df.rule=="combined_first1_liq")].groupby(["family","tf"]).agg(
    configs=("config","size"),median_oos_wk=("oos_avg_per_week","median"),
    best_oos_wk=("oos_avg_per_week","max"),oos_pos=("oos_avg_per_week",lambda x:int((x>0).sum())),
    oos_ruin=("oos_ruin","sum"),median_is_wk=("is_avg_per_week","median")).round(3).reset_index()\
    .sort_values("median_oos_wk",ascending=False)
rules=df[df.scope=="COMBINED"].groupby("rule").agg(configs=("config","size"),
    median_oos_wk=("oos_avg_per_week","median"),best_oos_wk=("oos_avg_per_week","max"),
    oos_pos=("oos_avg_per_week",lambda x:int((x>0).sum())),oos_ruin=("oos_ruin","sum"),
    median_tr_day=("oos_trades_per_day","median")).round(3).reset_index()
ref=df[(df.reference==True)&(df.scope=="COMBINED")]
best=top("combined_first1_liq",1).iloc[0]; best_ispos=top("combined_first1_liq",1,True).iloc[0]
n_first1=len(df[(df.scope=="COMBINED")&(df.rule=="combined_first1_liq")])
pos_first1=int((df[(df.scope=="COMBINED")&(df.rule=="combined_first1_liq")].oos_avg_per_week>0).sum())
both_pos=int(((df[(df.scope=="COMBINED")&(df.rule=="combined_first1_liq")].oos_avg_per_week>0)&
              (df[(df.scope=="COMBINED")&(df.rule=="combined_first1_liq")].is_avg_per_week>0)).sum())

with open(os.path.join(OUT,"TRACKB.md"),"w") as f:
    f.write(f"""# Track B — micro-account ($100, fixed 0.01 lot) intraday backtests

**Headline verdict: the $5–6/week target is NOT reached by any ~1-trade/day
config.** Best OOS combined first-1/day config averages **${best.oos_avg_per_week:.2f}/week**
({best.config}), and it *ruined in-sample* with gold ATR risk of $9 median /
up to $151 per trade — not a usable $100-account config. The best config that
was also IS-positive, **{best_ispos.config}**, averages
**${best_ispos.oos_avg_per_week:.2f}/week OOS** ({best_ispos.oos_pct_weeks_ge5:.1f}% of weeks >= +$5,
median week ${best_ispos.oos_median_week:.2f}, worst week ${best_ispos.oos_worst_week:.2f},
max DD ${best_ispos.oos_max_dd_usd:.2f} on $100 start). Only trading ~4.4x/day across all
symbols (combined_all_max3, asian_h1_atr1.5_rr2) approaches the target at
$4.69/week OOS — with IS ruin, worst day -$135 and max DD $509. That is not
the ~1/day intraday frame and not survivable sizing. **Demo/paper only;
nothing here is proven. All P&L is gross — charges/swap NOT calculated
(user instruction), so real results would be worse.**

## Setup / conventions (exact)

- Capital $100 fresh at each window start; fixed 0.01 lot; long+short;
  RR>=1 always; no martingale/grid/averaging-down. Crypto skipped.
  Symbols EURUSD USDJPY GBPUSD AUDUSD USDCAD XAUUSD **spot** (never GC=F),
  canonical loader `research/engine.py:load_canonical`.
- $ P&L at 0.01 lot: EUR/GBP/AUD `1000*(exit-entry)*dir` ($0.10/pip);
  USDJPY/USDCAD `1000*(exit-entry)*dir/exit_price`
  (USDJPY pip = 10/price ≈ $0.062 at 161; USDCAD pip = 0.1/price ≈ $0.069 at 1.44);
  XAUUSD `$1 per $1 move` (1 oz). Fixed-SL tiers: forex 20/30/50 pips =
  gold $2/$3/$5 SL distance.
- Intraday headline: signal on bar close, entry next bar open, SL/TP checked
  intrabar on same-TF bars, **both-hit = SL first** (conservative), gap
  through SL/TP fills at open, one position/symbol/config, **forced exit at
  close of last bar starting before 21:00 UTC same day** (M15 20:45 / H1 20:00
  bar), no overnight. Signal hours restricted per family (below), Mon–Fri only.
  Fixed UTC session hours, **no DST adjustment** (London/NY clock shifts not modelled).
- Windows: IS <= 2020-12-31, OOS 2021-01-01 → 2026-12-10. IS start 2011-01-01
  for H1 (data from 2010-11) but **2019-01-01 for M15** (data from 2018-11) —
  M15 IS is only 2 years, H1 IS 10 years; IS comparisons across TF are not
  like-for-like. OOS is identical for all (311 ISO weeks, 1,550 weekdays).
- Weekly/daily stats: P&L assigned by **exit date**; denominators are **all**
  calendar ISO weeks / all Mon–Fri weekdays in the window (zero-trade weeks
  and days included) — avg $/week, median week, %weeks>=+$5, %weeks>0,
  avg $/day, %days>=+$1, worst day/week all on that basis.
- Max DD: realized-equity curve stepped daily by exit date (open-position MTM
  not included — intraday positions are flat by 21:00 UTC, so this is exact
  at day granularity for intraday configs; reference D1/W1 DD is realized-only).
- Ruin: if realized equity < $20 before an entry, no further trades in that
  window (flagged). Combined: max 3 concurrent, one/symbol; margin otherwise
  ignored. Note raw per-symbol trade lists assume one position/symbol; a trade
  skipped by combined concurrency/ruin does not resurrect later signals that
  were blocked by it in the raw list (conservative approximation).
- Combined ~1/day ranking rule (ex-ante, no hindsight): **first signal
  chronologically each day**; simultaneous signals tie-broken either by
  pre-set liquidity priority EUR>GBP>JPY>AUD>CAD>gold (`combined_first1_liq`,
  headline) or by strongest |close−level|/ATR known at signal close
  (`combined_first1_strong`). Strongest-tie was *worse* (median OOS
  −$0.26/wk, 123/240 ruin vs liq median −$0.07/wk, 102/240 ruin) — big
  breakouts at the first time slot are not better entries here.

## Grid (240 intraday config definitions + 2 reference)

20 family×TF combos × 12 exit configs. Exit grid per combo: fixed30 × RR
1/1.5/2/3; fixed20 and fixed50 × RR 1.5/2; ATR1.0 and ATR1.5 × RR 1.5/2
(ATR14, ewm). Families (signal bar close → next open):

| family | TF | definition |
|---|---|---|
| asian | H1,M15 | Asian range 00–07 UTC; first close beyond range+0.05ATR 07–16 UTC, 1/day/dir |
| london_ny | H1,M15 | London range 07–13 UTC; first close beyond 13–20 UTC, 1/day/dir |
| or_london | M15 | Opening range 07–08 UTC; breakout close 08–16 UTC, 1/day/dir |
| or_ny | M15 | Opening range 13–14 UTC; breakout close 14–20 UTC, 1/day/dir |
| vwap | H1,M15 | Session VWAP from 00 UTC (typical price × volume); EMA50>EMA200 trend, pullback to VWAP+0.1ATR, close back trend-side above prev high (mirror short), 07–20 UTC |
| ema_pull | H1,M15 | EMA50 vs EMA200 trend, pullback to EMA21+0.3ATR, resume close beyond prev bar extreme, 07–20 UTC |
| donch10 / donch20 | H1,M15 | Close beyond prior 10/20-bar range, 07–20 UTC, cooldown 8/16 bars/dir |
| sr_retest | H1,M15 | Confirmed fractal swing (k=2) close-break, retest within 15 bars holds, 07–20 UTC |
| pdhl | H1,M15 | Close beyond previous weekday high/low, 07–20 UTC, 1/day/dir |
| gold_ny_mom | H1,M15 | XAUUSD only: Donchian10 break 13–20 UTC |
| REF_donch20 | D1,W1 | Reference only: Donchian20, SL1.5ATR, RR2, timeout 60/52 bars, overnight allowed |

VWAP volume caveat: forex volume is tick volume (usable as activity proxy,
with occasional spikes); **gold volume is near-constant (≈15/M15 bar, 60/H1)
so gold VWAP ≈ TWAP** — gold VWAP signals are not volume-based in any real sense.

Rule variants evaluated for every config (rows in CSV): per-symbol
max1/day, max2/day, max2/day+stop-for-day (no new entry after day realized
P&L >= +$2 or <= −$3); combined all-symbols max3 concurrent (max1/day/symbol),
first1/day (liq + strong tie-breaks), first2/day, first2/day+stop-for-day.
CSV: {len(df)} rows = 240 configs × (per-symbol + combined rule variants) + reference.

## Combined first-1/day (headline, liq tie-break) — top 10 by OOS $/week

{md_table(top('combined_first1_liq',10),COLS,REN)}

**Selection-bias flag:** ranking 240 configs by OOS $/week inflates the top.
{pos_first1}/240 configs are OOS-positive, only {both_pos}/240 positive in both IS and OOS,
median config −$0.07/week OOS and 102/240 ruin OOS. The top row ruined IS
in 55 trades (2011) and its OOS is concentrated in 2026 (+$360 of +$553);
its median risk is $9.20/trade (9% of capital) with single-trade losses of
−$110/−$93 — on a real $100 account that sizing is the story, not the average.

## Best IS-positive combined first-1/day — top 10

{md_table(top('combined_first1_liq',10,True),COLS,REN)}

Opening-range families are the standouts: **or_london and or_ny M15 both have
all 12 exit configs OOS-positive with median IS-positive** under first1_liq
(or_london median +$0.74/wk OOS, or_ny +$0.40/wk). Even so: ~$1.0–1.1/week average,
only ~29–33% of weeks reach +$5, median week ≈ $0–1.60, max DD $91–130
(≈ starting capital), and IS is just 2019–2020. Gross of all charges.

## Family medians (combined first1_liq, 12 exit configs each)

{md_df(fam)}

## Rule variants (combined, all 240 configs)

{md_df(rules)}

More trades/day raises the best OOS $/week mechanically (first2 best
$3.22/wk, all-max3 best $4.69/wk) but the *median* config gets worse and
ruin counts rise (178–211/240) — extra same-day trades are mostly extra
exposure to a negative-median signal set, and stop-for-day (+$2/−$3) does
not rescue the median. Per-symbol max2/stop-day medians are likewise worse
than max1 (CSV).

## Per-symbol max1/day — top 10 by OOS $/week (selection bias worse: 1,320 rows)

{md_table(df[df.rule=='max1_day_sym'].sort_values('oos_avg_per_week',ascending=False).head(10),['scope']+COLS,dict(REN,scope='symbol'))}

Gold H1 ATR configs dominate per-symbol OOS for the same reason as combined:
ATR-scaled gold risk in 2025–26 is $10–50+/trade, so $/week is mostly a
volatility-sizing artifact. The best IS-positive per-symbol row is
USDJPY or_london_m15_fix50_rr1.5 ($1.40/wk OOS, IS +$0.13/wk, worst day −$4.72).

## Yearly walk-forward (fixed params, first1_liq; P&L $ by exit year)

{md_df(yr.assign(col=yr.window+'_'+yr.year.astype(str)).pivot_table(index='config',columns='col',values='pnl',aggfunc='sum').round(2).reset_index())}

OR-London configs: positive 4 of 6 OOS years, negative 2023 and 2026 —
regime-dependent, not steady $5/week. Gold NY momentum: negative 2021 and
2025, +$360 in 2026 alone.

## Lot step-up vs fixed 0.01

Step-up rule: lot = 0.01 × max(1, floor(realized equity/100)) — 0.02 at
>=$200, 0.03 at >=$300, uncapped; below $100 stays 0.01 (min lot, no
step-down possible). Sizing on realized equity only.

{md_df(su)}

Step-up **ruins the best-OOS config OOS** (equity $2.87 vs $653 fixed):
scaling into gold ATR risk after wins makes the −$110-class loss fatal.
On the IS-positive OR-London config it lifts OOS to $2.79/week but with
worst day −$51 and max DD $1,056 at 0.17 lot — still below the $5–6/week
target and with drawdown ~10x starting capital. Step-up is leverage on an
unproven edge, not a fix.

## Reference rows (D1/W1 Donchian20, overnight — not headline)

{md_table(ref,['config']+COLS[1:],REN)}

Fixed 0.01 lot with 1.5×ATR daily/weekly stops risks $10–50+/trade on $100:
both reference combined rows ruin IS and OOS. Overnight Donchian at this
lot size is simply oversized for $100.

## Files

- `results_all_configs.csv` — all {len(df)} rows (config × scope × rule, IS+OOS stats).
- `top5_trades.csv` — trades (IS+OOS) for top-5 combined first1_liq configs
  and top-5 per-symbol max1 rows, with entry/exit/SL/TP/$ P&L/risk/reason.
- `trackB.py` — engine + grid; `make_report.py` — this report + trades CSV.

## Caveats

Gross P&L only (no spread/slippage/swap, per instruction) — at ~1 trade/day
with expectancy ≈ +$0.22/trade on the best IS-positive config, realistic
execution costs could erase most or all of it. Both-hit=SL-first is
conservative and penalises tight fixed SLs on H1 (gold $2–5 SL vs H1 range).
Fixed-UTC sessions ignore DST. M15 IS is 2 years. 240-config OOS ranking is
selection-biased; family-median and IS+OOS-positive counts are the honest
summary: **median intraday config loses money and ~42% ruin OOS at fixed
0.01 lot on $100; the least-bad family (London opening-range breakout,
M15) makes ~$1/week gross, not $5–6.** Demo/paper only.
""")
print("wrote TRACKB.md, top5_trades.csv rows",len(tr))
print(su.to_string(index=False))
