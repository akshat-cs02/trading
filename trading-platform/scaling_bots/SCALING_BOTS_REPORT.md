# Scaling Sizing + High Win-Rate Bots — Combined Report (14 Dec 2026)

Raw calculation only: koi fees/brokerage/spread/swap nahi, $1 profit = $1.
Intraday forex+gold, long+short, same-day exit, RR>=1, demo/paper only.

## Plain verdict

1. **Position sizing scale karna sahi soch hai, lekin % return nahi badhata — $ badhata hai.**
   $100 se $200 realistic hai, $500 mushkil, $1000 tail event hai (Monte Carlo 3 saal me
   best configs par 4-23% chance). Scaling median equity ko fixed lot se kam/barabar rakhta
   hai; fayda sirf upar wali tail me hai, aur DD bhi $ me utna hi bada hota hai.
2. **Twitter/GitHub ke 18+ naye high win-rate bots me se ek bhi user rules par edge nahi
   dikhata.** High win rate har jagah chhota target/bada SL ya grid/martingale se aata hai.
   Rules-fit 6 logics clean reimplement karke raw OOS test kiye — expectancy ~0 ya negative.

## Track 1 — Scaling sizing (lot = equity/100 x 0.01, step floor, symmetric)

Detail: [track1_scaling/TRACK1_REPORT.md](track1_scaling/TRACK1_REPORT.md)

OOS, $100 start, step-scaling vs fixed 0.01 final equity:
- M5 scalping best gross: $197 vs $220 (peak ke baad DD ne scaling wala $ zyada khaya)
- S/R dynamic headline: $124 vs $124 ($200 gaya hi nahi, scaling ka zero asar)
- OB RR5 best-saved (selection-inflated): $158 vs $606 (peak $1,236 Jan-2026, phir 88% DD)
- London ORB: $602 vs $379 ($1000 Mar-2025 me chhua, tika nahi; peak $1,309)
- Meta intraday forex: $341 vs $279 ($500 kabhi nahi)

Monte Carlo 20k paths, 3 saal: P($1000) scaling me scalp 17%, OB 23%, London 4%,
meta 0.1%, S/R 0%. P(account aadha) 6-49% config ke hisaab se. Median final equity
scaling me har config me fixed se kam/barabar — volatility drag.

Withdraw variant ($200 cap, upar ka profit bahar): crash wale config me $603 bacha liya,
bina crash wale me scaling se peeche ($426 vs $602). Crash aayega ya nahi pehle se nahi pata.

Recovery: DD ke baad lot ghataane se recovery slow hoti hai (London: -64% DD ke baad
median 20.3 mahine wapas, 1 saal me recover chance 11% vs lot-freeze 48% — lekin freeze
trough par ~8x % risk hai).

Step rule ki kamzori: $199 tak lot nahi badhta, $200 par ekdum double — agla DD double $ me.
Continuous proportional thoda behtar raha jahan edge tha.

## Track 2 — High win-rate bots audit (18+ naye, Phase 4 wale repeat nahi)

Detail: [track2_bots/TRACK2_REPORT.md](track2_bots/TRACK2_REPORT.md)

Rules-fit 6 logics, raw OOS 2021-2026, $100/0.01 lot, same-day exit:
- Asian breakout (GoldScalperM15): win 50.3%, expectancy +0.007R — coin toss
- EMA9/21+RSI (WHAM): win 40.6%, -0.009R
- Swing breakout+ADX (GoldenKafle): win 39.2%, -0.039R
- Trend pullback (SlingShot proxy): win 40.2%, -0.012R
- EMA+MACD+RSI (Deriv): win 41.0%, -0.001R
- Waka first-entry bina grid: win 49.5%, -0.015R

Win rate ka sach numbers me:
- Wahi pullback entries, TP sirf 0.25R kar do: win 40% -> 77.2%, lekin avg win +$0.44
  vs avg loss -$1.67, total -$1,197. High win rate = chhota target geometry, edge nahi.
- Gold Scalper Trading: 98.19% win lekin TP ~$1 / SL ~$30.
- Martingale grid: gold $40 against = -$2,510 (account ka 25x). Waka Waka developer ka
  apna signal Oct 2026 me -99% blow ho chuka hai.
- AI Gold Scalp Pro 89% win + PF 2.02 ka matlab hi hai avg loss ~4x avg win.

Koi bot adopt nahi, tracker me change nahi. TwisterPro (80% win, 105 live trades) sabse
kam-bura claim hai lekin closed-source, chhota sample — proven nahi.

## Bottom line user frame me

- Scaling: $100 -> $200 realistic (3 saal me 54-80% chance, best configs), $1000 tail hai.
  Lot badhaane se $/week badhega jab equity badhegi, lekin % wahi rahega jo strategy ka hai.
- Bots: win rate dekh ke kuch nahi milta; expectancy hi asli number hai, aur wo in bots me
  ~0 ya negative hai jab RR>=1 aur no-grid rules lagte hain.
- Kuch proven nahi, demo/paper only, koi guarantee nahi.
