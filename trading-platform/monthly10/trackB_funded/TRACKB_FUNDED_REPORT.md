# Track B — Funded-firm (prop) simulation, INTRADAY forex+gold: monthly ~10% payout claim test

Date: 2026-12-13 (user correction ke baad revise: headline sirf **intraday
forex pairs + gold, buy/sell dono, same-day exit**; meta-filter Donchian
D1/W1 sirf reference line me hai, headline nahi). Demo/paper only, koi
guarantee nahi. Charges/swap calculate nahi kiye (user instruction) —
spread ka asar alag se sensitivity me diya hai. RR ≥ 1 har strategy me.
Ye report challenge kharidne ki recommendation **nahi** hai.

## Plain verdict pehle

**Monthly ~10% average payout (firm cut ke baad) intraday forex+gold ki
kisi tested config se nahi banta — kisi risk level par nahi.** $10,000
account par 10% payout = $1,000/month haath me = 80% split par
**12.5%/month gross profit** chahiye, har month average, account zinda
rakh ke. 15% ke liye 18.75% gross.

- Sane risk (1%/trade) par expected payout **$77–138/month (0.8–1.4%
  account)** hai — target ka ~1/8 se 1/13. Median month aksar $0 hai
  (deficit month me payout nahi milta).
- Risk 3%/trade karne par bhi expected payout sirf **$95–148/month
  (1.0–1.5%)**, aur funded account ke 12 month zinda rehne ki probability
  **0–1.3%** reh jaati hai.
- 5%/trade par ek full SL = daily loss limit (5%) touch = **account khatm**.
  Funded survival ~0%, expected payout ~$0. Claim ke liye chahiye wala risk
  (7.3–25%/trade, neeche math) daily limit ke andar physically possible
  hi nahi hai.
- **Claim kahan se aata hai, wo bhi dikhta hai:** jo account kisi month
  zinda hai, us month ka median payout 3% risk par ORB me **$1,034
  (~10.3%)** hai. Matlab "10% payout wala month" sach me hota hai — lekin
  sirf survivors ke achhe months me. Unconditional average $137/month hai
  aur 12-month survival 0.1%. Social media par survivor ka achha month
  dikhta hai, bust hue 99 accounts nahi.
- Industry data bhi yahi kehta hai: sabse bade public dataset (FPFX Tech,
  300k+ accounts) me **14% traders funded hue, ~7% ko kabhi payout mila,
  average payout ~4% of account size** (per payout; monthly 10–15% nahi).

Ek honest ulta point bhi hai: sim me challenge ka EV fee ke muqable
positive aata hai (neeche), kyunki $100 fee par $10k account ka upside
milta hai aur downside firm ka hai — ye ek sasta call option jaisa hai
**agar** strategy ka edge asal ho, firm pay kare, aur saare hidden rules
(consistency, trailing DD, news/weekend, intraday equity breach, payout
review) na kaatein. Hamari sim inme se kuch bhi model nahi karti, edge
selection-inflated hai, aur charges zero maane hain. Isliye EV number ko
"paisa banta hai" mat padhna — §7 me poori list hai ki sim reality se
kahan optimistic hai.

## 1) Data — actual trade CSVs use hue, reconstruct nahi

| Strategy | n (OOS) | Trades/mo | Win% | Exp R | Avg win/loss R |
|---|---:|---:|---:|---:|---|
| London ORB M15 RR3 (`micro100/trackB_backtest/top5_trades.csv`) | 1,543 | 21.7 | 43.9 | +0.079 | +1.28 / −0.86 |
| ML55 ICT M15 (`finsight_v2/trades_final.csv`, gold incl.) | 865 | 12.2 | 44.9 | +0.103 | +1.31 / −0.88 |
| ML55 ICT M15 forex-only subset | 827 | 11.6 | 44.3 | +0.083 | +1.30 / −0.88 |
| Meta intraday XGB filtered, first signal/day, forex+gold (`finsight_v2/meta_oos_xgb.pkl` se extract) | 1,539 | 21.7 | 39.5 | +0.030 | +1.51 / −0.94 |
| Meta intraday HistGB max-p/day forex-only (same-day selection, mild hindsight) | 1,540 | 21.7 | 47.7 | +0.023 | +0.83 / −0.71 |

