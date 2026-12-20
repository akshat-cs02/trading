# Budhvaar 25 Nov 2026 — Intraday live test briefing (demo only, no real money)

## Monday 23 Nov ka outcome — verified Tue 24 Nov subah
- **Monday ka live test hua hi nahi.** User ki haan 09:10 tak nahi aayi, isliye kuch start nahi hua — khamoshi ko haan nahi mana gaya.
- Proof: `intraday/` me 23 Nov ka koi snapshot folder nahi, `demo_tracker.csv` abhi bhi header-only hai (127 bytes, 21 Nov se unchanged). Koi signal logged nahi.
- **Tue 24 Nov: market band hai (Guru Nanak Jayanti)** — aaj koi trading, signal ya recording nahi.

## Monday 23 Nov close — Wednesday ka starting spot (sirf reference, prediction nahi)
- Monday monthly expiry pe bada sell-off tha, ~5 mahine ki sabse badi ek-din girawat (Moneycontrol / market wrap, 23 Nov 2026):
  - **NIFTY 25,349.65, -450.95 (-1.75%)** — Friday 25,800.6 se 451 pts neeche; din ka high 25,992.60 (26000 ke paas reject), low 25,343.85, close low ke paas.
  - **BANKNIFTY 62,585.35, -2,049.85 (-3.17%)** — Friday 64,635.2 se 2,050 pts neeche; subah all-time high 65,193.40, low 62,546.20.
  - **SENSEX 82,435.99, -1,483.72 (-1.77%)** — Friday 83,919.71 se 1,484 pts neeche; high 84,662.96, low 82,395.88.
  - India VIX 17.70 (+2.18%).
- Matlab: Wednesday 09:15 pe spot Monday close ke aas-paas se khulega, Friday levels se nahi. NIFTY/BANKNIFTY ke Friday OI levels to series-expire hone se stale the hi, ab spot bhi unse bahut door hai. **Wednesday ki support/resistance sirf live December chain se banegi.**
- SENSEX note sudhaar: uski OI series abhi bhi wahi hai (expiry Thu 26 Nov), lekin spot Friday 83,919.71 se 82,435.99 aa gaya hai — **Friday support 83000 ab spot se UPAR hai (toot chuka)**, use support mat samajhna. Wednesday SENSEX reading live chain se phir se karni hogi.

## Wednesday 25 Nov — December series, pehla din
- **NIFTY:** nearest expiry **Tue 1 Dec 2026 (weekly)**; monthly expiry Tue 29 Dec 2026. Wednesday expiry day nahi hai — normal reading day.
- **BANKNIFTY:** weekly expiry nahi hota; monthly expiry **Tue 29 Dec 2026**.
- **SENSEX:** monthly expiry **Thu 26 Nov 2026** (is hafte) — Wednesday uska expiry-eve hai, unwinding nazar aayega. Lot 20, strike step 100.
- Expiry dates verified 24 Nov subah via F&O expiry calendar (quantpower.tech / quantsapp.com): NIFTY weekly har Tuesday, BANKNIFTY monthly last Tuesday, SENSEX weekly har Thursday, monthly last Thursday.

## Reference levels — dhyaan se: NIFTY/BANKNIFTY ke Friday levels ab STALE hain
- **NIFTY/BANKNIFTY Friday 20 Nov levels (25800.6 / 64635.2, PCR, Max Pain) November series ke the — wo series Monday ko expire ho gayi. Wednesday ke liye ye reference NAHI hain, prediction to bilkul nahi.** Wednesday ki support/resistance sirf 09:15 ke baad live December chain se banegi — pehle 20 min (09:15–09:35 No Trade Zone) me OI banne do, phir padho.
- **SENSEX ke Friday levels abhi bhi current series ke hain** (expiry Thu 26 Nov, abhi expire nahi hui) — sirf reference, prediction nahi (SAHI option-chain page, 20 Nov 15:40 IST) — lekin spot ab 82,435.99 hai, upar Monday close section dekho: 83000 support ab spot se upar hai, use support mat samajhna:
  - Spot 83919.71; support 83000 PE (OI 4.28L); resistance 84500 CE (OI 5.63L); Max Pain 83200; PCR 1.43.

## Wednesday flow (INTRADAY_PLAN.md se)
- 09:15–09:35: No Trade Zone — sirf record.
- Har 3 min: snapshot via intraday_recorder.py (`--loop`, 09:10–15:35 IST); SENSEX ke liye sensex_recorder.py.
- 09:35 ke baad: support = sabse zyada fresh PE writing wala strike; resistance = sabse zyada fresh CE writing. Signal sirf shift / unwinding + breakout ya band-edge rejection pe. Band ke beech = NO TRADE. Max 2–3 signals/day, har signal demo_tracker.csv me log.

