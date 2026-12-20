# Trading Bot v1 - Blueprint (Demo / Paper Only)

Goal: Har trading day ek clear signal - CALL ya PUT, strike ke saath - NIFTY / BANKNIFTY / SENSEX me se. Pehle 1-2 mahine sirf demo (paper) pe accuracy check, koi real paisa nahi.

## Phase 1 - Data & Insights (pehle ye banega)
Source: NSE/BSE daily Bhavcopy (free, official) + spot/futures OHLC
Har din ke liye per underlying:
- PCR (OI aur Volume) - trend ke saath (aaj vs kal vs 5-day avg)
- Max Pain
- Sabse bade CE OI = Resistance, sabse bade PE OI = Support
- Change in OI - kis strike pe fresh writing / unwinding hui
- Underlying trend: close vs 5/10/20 EMA, RSI, pichle din ke high/low break
- ATM premium aur usse implied IV (Black-Scholes se calculate)
- Expiry day / event day flag (zyada risk wala din = No Trade bhi ek valid signal)

Sample verified 20-Nov-2026 (NSE Bhavcopy se live test):
- NIFTY close 25800.6, nearest expiry 23-Nov-2026
- PCR (OI) 1.67, Max Pain 25500
- Resistance 26000 CE (OI 1.37 Cr), Support 25500/25000 PE (OI 1.38 / 1.56 Cr)
- BANKNIFTY PCR (OI) 1.37

## Phase 2 - Signal Rule v2: OI-FIRST (user ki requirement, 21 Nov 2026)
Bade traders wali reading: pehle OI bolega direction, price sirf confirmation hai. Indicators (EMA/RSI) sirf tie-breaker, main signal nahi.

OI padhne ke 5 core rules:
1. **Price + OI = 4 bhav:** Price up + OI up = Long Buildup, Price down + OI up = Short Buildup, Price up + OI down = Short Covering, Price down + OI down = Long Unwinding. Futures + ATM options dono pe check.
2. **Writer hi smart money hai:** PE writing badhna = writer ko lagta hai market neeche nahi jayega = bullish. CE writing badhna = bearish. Writing kis strike pe hai, wahi asal support/resistance hai.
3. **Support/Resistance SHIFT sabse bada signal hai:** Agar PE writing roz upar wale strike pe shift ho rahi hai (25000 -> 25300 -> 25700) to support upar chadh raha hai = uptrend jaari. Agar CE writing neeche shift ho to resistance neeche aa raha hai = downtrend.
4. **Unwinding = deewar tootna:** Resistance strike pe CE OI ghata (unwinding) + price uske paas = breakout ke chances. Support pe PE unwinding = support kamzor.
5. **PCR + Max Pain = context, signal nahi:** PCR extreme (>1.5 ya <0.6) pe caution, Max Pain expiry ke aas-paas pull deta hai. Sirf PCR dekh ke trade nahi.

Score (OI ko double weight):
- Fresh PE writing / CE unwinding (bullish OI) = +2, fresh CE writing / PE unwinding = -2
- Support shift up = +2, resistance shift down = -2 (aur ulta bhi)
- Price+OI quadrant: Long Buildup +1, Short Buildup -1, Short Covering +0.5, Long Unwinding -0.5
- PCR / Max Pain / trend = sirf +1 / -1 confirmation each
Score >= +3 => CALL, Score <= -3 => PUT, beech me => NO TRADE

### OI reading ka live example (23-Nov expiry, NIFTY) - aise hi bot padhega
- 13 Nov: Spot 25144, PCR 1.13, support 25000 PE, resistance 26000 CE - neutral
- 19 Nov: Spot 25514. Ek din me PE OI +7.49 Cr, CE OI -2.65 Cr. Fresh PE writing 25300/25350/25400 pe (spot ke bilkul paas), CE unwinding 25500/25400 pe. Matlab writers ne support 25000 se utha ke 25300+ kar diya, resistance ki deewar toot rahi thi = strong bullish reading
- 20 Nov: Spot 25801. PE OI phir +2.0 Cr, fresh PE writing ab 25500/25650/25700 pe - support phir upar shift. CE unwinding 25500/25600 pe jaari. Ekmatra bachi deewar 26000 CE (1.37 Cr OI)
- Bot ka nateeja us din: CALL bias, jab tak 25500-25700 support tootta nahi. Caution: PCR 1.67 extreme hai aur Max Pain 25500 hai, expiry paas hai - position size / confidence ghata ke
Strike selection: ATM ya 1 strike ITM (delta ~0.5-0.6), expiry = nearest weekly/monthly
Har signal ke saath: Entry premium range, Stop Loss (premium ka ~30% ya underlying level), Target 1 / Target 2, Reason (konsa factor kya bola), Confidence (score based)

Note: Ye rules backtest ke baad hi final honge. Pehle 3-5 saal ke EOD data pe backtest, phir hi demo shuru.

## Phase 3 - Backtest
- 2019-2026 NIFTY EOD pe rule test: total signals, win rate, avg win/loss, max drawdown, expiry vs non-expiry alag performance
- Agar win rate + risk-reward milake expectancy positive nahi, to rule badlenge - demo me jaane se pehle

## Phase 4 - Demo (1-2 mahine, user ka plan)
- Roz subah signal (proposed time: 8:45 AM market se pehle, pichle close ke data pe; ya 9:25 AM opening confirmation ke baad - user decide karega)
- Har signal ek tracker sheet me log: date, underlying, CE/PE, strike, entry, SL, target, actual result, P&L (points/premium me)
- Hafte ke end pe accuracy report: win rate, net points, galtiyon ka pattern
- Demo ke 1-2 mahine baad hi real money pe sochna hai, pehle nahi

## Risk / Sachchai
- Option buying me time decay (theta) khilaf hota hai, 50-55% win rate bhi achhe RR ke saath hi kaam karta hai
- Koi bot 100% ya guarantee nahi de sakta. Bot ka kaam discipline aur data-based bias hai, prediction guarantee nahi
- No Trade wale din bhi bot bolega - zabardasti roz trade nahi

## Pending decisions (user se)
1. Pehle sirf NIFTY se shuru karein ya teeno (NIFTY+BANKNIFTY+SENSEX) ek saath?
2. Intraday (usi din square-off) ya 1-3 din positional?
3. Signal time: 8:45 AM pre-market ya 9:25 AM open ke baad?