Saare headline configs intraday hain: forex pairs + XAUUSD spot, long+short,
same-day exit, ~1 trade/day. Meta intraday ka edge sabse kamzor hai
(+0.023–0.030R, yearly decay ke saath) — ML filter intraday noise me
lagbhag kha gaya. Saare best-of-grid / selection-inflated hain.
Reference (headline nahi): meta-filter Donchian D1/W1 +0.491R, n=277 —
CSV me `MetaDonchian_logreg_REFERENCE_D1W1` naam se hai, report me sirf
ek line §6 me. Detail: `distributions.csv`.

## 2) Sim rules (assumptions saaf)

- **Challenge (main):** 1 phase, target **+10%**, static max loss **−10%**
  of initial, daily loss **−5%** of initial, min **4 trading days**, no
  time limit. Sensitivity: 2-phase 10%+5% (FTMO 2-Step style).
- **Funded:** wahi loss limits, monthly payout cycle — month ke end par
  initial se upar ke profit ka **80%** payout, profit withdraw (balance
  reset), deficit carry. Bust wale month ka profit forfeit.
- Risk = fixed % of **initial** balance/trade (1/2/3/5%). Monte Carlo
  **50,000 paths/config**, bootstrap actual R. Daily loss closed-trade
  basis par (intraday 1 trade/day, isliye exact; meta me sequential
  approx). Intraday floating-equity breach, consistency rule,
  news/weekend ban, trailing DD — model nahi hue.
- **Fee assumption:** $100/attempt ($10k account; FTMO 2-Step €89 / US
  $99, Nov–Dec 2026 checks). Sensitivity $500 aur fee-refund-on-first-
  payout bhi CSV me hai.

## 3) Challenge pass / bust probability ($10k frame)

| Strategy | Risk | Pass % | Bust % | Pass % (2-phase) | Median months to pass | Median months to bust |
|---|---:|---:|---:|---:|---:|---:|
| ORB | 1% | 73.9 | 26.1 | 60.4 | 2.4 | 2.5 |
| ORB | 2% | 62.0 | 38.0 | 43.9 | 0.7 | 0.8 |
| ORB | 3% | 57.1 | 42.9 | 36.6 | 0.4 | 0.4 |
| ORB | 5% | **8.1** | **91.9** | 0.8 | 0.2 | 0.1 |
| ML55 | 1% | 81.6 | 18.4 | 70.4 | 4.2 | 4.4 |
| ML55 | 2% | 67.6 | 32.4 | 50.8 | 1.2 | 1.4 |
| ML55 | 3% | 61.4 | 38.6 | 43.0 | 0.7 | 0.7 |
| ML55 | 5% | **8.1** | **91.9** | 0.7 | 0.3 | 0.2 |
| ML55 forex | 1% | 76.8 | 23.2 | 63.7 | 4.6 | 4.8 |
| ML55 forex | 3% | 59.2 | 40.8 | 39.7 | 0.7 | 0.8 |
| ML55 forex | 5% | **7.6** | **92.4** | 0.7 | 0.3 | 0.2 |
| Meta intraday XGB | 1% | 59.1 | 40.9 | 41.8 | 2.4 | 2.5 |
| Meta intraday XGB | 2% | 53.4 | 46.6 | 34.3 | 0.7 | 0.7 |
| Meta intraday XGB | 3% | 51.4 | 48.7 | 31.1 | 0.4 | 0.4 |
| Meta intraday XGB | 5% | **4.1** | **95.9** | 0.2 | 0.2 | 0.1 |
| Meta intraday HistGB forex | 1% | 63.1 | 36.9 | 47.1 | 4.4 | 4.5 |
| Meta intraday HistGB forex | 3% | 53.7 | 46.3 | 35.0 | 0.6 | 0.6 |
| Meta intraday HistGB forex | 5% | **15.0** | **85.1** | 2.8 | 0.2 | 0.1 |

