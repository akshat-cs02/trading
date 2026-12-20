#!/usr/bin/env python3
import pandas as pd, numpy as np, os
OUT = os.path.dirname(os.path.abspath(__file__))
res = pd.read_csv(f"{OUT}/exit_frontier_results.csv")
dec = pd.read_csv(f"{OUT}/decomposition.csv")
def md(d):
    cols=list(d.columns)
    rows=["| "+" | ".join(map(str,cols))+" |","| "+" | ".join(["---"]*len(cols))+" |"]
    for _,r in d.iterrows():
        rows.append("| "+" | ".join(f"{v:.3f}" if isinstance(v,float) else str(v) for v in r)+" |")
    return "\n".join(rows)
def fmt(df, cols):
    return md(df[cols].copy())
L = []
A = L.append
A("# Exit Frontier — win rate vs return, exit engineering grid (RAW, $100 scaling lot)")
A("")
A("**Frame:** RAW calculation only — koi fees/brokerage/spread/swap nahi kata, $1 profit = $1. "
  "$100 start, lot = max(0.01, floor(equity/100) x 0.01) (equity ke saath scale). Demo/paper only, kuch proven nahi. "
  "Signal closed bar par, entry next bar open, first-touch exit, same-bar SL+TP = SL first, "
  "trailing/BE stop same-bar conservative (bar ka favourable extreme pehle aaya maan kar raised stop usi bar me hit).")
A("")
A("**Entry families (entry fixed, sirf exit vary):**")
A("- `london_orb` M15: 07-08 UTC opening range, breakout close 08-12, SL 30 pip / gold $3, portfolio pehla signal 1/day, flat 21:00 UTC. 6 symbols (forex+gold spot).")
A("- `m5_scalp` M5: EMA9 retest, full alignment 9>50>200 (mirror short), SL EMA9 -/+ 0.25ATR, cap 5/day, flat 21:00. **M5 data sirf 2024-02+ hai, isliye IS=2024, OOS=2025+** (2021 split possible nahi).")
A("- `sr_bounce` M15: 24h support/resistance level touch + confirmation candle, swing SL (risk $0.5-5 filter), 1/day portfolio, flat 21:00. TrackE cluster-zone ka simplified version.")
A("- `donchian_d1` D1: Donchian20 breakout, SL 1.5xATR, max hold 90d, 9 symbols (crypto 0.01 coin lot).")
A("")
A(f"**Configs total: {len(res)}** (har family {res.groupby('family').size().to_dict()}). "
  "Exit grid: fixed RR 0.25/0.5/0.75/1/1.5/2/3/5, structure-next (cap 5R), trailing (act/dist 0.5/0.5, 1/1, 1/2, 1/ATR), "
  "partial 50% + breakeven (rest RR2/RR3/trail), BE-only, time-exit caps, time-only. "
  "IS tune / OOS judge: ORB/SR/Donchian IS<2021, OOS 2021-2026; scalp IS 2024, OOS 2025-2026. "
  "Monthly % = month P&L / month-start equity (scaling lot ke saath). Ruin/halve = 12-month bootstrap MC (2000 paths, scaling lot).")
A("")
cols = ["exit","is_expR","oos_n","oos_win","oos_expR","oos_avg_risk","oos_avg_month_pct_base","oos_pct_months_ge10_base",
        "oos_worst_month_base","oos_avg_month_pct","oos_maxdd_pct","oos_final_eq","oos_ruin12","oos_halve12","oos_trades_day","folds_pos"]
for fam in ["london_orb","m5_scalp","sr_bounce","donchian_d1"]:
    sub = res[res.family==fam].sort_values("oos_expR", ascending=False)
    A(f"## {fam} — OOS frontier (expR se sorted; avg_month_pct_base = 0.01 lot fixed $100 base monthly %, avg_month_pct = scaling-lot month-start-equity %)")
    A("")
    A(fmt(sub, cols)); A("")
    isbest = sub.sort_values("is_expR", ascending=False).iloc[0]
    A(f"IS-best (expR) config: `{isbest.exit}` IS expR {isbest.is_expR:+.3f} -> OOS expR {isbest.oos_expR:+.3f}, "
      f"win {isbest.oos_win:.1f}%, avg month {isbest.oos_avg_month_pct:+.2f}%, final ${isbest.oos_final_eq:.0f}.")
    A("")
A("## Fixed-RR frontier sirf (win rate vs return trade-off saaf)")
A("")
fx = res[res.exit.str.match(r"fixed_RR[0-9.]+$")].copy()
fx["rr"] = fx.exit.str.replace("fixed_RR","").astype(float)
piv_w = fx.pivot(index="family", columns="rr", values="oos_win").round(1)
piv_e = fx.pivot(index="family", columns="rr", values="oos_expR").round(3)
piv_m = fx.pivot(index="family", columns="rr", values="oos_avg_month_pct_base").round(2)
A("OOS win %:"); A(""); A(piv_w.reset_index().pipe(md)); A("")
A("OOS expectancy R:"); A(""); A(piv_e.reset_index().pipe(md)); A("")
A("OOS avg monthly % (0.01 lot, $100 base, non-compounding):"); A(""); A(piv_m.reset_index().pipe(md)); A("")
A("## Decomposition — har family ke top-2 OOS configs")
A("")
A(fmt(dec, list(dec.columns))); A("")
# sweet spot: win>=50 and avg_month>0 sorted
sw = res[(res.oos_win>=50)&(res.oos_expR>0)&(res.oos_final_eq>100)].sort_values("oos_expR", ascending=False)
A("## Sweet-spot candidates (OOS win >=50% AND expR>0 AND scaling final equity >$100)")
A("")
A(fmt(sw, ["family"]+cols) if len(sw) else "Koi nahi."); A("")
A("## Caveats (plain)")
A("- Selection bias: 104 configs me se best chunna inflated hai; IS-best ka OOS result upar har family me diya hai, wahi honest judge hai.")
A("- Scalp OOS sirf ~2 saal (2025-26) hai; baaki families ka OOS 2021-26 (~6 saal). Scalp numbers sabse kam reliable hain.")
A("- Entry pre-selection exit-independent rakhi hai (cap/spacing fixed) taaki exit comparison saaf ho; live me overlap rules thode alag honge.")
A("- Donchian trades overlap kar sakte hain (per-symbol spacing 10d); equity sequential entry-order me hai, margin model nahi hai.")
A("- Gap-through-SL par exit -1R exact mana hai (thoda optimistic). RAW hai: asal spread/fees lage to khaaskar scalp/tight-trail numbers girenge — user rule ke hisaab se kata nahi gaya.")
A("- Final equity scaling-lot compounding se bada dikhta hai; worst month / maxDD / ruin-halve saath padho.")
open(f"{OUT}/TRACK_REPORT.md","w").write("\n".join(L))
print("written", len(res), "configs")
print(sw[["family","exit","oos_win","oos_expR","oos_avg_month_pct","oos_final_eq"]].to_string() if len(sw) else "no sweet")
