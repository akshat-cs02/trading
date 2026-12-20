# Forex + Gold — pehli jhalak (5 saal, daily)

Computed Fri 27 Nov 2026 ~17:45 IST from `~/workspace/forex-gold/` CSVs
(Yahoo Finance, downloaded 27 Nov ~16:42 IST). 27 Nov wala bar partial ho sakta hai.
Gold = COMEX futures GC=F, XAUUSD spot nahi.

## 5 saal ka hisaab (Nov 2021 → 27 Nov 2026)

| Pair | Start → Last | 5y | 1y (~260 din) | 2026 YTD | 30 din | Annual vol |
|---|---|---|---|---|---|---|
| Gold GC=F | 1785.50 → 3705.80 | +107.5% | -9.5% | -14.4% | -8.5% | 19.6% |
| USDINR | 74.98 → 92.98 | +24.0% | +4.3% | +3.4% | -2.3% | 5.2% |
| USDJPY | 113.72 → 159.48 | +40.2% | +2.1% | +1.8% | +1.0% | 9.8% |
| EURUSD | 1.13 → 1.10 | -2.9% | -5.5% | -6.7% | -1.7% | 7.5% |
| GBPUSD | 1.33 → 1.31 | -1.5% | -0.8% | -2.5% | -1.5% | 8.3% |

## Sabse badi baat: gold peak se -30.3%

- Gold ka peak close **5318.40 on 29 Jan 2026** (us din high 5586.20).
- Aaj 3705.80 — peak se **-30.3%**.
- 27 Aug 2026 ko bhi 4664.00 tha; matlab girawat Aug ke baad tez hui.
- Ek din ki sabse badi girawat -10.78%, sabse bada uchhal +6.07% — gold FX pairs se ~2-3x zyada volatile hai (vol 19.6% vs EURUSD 7.5%).
- Note: 25 Nov close 3535.80 → 27 Nov close 3705.80 (+4.8% in 2 din) — abhi bhi tez moves chal rahe hain.

## Rupee / Yen

- USDINR peak **96.88 on 23 Jul 2026**, ab 92.98 — peak se -4.0%, pichhle 30 din me -2.3% (rupaya mazboot hua).
- USDJPY peak **163.86 on 28 Jul 2026**, ab 159.48 — peak ke paas hi hai, 5 saal me +40.2%.

## Correlation (daily returns, 1111 common dates)

- EURUSD vs GBPUSD: +0.79 (dono saath chalte hain)
- Gold vs EURUSD: +0.27, Gold vs USDINR: -0.19, Gold vs USDJPY: -0.21
- Matlab gold ka FX se koi mazboot daily link nahi — alag driver hai.

## Caveats

- Sirf daily data hai; hourly nahi. Yahoo pe 1h max ~2 saal milti hai.
- Gold spot (XAUUSD) nahi hai — Yahoo pe XAUUSD=X "No data found" deta hai.
- Ye koi signal/prediction nahi hai — sirf data ki pehli jhalak hai.

## Aage ke options (user choose kare)

1. Gold ki girawat ka detail: Jan peak se ab tak ke drawdown phases, ya 2026 ke monthly returns.
2. Hourly data (max ~2 saal, Yahoo) download karna.
3. XAUUSD spot ke liye dusra source (broker / Metals API / FRED LBMA) try karna.
4. Isi data pe NIFTY wali backtest-style check — pehle batana hoga kya test karna hai.
