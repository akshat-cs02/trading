# Monthly ~10% target — intraday forex/gold research (13 Dec 2026)

User frame: har week profit nahi chahiye, loss weeks accepted; monthly
20-30% nahi to kam se kam ~10%/month average. Trading = sirf INTRADAY
forex pairs + gold, buy/sell, long/short, same-day exit. $100 capital,
0.01 lot reference. Demo/paper only, no guarantee, charges not
calculated (spread sensitivity alag se dikhayi hai jahan relevant hai),
RR>=1. Indian swing track user ke kehne par cancel hua.

## Plain verdict

**Monthly 10% average intraday par reliably nahi banta — kisi tested
setup par nahi.** 10% average risk badha kar kharida ja sakta hai, lekin
uski keemat worst month -34% se -55%, drawdown -36% se -96%, aur
capital aadha hone ka 28-54% chance hai (Track C). Funded-firm payout
10%/month bhi nahi banta: expected payout $77-148/month on $10k
(0.8-1.5%), claim survivor ke achhe month ka hai (Track B). Gold par
chhota target ($1-3) spread kha jata hai — 207/207 configs spread ke
baad negative (Track D). Real-trader S/R bounce + volume + confirmation
+ ICT confluence, dynamic exits ke saath: >=+10% months 0/98 headline
config par (Track E). M5 MA-retest scalping: gross halka edge, spread
lagte hi har config negative (Track F).

## Track B — Funded-firm style (intraday configs headline)

Rules: target +10%, max loss -10%, daily -5%, min 4 days, 80% split,
fee $100 assumed. Actual OOS trade CSVs bootstrap, 50k paths/config.
Configs: London ORB M15 RR3 (+0.079R), FinSight v2 ML55 (+0.103R),
meta intraday (+0.023-0.030R).

- Pass probability 1% risk: 59-82%; 3% risk: 51-61%; 5% risk: 4-15%
  (ek full SL = daily limit = account khatm). Industry ke 8-17% pass
  se match karta hai kyunki typical challenger zyada risk leta hai.
- Expected payout $10k par (bust months shamil): 1% risk $77-138/mo,
  3% risk $95-148/mo lekin 12-month funded survival 0-1.3%.
  10% payout = $1,000/mo haath me = 12.5%/mo gross chahiye; best
  intraday edges usse 7-13 guna door.
- Claim ka source: 3% risk par zinda month ka median payout ~$952-1,034
  (~10%) — survivor ka achha month sach hai, unconditional average
  $96-137/mo hai.
- Industry stats (unaudited): FPFX 300k+ accounts — 14% funded, ~7%
  ko kabhi payout, average payout ~4% of account. FTMO Challenge pass
  ~8-10%. Firm closures/unpaid payouts documented.
- $100/0.01-lot: prop account $100 ka hota hi nahi, fee hi ~$100 hai.
- Detail: trackB_funded/TRACKB_FUNDED_REPORT.md

## Track C — 10%/month ke liye kitna risk, aur keemat

Exact portfolio compounding sim, OOS Jan 2021-Nov 2026, 71 months.

| Config | Risk/trade for avg +10%/mo | Median mo | %mo >=10% | %neg | Worst mo | Max DD | P(halve 12m) |
|---|---:|---:|---:|---:|---:|---:|---:|
| London ORB M15 RR3 | 5.47% | +6.5% | 42.3% | 39.4% | -53.2% | -84.4% | 28.2% |
| Meta Donchian logreg (D1/W1, reference) | 6.12% | +8.0% | 46.5% | 32.4% | -33.7% | -36.0% | 1.3% |
| Tracker pair W1+D1 (reference) | 14.87% | -1.0% | 43.7% | 50.7% | -54.6% | -96.0% | 53.8% |

- ORB sane band: 1% risk = avg +1.8%/mo DD -25%; 2% = +3.6%/mo
  DD -45%. Geo growth ~5% risk par peak karke girti hai.
- Meta (reference, intraday nahi) ekmatra config hai jahan ladder sane
  rehta hai: 2-3% risk = avg +3.4-5.0%/mo, DD -13 to -19% — lekin
  selection-inflated expectancy par tika hai, paper-shadow prove karega.
