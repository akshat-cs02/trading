# Agla window — Tue 15 Dec NIFTY / Thu 17 Dec SENSEX (demo only, no real money)

Updated Thu 10 Dec 2026 ~16:40 IST (after close). Tue 8 Dec NIFTY aur
Thu 10 Dec SENSEX windows bhi bina broker naam ke beet gaye — koi recording
start nahi hui, demo_tracker.csv abhi bhi header-only hai (verified 10 Dec).
Broker wala sawaal baar-baar nahi dohrana hai; ye brief sirf taiyaari ready
rakhne ke liye hai taaki user jab haan bole, setup aakhri raat par na atke.

## Agle expiry windows (verified 3 Dec 2026, Dhan/QuantsApp/Rupeezy calendars)
- **Tue 15 Dec 2026 — NIFTY weekly expiry** (NSE, lot 65). Setup: Mon 14 Dec raat.
- **Thu 17 Dec 2026 — SENSEX weekly expiry** (BSE, lot 20, strike step 100).
  Setup: Wed 16 Dec raat (ya Mon 14 Dec raat hi dono ka test call).
- Aage: NIFTY Tue 22 Dec, SENSEX Thu 24 Dec, NSE monthly
  (NIFTY/BANKNIFTY) Tue 29 Dec, BSE monthly Thu 31 Dec. 25 Dec Christmas
  holiday kisi expiry se nahi takrata — koi date shift nahi.

## Naya: 7 Dec 2026 se timing change (SEBI revised framework)
- F&O contracts 15:45 tak trade honge, lekin **expiry day par expiring index
  contracts 15:30 par ruk jayenge**; stock derivatives expiry day bhi 15:45 tak.
- Expiring index ka final settlement price last 30 min ke constituent-stock
  VWAP se banege.
- Matlab Tue 8 Dec se har expiry is naye timing par hogi; 1/3 Dec purane timing
  par the. Recorder ke liye: expiry-day recording 15:30 par khatm samjho,
  uske baad ke snapshots settlement noise honge, signal nahi.
- Source: Dhan, "F&O Expiry Dates in December 2026" (published 1 Dec 2026).

## Recorder status (10 Dec 2026 update)
- `broker_recorder.py` EXPIRIES (verified Thu 10 Dec 2026, `--selftest` pass):
  NIFTY **`2026-12-15`**, SENSEX **`2026-12-17`** (10 Dec close ke baad roll),
  BANKNIFTY **`2026-12-29`**. Teeno dates aage ki hain, koi recording start nahi hui.
- Keys wahi: NIFTY `NSE_INDEX|Nifty 50`, SENSEX `BSE_INDEX|SENSEX`,
  BANKNIFTY `NSE_INDEX|Nifty Bank`. Sirf Upstox adapter ready hai; Fyers/Angel/
  Zerodha ho to adapter setup wali raat banana padega.
- Timezone fix (Fri 4 Dec 2026): broker_recorder.py naive local time use kar
  raha tha aur ye VM UTC par hai — loop 09:10 IST ki jagah 14:40 IST se
  shuru hota aur snapshot timestamps bhi UTC hote. Ab sab IST
  (Asia/Kolkata) hai, aur 7 Dec timing change code me hai: expiry wale
  index ka cutoff 15:30, baaki index 15:45. `--selftest` pass (IST offset
  + cutoff asserts ke saath). intraday_recorder.py (band direct route)
  abhi bhi naive time par hai — use chalana ho to pehle wahi fix lagega.

## Lot size — resolved Fri 4 Dec 2026
- NIFTY lot **65** hai (75 purana tha; Jan 2026 series se 65, NSE circular
  Oct/Nov 2025). BANKNIFTY lot **30** (35 purana). SENSEX lot **20** Dec 2026
  expiries tak, Jan 2027 se 25.
- Sources checked 4 Dec 2026: QuantsApp lot-size page (NSE lot file: DEC-26/
  JAN-27/FEB-27 sab 65), Navia (NSE circular NSE/FAOP/70616, BSE Notice
  20260930-58), JournalPlus (NSE F&O market-lots file, checked 2 Dec 2026).
- demo_tracker.csv header-only hai aur broker_recorder.py me lot size kahin
  hardcoded nahi hai — koi P&L hisaab bigda nahi. Setup wali raat broker
  terminal par ek nazar phir bhi confirm kar lena.

## Setup checklist (Mon 14 Dec raat, ~10 min)
1. Sirf broker ka NAAM (jo account pehle se hai) — API keys/secrets chat me nahi.
2. Login + ek test chain call: NIFTY expiry `2026-12-15`, har leg par
   `oi` + `prev_oi` aa raha hai ya nahi. Upstox: Analytics Token (1 saal,
   read-only) ya daily OAuth.
3. Lot size: NIFTY 65 / BANKNIFTY 30 / SENSEX 20 (resolved 4 Dec, upar dekho);
   broker terminal par ek nazar confirm.
4. Tue 15 Dec 09:10 pe sirf user ki "haan" — bina haan kuch start nahi hoga.
5. Flow wahi: 09:15–09:35 No Trade Zone (sirf 3-min snapshots), phir fresh
   PE writing = support, fresh CE writing = resistance, band ke beech
   NO TRADE, max 2–3 signals, sab demo_tracker.csv me log. Demo/paper only.
