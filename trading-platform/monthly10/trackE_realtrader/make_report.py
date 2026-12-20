#!/usr/bin/env python3
import os
import pandas as pd, numpy as np
OUT=os.path.dirname(os.path.abspath(__file__))
res=pd.read_csv(os.path.join(OUT,'configs.csv'))
def tbl(df, cols, rename=None):
    d=df[cols].copy()
    for c in d.columns:
        if d[c].dtype.kind=='f': d[c]=d[c].round(3)
    if rename: d=d.rename(columns=rename)
    hdr='| '+' | '.join(d.columns)+' |'
    sep='| '+' | '.join(['---']*len(d.columns))+' |'
    rows=['| '+' | '.join(str(x) for x in r)+' |' for r in d.itertuples(index=False)]
    return '\n'.join([hdr,sep]+rows)
cols=['tf','setup','cap','exit','n','win','expR','total','usd_week','m_ge10','m_pos','m_worst','maxdd','half1y','avg_risk','is_expR','oos_expR']
abl=res[(res.exit=='struct_next')&(res.cap=='cap10')]
exc=res[(res.cap=='cap10')&res.setup.isin(['full_vol_conf','a_sweep','c_ob_retest'])&
        res.exit.isin(['struct_next','struct_next_any','struct_next_trail','trail_only','partial_BE_next','partial_BE_trail','fixed_RR2'])]
