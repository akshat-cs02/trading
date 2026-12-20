# Freestyle Deep Research — Win Rate + Return

User ne full freedom di: SL/TP/pair kuch bhi, bas achha win rate aur achha return.
RAW calculation only (koi fees/brokerage/spread/swap nahi kata), $100 start,
lot equity ke saath scale (0.01 per $100), long+short, intraday headline,
IS tune / OOS 2021-2026 judge, demo/paper only, koi guarantee nahi.
4 tracks: exit_frontier (104 configs), new_entries (344), ml_meta (60 combos),
portfolio (52) — is round me ~560 configs, ab tak kul ≥2,331 documented configs.

## Plain verdict

**High win rate aur high return ek saath nahi milta — ye frontier hai, choice hai.**
Win rate kharida ja sakta hai (chhota target), return nahi. RR 0.25 par win
69-79% har family me, expectancy har jagah negative. RR badhao to win girta hai,
expectancy badhti hai. Sweet spot beech me hai: win 46-55%, return +1.3 se
+4.7%/month raw, bade worst months ke saath. 10%/month average kahin nahi mila.

## Top configs (OOS, raw)

Note: monthly % ke base track ke hisaab se alag hain (exit track = 0.01-lot
$100-base; ML track = 1% risk/trade; portfolio = split weight). Final equity
sab me $100 start, scaling lot ke saath.

| # | Config | Win% | Avg/median mo% | %mo ≥10% | Worst mo | Max DD | Final $ | Trades/day |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | London ORB RR3 (return-max) | 43.5 | +4.74 avg | 34.7 | −38.0% | −61% | 836 | ~1 |
| 2 | London ORB RR1 (sweet spot) | 51.7 | +1.77 avg | 26.4 | −38.5% | −49% | 206 | ~1 |
| 3 | London ORB structure-next exit | 55.4 | +1.28 avg | 30.6 | −32.3% | −48% | 192 | ~1 |
| 4 | ICT sweep+FVG + ML meta RR2 | 45.9 | +1.01 median | 5.2 | −7.8% | −16% | 183 | 0.31 |
| 5 | Portfolio P3 split (ORB+meta+sweep) | 46.3 | +2.14 avg | — (63% pos mo) | −8.8% | −26% | 400 | 2.8 |
| 6 | M5 scalp trail 0.5/0.5 (2025-26 OOS) | 60.3 | +2.89 avg | 25.0 | −19.3% | −42% | 169 | ~5 |

Reference (D1, intraday nahi): meta Donchian sabse strong t-stat (4.56) lekin
$100/0.01 lot par asal SL ~$26/trade — fractional lot chahiye, is frame me
chal nahi sakta.

## Win rate vs return frontier (London ORB, same entries, sirf exit badla)

| RR | Win% | expR | Avg mo% | Final $ |
|---|---:|---:|---:|---:|
| 0.25 | 78.1 | −0.007 | −0.46 | 67 |
| 0.5 | 66.1 | +0.018 | +1.10 | 170 |
| 1 | 51.7 | +0.028 | +1.77 | 206 |
| 2 | 44.9 | +0.059 | +3.29 | 364 |
| 3 | 43.5 | +0.084 | +4.74 | 836 |

Partial+breakeven aur trailing expectancy nahi badhate, sirf win-rate ki shape
badalte hain. ML meta ke saath bhi RR<1 fail hai: win 64-71% lekin breakeven
66.7% ke aas-paas hi, expectancy ~0 ya negative. Edge RR2-3 par hai, win
36-46% ke saath.

## Kya naya mila, kya fail hua

- **ICT sweep+FVG + ML meta (HistGB) RR2/3** is round ka sabse strong survivor:
  exp +0.125/+0.135R, AUC 0.57, placebo p=0.000/0.016, sab symbols positive.
  Lekin sirf 0.3 trades/day, 2022 aadha profit deta hai. Paper-shadow layak,
  proven nahi.
- **Opening-drive continuation** ekmatra nayi entry lead: London drive median
  OOS +0.040R, 14/16 configs positive, walk-forward +0.052R, lekin 2026 me
  −0.104R crash. Baaki 9 nayi families (vol regime, session-symbol, VWAP MR,
  RSI extremes, BB squeeze, ATR expansion, best-signal scan, range/trend day,
  DOW filter) — sab kill, koi clean IS→OOS survive nahi.
- **Portfolio diversification asli hai:** streams uncorrelated (−0.05…+0.07),
  P3 split se positive months 54%→63%, worst month −24%→−9%, DD 64%→26% —
  keemat avg return kam (3.68→2.14%/mo). Win rate portfolio se nahi badhta.
- **Sizing:** sirf DD-half kaam karta hai (DD>10% par size aadha). Daily
  target/loss stops, weekly stops, anti-martingale — koi fayda nahi, noise.
- **S/R bounce** kisi exit/meta se nahi bachta (ex-SOL negative).

## Selection-inflation warning (numbers me)

≥2,331 configs try ho chuke hain. Itni searching par bina edge ke bhi best
|t| ≈ 3.94 expected hai; intraday streams ke t = 0.96-2.24 — ek bhi selection
threshold paar nahi karta. Holdout decay 2021-24 → 2025-26: ORB expectancy
−54%, meta −47%, sweep −11%. Portfolio 2021-25 har saal positive, 2026
negative. Matlab upar ke numbers selection-inflated hain; asal forward return
isse kam hone ki poori sambhavna hai.

## Recommendation — ek hi chalana ho to

**London ORB RR1 (ya structure-next exit)** — win 52-55% aur return dono ka
best balance, IS+OOS dono positive, ~1 trade/day, rules simple. Return zyada
chahiye aur win rate kam chalega to RR3 version (+4.74%/mo raw, win 43.5%,
DD −61%) — yehi config abhi intraday paper shadow me chal bhi raha hai.
Smoothness chahiye to P3 split portfolio + DD-half sizing.

Paper-shadow ke liye ready rules (ORB RR1): London opening range 12:30-13:30
IST, M15 close range ke bahar = entry direction me, din ka pehla signal hi,
SL 30 pips (gold $3), TP 1:1, same-day flat, $100 paper, lot 0.01 per $100
equity, max 1 trade/day. Judge 30-50 closed trades par. Saath me ICT+ML meta
ko alag shadow me rakhna dusra candidate hai.

Demo/paper only. Kuch proven nahi, koi guarantee nahi. Raw numbers hain —
asal account me spread lagega to scalp/tight-exit configs sabse pehle girenge.
