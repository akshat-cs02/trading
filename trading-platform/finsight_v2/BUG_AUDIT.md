# FinSight Exit-Bug Audit (Task A)

**Date:** 13 Dec 2026 · **Mode:** READ ONLY — koi FinSight code execute/import/install nahi hua, sirf text reading.
**User-reported bug:** SL pehle hit ho jaye to trade close nahi hoti thi; TP hit hone par hi positive close count hoti thi.

## Verdict summary

| Path | Verdict | Ek line me |
|---|---|---|
| Paper trading (`paper_trading_service.py`) | **BUG HAI — exact user-reported bug** | `any()` TP-touch poori post-entry history me dhoondhta hai aur TP pehle check hota hai; SL pehle hit hua ho tab bhi baad ka TP touch win ban jata hai |
| Live signal resolver (`signal_service.py:resolve_signal_outcomes`) | **PARTIAL — purana TP-first bug fix ho chuka, naye bugs bache hain** | First-touch logic ab sahi hai (code comment khud purane bug ko admit karta hai), lekin scan window signal se *pehle* ki candles bhi include karta hai, breakeven-SL retroactively lagta hai, aur expiry hai hi nahi |
| Backtest engine (`backtesting_service.py:_simulate_trades`) | **PARTIAL — close-only exit** | SL/TP sirf bar *close* par check hota hai; intrabar wick SL ko chhoo kar wapas aa jaye to trade zinda rehti hai aur baad me TP par win ban sakti hai |
| ICT daily runner (`ict_backtest_runner.py`) | **Exit logic sahi, lookahead hai** | Same-bar SL pehle check hota hai (conservative), EOD exit count hota hai; lekin swing levels 5 bar future dekh kar bante hain |
| ICT pro 1H (`ict_pro_backtest.py`) | **Exit logic sahi, lookahead hai** | SL pehle, 4-bar cap, timeout count hota hai; swing 3-bar future + same-day daily HTF bias (din ka close pehle se pata) |
| ML backtest service (`backtest_service_ml.py`) | **N/A — exit logic hi nahi** | Sirf cache + delegate hai `app.ml.backtesting` ko (scope ke bahar; REPORT §3 me us file ke lookahead/off-by-one pehle se documented hain) |
| Prediction service (`prediction_service.py`) | **N/A — exit logic hi nahi** | Sirf entry/SL/TP levels banata hai (SL 1.5×ATR, TP 2.5×ATR, L175-176); "confidence" formula hai, measured probability nahi (L203-214, score 100 se shuru) |
| Accuracy/win-rate denominators | **PARTIAL — EXPIRED + PENDING exclude** | Live win-rate = TP/(TP+SL); EXPIRED aur abhi-open (PENDING) signals denominator me nahi. Headline 78.4%/0.72 hardcoded hain (REPORT §2) |

---

## 1) Har exit path, line-by-line

### 1a. Paper trading — BUG HAI (sabse bada)

`backend/app/services/paper_trading_service.py`, `resolve_paper_positions` (L122):

```python
# L174-178
hit_tp = any(h >= pos.take_profit for h in post_highs)
hit_sl = any(l <= pos.stop_loss for l in post_lows)
...
# L180
if hit_tp:
    ... pos.status = "CLOSED_TP" ... acct.wins += 1
# L202
elif hit_sl:
    ... pos.status = "CLOSED_SL" ... acct.losses += 1
```

- `post_highs/post_lows` = entry ke baad ki **saari** candles jo fetched df me hain (L162-166, `mask = idx > entry_dt`). Order/time ka koi hisaab nahi — sirf "kabhi touch hua ya nahi".
- **TP pehle check hota hai.** SL pehle hit hua ho aur TP uske baad kabhi bhi touch ho gaya ho (usi df window me), to trade `CLOSED_TP` win count hogi. Ye exactly user-reported bug hai.
- Same-bar dono touch: TP jeet-ta hai (galat; conservative convention SL-first hai).
- **Expiry/timeout hai hi nahi.** Jo position na TP na SL chhooe, hamesha OPEN rehti hai. Win-rate (L255) `wins/total_trades` hai jahan `total_trades` sirf close par badhta hai — open losing positions denominator me kabhi aati hi nahi jab tak close na hon.
- Magnitude ka nuance: resolver `signal_service.py:486` se har ~18s chalta hai, lekin sirf un symbols ke liye jinke PENDING signals hain. Agar resolver frequently chale aur position fresh ho, to SL-first aksar sahi close ho jayega (us moment TP touch nahi hua hota). Bug tab full force me lagta hai jab dono levels ek hi resolution window me touch ho chuke hon — server down raha ho, symbol par koi PENDING signal na hone se paper resolution ruka raha ho, ya df window lamba ho (purane pending signal ki wajah se `period = age+2 din`, signal_service L462). Window jitna lamba, inflation utna bada (§4 sensitivity).

