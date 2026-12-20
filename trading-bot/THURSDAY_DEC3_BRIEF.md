# Guruvaar 3 Dec 2026 — SENSEX weekly expiry, intraday live test briefing (demo only, no real money)

Prepared Tue 1 Dec 2026 ~12:45 IST, after the Tue 1 Dec NIFTY test was missed (broker name never came by the 08:30 IST deadline / 09:10 IST start — third missed test after Mon 23 Nov and Thu 26 Nov). This brief is ready in advance so the Wed 2 Dec night setup is the only thing left.

## Kal kya hai — Thu 3 Dec 2026
- **SENSEX weekly expiry** (lot 20, strike step 100). Expiry din — unwinding + premium decay tez hoga, intraday reading ke liye achha test din hai, expiry-day risk bhi zyada hai. Demo only.
- Aage: SENSEX weekly Thu 10 Dec, Thu 17 Dec; BANKNIFTY monthly Tue 29 Dec 2026.
- Reference closes — **Wed 2 Dec 2026 (filled Wed evening ~19:40 IST, consistent across MarketCalls / Univest / OneTrader post-market reports): SENSEX 83,630.69 (−1.01%, −852.39), NIFTY 25,670.00 (−0.86%, −223.25), BANKNIFTY 63,785.55 (−0.60%, −382.50).** Tue 1 Dec close (ab stale): SENSEX 84,483.08, NIFTY 25,893.25, BANKNIFTY 64,168.05. Ye closes sirf reference hain — Thu ke S/R sirf live chain se banenge, in closes se nahi. Reference ke liye: Wed close ke aas-paas SENSEX strikes 83,500 / 83,600 / 83,700 hain (step 100) — ye sirf strike grid ka hisaab hai, koi signal nahi. Note: Tue expiry-day closing auction me NIFTY briefly ~3% gira tha (25,370.45 indicative) phir 25,893.25 pe settle hua — expiry-day CAS volatility ka reminder, signal nahi.

## Route status — verified Wed 25 Nov, market hours
- **Direct API (is VM se): BLOCKED.** NSE homepage + v3 API Akamai 403, BSE curl 56. Koi snapshot nahi bana.
- **Plan B browser: BLOCKED.** NSE aur BSE dono sites par Akamai "Access Denied", koi CAPTCHA nahi.
- **Bacha hua rasta: sirf Plan C (broker API).** Phone se chain khol ke bhejne wala one-off offer Thu 26 Nov ko expire ho gaya tha — dobara offer nahi karna (memory 27 Nov).

## Broker — comparison (verified Wed 25 Nov ~14:50 IST, official docs + broker community; live account test abhi bhi baaki)
| Broker | Option-chain / OI data | Cost | Login / token |
|---|---|---|---|
| Upstox API | Dedicated endpoint `GET /v2/option/chain` — per strike CE/PE `oi` + `prev_oi`, PCR, spot | Free (market-data APIs free) | Daily OAuth token agle subah ~03:30 tak; **1-saal ka read-only Analytics Token** bhi — chain + OI + India VIX bina daily login |
| Fyers API v3 | Dedicated endpoint `/data/options-chain-v3` — per-leg OI, OI change, IV, Greeks, LTP; max 50 strikes; OI NSE se har 3 min update — recorder ki 3-min cadence se match | Free | Daily browser OAuth, token agle subah tak; refresh-token endpoint Oct 2026 se band, har subah fresh login |
| Angel One SmartAPI | No server-side chain endpoint — chain scrip-master + quotes se assemble karni padegi; alag OI-data / OI-buildup / PCR / Greeks endpoints | Free | Client code + MPIN + **TOTP se headless API login** — subah 09:15 bina browser ke login ho sakta hai; JWT aadhi raat khatm |
| Zerodha Kite Connect | No dedicated chain endpoint — quotes/candles + WebSocket se chain banani padegi | Connect ₹500/month per app (Personal free, par usme market data nahi) | Daily browser OAuth, token agle subah ~06:00 tak |

Seedha matlab: chain ke liye **Upstox ya Fyers sabse seedhe** hain; **Angel hi ekmatra hai jo 09:15 bina browser ke login kar sakta hai**; Zerodha sabse mehenga aur usme bhi chain khud banani padegi.
- SEBI 1 Apr 2026 static-IP rule sirf order API pe hai, market-data / option-chain pe nahi.

## Underlying keys — SENSEX ke liye resolved (live account test abhi bhi baaki)
| Index | Upstox `instrument_key` | Fyers symbol |
|---|---|---|
| SENSEX | `BSE_INDEX\|SENSEX` (Upstox community staff ne confirm kiya, Thu 26 Nov ~12:40 IST) | `BSE:SENSEX-INDEX` (wrapper-sourced, official docs se confirm nahi) |
| NIFTY | `NSE_INDEX\|Nifty 50` | `NSE:NIFTY50-INDEX` |
| BANKNIFTY | `NSE_INDEX\|Nifty Bank` | `NSE:NIFTYBANK-INDEX` |

## Wed 2 Dec raat ko setup checklist (Thu 3 Dec subah 09:10 pe nahi)
1. Sirf broker ka **NAAM** batana hai (jo account pehle se hai) — API keys/secrets chat me bilkul mat bhejna, setup secure flow se hoga.
2. Broker app + login usi raat: Upstox ho to Analytics Token (1 saal) ya daily OAuth; Fyers ho to daily OAuth; Angel ho to TOTP login check.
3. Ek test chain call: SENSEX, expiry `2026-12-03`, `oi` + `prev_oi` har leg pe aa raha hai ya nahi — ye check Wed raat ko hi hona chahiye. **Correction (Tue 1 Dec ~13:45 IST, verified): `broker_recorder.py` me koi code change nahi chahiye** — `KEYS`/`EXPIRIES` me SENSEX pehle se hai (`BSE_INDEX|SENSEX`, expiry `2026-12-03`), aur `--selftest` pass hua. Wed raat command: `UPSTOX_ACCESS_TOKEN='<token>' python3 broker_recorder.py --test-call SENSEX` (token env var se, chat me kabhi nahi). Sirf Upstox ke liye hai — koi aur broker ho to uska adapter Wed raat ko banana padega.
4. Recorder + demo_tracker.csv ready (abhi header-only, zero snapshots — Mon 23 Nov, Thu 26 Nov aur Tue 1 Dec teeno test miss hue).
5. Thu subah 09:10 pe sirf "haan" — setup dobara nahi hoga.

## Agar Thu test hota hai to flow (INTRADAY_PLAN.md se)
- 09:15–09:35: No Trade Zone — sirf record (har 3 min snapshot).
- 09:35 ke baad: support = sabse zyada fresh PE writing wala strike; resistance = sabse zyada fresh CE writing. Signal sirf shift / unwinding + breakout ya band-edge rejection pe. Band ke beech = NO TRADE. Max 2–3 signals/day, har signal demo_tracker.csv me log.
- Koi live run ya schedule user ki haan ke bina nahi banega. Demo/paper only, koi real paisa nahi.

## Tue 1 Dec ka kya hua (record ke liye)
- NIFTY weekly expiry ka poora live test miss ho gaya — broker ka naam Mon raat ko nahi aaya, Tue subah 06:43 IST wale aakhri-window message (08:30 deadline, sirf Upstox subah salvage ho sakta tha) ka bhi koi jawab nahi aaya, isliye 09:10 recording shuru nahi hui. 09:15–09:35 No Trade Zone aur morning OI shifts dobara nahi milenge.
