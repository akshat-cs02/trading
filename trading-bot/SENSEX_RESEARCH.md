# SENSEX source research — Sat 21 Nov 2026 (weekend, market closed)

## Kyun ye note hai
Monday 23 Nov ka live test abhi NIFTY + BANKNIFTY only hai — recorder me
SENSEX ka koi source nahi hai (MONDAY_BRIEF.md me gap pehle se likha hai).
Bot ka original brief teeno indices ka tha (NIFTY, BANKNIFTY, SENSEX), isliye
weekend pe SENSEX ka free/public raasta dhoondha gaya.

## Kya mila (Oct 2026 field notes, ek live NSE+BSE tool ke author se)
Source: dev.to article "No API key, no data vendor: pulling live NSE + BSE
option chains in Python" (26 Oct 2026) + uska MIT repo Strike & Hedge
(github.com/85599/Strike-and-Hedge), jisme SENSEX chain BSE se live load
hoti dikhayi gayi hai.
- BSE SENSEX chain endpoint ka naam: **`DerivOptionChain`**.
- Expiry is format me maangta hai: **`26 Nov 2026`** (dd Mon yyyy).
- **BSE expiry list publish nahi karta** — aane wale Thursdays ko ek-ek
  karke probe karna padta hai jab tak ek jawab na de.
- Dono exchanges Akamai ke peeche hain — plain `requests`/`urllib` ko 403
  milta hai; kaam karne wala tareeka `curl_cffi` (Chrome TLS fingerprint)
  + homepage se warm cookies hai. Hamara recorder abhi `urllib` use karta
  hai — SENSEX ke liye wahi code seedha nahi chalega.
- **BSE intraday `Absolute_Change_OI` = 0 bhejta hai** — matlab "flat" nahi,
  "abhi publish hi nahi hua". Hamare OI-first method ke liye iska matlab:
  BSE se day-change mat lo; **apne 3-min snapshots ka farak (OI_t −
  OI_{t-3min}) hi fresh writing ka source hoga.** Ye recorder ke design se
  waise bhi mil jayega.
- BSE koi IV nahi bhejta (hamare method ko IV chahiye bhi nahi — OI first).
- Ye scraper hai, licensed feed nahi; endpoint kabhi bhi badal sakta hai.

## Monday ke liye SENSEX kyun useful hai
- SENSEX weekly expiry **Thursday** hai; agla expiry **Thu 26 Nov 2026
  (monthly)** hai, phir 3 Dec, 10 Dec, 17 Dec (weekly). Matlab Monday 23 Nov
  SENSEX ke liye **expiry day nahi hai** — NIFTY wali expiry-day noise ke
  bina ek saaf test milega.
- Contract: lot size **20**, strike step **100** (BSE contract list, 20 Nov 2026 tak).
- Friday 20 Nov close (reference only, prediction nahi):
  - SENSEX spot **83,919.71** (+1.08%), PCR (OI) **~1.40**,
    Max Pain **83,500**, call wall **84,500**, put wall **81,500**
    (Bullmatics SENSEX page, close 20 Nov, expiry 26 Nov).
  - Dusra vendor (Nubra) thoda alag bolta hai — Max Pain 83,200, PCR 1.43 —
    isliye ye levels approximate reference hain, exact nahi.

## Update — Sat 21 Nov ~13:00 IST
- `curl_cffi` **ab available hai**: system pip PEP 668 se blocked tha, lekin
  `~/workspace/trading-bot/.venv` (Python venv) me `curl_cffi 0.17.0`
  install ho gaya aur import test pass hai. SENSEX recorder isi venv ke
  Python se chalega (`~/workspace/trading-bot/.venv/bin/python`).
- **Exact endpoint CONFIRM ho gaya** — Strike & Hedge `copilot/bse.py`
  (MIT repo, browser se padha 21 Nov 12:43 IST):
  `GET https://api.bseindia.com/BseIndiaAPI/api/DerivOptionChain/w?scrip_cd=1&ProductType=IO&Expiry=26 Nov 2026`
  (expiry `%d %b %Y`; dash format silently empty Table deta hai).
  Rows `Table` me, timestamp `ASON[0].DT_TM` me. Strike `Strike_Price`,
  spot `UlaValue`, CE OI `C_Open_Interest`, PE OI `Open_Interest`
  (PE cols unprefixed). Warm cookies `https://www.bseindia.com/` se,
  headers me Referer `https://www.bseindia.com/derivatives/OptionChain`.
  Expiry probing: aane wale 6 Thursdays probe karo, jiski `Table`
  non-empty ho wahi live expiry hai.