- IS check: ORB 10% sizing IS me avg +8.0%/mo (nahi tika); tracker IS
  avg +11.3% lekin account 10,000 -> 4,627 (avg != growth).
- $100/0.01 lot par D1/W1 sizing physically impossible (SL ~$26/trade).
- Detail: trackC_sizing/TRACKC_SIZING_REPORT.md

## Track D — Gold micro, chhota target ($100, 0.01 lot = 1 oz)

207 configs: 7 entries x sessions x TP $1/2/3/5 x SL $1/2/3 (RR>=1),
1 trade/day, M15 2018-2026. Margin 1:100 par ~$37 (37% account).

- TP$1/SL$1: breakeven 50% gross, 67.5% with $0.35 spread (spread =
  target ka 35%); achieved ~36-39%. Target jitna chhota, spread utna
  bada hissa khata hai.
- Best strategy prev-day H/L breakout NY TP5/SL3: gross +$0.02/day,
  spread ke baad -$0.14/day, sirf 9.8% months >=+$10, worst month
  -$30.15, max DD -$349 ($100 account khatm).
- Control: roz 08:00 bina-socche long gross +$0.24/day (gold bull
  drift, edge nahi), spread ke baad -$0.11/day.
- $1/day ke liye best gross se ~20x gap. MC halving chance 42%/yr.
- Detail: trackD_gold/TRACKD_REPORT.md

## Track E — Real-trader setup, dynamic exits (576 configs)

S/R bounce + volume decline + confirmation candle, sweep/FVG/OB
ablation, structure exits headline (swing SL, next-level TP, trailing,
partial+BE), fixed $5/$10 sirf reference. $100, 0.01 lot, 1/day.

- Headline structure config: win 39.2%, expR +0.042, $0.035/week,
  >=+10% months 0/98, worst -$8.19, DD $24.76, IS/OOS sign flip.
  Wajah: swing SL median risk sirf $0.56-0.98 hai 0.01 lot par —
  +$10/month ke liye ~15-20 net R chahiye.
- Best structure candidate H1 sweep+trail: $0.38/week, >=+10% months
  16.8%, worst -$24.11, DD $52.06; $0.10/trade spread hi total ~$0.
- Fixed $5 reference best: >=+10% months 35.9% lekin DD $116
  (capital se bada), halving 25.9% — +10% months ruin risk se kharide.
- Ablation: koi piece akela edge nahi; trailing sabse kam bura,
  partial+BE sabse kharab expectancy; FVG sabse kharab setup.
- Limitation: XAUUSD tick volume CSV me constant hai — volume filter
  gold par meaningless; forex tick volume broker proxy hai.
- Detail: trackE_realtrader/TRACKE_REPORT.md

## Track F — M5 scalping 9/50/200 MA retest

48 configs x gross/spread, cap 3/5/day, daily loss/target limits,
gold + forex majors, $100, 0.01 lot. M5 history ~2.7 saal
(IS 2024 / OOS 2025+).

- Best config (9-EMA retest, full alignment, RR1.5, cap5) gross:
  exp +$0.053/trade, avg month +6.2%, months >=+10% 30.3%, DD -$96.
- Full spread (1 pip / $0.35 gold): exp -$0.092/trade, avg month
  -9.0%, DD -$344, halving 88.9%. Half spread par bhi negative.
- Avg spread $0.144/trade gross edge se ~2.7x bada. 48 configs me
  ek bhi spread-adjusted positive nahi. Koi ablation rescue nahi karta.
- Detail: trackF_scalp/TRACKF_REPORT.md

## Bottom line

Monthly 10% average intraday forex/gold par tested setups se nahi
banta. Jo numbers 10% ke paas dikhte hain wo ya survivor months hain
(funded payout), ya ruin-level risk se kharide gaye hain (Track C/E
fixed), ya spread ginne par negative ho jate hain (Track D/F).
Honest band intraday par ~+1-4%/month average hai aggressive-but-sane
risk par, bade worst months ke saath. Kuch proven nahi, demo/paper only.