Historical rolling starts (actual order, har trade se start) MC ke paas
hi aaye — e.g. ORB 1% pass 69.2% of resolved starts (MC 73.9%), ML55 1%
84.2% (MC 81.6%), meta intraday XGB 1% 64.2% (MC 59.1%). Detail:
`mc_challenge.csv`, `historical_rolling.csv`.

**Ye pass rates industry ke 14–17% se bahut upar kyun hain?** Teen wajah:
(1) hamari strategies best-of-grid positive-edge configs hain, average
challenger ka edge negative hota hai; (2) no time limit + symmetric
+10%/−10% barriers par **zero-edge trader bhi ~49% pass** karta hai
(reference sim, `reference_traders.csv`: expR 0 → 49.0% pass @1% risk;
expR −0.10 → 21.1%; 5% risk par sab ~7–8%); (3) hidden rules model nahi
hue. Industry ka ~8–17% pass tab banta hai jab trader zyada risk leta
hai (5% par hamara intraday pass bhi 4.1–15.0% hai — FTMO ke "8–10%" ke aas-paas),
roz kai trades karke daily limit khata hai, ya edge negative hai.
Matlab pass karna asal mushkil nahi hai — **funded account zinda rakh ke
har month payout nikalna** mushkil hai, jo agla table hai.

## 4) Funded phase — payout asal me kitna

Expected payout/month, pehle 12 months ka average (bust ke baad ke $0
months shamil), $10k account, 80% split:

| Strategy | Risk | E[payout]/mo | % account/mo | P(month payout ≥10%) | P(≥15%) | Survival 6mo / 12mo | Median payout, zinda month me |
|---|---:|---:|---:|---:|---:|---:|---:|
| ORB | 1% | $138 | 1.38% | 2.0% | 0.2% | 56% / 28% | $81 |
| ORB | 2% | $141 | 1.41% | 6.0% | 2.8% | 13% / 1.5% | $512 |
| ORB | 3% | $137 | 1.37% | 5.8% | 3.9% | 3.3% / 0.1% | $1,034 |
| ORB | 5% | $0 | 0% | 0% | 0% | 0% / 0% | — (month survive hi nahi) |
| ML55 | 1% | $116 | 1.16% | 0.3% | 0% | 79% / 57% | $0 |
| ML55 | 2% | $145 | 1.45% | 4.5% | 1.1% | 31% / 8.6% | $250 |
| ML55 | 3% | $148 | 1.48% | 6.4% | 3.2% | 12% / 1.3% | $585 |
| ML55 | 5% | ~$0 | ~0% | 0% | 0% | 0% / 0% | — |
| ML55 forex | 1% | $101 | 1.01% | 0.2% | 0% | 76% / 51% | $0 |
| ML55 forex | 3% | $129 | 1.29% | 5.5% | 2.7% | 10% / 0.9% | $538 |
| Meta intraday XGB | 1% | $87 | 0.87% | 1.0% | 0.1% | 39% / 13% | $16 |
| Meta intraday XGB | 2% | $91 | 0.91% | 3.7% | 1.6% | 6.0% / 0.4% | $459 |
| Meta intraday XGB | 3% | $96 | 0.96% | 4.1% | 2.7% | 1.4% / 0% | $952 |
| Meta intraday XGB | 5% | $0 | 0% | 0% | 0% | 0% / 0% | — |
| Meta intraday HistGB forex | 1% | $77 | 0.77% | 0.2% | 0% | 63% / 34% | $0 |
| Meta intraday HistGB forex | 3% | $95 | 0.95% | 4.0% | 2.0% | 5.2% / 0.3% | $521 |

Dhyaan do: risk badhane se expected payout lagbhag **badhta hi nahi**
(ORB $138 → $141 → $137 → $0; meta intraday $87 → $91 → $96 → $0) —
zyada risk sirf payout ko kuch bade months me concentrate karke account
jaldi mar deta hai. Yahi funded model ka core math hai. 4%/4.9% risk
sensitivity bhi yahi dikhati hai (E[payout] ~$97–154 intraday, 12mo
survival ~0%): 5% par cliff daily
limit ki wajah se hai, lekin uske neeche bhi survival nahi bachta
(`risk_cliff_sensitivity.csv`, `mc_funded.csv`, `funded_conditional.csv`).