top_oos=res[res.n>=300].sort_values('oos_expR',ascending=False).head(10)
top_tot=res[res.n>=300].sort_values('total',ascending=False).head(10)
with open(os.path.join(OUT,'TRACKE_REPORT.md'),'w') as f:
    f.write(f"""# Track E — Real-trader intraday setup test (structure-based exits headline)

Demo/paper only. No guarantee. Charges/swap not calculated (user rule); spread sensitivity alag se diya hai.
Capital $100, 0.01 lot, long+short, 1 trade/day portfolio cap (sab symbols mila ke, din ka pehla signal),
same-day exit, flat 21:00 UTC, entries 07:00–19:59 UTC (London/NY).
Symbols: EURUSD, GBPUSD, AUDUSD, USDCAD, USDJPY, XAUUSD **spot** (futures nahi). Timeframes M15 + H1.
Data: ForexSB/Dukascopy primary (`~/workspace/forex-gold/forexsb/`) + `~/workspace/trading-platform/data/*_refresh_*.csv` gap merge.
M15: 2018-06/11 → 2026-12-11 (~8.5 saal); H1: 2010-02/11 → 2026-12-11 (~16.8 saal).

## Verdict pehle (plain)

1. **Monthly +10% reliably nahi aaya kisi bhi structure-based config me.** Sabse saaf headline config
   (M15 full setup, swing SL, next-level TP) me **0/98 months** +10% tak pahunche — kyunki swing SL ka
   median risk sirf ~$0.56 (M15) / ~$0.98 (H1) hai $100 par. 0.01 lot par structure risk itna chhota hai
   ki mahine me +$10 ke liye ~15-20 net R chahiye, jo 1 trade/day par nahi banta.
2. Monthly +10% wale months sirf un configs me dikhe jahan per-trade risk bada tha (fixed $5 SL reference,
   ya no-cap bade swing) — wahan 31-41% months >=+10% aaye, lekin max DD $116–$245 (capital se bada),
   worst month -$43 se -$104, aur 1-year halving probability 26-36%. Matlab +10% months kharide gaye
   ruin risk se, edge se nahi.
3. **Expectancy lagbhag zero ke aas-paas hai.** 576 configs me median expR setup-wise -0.025 se +0.002,
   sirf 33% configs full-period expR>0. Best numbers selection-inflated hain (576 correlated configs).
4. Exit style me **trailing stop sabse kam bura** raha (median expR +0.032 across configs),
   partial-book+breakeven sabse kharab (median -0.063 next-level version) — win rate badhta hai,
   expectancy girti hai. Ye pehle ke ladder result se consistent hai.
5. **Volume-decline filter gold par kaam hi nahi kar sakta:** XAUUSD tick volume CSV me constant hai
   (M15 par 15/bar, H1 par 60/bar — placeholder/capped). Full setup (vol+conf) me gold trades lagbhag
   zero hain (vol_ok rate 0.04%). Forex tick volume broker tick-count proxy hai, real volume nahi.

## Setup definitions (exact, no lookahead)

- **S/R zone:** fractal swing high/low (k=3 bars dono taraf), swing **3 bars baad confirm** hota hai,
  tabhi zone ban sakta hai. Zone = confirmed swings ka cluster (lookback M15 384 bars / H1 240 bars,
  tolerance 0.20×ATR14, kam se kam 2 swings cluster me). Touch: price zone me aaye, pichhla bar zone se
  bahar tha (first touch), aur pichhle 10 bars me price zone se >=1 ATR door tha (approach, range-on-zone nahi).
- **Volume decline:** approach ke last 3 bars ka avg tick volume < usse pehle 10 bars ke avg ka 0.90×.
- **Confirmation candle:** bullish/bearish engulfing, pin bar (wick >=2× body, close range ke top/bottom 40% me),
  ya zone pierce karke close wapas zone ke paar (reclaim). Entry **next bar open**.
- **SL (structure):** touch sequence ke last swing low/high ke paar + buffer (0.08×ATR, min gold $0.30 / forex 3 pips).
  Per-trade risk $ me stated hai (avg_risk column). Risk caps: `cap5` (>$5 skip), `cap10` (>$10 skip), `nocap`.
  Minimum risk $0.50 se kam wale micro-SL trades skip (noise). Median swing risk M15 $0.56, H1 $0.98;
  risk >$5 sirf 1.6% (M15) / 3.9% (H1) signals me, >$10 sirf 0.3% / 1.1% me — cap rarely bind karta hai.
- **TP headline (structure):** next opposite S/R zone. Agar next level 1R se paas hai to trade **skip**
  (RR>=1 rule) — ye **48.6%** base signals ko skip karta hai, kyunki next level/SL ratio ka median sirf 1.36 hai.
  `struct_next_any` variant bina skip ke leta hai (avg realized RR ~0.73-0.94, expectancy negative — chhota target/bada SL trap confirm).
- **Trailing:** +1R favorable extreme ke baad stop = max favorable − 1R, bar-close par update, intrabar check purane stop se.
  `trail_only` me koi fixed TP nahi, sirf trail + 21:00 time exit. `struct_next_trail` = next-level TP + trail dono.
- **Partial+BE:** +1R par 50% book, SL breakeven, baaki next level (`partial_BE_next`) ya trail (`partial_BE_trail`).
  Partial wale bar me TP touch ho to remainder continue (conservative), SL+partial same bar ho to SL-first.
- **Fixed reference only:** SL exactly $5 distance (gold $5, EUR/GBP/AUD 50 pips, USDCAD/USDJPY pip-value adjusted
  ~67/75 pips), TP $10/$15/$25 (RR 1:2/1:3/1:5). `struct_RR2/3/5` = swing SL + fixed RR multiple (secondary).
- **ICT variants:** (a) `a_sweep` zone pierce + reclaim close; (b) `b_fvg_mss` touch ke baad MSS
  (5-bar high/low break) phir FVG formation par entry next open (limit-entry simplification stated);
  (c) `c_ob_retest` displacement candle (body>=0.8 ATR, 5-bar break) se pehle ki opposite candle = order block,
  retest + confirmation close par entry. Mirror shorts sab me.
- **Intrabar ordering:** SL-first conservative (ek bar me SL+TP dono to SL). Gap-through-SL par exit stop price par
  capped hai (thoda optimistic). Time exit: 21:00 se pehle ke last bar ke close par.
- **Metrics:** win%, expectancy R aur $, $/day aur $/week (252/52 per year), monthly $ (= % on $100) distribution
  saare calendar months par (zero-trade month = 0), worst month, max DD $, Monte Carlo 1-year bootstrap
  (2000 paths, fixed $ per trade kyunki lot fixed hai) ruin (<=0) / halving (<=50) probability,
  IS (<2021) vs OOS (2021+) expectancy. Breakeven win rate: RR2 = 33.3%, RR3 = 25%, RR5 = 16.7% —
  lekin time-exit ki wajah se realized avg win/loss hi asal breakeven deta hai (realized_RR column).

## Ablation — har piece ka contribution (headline exit: swing SL + next-level TP, cap10)

{tbl(abl, cols)}

Padhna: M15 par full (vol+conf) base se behtar hai (expR +0.042 vs -0.019, OOS +0.111 vs -0.074) lekin
IS expR -0.165 hai — regime-dependent, proven nahi. H1 par koi piece consistently positive nahi.
Volume akela (e) aur confirmation akela (f) dono base se kharab ya barabar — contribution sirf combination
me dikhta hai aur wo bhi IS/OOS sign flip ke saath. Sweep (a) struct_next par negative; FVG (b) sabse kharab;
OB (c) M15 OOS +0.081 lekin IS -0.326. **Koi ICT piece akela edge nahi deta.**
Gold volume waived variant (`full_goldvolwaived`) M15 par bahut kharab (-0.136) — gold S/R bounce bina
volume filter ke paisa dubota hai; H1 par ~zero.

## Exit-style comparison (cap10, full / sweep / OB)

{tbl(exc, cols)}

Trailing (`trail_only`, `struct_next_trail`) har setup me struct_next se behtar ya barabar expectancy deta hai
aur win rate ~46-51% tak le jata hai (avg win ~ avg loss, realized RR ~1.0-1.2). Partial+BE win rate badhata
hai lekin expectancy sabse zyada girata hai. Fixed $5 reference (fixed_RR2) full/sweep par negative hai —
50-pip SL intraday noise me fasta hai; sirf OB setup par positive dikha (neeche).

## Best configs (selection-inflated — 576 configs me se top, sach mat mano)

Top by OOS expectancy (n>=300):
{tbl(top_oos, cols)}

Top by total $ (n>=300):
{tbl(top_tot, cols)}

### Teen candidates detail se

**1. Headline structure config — M15 full_vol_conf, cap10, struct_next:** n=497, win 39.2%, expR +0.042,
total +$15.38 / 8.5 saal ($0.035/week), avg risk $0.79, monthly >=+10%: **0/98 months**, positive months 55.1%,
worst month -$8.19, max DD $24.76, halving prob 0%. IS expR -0.165, OOS +0.111. Gold trades ~zero (volume data).
Spread sensitivity: $0.10/trade cost hi total ko -$34 kar deta hai. Ye "safe lekin bekaar" config hai —
risk itna chhota ki monthly 10% mathematically door hai.

**2. Best structure-exit candidate — H1 a_sweep, cap5, trail_only:** n=3389, win 45.7%, expR +0.065,
total +$329 / 16.8 saal ($0.38/week), avg risk $1.37, monthly >=+10%: 34/202 (16.8%), positive 57.9%,
worst month -$24.11, max DD $52.06, halving 1.8%, ruin 0%. OOS expR +0.079. Per-symbol: gold sabse bada
contributor (+$189, expR +0.23, avg risk $2.17), forex mila ke +$121 (own 1/day par expR +0.036).
Gold-only (own 1/day): n=933, expR +0.154, +$267, m>=10% 15.5%, worst -$18.21, DD $54.78.
Lekin $0.10/trade spread cost total ko ~$0 kar deta hai (-$9.58) — edge spread ke barabar hai.
Yearly: 2012/2015/2020/2023/2025 bade saal, beech me flat/negative saal bhi. Demo/paper candidate se aage nahi.

**3. Fixed reference jo sabse achha dikha — M15 c_ob_retest, cap10, fixed_RR2 ($5 SL / $10 TP):**
n=2169, win 48.3% (breakeven 33.3% se upar, lekin 69% exits TIME par hain, TP sirf 6.8%),
expR +0.035, total +$381, $0.86/week, monthly >=+10%: 37/103 (35.9%), positive 60.2%, worst month -$43.10,
max DD $116.21, halving 25.9%, ruin 3.8%. Profit 2024-25 me concentrated (+$233 of +$381);
gold-only version negative hai (-$210), pooled me gold +$177 — 1/day selection ka artifact/regime.
$0.20/trade cost par total negative. **Monthly 10% yahan aata hai, lekin $100 account par DD capital se
bada hai — asal me account pehle khatam hota.**

No-cap OB struct_RR5 total +$531 dikhata hai lekin worst month -$103.50, DD $211.99, halving 35.7% —
bade gold swings (avg gold risk $4.08, kuch trades >>$10) ka khel hai, 2025 akela +$231.

## Monthly 10% ka seedha jawab

- Structure risk (median $0.56-$0.98/trade, 1 trade/day): +10% month **0-17% months** me, config par depend.
  Sabse saaf headline config me 0%. Best trail candidate me 16.8% months, median month sirf +$1.11.
- Fixed $5 risk reference: 36-41% months >=+10%, lekin worst month -43% aur halving chance ~26-30%/saal.
- Matlab: 0.01 lot + $100 par ya to risk itna chhota hai ki 10% month banta nahi, ya risk itna bada hai
  ki account survive nahi karta. Beech ka koi config is test me nahi mila jo dono kare.

## Limitations

- Tick volume broker proxy hai; gold ka constant/placeholder hai — volume filter gold par meaningless.
- S/R zone definition ek specific choice hai (fractal k=3, cluster>=2, tol 0.2 ATR); doosri definition
  numbers badlegi, lekin 576 configs ka overall pattern (median ~zero) definition se bada hai.
- FVG entry market-next-open hai, limit-at-FVG nahi. OB standalone hai (support confluence nahi manga).
- 1 trade/day = din ka pehla signal (London open bias). Per-symbol 1/day alag hoga.
- SL-first conservative hai; gap-through-SL optimistic capped hai. Spread/swap/slippage included nahi
  (sensitivity upar: $0.10-0.20/trade hi zyadatar edge kha jata hai).
- 576 correlated configs — top rows selection-inflated hain, OOS bhi selection ke baad ka hai.

## Files

- `configs.csv` — saare 576 configs, saare metrics
- `ablation_struct_next_cap10.csv`, `exit_compare_cap10.csv`
- `signals.csv` — saare raw signals (139k) vol/conf attributes ke saath
- `trades_*.csv`, `monthly_*.csv` — 5 candidate configs ke trades + monthly PnL
- `trackE_engine.py` (signal generation), `trackE_analysis.py` (exits+metrics), `trackE_detail.py`, `make_report.py`
""")
print('report written')
