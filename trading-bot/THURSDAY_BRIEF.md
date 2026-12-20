# Guruvaar 26 Nov 2026 — SENSEX monthly expiry, intraday live test briefing (demo only, no real money)

## Route status — verified Wed 25 Nov, market hours (yeh nayi baat hai)
- **Direct API (is VM se): BLOCKED.** Wed 25 Nov 12:42 IST probe — NSE homepage + v3 API dono Akamai 403, BSE saare Thursday expiries pe curl 56. Koi snapshot nahi bana.
- **Plan B browser (Muse browser se): BLOCKED — poori tarah band.**
  - NSE `nseindia.com/option-chain`, 13:41–13:42 IST: Akamai "Access Denied", koi CAPTCHA nahi, reload + homepage bhi blocked, route change refuse hua. Spot/expiry/OI kuch mila nahi.
  - BSE `bseindia.com/markets/derivatives/derivOptionChain.aspx`, 13:43–13:45 IST: wahi Akamai "Access Denied", homepage bhi blocked (site-wide). SENSEX spot/expiry/OI kuch mila nahi.
  - Matlab: NSE aur BSE dono sites Muse ko allow nahi karti — ye block is environment ke IP/route pe hai.
- **Bacha hua rasta: sirf Plan C (broker API).** Ya user apne khud ke phone/browser se chain khol ke padhe — us device ka IP alag hai, block wahan lagu ho bhi sakta hai, nahi bhi; untested hai.

## Kal kya hai — Thu 26 Nov 2026
- **SENSEX monthly expiry** (lot 20, strike step 100). Expiry din hai — unwinding + premium decay tez hoga, isiliye intraday reading ke liye achha test din hai, lekin expiry-day risk bhi zyada hai. Demo only.
- NIFTY nearest expiry Tue 1 Dec (weekly), BANKNIFTY monthly Tue 29 Dec — Thursday unka normal reading day hai.
- Monday 23 Nov close (sirf reference, prediction nahi): NIFTY 25,349.65 (-1.75%), BANKNIFTY 62,585.35 (-3.17%), SENSEX 82,435.99 (-1.77%). Friday SENSEX support 83000 ab spot se upar hai — use support mat samajhna. Thursday ke S/R sirf live chain se banenge.

## Plan C — broker API comparison (verified Wed 25 Nov ~14:50 IST, web research — official docs + broker community; live account test abhi bhi baaki)
| Broker | Option-chain / OI data | Cost | Login / token |
|---|---|---|---|
| Zerodha Kite Connect | No dedicated chain endpoint — quotes/candles (OI ke saath) + WebSocket se chain banti hai | Connect ₹500/month per app (Personal free, par usme market data nahi) | Daily browser OAuth; token agle subah ~06:00 tak |
| Upstox API | **Dedicated endpoint** `GET /v2/option/chain` (official docs) — per strike CE/PE `market_data.oi`, PCR, underlying spot; expiry keywords `current_week` / `current_month` | Free (market-data APIs free — Upstox community, Nov 2026) | OAuth daily token agle subah ~03:30 tak; **Analytics Token (1 saal, read-only)** bhi — option chain + OI + India VIX usse bhi chalte hain, daily login nahi |
| Angel One SmartAPI | **No server-side option-chain endpoint** — chain scrip-master + quotes se assemble karni padegi; alag analytics endpoints hain: OI data, OI buildup, PCR, Greeks | Free (market + historical data free) | Client code + MPIN + **TOTP se headless API login** (schedule refresh aasan); JWT aadhi raat khatm, refresh token usi din renew kar sakta hai |
| Fyers API v3 | **Dedicated endpoint** `/data/options-chain-v3` — per-leg OI, OI change (`oich`), IV, Greeks, LTP, volume; `strikecount` max 50; **OI NSE se har 3 min update hota hai** (Fyers community) — recorder ki 3-min cadence se match | Free | OAuth (auth code, browser login har subah); token agle subah tak; refresh-token endpoint Oct 2026 se band (SEBI compliance) |

