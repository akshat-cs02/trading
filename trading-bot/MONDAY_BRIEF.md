# Somvaar 23 Nov 2026 — Intraday live test briefing (demo only, no real money)

## Friday 20 Nov close — starting reference only (NOT a prediction)
- NIFTY close: 25800.6
- Expiry for the chain read on Fri: **23 Nov 2026 — i.e. Monday itself is expiry day.** Expect fast OI unwinding / Max-Pain pull and noisy expiry-day moves. First live day is therefore a recorder + discipline test first, signal accuracy second.
- PCR (OI): 1.67 (put writers aggressive); BANKNIFTY PCR 1.37
- Max Pain: 25500 (300 pts below spot — expiry-day pull risk toward it)
- Biggest resistance: 26000 CE (OI 1.37 crore); biggest support: 25000–25500 PE (OI 1.56 / 1.38 crore)
- Fri shift story: 19 Nov PE OI +7.49 crore, CE OI −2.65 crore; 20 Nov PE OI +2 crore, writing shifted to 25500–25700. Support moved up 25000 → 25300+ → 25500–25700. CALL bias *only while that support holds*.

## BANKNIFTY Friday 20 Nov close — starting reference only (NOT a prediction)
Added Sun 22 Nov, computed from the same 20 Nov UDiFF Bhavcopy with the same method as the NIFTY levels above (nearest expiry 23 Nov 2026 — Monday itself is monthly expiry for BANKNIFTY too):
- BANKNIFTY close: 64635.2
- PCR (OI): 1.37 (matches the brief's earlier 1.37 — cross-check passes)
- Max Pain: 62500 (2135 pts below spot — expiry-day pull risk is far bigger than NIFTY's 300 pts; do not read Friday's Max Pain as Monday's target)
- Biggest support: 63000 PE (OI 14.9 lakh); next 62000 / 61000 (~11 lakh each)
- Biggest resistance: 66000 CE (OI 10.4 lakh); next 65000 (10.2 lakh), 64500 (8.6 lakh)
- Near-spot fresh writing on Fri: PE +17.2 lakh vs CE +14.6 lakh — both sides wrote near spot, PE slightly heavier. No one-sided story; Monday's fresh writing after 09:35 decides.
- Note the asymmetry vs NIFTY: BANKNIFTY's support/resistance band (63000–66000 = 3000 pts) is much wider than NIFTY's, and its Max Pain sits far below spot, so the v3-style "band >= 800" filter would fire trivially here — band width alone means nothing on BANKNIFTY.

## Monday flow (from INTRADAY_PLAN.md)
- 09:15–09:35: No Trade Zone — only record.
- Every 3 min: snapshot via intraday_recorder.py (`--loop`, 09:10–15:35 IST).
- After 09:35: support = strike with most fresh PE writing; resistance = most fresh CE writing. Signal only on shift / unwinding + breakout, or rejection at the band edge. Band ke beech = NO TRADE. Max 2–3 signals/day.
- Every signal logged in demo_tracker.csv (entry, SL, targets, result).

## Readiness checked Sat 21 Nov (weekend, market closed)
- intraday_recorder.py compiles OK (`python3 -m py_compile`).
- **Parser fix done Sat 21 Nov ~07:45 IST, tested offline:** the v3 endpoint has never returned live data in our tests (weekend => {}), so the recorder's parsing was unverified. Checked against the published v3 sample + NseIndiaApi v5 source: the old code would have failed silently in two ways — (1) spot came only from `records.underlyingValue`, which the published v3 sample omits (spot lives inside each CE/PE leg there) → spot=None in summary.csv; (2) v5-style rows carry `expiryDates` (plural) not `expiryDate`, which the old filter would have rejected wholesale → zero rows saved all day. `summarise()` now accepts both field names, both data locations (`records.data` / `filtered.data` / top-level `data`), derives expiry from rows if `expiryDates` is missing, and falls back to leg-level spot. Verified with synthetic payloads in all 4 shapes (sample-shape, v5-shape, empty {}, no-expiryDates) — spot/PCR/support/resistance all correct. Live v3 shape still unconfirmed until Mon 09:15 market hours; empty responses now also log the keys received, so a populated-but-unparsed reply is diagnosable instead of silent.
- No `intraday/` snapshots yet and no demo tracker existed — tracker created now: demo_tracker.csv (header row only).
- No scheduled run exists yet for Mon 09:10 — the "haan bolo" live-start proposal from Fri night is still unanswered. Needs the user's yes before anything is booked.
- Gap: recorder covers NIFTY + BANKNIFTY only. **SENSEX update Sat 21 Nov ~13:00 IST:** BSE route mil gaya aur `sensex_recorder.py` likh diya gaya (exact endpoint `api.bseindia.com/.../DerivOptionChain/w`, `curl_cffi 0.17.0` venv me installed, offline tests pass). **Lekin is VM se live BSE API abhi nahi khul rahi** — plain transport pe Akamai 403, curl_cffi impersonation pe connection died (curl 56); homepages 200 deti hain, sirf API subdomain drop ho raha hai. Monday 09:15 live test hi decide karega; SENSEX ke liye Plan B browser se BSE chain page, Plan C broker API. Details `SENSEX_RESEARCH.md` me.
- Data risk (known): old NSE API = 404; new v3 endpoint returned empty {} on the weekend. Real test only possible Mon 09:15 in market hours. Plan B: read NSE chain page in browser. Plan C: user's broker API (Upstox/Zerodha/Fyers).
- **Update Sat 21 Nov ~18:15 IST — Monday is MONTHLY expiry, and Tuesday is a holiday:** NSE's 2026 holiday circular lists Tue 24 Nov 2026 as Prakash Gurpurb Sri Guru Nanak Dev (market closed); the November monthly F&O expiry for NIFTY/BANKNIFTY etc. therefore moves to **Mon 23 Nov**. So Monday is not just the weekly expiry of Friday's chain — it is monthly-expiry day, with heavier OI unwinding/settlement and a stronger Max-Pain pull risk than the brief first assumed. Day 1 is even more a recorder + discipline test, signal accuracy second. **Tue 24 Nov: no trading at all** — no signals, no recording; the demo resumes Wed 25 Nov on the December series. (SENSEX monthly expiry Thu 26 Nov is unaffected.)
- BSE retest Sat 21 Nov 18:11 IST: `sensex_recorder.py` still fails from this VM on all 6 Thursday expiries — curl 56 connection died, same as the ~12:44 IST probe. SENSEX live test still undecided until Mon 09:15; Plan B/C unchanged.

## What the user needs to decide
1. "Haan" to the Mon 23 Nov 09:10 live start (recorder + reading, demo only)?
2. NIFTY only first, or NIFTY + BANKNIFTY together?
3. If the v3 API fails at 09:15, go to Plan B (browser) immediately, or wait / stop for the day?