- **Recorder code likh diya gaya**: `~/workspace/trading-bot/sensex_recorder.py`
  (upar wale exact endpoint/fields se). Offline test pass: synthetic
  BSE payload pe spot 83919.71, support 83500, resistance 84500, PCR
  0.753 sahi nikle; Thursday list 26 Nov / 3 Dec / 10 Dec sahi hai.
  File compile hoti hai. ΔOI hamesha apne snapshots se (BSE day-change 0
  hota hai, use nahi karna).
- **Live probe Sat 21 Nov ~12:44 IST — FAIL, aur ye Monday ka sabse bada
  risk hai**: is VM se `api.bseindia.com` nahi khul raha. Plain transport
  (urllib / curl_cffi bina impersonation) pe Akamai **403 Access Denied**;
  `curl_cffi` impersonate=chrome/safari pe connection hi mar jata hai
  (curl 56, 5 retries). Lekin `curl_cffi` se `www.bseindia.com` aur
  `www.nseindia.com` homepages 200 deti hain — matlab curl_cffi kaam
  karta hai, sirf API subdomain + impersonated handshake drop ho raha
  hai (ya VM egress usko rok raha hai). NSE recorder (urllib) isse
  unaffected hai — uska weekend test `{}` deke kaam kar gaya tha.
  **SENSEX live test Monday 09:15 pe hi decide hoga**; agar tab bhi na
  khule to Plan B (browser se BSE chain page) ya Plan C (broker API).

## Abhi bhi unverified kya hai (imaandari se)
1. ~~`DerivOptionChain` ka **exact URL + parameters** is run me confirm nahi
   hue~~ — **confirm ho gaye (upar dekho)**, code bhi likh diya gaya.
2. Live BSE shape kabhi test nahi hua — weekend pe market band hai, isliye
   pakka test sirf Monday 09:15 ke baad. **Aur is VM se API abhi
   reachable bhi nahi hai (403 / connection-died, upar) — Monday ko
   dobara check karna hoga, browser Plan B taiyaar rakho.**
3. Agar BSE endpoint na chale to SENSEX ke liye Plan B/C wahi: browser se BSE
   chain page padhna, ya broker API (Upstox/Zerodha/Fyers) — user ne abhi tak
   apna broker bataya nahi hai.

## Draft approach (code nahi, plan — endpoint mile tab likhna hai)
- `curl_cffi` session, BSE homepage se cookies warm karo, phir
  `DerivOptionChain` ko expiry `26 Nov 2026` ke saath bulao; na mile to agla
  Thursday (3 Dec 2026) probe karo.
- Har 3 min raw JSON save karo (`intraday/YYYY-MM-DD/HHMMSS_SENSEX.json`),
  aur NIFTY wali `summary.csv` jaisi row banao: time, spot, expiry, PCR,
  CE/PE OI, support (max PE OI), resistance (max CE OI).
- ΔOI hamesha consecutive snapshots se nikalo, BSE ke `Absolute_Change_OI`
  (0) se kabhi nahi.
- Fail ho to loud fail karo (kaunsi expiry probe ki, kya status aaya) —
  silent khaali data nahi, wahi galti jo NIFTY recorder me Friday fix hui thi.

## User se kya chahiye (Monday 09:10 IST se pehle)
1. Monday live start pe "haan" ya "na" — **abhi tak koi schedule bana nahi
   hai** (tracking note me "scheduled" likha hai, wo galat hai — sahi
   karna hai). Saath me: NIFTY only, ya NIFTY + BANKNIFTY?
2. v3 API fail ho to Plan B (browser) turant, ya us din ruk jayein?
3. SENSEX: upar wala BSE route try karun Monday ko, ya broker API batate ho?