- Sources (25 Nov 2026): Upstox official docs upstox.com/developer/api-documentation/get-pc-option-chain/; Upstox community token/Analytics Token threads; Zerodha pricing — indfolio.com/blog/zerodha-kite-connect-api-charges, elitealgo.in (Zerodha pages se 9 Nov 2026 re-check); Angel One — indfolio.com/blog/angel-one-smartapi-algo-trading, brokerkit-angelone; Fyers — fyers.in/community option-chain frequency thread, antsheel.com 4-broker comparison (Oct 2026 integrations), fyers-apiv3 docs.
- **Bot ke liye matlab:** Upstox aur Fyers chain ke liye sabse seedhe hain (dedicated endpoint, OI field ready). Angel me chain assemble karni padegi, par uska TOTP login hi ekmatra headless/schedule-friendly hai — subah 09:15 bina browser ke login ho sakta hai. Zerodha sabse mehenga (₹500/month) aur usme bhi chain khud banani padegi.
- **SENSEX key — RESOLVED Thu 26 Nov ~12:40 IST (web research, live account test abhi bhi baaki):**
  - **Upstox:** underlying key `BSE_INDEX|SENSEX` — Upstox community staff ne confirm kiya ("instrumentKey is correct and it is working fine"), aur usi key se option chain + strikes data sahi aata hai (Mar 2026 thread). Official docs: `GET /v2/option/chain?instrument_key=BSE_INDEX|SENSEX&expiry_date=2026-11-26` — har leg pe `oi` + `prev_oi` milta hai.
  - **Fyers:** underlying symbol `BSE:SENSEX-INDEX` — Fyers API wrapper (pkg.go.dev, All-In-One-Broker/Fyers) me NIFTY ke `NSE:NIFTY50-INDEX` wale pattern pe; official Fyers docs se abhi confirm nahi hua, live check baaki hai. Options-chain-v3 call: `symbol=BSE:SENSEX-INDEX`, `strikecount` max 50.
  - Matlab: broker chunte hi SENSEX key pehle se pata hai — ye blocker khatm. Live account test abhi bhi baaki hai.
- Note: 1 Apr 2026 se SEBI/exchange rule — order API ke liye registered static IP chahiye, lekin market-data / option-chain ke liye nahi. Isiliye broker API ka data route VM ke NSE/BSE block se alag hai.
- **User ko kya karna hai (Tue 1 Dec test ke liye, Mon 30 Nov raat ko — 1 Dec subah 09:10 pe nahi): sirf broker ka NAAM batana hai.** API keys/secrets chat me bilkul mat bhejna — setup secure flow se hoga. Broker app banani + login karni us raat hogi, tabhi 1 Dec 09:15 pe reading shuru ho sakti hai.
- Thu 26 Nov ka live test nahi ho paya (upar midday status dekho) — agla mauka Tue 1 Dec (NIFTY weekly expiry) hai.

## Thu 26 Nov midday status — 12:40 IST (verified, web sources)
- **Aaj ka poora live test nahi ho paya:** broker ka naam raat ko nahi aaya, isliye koi broker setup nahi hua aur 09:15 recording shuru nahi hui. Subah ke 09:15–09:35 No Trade Zone aur morning OI shifts dobara nahi milenge — aaj sirf dopahar ki ek-off reading possible hai, poora test nahi.
- **Aaj ka market (reference only, bot signal nahi):** Wed 25 Nov close SENSEX 83,938.28, NIFTY 25,819.25 (Monday close 82,435.99 ab stale hai). Thu ~12:00 IST SENSEX ~84,420 (+0.57%), NIFTY ~25,930 (+0.43%); day high 84,551.74, low 83,754.66, open 84,301.40. Third-party chain snapshot 09:34 IST (Bullmatics): spot 84,068.23, PCR (OI) 0.92, Max Pain 84,000, call wall 85,000, put wall 83,000, 84,100 straddle 612.25, India VIX 17.48 — ye aggregator snapshot hai, recorder data nahi.
- **Agla mauka: Tue 1 Dec (NIFTY weekly expiry).** Broker setup usse pehle wali raat hona chahiye; SENSEX key ab upar resolved hai.
- **Aaj dopahar ka ek rasta (15:30 close tak):** user apne phone pe bseindia.com / nseindia.com khol ke chain dekhe — agar us device pe khul jaaye to spot + top CE/PE OI strikes bhej de, Muse usse ek-off afternoon reading bana dega. Ye broker API ka replacement nahi, ek baar ka kaam-chalau tareeka hai.

## Agar kal test hota hai to flow (INTRADAY_PLAN.md se)
- 09:15–09:35: No Trade Zone — sirf record (har 3 min snapshot, jab route mile).
- 09:35 ke baad: support = sabse zyada fresh PE writing wala strike; resistance = sabse zyada fresh CE writing. Signal sirf shift / unwinding + breakout ya band-edge rejection pe. Band ke beech = NO TRADE. Max 2–3 signals/day, har signal demo_tracker.csv me log.
- Koi live run ya schedule user ki haan ke bina nahi banega.

## Manual fallback (untested)
- User apne phone pe nseindia.com / bseindia.com khol ke chain dekh sakta hai — agar us device pe khul jaaye to spot + top CE/PE OI strikes bhej de, Muse usse reading bana dega. Ye broker API ka replacement nahi, ek baar ka kaam-chalau tareeka hai.
