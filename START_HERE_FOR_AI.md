# START HERE (for next AI / reviewer)

This folder is a **research + demo/paper trading handover snapshot** (snapshot: 19 Dec 2026). 
**Nothing is proven. Demo/paper only. No real-money advice. No profit guarantee.**

## What the user wants
- User trades **intraday forex + XAUUSD gold (spot)** (sometimes BTC/ETH/SOL context). No delivery/swing stock advice.
- Capital frame: **$100 start, 0.01 lot, lot scales with equity** ($200->0.02, $1000->0.10).
- **RAW calculation only**: no fees, no brokerage, no spread, no swap/charges. $1 profit = $1 counted.
- Goal: good win rate + good return. ~10%/month average desired (not achieved). Losing weeks/months acceptable.
- Multi-entry rule (user): can take all entries in a day, but **after 2 stop-loss hits, no new trade that day**.
- Backtests should use full available historical data and report table: `Pair | Month | Trades | Win% | Starting Capital | Profit $ | Ending Capital`.
- Always disclose data coverage first (important: forex/gold M5 only from Mar 2024 due 200k-bar cap).
- User prefers direct Hinglish/Roman or Devanagari as they write. Be plain, numbers-first, no hype.
- Do **not** execute/import/install third-party repo code; read-only audit + clean reimplementation.

## What is in this repo
- `README.md` ï¿½?" full handover (read after this).
- `forex-gold/` ï¿½?" canonical historical data + early research.
  - `forex-gold/multi-asset/data/` = canonical OHLC used by platform (W1/D1/H4/H1/M15).
  - `forex-gold/forexsb/` = raw intraday CSVs (M1/M5/M15/M30/H1/H2/H4; 200k-bar cap).
  - `forex-gold/spot-max/` = XAUUSD spot max history.
- `trading-platform/` ï¿½?" main platform + research.
  - `platform/` = full platform source (candles + overlays/indicators/replay). Run: `python3 trading-platform/platform/server.py` then open http://127.0.0.1:8765.
  - `data/` = refresh bars + crypto M1/M5 sub-bars.
  - `paper_tracker/`, `intraday_shadow/`, `intraday_shadow_rr1/`, `scalp_shadow_2sl/`, `meta_shadow/` = paper tests (rules frozen; do not tweak mid-test).
  - Reports: `RESEARCH_REPORT.md`, `PHASE2_REPORT.md`, `PHASE3_REPORT.md`, `QA_REPORT.md`, `VALIDATION_REPORT.md`, `YAHOO_VERIFICATION.md`, etc.
  - Research folders: `freestyle/`, `multi_entry/`, `btc5m_prediction/`, `github_sweep2/`, `finsight_v2/`, `monthly10/`, `micro100/`, `scaling_bots/`, `phase4_*`.
- `platform-simple/` ï¿½?" simple candle-only viewer (no indicators). `standalone.html` opens directly.
- `scoreboard/` ï¿½?" 5 paper tests one-page scoreboard (`paper_scoreboard.html`).
- `trading-bot/` ï¿½?" Indian index OI intraday bot (NIFTY/BANKNIFTY/SENSEX). Demo only; live NSE/BSE route blocked (403), broker pending.
- `finsight-audit/` ï¿½?" FinSight repo audit/retest.

## Current honest result (do not oversell)
- No strategy reliably gives 10%/month average. Honest intraday band seen: ~+1-4%/month average on aggressive-but-sane risk, with big worst months.
- Best OOS candidates (raw, $100 start, lot scale): London ORB RR3 (win 43.5%, avg +4.74%/mo, worst -38%, $100->$836) and RR1 (win 51.7%, avg +1.77%/mo, worst -38.5%, $100->$206). Selection bias / holdout decay exists.
- Failed / not edge: ICT/SMC intraday OOS negative, M5 scalping 2SL fails on full data (ruin), multi-entry ORB/ICT ruin, BTC 5-min "sure shot" is 52-57% not 80%, FinSight 78.4% claim false (~48-50%), ML direction = coin toss (meta-labeling only somewhat promising), Indian OI EOD ~49.3%.
- Paper tests (18 Dec 2026 close): RR3 $118.11 (5 trades, 80%), RR1 $107.86 (5 trades, 80%), scalping 2SL $102.81 (30 trades, 73.3%, but long-data ruin warning), Donchian tracker MTM ~$9991.61 (0 closed, 4 open), ML meta shadow MTM ~$9976.46 (0 closed). Small samples = not proven.

## What the next AI should do
1. Read `README.md` fully before touching anything.
2. Do not change paper-test rules mid-run; evaluate at pre-registered windows.
3. When running new tests: use full data, raw calc, lot scaling, disclose coverage first, output `Pair|Month|Trades|Win%|Starting Capital|Profit $|Ending Capital`.
4. Verify claims by rerunning scripts on included data; do not trust summary numbers blindly.
5. Never present backtests as proof/live-ready. Flag selection bias and worst-month risk.

## Data / size notes
- **Historical data CSV files are intentionally NOT committed/pushed to GitHub** (*.csv ignored) as requested. Scripts/reports may reference them; keep local data in the same paths or regenerate via included download scripts.
- Large raw archives (*.zip) are also ignored.
- Original local folder was large (~1.26 GB, 1281 files). Biggest local-only files:
  - `forex-gold/spot-max/kaggle_XAUUSD_M1_2004_2026.zip` (~296 MB, raw source archive) ï¿½?" excluded by `.gitignore` (use Git LFS if needed).
  - `trading-platform/data/BTCUSDT_M5.csv` (~77 MB), `ETHUSDT_M5.csv` (~73 MB).
- Gold spot (XAUUSD) and gold futures (GC=F) are different series ï¿½?" never mix.
- Forex/gold M5 has limited history (Mar 2024+) because of ForexSB 200k-bar cap; M15 goes back to ~2018.

