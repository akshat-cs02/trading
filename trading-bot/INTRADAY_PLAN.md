# Intraday OI Bot - Asli Plan (User correction, 21 Nov 2026)

Galti sudhari: Bade traders next-day prediction nahi karte. Wo subah 9:15 pe live option chain ke saamne baithte hain, din bhar OI padhte hain, support/resistance wahi se decide karke intraday trade lete hain.
Isiliye bot ka main mode ab INTRADAY hoga. EOD backtest (Run 1) waste nahi gaya - usse 2 seekh mili jo intraday pe bhi lagegi: (1) pinned/tang range me trade mat karo, (2) ek akela signal nahi, confluence chahiye.

## Din ka flow
- **9:15-9:35 - No Trade Zone:** Market khulne do, OI banne do. Bot sirf record karega. Kal ke EOD levels (support/resistance/Max Pain) starting reference rahenge.
- **Har 3 minute:** Live chain ka snapshot save hoga - strike-wise OI, Change in OI, spot, IV. Yehi hamara apna intraday database banega.
- **9:35 ke baad - Reading shuru:**
  1. Subah kis strike pe sabse zyada fresh OI juda? CE side wala = din ka resistance, PE side wala = din ka support.
  2. **Shift hi signal hai:** PE writing upar ke strike pe shift = writers bullish, din upar ja sakta hai. CE writing neeche ke strike pe shift = bearish.
  3. **Unwinding + Breakout:** Price resistance ke paas + wahan CE unwinding = deewar toot rahi hai, CALL setup. Price support ke paas + PE unwinding = PUT setup.
  4. **Price + OI (intraday):** 15-min pe price up + futures/ATM OI up = Long Buildup (asli taqat), price up + OI down = Short Covering (kamzor, jaldi thak sakta hai).
  5. **Band ke beech = No Trade:** Price din ke support-resistance ke beech fansa hai to koi trade nahi. Trade sirf band ke kinare pe rejection ya band ke bahar breakout pe.
- **Signal format (jab setup bane, fixed time nahi):**
  `10:12 AM | NIFTY 25900 CE BUY | Spot 25840 | Kaaran: 25800 PE pe 40L fresh writing, support 25750 se shift hoke 25800 hua, 26000 CE unwinding | SL: spot 25780 ke neeche | Target: 25980 / 26050`
- **Ek din me max 2-3 signal.** Har signal demo tracker me log hoga - entry, SL, target, result.

## Sabse badi practical sachchai - DATA
- Intraday option chain ka purana (historical) data free me kahin nahi milta. Isiliye intraday ka backtest EOD ki tarah peeche ja ke nahi ho sakta.
- Hal: **Somvaar se hum khud har 3 min snapshot record karke apna data banayenge.** User ka 1-2 mahine demo plan bilkul isi ke liye perfect hai - data bhi banta jayega, accuracy bhi live measure hogi, aur jo galat hoga wo intraday data pe hi sudhrega.
- Live source test (21 Nov, Saturday): NSE ka purana API endpoint band ho chuka hai (404). Naya v3 endpoint mila lekin weekend pe khaali {} deta hai. **Pakka test Somvaar 9:15 pe market hours me hi hoga.** Agar direct API na chala to Plan B: live browser se NSE chain page padhna. Plan C: user ka broker API (Upstox/Zerodha/Fyers) connect karna.

## 8/10 wali baat pe imandaari
TV/YouTube pe dikhne wale traders ke 8/10 ka hisab koi audit nahi karta, aur unka edge sirf OI padhna nahi hota - setup na bane to trade na lena, chhota SL, aur galat hote hi turant nikalna bhi hota hai. Bot me ye teeno discipline bhi code karenge. Hamara 8/10 ka dawa nahi, demo tracker jo sach dikhayega wahi final hoga.