### 1b. Live signal resolver — PARTIAL (purana bug fix, naye bache)

`backend/app/services/signal_service.py`, `resolve_signal_outcomes` (L419):

- **First-touch ab sahi hai** (L528-554): `tp_idx`/`sl_idx` candle order me dhoondhe jate hain, TP tabhi jeet-ta hai jab `tp_idx < sl_idx`. Same-bar dono touch → SL jeet-ta hai (strict `<`), conservative aur sahi. Code comment L525-527 khud kehta hai: *"The old TP-first check credited a win even when SL got hit before TP (both any() scans were true) — inflating the TP_HIT count."* Matlab user ka bug is path me pehle tha, kisi ne fix kiya — lekin paper trading (1a) me wahi purana `any()` pattern ab bhi zinda hai.
- **Lekin scan window galat hai:** `highs = df["high"].values` (L479) poora fetched df hai, signal ke `generated_at` se filter **nahi** hota. df `period = max_age+2 din` (L462) ka hai, to signal banne se *pehle* ki candles bhi first-touch scan me hain. TP/SL level signal se pehle touch hua ho to wahi outcome ban sakta hai. Paper path me ye filter hai (L162), signal path me nahi — inconsistency.
- **Breakeven trailing retroactive hai:** `best_r` poore window ke max high se banta hai (L503-505, pre-signal candles samet); agar `best_r >= 1.5` to `effective_sl = sig.entry` (L519-521) aur phir first-touch scan *shuru se* breakeven SL ke saath chalta hai. Matlab +1.5R kabhi bhi aaya ho (chahe original SL pehle hit ho chuka ho), scan entry-level touch ko SL_HIT 0R bana sakta hai — sequence ka hisaab nahi.
- **Expiry hai hi nahi:** L422 *"Signals persist until TP or SL is hit — no auto-expiry."* `EXPIRED` outcome is file me kabhi assign hi nahi hota (sirf cleanup L582 aur stats L606-609 me padha jata hai). Jo signal kabhi resolve na ho, PENDING rehta hai aur win-rate se bahar rehta hai.

### 1c. Backtest engine — PARTIAL (close-only)

`backend/app/services/backtesting_service.py`, `_simulate_trades` (L393):

```python
# L430
price = float(rows[i][cols["close"]])
# L443-451
hit_sl = (side LONG and price <= sl) or (SHORT and price >= sl)
hit_tp = (side LONG and price >= tp) or (SHORT and price <= tp)
# L458
reason = "SL" if hit_sl else ("TP" if hit_tp else ...)
```

- Exit sirf **close** par check hota hai; high/low kabhi dekhe hi nahi jate. Intrabar wick SL ke paar jaakar close wapas andar aa jaye to real trade stop-out hoti, backtest me zinda rehti hai — aur baad me close TP ke paar jaye to win. Ye user-bug ka halka version hai (quantified §4: win-rate +3.1pp, avg R +0.005 → +0.097).
- Order sahi hai: SL priority (L458), lekin close-based hone se dono ek saath true ho hi nahi sakte.
- Opposing-signal aur intraday EOD exits bhi trades me count hote hain; denominator saare trades hain (L542-544: `win_rate = len(win_trades)/len(trades)`, `pnl <= 0` losing). Ye hissa sahi hai.
- Entry signal-bar ke close par hoti hai, exit check agle bar se — theek hai.
- Lookahead (entry side): `_swing_highs/_swing_lows` ±3 bar window (L60-65) aur SR_Bounce level usi bar add kar deta hai jis bar swing "confirm" future bars se hota hai — level 3 bar pehle pata chal jata hai. MSS_OrderBlock `red & green.shift(-1)` (L137-138): signal bar *i* par agle bar ka rang dekh kar banta hai, entry close *i* par — seedha 1-bar lookahead.