## 5) Claim ka direct math — 10–15% payout ke liye kya chahiye

E[gross %/mo] = trades/mo × risk% × expR. 10% payout ke liye gross
12.5%/mo, 15% ke liye 18.75%/mo chahiye:

| Strategy | E[payout] @1% risk | 10% payout ke liye risk/trade | 15% ke liye | Ya 1% risk par expR chahiye (10% / 15%) |
|---|---:|---:|---:|---:|
| ORB (21.7 tr/mo, +0.079R) | 1.38%/mo | 7.3% | 10.9% | +0.58R / +0.87R |
| ML55 (12.2, +0.103R) | 1.01%/mo | 9.9% | 14.9% | +1.03R / +1.54R |
| ML55 forex (11.6, +0.083R) | 0.77%/mo | 13.0% | 19.5% | +1.07R / +1.61R |
| Meta intraday XGB (21.7, +0.030R) | 0.52%/mo | 19.3% | 29.0% | +0.58R / +0.87R |
| Meta intraday HistGB forex (21.7, +0.023R) | 0.40%/mo | 25.2% | 37.8% | +0.58R / +0.86R |

Chahiye wala risk (7.3–37.8%) daily loss limit 5% se upar hai — ek SL
aur account gaya. Chahiye wala expR (+0.58R se +1.61R sustained intraday)
hamare kisi test me nahi mila; best intraday +0.08–0.10R hai, meta
intraday sirf +0.02–0.03R. Monthly ~10% average intraday par isiliye
judge hota hai: **nahi banta, ~7–13 guna door hai.** Detail:
`claim_math.csv`.

## 6) EV per attempt (fee shamil) — aur isse kyun nahi kharidna chahiye

EV = −fee + P(pass) × E[lifetime payout | funded] (36-month cap):

| Strategy | Risk | P(pass) | E[lifetime payout \| funded] | EV/attempt (fee $100) | EV (fee $500) | Expected fees to first funded |
|---|---:|---:|---:|---:|---:|---:|
| ORB | 1% | 73.9% | $2,157 | +$1,494 | +$1,094 | $135 |
| ORB | 3% | 57.1% | $1,648 | +$841 | +$441 | $175 |
| ML55 | 1% | 81.6% | $2,428 | +$1,880 | +$1,480 | $123 |
| ML55 forex | 1% | 76.8% | $1,970 | +$1,412 | +$1,012 | $130 |
| Meta intraday XGB | 1% | 59.1% | $1,164 | +$588 | +$188 | $169 |
| Meta intraday HistGB forex | 1% | 63.1% | $1,250 | +$689 | +$289 | $159 |
| Sab intraday | 5% | 4.1–15.0% | ~$0 | −$100 | −$500 | $669–2,461 |

Reference line (D1/W1, headline nahi): meta-filter Donchian 1% risk par
pass ~99%, E[payout] ~$165/mo — wo bhi 10% se 6 guna door hai, aur
overlapping positions/beta ki wajah se optimistic hai.

Ye EV **sim ke andar** sach hai lekin reality me teen bade leak hain:
(1) **charges zero maane hain** — ORB ka SL 30 pips hai, ~1 pip spread =
~0.033R/trade, expR +0.079 → ~+0.046; ML55 forex ka median risk ~11
pips hai, 1 pip spread ≈ 0.09R > expR +0.083 — edge khatm; meta intraday ka median risk ~$1.90–2.03 (19–20 pips equiv.) par
spread ~0.05R hai, jo uske +0.02–0.03R edge se bada hai. (2) **Hidden rules** (§7) pass aur payout
dono kaat-te hain. (3) **Edge asal hai ya selection**, ye paper-shadow
se hi pata chalega; zero-edge reference trader ka EV bhi sim me +$311
aata hai, jo dikhata hai ki EV ka bada hissa option-structure se hai,
edge se nahi — aur firm isiliye rules lagati hai taaki wo option mehenga
pade. Detail: `ev_per_attempt.csv`, `reference_traders.csv`.

