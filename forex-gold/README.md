# Forex + Gold — 5 saal ka daily data

Downloaded Fri 27 Nov 2026 ~16:42 IST, Yahoo Finance chart API se (free, no key).
Range: 26/29 Nov 2021 → 27 Nov 2026 (aaj ka bar abhi partial ho sakta hai).

| File | Kya hai | Rows | Last close |
|---|---|---|---|
| EURUSD.csv | EUR/USD spot | 1300 | 1.0967 |
| GBPUSD.csv | GBP/USD spot | 1300 | 1.3135 |
| USDINR.csv | USD/INR spot | 1300 | 92.98 |
| USDJPY.csv | USD/JPY spot | 1300 | 159.48 |
| gold_futures_GC_F.csv | COMEX gold futures GC=F, USD/oz | 1259 | 3705.80 |

Columns (sab files): date, open, high, low, close, volume. FX pairs ka volume 0 hota hai (spot FX me volume nahi milta).

## Caveats — zaroori

- **Gold spot (XAUUSD) Yahoo pe nahi mila**: `XAUUSD=X` "No data found / symbol may be delisted" deta hai. Isliye gold ke liye COMEX futures `GC=F` liya hai — spot se milta-julta hai, par futures hai (roll/contract farak, intraday expiry nahi). Asli XAUUSD spot chahiye to kisi aur source (broker / Metals API / FRED LBMA) se lena padega — FRED ka probe aaj timeout hua.
- **Sirf daily hai.** Hourly abhi download nahi hua — user ne timeframe abhi choose nahi kiya hai (side chat me daily vs hourly poochha gaya hai). Hourly chahiye to Yahoo se `interval=1h&range=5y` nahi milta (1h max ~2 saal); alag source chahiye hoga.
- USDJPY extra me liya hai — side chat ka naam "Japan forex and gold data" hai, isliye Japan pair bhi cover kar diya.
- Ye data NIFTY/BANKNIFTY/SENSEX wale Bhavcopy data se alag folder me hai (`~/workspace/trading-bot/` me wahi purana index data hai, ~1200 din, 2022–Nov 2026).