## Readiness — checked Tue 24 Nov subah
- Dono recorder compile OK hain (23 Nov ko check hua). v3 parser fix (leg-level spot, expiryDates) offline-tested hai; **live v3 shape abhi bhi unconfirmed** — pakka test sirf Wed 09:15 market hours me hoga.
- **BSE probe Tue 24 Nov ~06:45 IST: abhi bhi fail** — `curl 56 Connection died`, Saturday jaisa hi. Is VM se SENSEX live access abhi bhi blocked hai; Plan B browser se BSE chain page, Plan C broker API. (Probe ne koi snapshot file nahi banayi — holiday data pollute nahi hua.)
- Koi schedule bana nahi hai — Wednesday 09:10 live start ke liye bhi user ki explicit haan chahiye hogi.

## User ko decide karna hai (Wednesday ke liye — aaj dobara nahi poochha ja raha)
1. "Haan" to Wed 25 Nov 09:10 live start (recorder + reading, demo only)?
2. NIFTY only pehle, ya NIFTY + BANKNIFTY saath?
3. 09:15 pe v3 API fail ho to Plan B (browser) turant, ya us din rukna?

## Live probe — Wed 25 Nov 12:42 IST (market hours, verified)
- **NSE direct API is VM se BLOCKED hai, v3 shape tak pahunche hi nahi:** `intraday_recorder.py` (urllib) homepage pe hi HTTP 403; phir curl_cffi Chrome impersonation se dobara probe — homepage bhi 403, v3 NIFTY bhi 403 (Akamai "Access Denied"). Matlab weekend ka khaali {} alag baat thi — live market hours me is machine se NSE ko chhoo hi nahi sakte.
- **BSE bhi wahi haal:** `sensex_recorder.py` (curl_cffi venv) 12:42 pe — 26 Nov se 31 Dec tak ke saare Thursday expiries pe `curl 56 Connection died`, Tue 24 Nov subah jaisa hi. Koi snapshot file nahi bani, `intraday/2026-11-25/` khaali folder hata diya gaya — demo_tracker.csv abhi bhi header-only.
- **Nateeja:** Recorder ka `--loop` chalaane se pehle hi transport fail hai — Wednesday ka live test is route se ho hi nahi sakta tha, haan milti tab bhi. **Plan B (browser se NSE/BSE chain page padhna) ya Plan C (broker API — Upstox/Zerodha/Fyers) hi bacha hai.** Kal Thu 26 Nov SENSEX monthly expiry hai — usse pehle ye route decide karna hoga, warna Thursday bhi aise hi nikal jayega.
- Probe files: `/tmp/nse_probe.py` (curl_cffi NSE probe, 403 dono jagah).

## Plan B browser probe — Wed 25 Nov 13:41–13:42 IST (market hours, verified)
- **Browser se bhi NSE BLOCKED hai — Plan B (Muse browser) band:** `https://www.nseindia.com/option-chain` pe sirf Akamai "Access Denied" page — "You don't have permission to access \"http://www.nseindia.com/option-chain\" on this server." Koi CAPTCHA/puzzle/button nahi tha. Reload pe bhi wahi block (naya reference no. har baar), homepage `https://www.nseindia.com/` bhi Access Denied, fresh-browser route change runtime ne refuse kiya. Koi spot, expiry ya CE/PE OI table dikha hi nahi — data mila hi nahi.
- **Matlab:** Direct API + Muse browser — dono raste is environment se band hain. **Sirf Plan C (broker API) bacha hai,** ya user apne khud ke phone/browser se chain khol ke padhe/bataye (us device ka IP alag hai, block wahan lagu nahi ho sakta — untested).
- BSE browser check (SENSEX chain, kal Thu 26 Nov expiry ke liye) alag se chal raha hai — uska nateeja aane par ye brief update hoga.

## Plan B browser probe — BSE — Wed 25 Nov 13:43–13:45 IST (market hours, verified)
- **Browser se BSE bhi BLOCKED hai:** `https://www.bseindia.com/markets/derivatives/derivOptionChain.aspx` pe sirf Akamai "Access Denied" — "You don't have permission to access \"http://www.bseindia.com/markets/derivatives/derivOptionChain.aspx\" on this server." Koi CAPTCHA/puzzle/button nahi. Reload pe bhi wahi, homepage `https://www.bseindia.com/` bhi Access Denied (site-wide block, sirf chain page ka nahi), fresh-browser route change runtime ne refuse kiya. SENSEX spot, Thu 26 Nov expiry ya CE/PE OI kuch dikha hi nahi.
- **Final natija (25 Nov ~13:45 IST):** Direct API + Muse browser — NSE aur BSE, dono exchanges, dono raste band. **Plan B poori tarah band hai. Sirf Plan C (broker API) bacha hai,** ya user apne khud ke phone/browser se chain khol ke padhe/bataye (alag IP, untested).
