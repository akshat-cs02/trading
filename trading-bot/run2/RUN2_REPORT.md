# Backtest Run 2 — 22 Nov 2026 (Sunday, market closed)

Data badhaya gaya: NSE FO Bhavcopy (UDiFF), **2 Jan 2024 – 20 Nov 2026, 711 trading days**
(346 naye din Jan 2024–May 2025; purana features.csv Jun 2025–Nov 2026 seed ki tarah use hua).
Method wahi: Day T close ke OI se Day T+1 prediction, agle din ke asli close se match, koi lookahead nahi.
Code: `run2/run2_backtest.py` (original `backtest.py` ki copy, sirf START बदला + v3 add kiya).
Original files chhooee nahi gayi — sab kuch `run2/` folder me hai.

## Data range ki khoj (probe, 22 Nov subah)
- UDiFF pattern (`nsearchives...BhavCopy_NSE_FO_0_0_0_YYYYMMDD_F_0000.csv.zip`) **2024-01-02 se chalta hai** — purana parser bina badle chal gaya. REPORT me "Jul-2024 ke baad" wali baat conservative thi.
- 2023 isi pattern pe 404 deta hai. 2022 ka purana format alag URL pe milta hai
  (`archives.nseindia.com/content/historical/DERIVATIVES/2022/JAN/fo03JAN2022bhav.csv.zip`,
  columns INSTRUMENT/SYMBOL/EXPIRY_DT/STRIKE_PR/OPTION_TYP/OPEN_INT/CHG_IN_OI/CLOSE) —
  **lekin usme underlying price ka column hi nahi hai.** 2022 tak badhane ke liye spot
  alag se lana padega (NIFTY futures close ya equity bhavcopy se). Ye Run 3 ka kaam hai.

## v3 reconstruction — validation
REPORT.md me v3 ka code save nahi tha, sirf description thi. Maine usse dobara banaya:
CALL sirf jab — support upar shift + spot ke paas fresh PE writing (>20 lakh) + support-resistance band >= 800.
Baaki sab NO TRADE, PUT kabhi nahi.
**Validation:** Jun 2025–Nov 2026 pe ye reconstruction REPORT ke numbers ko *exact* reproduce karta hai —
36 signals, 61.1%; PCR>1 filter ke saath 22 signals, 68.2%. Matlab reconstruction sahi hai.

## Results — poora period (710 evaluated days)

| Version | Signals | Accuracy | CALL acc | PUT acc |
|---|---|---|---|---|
| v1 (total OI + PCR) | 341 | 37.8% | 40.9% (149) | 35.4% (192) |
| v2 (near-spot writing) | 339 | 38.1% | 42.2% (192) | 32.7% (147) |
| v3 (confluence + band>=800, CALL only) | 80 | 43.8% | 43.8% (80) | — |
| v3 + PCR>1 | 40 | 50.0% | 50.0% (40) | — |

## Period split — asli kahani yahin hai

| Rule | Jan 2024–May 2025 (346 din) | Jun 2025–Nov 2026 (364 din) |
|---|---|---|
| v2 | 160 signals, 34.4% | 179 signals, 41.3% |
| v3 CALL | 44 signals, **29.5%** | 36 signals, **61.1%** |
| v3 + PCR>1 | 18 signals, **27.8%** | 22 signals, **68.2%** |

## Imaandaar nateeja
- **v3 wala "best" CALL rule lambe data pe fail hai.** Pehle ke 17 mahino me 29.5% — coin toss se bhi bura.
  61.1% sirf recent 17 mahino ka hai. Matlab rule overfit tha us period pe, universal edge nahi.
- v1/v2 bhi lambe data pe aur kharab (37.8% / 38.1% vs 43.1% / 41.3% recent period pe).
- PUT rules abhi bhi fail: v2 PUT accuracy 32.7% poore period pe.
- v3+PCR>1 poore period pe 50.0% (40 signals) — matlab edge zero hai, bas coin toss.

## Monday 23 Nov ke liye iska matlab
- EOD backtest se nikla confluence rule **intraday signal ka proven base nahi hai.**
  Monday ka live test pehle jaisa hi rahega: **recorder + discipline test first, signal accuracy second.**
- Intraday me jo seekhna hai wo live OI reading se hi seekhna hoga — EOD rule ko Monday ke
  signal ki tarah bharosa karke mat chalo. Demo/paper only, koi real paisa nahi — ye baat aur pakki ho gayi.

## Agle steps (Run 3)
1. 2022 data: purana-format parser + spot ka alag source (futures close / equity bhavcopy).
2. PUT ke naye rules (abhi bhi sab fail) — ya PUT ko sirf "CALL mat lo" filter ki tarah.
3. Walk-forward testing: purane data pe rule banao, naye pe test karo — overfitting pakadne ke liye.
4. Strike-wise premium P&L (direction sahi hone pe bhi premium haar sakta hai — abhi bhi pending).
