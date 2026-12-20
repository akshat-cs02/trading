# Backtest Report - Run 1 (21 Nov 2026)
Data: NSE FO Bhavcopy, 2 Jun 2025 - 20 Nov 2026, 365 trading days, NIFTY nearest expiry chain.
Method: Day T close ke OI se Day T+1 prediction, Day T+1 ke asli close se match. Koi lookahead nahi.
Market baseline: UP din 149, DOWN din 149, FLAT din 66 (0.15% band). Matlab bina soche guess = 50%.

## Results
| Version | Signals | Accuracy | CALL acc | PUT acc |
|---|---|---|---|---|
| v1 (total OI + PCR) | 195 | 43.1% | 46.9% (96) | 39.4% (99) |
| v2 (near-spot writing) | 179 | 41.3% | 44.1% (102) | 37.7% (77) |
| v3 (confluence + band filter) | 41 | 56.1% | 61.1% (36) | 5 signals only |

## Galtiyon se seekha (sabse important hissa)
1. **Flat/pinned range sabse bada dushman hai:** Jab support-resistance band <800 pts tha, v2 accuracy sirf ~40% (galat 47 vs sahi 31). Writers dono taraf likh ke market ko bandh dete hain - aise din NO TRADE hi sahi hai.
2. **Ek din ki writing noise hai:** Sirf 1 din ke PE/CE writing pe signal = ulta padta tha. Lekin **support shift + PE writing ek saath (confluence)** = kaam kiya.
3. **CALL rule mila hai:** Support upar shift + spot ke paas fresh PE writing + band >=800 pts => 36 signals, 61.1% accuracy. PCR >1 jodne pe 22 signals pe 68.2% (sample chhota hai, overfit ka khatra - aur data pe test hoga).
4. **PUT rules lagbhag sab fail:** Support shift down = 41.4% (87 signals), CE writing + PCR low = 37.5%. Is period me bearish OI agle din down nahi la paya - girne pe writers support bana dete the aur market palat jata tha. PUT ke liye alag approach lagegi (ya PUT ko sirf 'CALL mat lo' filter ki tarah use karenge).
5. **Sabse zyada predictive ek feature:** Near-spot PE OI change, correlation +0.13 next-day return se. Baaki sab isse kamzor.
6. Expiry din khaas kharab nahi tha (14 galat vs 15 sahi) - hamari purani dharna galat nikli, data ne sudhara.

## Imandaari wali chetaavni
- v3 ke 41 signals bohot kam hain. 56% accuracy ka matlab abhi pakka nahi - pehle half pe v3 = 50.0%, dusre half pe 59.3%. Sample badhana padega.
- Ye direction accuracy hai, option premium P&L nahi. Theta decay ke kaaran direction sahi hone pe bhi option khareedne wala haar sakta hai - premium wala hisab agle run me strike-wise data se hoga.

## Agle steps (Run 2)
1. Data 2022 se badhana (purana bhavcopy format ka parser banana padega) - taaki bear market wala period bhi aaye aur PUT rules fair test hon, sample 41 se 200+ signals ho.
2. PUT ke liye naye rules: PE unwinding + price pehle se weak, ya bearish signal ko sirf filter ki tarah.
3. Strike-wise premium tracking: ATM CE/PE kal ke close pe kharido, parso becho - asal P&L wali accuracy.
4. Walk-forward testing: purane data pe rule banao, naye pe test karo - overfitting pakadne ke liye.