## 7) Industry statistics (public sources, dates ke saath)

Koi audited industry-wide number nahi hai; har firm alag cheez count
karti hai (per attempt vs per person). Poori table + caveats:
`industry_stats.csv`.

- **FPFX Tech dataset (Finance Magnates, 18 Sep 2024):** 300k+ accounts,
  ~100k traders, 10 firms — **14% funded hue, ~7% ko kabhi payout mila
  (~45% of funded), average payout ~4% of account size.** Vendor
  self-reported, unaudited. Sources: marketpedia.co/prop-firms/
  prop-firm-pass-rate (reviewed 25 Nov 2026), fundedpro.com/guides/
  prop-firm-statistics-2026 (3 Dec 2026).
- **Topstep 2025 (firm disclosure):** 16.8% combines passed (per attempt),
  51.8% participants kabhi funded (per person, repeat attempts), funded
  me se **33.3% ko payout**, sirf **0.71% live account** par gaye — zyadatar
  "funded" accounts simulated hote hain. Tradeify similar: 17.2% /
  40.3% / 28.5% payout. My Funded Futures: 19.97% pass, 39.2% payout.
  Source: propfirmbrowser.com/guides/prop-firm-pass-rate (firms ki sites
  12 Dec 2026 ko padhi gayin), propdesknews.com/guides/prop-firm-pass-rates/.
- **FTMO:** CEO ke mutabiq Challenge phase ~**8–10%** pass karte hain
  (Forbes interview, FTMO ne republish kiya; TradeInformer Mar 2024 me
  ~10%). Verification ke baad funded share aur kam. 2-Step $10k fee €89
  (US $99), targets 10%+5%, daily 5%, max loss 10% static, min 4
  days/phase, fee pehle reward ke saath refund. Sources:
  proprules.trade/firms/ftmo/ (checked 30 Nov 2026),
  fxrecap.com/prop-trading/ftmo-review (1 Dec 2026).
- **Breach/denial caveats:** ek 500k-trader analysis (hoc-trade, Velotrade
  report ke through) ke mutabiq ~**70% failures loss-limit breach** se
  hote hain, profit target miss se nahi. Consistency/best-day rules
  (ek din ka profit total ke 33–50% se zyada to fail/reduce), per-trade
  floating-loss caps, news/weekend restrictions funded stage par activate
  hote hain — ye sab hamari sim me nahi hain. Firm band hona bhi asal
  risk hai: The Funded Trader ne >$2M denied payouts maane, True Forex
  Funds band hua ~300 traders ke $1.2M baki, SurgeTrader ke ~10%
  obligations unmet rahe (2024). Finance Magnates Intelligence ka
  estimate: early 2024–late 2025 me up to ~100 firms band huin. Sources:
  invezz.com/news/2026/07/24/a-review-of-six-prop-firms-rulebooks-why-
  funded-traders-rarely-get-paid/ (24 Jul 2026; Velotrade khud ek firm
  hai, impartial nahi), fundingpips.com/blog/do-prop-firms-actually-payout,
  tradernode.com/blog/how-prop-firm-payouts-work (checked 1 Dec 2026).
- Ek conflicting claim (PropDNA: 99.5% ko kabhi payout nahi) FPFX ke 7%
  se match nahi karta — unverified hai, headline me use nahi kiya.

Industry ka average payout ~4% of account (kabhi-kabhi, ek baar) aur
hamara intraday sim E[payout] 0.8–1.5%/month (bust months shamil) —
dono hi "har month 10–15% haath me" se bahut door hain. Jo trader
sach me 10–15% month nikalta hai wo ya to bade account par chhota %
nikaal ke % me bada dikhata hai, ya survivor month dikhata hai, ya
risk itna leta hai ki account ki umar kuch months hai aur fees/repeat
challenges ka kharcha nahi gin-ta.