### 1d. ML backtest + prediction services

- `backtest_service_ml.py` (75 lines): koi exit logic nahi, sirf cache aur `run_ml_backtest` delegate. Us engine ke flaws REPORT §3 me pehle se hain (in-sample, XGB off-by-one, `np.roll(y_pred,-1)` lookahead).
- `prediction_service.py`: koi exit/resolution nahi. Levels: SL 1.5×ATR / TP 2.5×ATR (L175-176). Confidence L203+ formula-based hai, calibrated nahi.

## 2) Win-rate denominators + hardcoded accuracy

- **Live stats** (`signal_service.py` L613-614): `closed = tp_hit + sl_hit; win_rate = tp_hit/closed`. EXPIRED exclude, PENDING exclude. Breakeven SL_HIT (pnl_r=0) denominator me hai (conservative) lekin daily losses me nahi (L626-632). REPORT §2 ke mutabiq platform ka `signal_accuracy` bhi yahi TP/(TP+SL) hai, 90 din.
- **Paper** (L255): `wins/total_trades`, total sirf closed; open losers bahar.
- **Backtest engine + dono ICT scripts:** denominator saare closed trades, timeout/EOD samet — sahi.
- **Hardcoded** (REPORT §2, verified pehle): landing page 78.4% (`landing.html:3386,3531`), `admin.py:215` model_accuracy=0.72, `predictions.py:107-111` accuracy 0.72 / win_rate 0.65 aadi `TODO: Fetch actual backtest results` ke saath. Koi computed 70-80% kahin nahi hai.

## 3) ICT backtest scripts

**`ict_backtest_runner.py`** (daily bars, entry next-open, single-bar hold):
- Exit sahi order me: LONG `if bar_l <= sl` (L538) pehle, `elif bar_h >= tp` (L541); SHORT ulta (L548-551). Same-bar dono → SL. EOD close exit count hota hai. Win-rate denominator saare trades (L589).
- Lookahead: `swing_highs` lb=5, window `h[i-lb:i+lb+1]` (L68-72), aur strategies swing level ko bar *i* par hi istemal kar leti hain — level asal me 5 bar baad confirm hota hai. Entry condition me `entry_price = o.iloc[i+1]` (L125, 205, 276, 345, 431) pehle se dekh kar OB-zone check hota hai — next open pehle se pata hai.

**`ict_pro_backtest.py`** (1H, max 4-bar hold):
- Exit sahi: per-bar SL pehle (L689-696), timeout par session close (L699) count hota hai, denominator saare trades (L726).
- Lookahead: swing lb=3 future window (L72+), wahi `entry_price = o.iloc[i+1]` pattern (L236, 373, 477, 603), aur HTF bias: `bias_map[d] = int(b)` (L809) jahan bias daily bar *d* ke close se banta hai, aur intraday strategies usi din `htf_bias_map.get(bar_date)` (L366, 473, 599) istemal karti hain — din ka close din shuru hone se pehle pata hai. HTF swing lb=5 bhi future-dekhta hai.
- Dono scripts frictionless hain (spread/commission/slippage zero), overlapping signals allowed hain — REPORT §5 pehle se note kar chuka hai. Repo ke apne stored results: daily ICT 39.2% win (2,360 trades, −205.5%), pro ~51% (1,078 trades).

## 4) Quantified inflation (bug-impact illustration)

**Label: ye sirf bug ka asar dikhane ke liye hai, koi strategy claim nahi.** Clean-room Python (`bug_impact.py`, is folder me), FinSight code istemal nahi hua.

Setup: Donchian20 H1 breakout entries (close > prior-20 high / < prior-20 low), entry next-bar open, **SL 1.5×ATR14, TP 2R**, horizon cap 240 H1 bars, timeout close par. Forex 5 (multi-asset H1) + XAUUSD spot (spot-max H1), 2010→Dec 2026. Non-overlapping entries, teeno logics par **same entries**. No costs.
Logics: `fixed` = first-touch intrabar, same-bar SL-first · `buggy` = paper-style any-TP-touch-in-window jeet-ta hai, SL-first ignore · `close-only` = backtesting_service style.

