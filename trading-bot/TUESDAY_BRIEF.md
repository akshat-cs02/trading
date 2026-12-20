# Mangalvaar 1 Dec 2026 — NIFTY weekly expiry, intraday live test briefing (demo only, no real money)

Prepared Thu 26 Nov 2026 ~13:45 IST, so the next window is locked in advance — Monday and Thursday were both missed because the broker decision was left to the morning of the test.

## Kal kya hai — Tue 1 Dec 2026
- **NIFTY weekly expiry** (lot 75, strike step 50). Expiry din — unwinding + premium decay tez hoga, intraday reading ke liye achha test din hai, expiry-day risk bhi zyada hai. Demo only.
- BANKNIFTY monthly expiry Tue 29 Dec 2026; SENSEX weekly expiry Thu 3 Dec 2026 (monthly last Thursday).
- Reference closes — **Mon 30 Nov 2026 close (updated Mon raat ~18:45 IST, market close ke baad): NIFTY 26,150.55 (+543.35, +2.12%), SENSEX 85,021.02 (+1,681.76, +2.02%), BANKNIFTY 64,787.15 (+1,746.25, +2.77%).** NIFTY 26,000 ke upar pehli baar ~11 mahine me band hua (Jan 2026 ke baad highest), November me ~13–14% up. Ye closes sirf reference hain — Tue ke S/R sirf live chain se banenge, in closes se nahi. Wed 25 Nov close (SENSEX 83,938.28, NIFTY 25,819.25) aur Thu 26 Nov ka close Tue ke liye stale hain. Reference ke liye: Mon close ke aas-paas NIFTY strikes 26,100 / 26,150 / 26,200 hain (step 50) — ye sirf strike grid ka hisaab hai, koi signal nahi. Sources: Moneycontrol / Hindu BusinessLine / CNBC-TV18 closing reports, 30 Nov 2026.

## Route status — verified Wed 25 Nov, market hours
- **Direct API (is VM se): BLOCKED.** NSE homepage + v3 API Akamai 403, BSE curl 56. Koi snapshot nahi bana.
- **Plan B browser: BLOCKED.** NSE aur BSE dono sites par Akamai "Access Denied", koi CAPTCHA nahi.
- **Bacha hua rasta: sirf Plan C (broker API).** Ya user apne phone/browser se chain khole — us device ka IP alag hai, untested hai.

## Broker — comparison (verified Wed 25 Nov ~14:50 IST, official docs + broker community; live account test abhi bhi baaki)
| Broker | Option-chain / OI data | Cost | Login / token |
|---|---|---|---|
| Upstox API | Dedicated endpoint `GET /v2/option/chain` — per strike CE/PE `oi` + `prev_oi`, PCR, spot | Free (market-data APIs free) | Daily OAuth token agle subah ~03:30 tak; **1-saal ka read-only Analytics Token** bhi — chain + OI + India VIX bina daily login |
| Fyers API v3 | Dedicated endpoint `/data/options-chain-v3` — per-leg OI, OI change, IV, Greeks, LTP; max 50 strikes; OI NSE se har 3 min update — recorder ki 3-min cadence se match | Free | Daily browser OAuth, token agle subah tak; refresh-token endpoint Oct 2026 se band, har subah fresh login |
| Angel One SmartAPI | No server-side chain endpoint — chain scrip-master + quotes se assemble karni padegi; alag OI-data / OI-buildup / PCR / Greeks endpoints | Free | Client code + MPIN + **TOTP se headless API login** — subah 09:15 bina browser ke login ho sakta hai; JWT aadhi raat khatm |
| Zerodha Kite Connect | No dedicated chain endpoint — quotes/candles + WebSocket se chain banani padegi | Connect ₹500/month per app (Personal free, par usme market data nahi) | Daily browser OAuth, token agle subah ~06:00 tak |

Seedha matlab: chain ke liye **Upstox ya Fyers sabse seedhe** hain; **Angel hi ekmatra hai jo 09:15 bina browser ke login kar sakta hai**; Zerodha sabse mehenga aur usme bhi chain khud banani padegi.
- SEBI 1 Apr 2026 static-IP rule sirf order API pe hai, market-data / option-chain pe nahi.

## Underlying keys — ab teeno indices ke liye resolved (live account test abhi bhi baaki)
| Index | Upstox `instrument_key` | Fyers symbol |
|---|---|---|
| NIFTY | `NSE_INDEX\|Nifty 50` | `NSE:NIFTY50-INDEX` |
| BANKNIFTY | `NSE_INDEX\|Nifty Bank` | `NSE:NIFTYBANK-INDEX` |
| SENSEX | `BSE_INDEX\|SENSEX` | `BSE:SENSEX-INDEX` (wrapper-sourced, official docs se confirm nahi) |