## 8) $100 / 0.01-lot frame (min-lot risk floor)

$100 ka prop account hota hi nahi (fee hi ~$100 hai), isliye ye frame
apne $100 account par wahi +10%/−10%/daily −5% rules lagata hai, actual
0.01-lot $ PnL bootstrap karke. Min-lot floor: ORB $3.00 (3% — 1–2%
risk possible hi nahi), ML55 median $1.11 (lekin gold trades me risk
$22 tak, isliye pass % frame se kam), meta intraday median $1.90–2.03.

| Strategy | Effective risk | Pass % | Bust % | Median trades to pass/bust |
|---|---:|---:|---:|---:|
| ORB (floor binds 1–3% request par) | $3.00 (3%) | 57.8 | 42.2 | 9 / 10 |
| ORB @5% (0.017 lot equiv.) | $5.00 (5%) | 14.4 | 85.6 | 4 / 2 |
| ML55 forex @ floor | $1.08 (1.1%) | 71.9 | 28.1 | 36 / 38 |
| ML55 forex @3% | $3.00 (3%) | 44.8 | 55.2 | 6 / 5 |
| ML55 (gold incl.) @ floor | $1.11 median | 63.4 | 36.6 | 15 / 15 |
| Meta intraday XGB @ floor | $1.90 (1.9%) | 44.2 | 55.8 | 8 / 7 |
| Meta intraday HistGB forex @ floor | $2.03 (2.0%) | 61.4 | 38.6 | 20 / 21 |

Matlab $100 par "funded-style" discipline me saare intraday configs
chal sakte hain lekin pass coin-flip ke aas-paas hai, aur
$100 par 10% payout = $10/month — wahi purana $5–6/week wala target,
jo micro100 report me already ~$1/week best credible aaya tha. Detail:
`micro100_frame.csv`.

## 9) Caveats — sim reality se kahan optimistic hai

1. Charges/spread/slippage zero (user instruction). Intraday edge ka
   bada hissa spread kha sakta hai (§6) — ye sabse bada leak hai.
2. Daily/max loss closed-trade basis par; asal firms floating equity par
   kaat-ti hain, kuch trailing DD lagati hain. Headline configs 1
   trade/day hain isliye daily-limit model exact hai; floating breach
   phir bhi model nahi hua.
3. Consistency/best-day, news, weekend, per-trade-cap, payout-review
   denial — kuch model nahi hua. Industry me yahi sabse zyada accounts
   khatm karte hain.
4. Edge estimates selection-inflated OOS hain (best-of-grid, meta
   multiple-testing). Bootstrap R ko i.i.d. maanta hai — regime clustering
   rolling-starts me partially dikha, numbers paas rahe.
5. Firm counterparty risk (band hona, payout rokna) EV me nahi hai.
6. Payout monthly maana hai; asal cycles 14-day/biweekly bhi hote hain —
   isse survival math thoda badlega, verdict nahi.

## Files

`sim.py`, `sim_extra.py` (code, seed fixed), `distributions.csv`,
`mc_challenge.csv`, `mc_funded.csv`, `funded_conditional.csv`,
`ev_per_attempt.csv`, `historical_rolling.csv`, `micro100_frame.csv`,
`claim_math.csv`, `reference_traders.csv`, `risk_cliff_sensitivity.csv`,
`industry_stats.csv`, `meta_intraday_*_trades.csv` (extracted series),
ye report. D1/W1 meta sirf CSVs me `..._REFERENCE_D1W1` rows me hai.

**Bottom line (intraday forex+gold):** funded firm leverage ka shortcut
hai, edge ka nahi. Best intraday edges par sane risk me expected payout
account ka **~0.8–1.4%/month** hai, risk badhane se payout nahi badhta
sirf survival girta hai, ~10% sirf survivor ke achhe month me dikhta
hai, aur use monthly average banane wala risk (7.3–25%/trade) daily
limit ke andar possible hi nahi. Demo/paper se aage kuch recommend nahi.