| Symbol | n | Fixed win% | Fixed net R | Buggy win% | Buggy net R | Close-only win% | Close-only net R | SL→TP flipped (buggy) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| EURUSD | 4,066 | 32.3 | −127.4 | 77.1 | +5,335.6 | 35.2 | +226.6 | 1,821 |
| GBPUSD | 4,115 | 33.0 | −36.3 | 77.9 | +5,504.7 | 36.1 | +338.7 | 1,847 |
| USDJPY | 4,104 | 34.3 | +122.0 | 77.5 | +5,438.0 | 37.8 | +549.7 | 1,772 |
| AUDUSD | 4,062 | 33.2 | −21.0 | 77.4 | +5,370.0 | 35.8 | +300.0 | 1,797 |
| USDCAD | 4,124 | 32.9 | −50.0 | 76.8 | +5,383.0 | 35.6 | +280.0 | 1,811 |
| XAUUSD | 3,993 | 35.2 | +223.2 | 76.8 | +5,209.2 | 39.0 | +671.4 | 1,662 |
| **POOLED** | **24,464** | **33.5** | **+110.6 (avg +0.005R)** | **77.3** | **+32,240.6 (avg +1.318R)** | **36.6** | **+2,366.5 (avg +0.097R)** | **10,710 / 16,271 SL trades (66%)** |

Pooled counts fixed: TP 8,189 / SL 16,271 / timeout 4. Buggy me un 16,271 SL trades me se 10,710 (66%) TP win ban jate hain kyunki 240-bar window me kabhi-na-kabhi TP level touch ho hi jata hai.

**Horizon sensitivity (pooled, wahi entries-logic):** window jitna lamba, inflation utna bada —

| Horizon (H1 bars) | Fixed win% | Buggy win% | Buggy net R | Flipped |
|---:|---:|---:|---:|---:|
| 24 | 35.9 | 44.7 | +6,973.9 | 2,332 |
| 48 | 33.8 | 53.2 | +14,516.2 | 4,828 |
| 120 | 33.5 | 68.5 | +25,789.6 | 8,562 |
| 240 | 33.5 | 77.3 | +32,240.6 | 10,710 |

Dhyan dein: buggy win-rate 240-bar window par **77.3%** hai — claimed 78.4% ke bilkul paas. Ye saboot nahi hai ki claim wahi se aaya (claim hardcoded hai, §2), lekin dikhata hai ki is class ka bug akele ~33% wali asal win-rate ko ~77% dikha sakta hai. EXPIRED/timeout exclusion ka asar is setup me chhota hai (240-bar par timeout sirf 4; 24-bar par buggy win 44.7% vs timeout-excluded 41.4% — wahan timeout-positive trades hatne se rate ulta girta hai). Asli inflation TP-priority se hai, denominator se nahi.

Caveats: entries Donchian20 H1 hain (FinSight ke ICT signals nahi), horizon cap hamara chuna hua hai, paper resolver asal me kitni der baad chalta hai us par real magnitude depend karega (§1a nuance). Direction aur order-of-magnitude pakka hai: bug win-rate ko double se zyada kar sakta hai.

CSV: `bug_impact.csv` (per-symbol + pooled, saare counts). Script: `bug_impact.py`.

## 5) Bottom line

1. User ka bug **real hai** aur paper trading me ab bhi zinda hai (`paper_trading_service.py:174-202`) — SL pehle hit ho to bhi baad ka TP touch win bana deta hai; expiry na hone se open losers win-rate se bahar rehte hain.
2. Live signal resolver me wahi bug fix ho chuka hai (comment khud admit karta hai), lekin pre-signal window scan + retroactive breakeven + no-expiry bache hain.
3. Backtest engine close-only hai — halka lekin real inflation (+3.1pp win, avg R ~20×).
4. Dono ICT scripts ke exit sahi order me hain, lekin swing/HTF/entry lookahead hai; unke apne stored results phir bhi 39-51% hi hain.
5. 70-80% claim hardcoded hai; is class ka exit bug akele 33.5% → 77.3% win-rate bana sakta hai (§4), to aisi numbers bina first-touch audit ke kabhi bharosa layak nahi.