- Upstox NIFTY/BANKNIFTY keys: Upstox community — websocket subscription aur option-chain example dono me yahi keys (`NSE_INDEX|Nifty 50`, `NSE_INDEX|Nifty Bank`), verified Thu 26 Nov ~13:45 IST.
- Fyers NIFTY/BANKNIFTY symbols: wrapper constants (`NSE:NIFTY50-INDEX`, `NSE:NIFTYBANK-INDEX`); Fyers official docs me bhi index example `NSE:NIFTY50-INDEX` hai.
- SENSEX Upstox key: Upstox community staff ne confirm kiya ("instrumentKey is correct and it is working fine"), Thu 26 Nov ~12:40 IST. Fyers SENSEX symbol wrapper se hai.
- Matlab: broker chunte hi kisi index ka key pehle se pata hai — ye blocker khatm. Live account test abhi bhi baaki hai.

## Mon 30 Nov raat ko setup checklist (Tue 1 Dec subah 09:10 pe nahi)
1. Sirf broker ka **NAAM** batana hai (jo account pehle se hai) — API keys/secrets chat me bilkul mat bhejna, setup secure flow se hoga.
2. Broker app + login usi raat: Upstox ho to Analytics Token (1 saal) ya daily OAuth; Fyers ho to daily OAuth; Angel ho to TOTP login check.
3. Ek test chain call: NIFTY, expiry `2026-12-01`, `oi` + `prev_oi` har leg pe aa raha hai ya nahi — ye check Mon raat ko hi hona chahiye. Recorder ready hai: `broker_recorder.py` (Upstox-only) — parser official Upstox docs shape se verified aur offline selftest pass (Fri 27 Nov subah, empty `market_data` edge case samet). Mon raat command: `UPSTOX_ACCESS_TOKEN='<token>' python3 broker_recorder.py --test-call NIFTY` — token env var se, chat me kabhi nahi. Live account test abhi bhi baaki hai. Agar broker Upstox nahi hua to ye file kaam nahi aayegi — us broker ka adapter Mon raat ko banana padega.
4. Recorder + demo_tracker.csv ready (abhi header-only, zero snapshots — Mon aur Thu dono test miss hue).
5. Tue subah 09:10 pe sirf "haan" — setup dobara nahi hoga.

## Agar Tue test hota hai to flow (INTRADAY_PLAN.md se)
- 09:15–09:35: No Trade Zone — sirf record (har 3 min snapshot).
- 09:35 ke baad: support = sabse zyada fresh PE writing wala strike; resistance = sabse zyada fresh CE writing. Signal sirf shift / unwinding + breakout ya band-edge rejection pe. Band ke beech = NO TRADE. Max 2–3 signals/day, har signal demo_tracker.csv me log.
- Koi live run ya schedule user ki haan ke bina nahi banega. Demo/paper only, koi real paisa nahi.

## Tue 1 Dec ka kya hua (record ke liye — updated Tue 1 Dec ~12:45 IST)
- NIFTY weekly expiry ka poora live test miss ho gaya — broker ka naam Mon raat ko nahi aaya, Tue subah 06:43 IST wale aakhri-window message (08:30 deadline, sirf Upstox subah salvage ho sakta tha) ka bhi koi jawab nahi aaya, isliye 09:10 recording shuru nahi hui. 09:15–09:35 No Trade Zone aur morning OI shifts dobara nahi milenge. demo_tracker.csv abhi bhi header-only, zero snapshots.
- Agla mauka: Thu 3 Dec SENSEX weekly expiry — brief ~/workspace/trading-bot/THURSDAY_DEC3_BRIEF.md me ready hai, setup Wed 2 Dec raat ko.

## Thu 26 Nov ka kya hua (record ke liye)
- SENSEX monthly expiry ka poora live test miss ho gaya — broker ka naam raat ko nahi aaya, isliye 09:15 recording shuru nahi hui. Subah ke 09:15–09:35 No Trade Zone aur morning OI shifts dobara nahi milenge.
- Aaj dopahar ka ek rasta 15:30 close tak khula tha: user apne phone pe bseindia.com / nseindia.com khol ke chain dekhe, spot + top CE/PE OI strikes bheje, Muse usse ek-off afternoon reading bana dega. Ye broker API ka replacement nahi.
