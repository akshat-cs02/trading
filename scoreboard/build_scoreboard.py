#!/usr/bin/env python3
"""Paper-tests scoreboard: reads the 5 shadow state.json files, writes one HTML page.
Demo/paper only. Raw P&L, no charges (user rule)."""
import json, os
from datetime import datetime
TP="/home/hatch/workspace/trading-platform"
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"paper_scoreboard.html")
def load(d):
    with open(f"{TP}/{d}/state.json") as f: return json.load(f)
rr3,rr1,scalp,tracker,meta=(load(d) for d in
    ["intraday_shadow","intraday_shadow_rr1","scalp_shadow_2sl","paper_tracker","meta_shadow"])
def money(v): return f"${v:,.2f}" if abs(v-round(v))>0.004 else f"${v:,.0f}"
def pnl(v):
    s="+" if v>0 else ("−" if v<0 else "")
    return f"{s}{money(abs(v))}" if v else "$0"
def card(title,sub,eq,start,trades,win,judge_n,note,accent):
    pct=min(100,100*trades/judge_n) if judge_n else 0
    win_s=f"{win:.0f}%" if win is not None else "—"
    return f"""<section class="card" style="--a:{accent}">
 <div class="top"><div><h2>{title}</h2><p class="sub">{sub}</p></div>
 <div class="eq">{money(eq)}<span>{pnl(eq-start)} / start {money(start)}</span></div></div>
 <div class="row"><div><b>{trades}</b><span>closed trades</span></div>
 <div><b>{win_s}</b><span>win rate</span></div>
 <div><b>{trades}/{judge_n}</b><span>judge target</span></div></div>
 <div class="bar"><i style="width:{pct:.1f}%"></i></div>
 <p class="note">{note}</p></section>"""
open_pos=tracker["open_positions"]; pend=tracker["pending_signals"]
open_s="; ".join(f"{p['symbol']} {'LONG' if p['direction']>0 else 'SHORT'} @ {p['entry']:.5f}, SL {p['stop']:.5f}, TP {p['tp']:.5f}" for p in open_pos) or "koi open position nahi"
pend_s="; ".join(f"{p['symbol']} {'LONG' if p['direction']>0 else 'SHORT'} pending" for p in pend) or "koi pending signal nahi"
cards="".join([
 card("London Breakout — RR3","Intraday M15 · din me max 1 trade · SL 30 pips / gold $3 · target 1:3",
      rr3["equity"],100,rr3["n_trades"],rr3["win_pct"],30,
      "Pehla trade: XAUUSD SHORT, TP hit, +$9. Ek trade se kuch prove nahi hota — 30–50 trades par judge hoga.","#22c55e"),
 card("London Breakout — RR1","Wahi entries, sirf target 1:1 · lot equity ke saath scale",
      rr1["equity"],100,rr1["n_trades"],rr1["win_pct"],30,
      "Pehla trade: XAUUSD SHORT, TP hit, +$3. RR3 vs RR1 ka asli jawab forward data dega.","#38bdf8"),
 card("M5 Scalping — tera 2-SL rule","Saari entries · 2 stop-loss hit = us din band · lot scale",
      scalp["equity"],100,scalp["n_trades"],scalp["win_pct"],100,
      "Aaj 15 Dec se fresh start, abhi 0 trades. Sach saath rakho: poore historical data par ye variant ruin hua tha — ye test usi ko forward me check karega.","#f59e0b"),
 card("Weekly/Daily Donchian Tracker","W1 + D1 breakout · 0.5% risk/trade · max 5 positions",
      tracker["realized_equity"],10000,tracker["closed_trades"],None,30,
      f"Open: {open_s}. {pend_s} (ML filter ne skip kiya).","#a78bfa"),
 card("ML Filter Shadow","Donchian signals par take/skip filter · frozen model, retrain nahi",
      meta["shadow"]["realized_equity"],10000,meta["shadow"]["closed_trades"],None,30,
      f"Ab tak {meta['eligible_signals']} signals aaye, dono skip — shadow flat hai. Filter sahi hai ya nahi, 30+ closed trades aur 6 mahine me pata chalega.","#f472b6"),
])
html=f"""<!doctype html><html lang="hi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Paper Tests Scoreboard</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#0b0f14;color:#e5edf5;font-family:system-ui,-apple-system,'Segoe UI',sans-serif;padding:20px 14px 36px}}
.wrap{{max-width:760px;margin:auto}}h1{{font-size:26px;margin:4px 0 2px}}.meta{{color:#8fa3b8;font-size:13px;margin:0 0 18px}}
.card{{background:#121a24;border:1px solid #1f2c3d;border-left:4px solid var(--a);border-radius:14px;padding:16px;margin:0 0 14px}}
.top{{display:flex;justify-content:space-between;gap:12px;align-items:flex-start}}h2{{font-size:17px;margin:0}}
.sub{{color:#8fa3b8;font-size:12.5px;margin:3px 0 0}}.eq{{font-size:24px;font-weight:700;text-align:right;white-space:nowrap}}
.eq span{{display:block;font-size:12px;font-weight:400;color:#8fa3b8}}
.row{{display:flex;gap:10px;margin:14px 0 10px}}.row div{{flex:1;background:#0d141d;border-radius:10px;padding:9px 10px}}
.row b{{font-size:17px;display:block}}.row span{{font-size:11.5px;color:#8fa3b8}}
.bar{{height:6px;background:#1c2938;border-radius:99px;overflow:hidden}}.bar i{{display:block;height:100%;background:var(--a);border-radius:99px}}
.note{{color:#b7c6d6;font-size:13px;line-height:1.5;margin:11px 0 0}}
.foot{{color:#72869c;font-size:12.5px;line-height:1.6;margin-top:18px}}
</style></head><body><div class="wrap">
<h1>Paper Tests Scoreboard</h1>
<p class="meta">Saare 5 demo/paper tests ek jagah · raw calculation, koi charges nahi · updated {datetime.now():%d %b %Y, %I:%M %p} IST</p>
{cards}
<p class="foot">Ye sab demo/paper hai, real money nahi. Koi bhi test abhi proven nahi — har card par judge target likha hai, usse pehle ke numbers sirf shuruaat hain, result nahi.</p>
</div></body></html>"""
with open(OUT,"w") as f: f.write(html)
print("written",OUT,len(html),"bytes")
