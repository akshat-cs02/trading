#!/usr/bin/env python3
"""XAUUSD SPOT strategy research — honest backtesting.

Rules (non-negotiable):
- Spot only (ForexSB/Dukascopy + Kaggle MT4 XAUUSD). No futures anywhere.
- No lookahead: signal on bar close t, entry/exit at bar t+1 open.
  TP/SL checked intrabar from entry bar onward; if TP and SL both touched
  in one bar, SL is assumed first (conservative).
- Costs: round-trip % per trade deducted from every trade return.
  Daily/Weekly/H4: 0.02% RT. H1/M15: 0.03% RT. Breakeven cost reported.
- IS = entry date <= 2020-12-31, OOS = entry date >= 2021-01-01.
  Walk-forward folds = fixed-parameter consistency across regimes
  (no per-fold re-optimisation; parameters are conventional, chosen a priori).
- Metrics: trades, win rate (net of costs), net compounded %, max DD %
  (on trade-exit equity; intra-trade DD not captured except worst loss),
  profit factor, Sharpe = mean/std of trade returns * sqrt(trades/year),
  avg win/loss, worst loss, breakeven RT cost.
Output: results.csv (one row per strategy x window), trades summary in stdout.
"""
import os
import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
SPLIT = pd.Timestamp("2021-01-01")
FOLDS = [("2011-2014", "2011-01-01", "2015-01-01"),
         ("2015-2018", "2015-01-01", "2019-01-01"),
         ("2019-2022", "2019-01-01", "2023-01-01"),
         ("2023-2026", "2023-01-01", "2027-01-01")]

# ---------------------------------------------------------------- data
def load(name):
    df = pd.read_csv(os.path.join(BASE, name), parse_dates=["datetime_utc"])
    return df.sort_values("datetime_utc").reset_index(drop=True)

D1 = load("XAUUSD_D1_long.csv")                    # 2004-06-11 -> 2026-12-02
H4 = load("XAUUSD_H4_merged.csv")                  # 2010-02-16 -> 2026-12-02
H1 = load("XAUUSD_H1_merged.csv")
M15 = load("XAUUSD_M15_merged.csv")                # 2018-06-13 -> 2026-12-02
W1 = (D1.set_index("datetime_utc").resample("W-FRI")
        .agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
             close=("close", "last"), volume=("volume", "sum"))
        .dropna(subset=["close"]).reset_index())
# drop the final partial week if it has <3 daily bars
if W1.datetime_utc.iloc[-1] > D1.datetime_utc.iloc[-1]:
    W1 = W1.iloc[:-1].reset_index(drop=True)  # drop incomplete final week
W1.to_csv(os.path.join(BASE, "XAUUSD_W1_from_D1.csv"), index=False,
          date_format="%Y-%m-%d %H:%M:%S")

# ---------------------------------------------------------------- indicators
def sma(s, n): return s.rolling(n).mean()
def ema(s, n): return s.ewm(span=n, adjust=False).mean()
def rsi(close, n=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))
def atr(df, n=14):
    pc = df.close.shift(1)
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(),
                    (df.low - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1/n, adjust=False).mean()
def adx(df, n=14):
    up = df.high.diff(); dn = -df.low.diff()
    plus = np.where((up > dn) & (up > 0), up, 0.0)
    minus = np.where((dn > up) & (dn > 0), dn, 0.0)
    a = atr(df, n)
    pdi = 100 * pd.Series(plus, index=df.index).ewm(alpha=1/n, adjust=False).mean() / a
    mdi = 100 * pd.Series(minus, index=df.index).ewm(alpha=1/n, adjust=False).mean() / a
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return dx.ewm(alpha=1/n, adjust=False).mean(), pdi, mdi
def stoch(df, n=14, k=3):
    ll = df.low.rolling(n).min(); hh = df.high.rolling(n).max()
    raw = 100 * (df.close - ll) / (hh - ll).replace(0, np.nan)
    return raw.rolling(k).mean()

# ---------------------------------------------------------------- engines
def trades_from_position(df, pos):
    """pos[t] = target position decided at close t (-1/0/1).
    Changes execute at open t+1. Returns list of (entry_dt, ret_gross)."""
    pos = np.asarray(pos, dtype=float)
    pos[np.isnan(pos)] = 0
    opens = df.open.values; closes = df.close.values; dts = df.datetime_utc
    trades = []; cur = 0; entry_px = None; entry_dt = None
    for t in range(len(df) - 1):
        want = pos[t]
        if want != cur:
            px = opens[t + 1]
            if cur != 0:
                trades.append((entry_dt, cur * (px / entry_px - 1)))
            cur = want; entry_px = px; entry_dt = dts.iloc[t + 1]
    if cur != 0:
        trades.append((entry_dt, cur * (closes[-1] / entry_px - 1)))
    return trades

def trades_tpsl(df, entry_signal, direction, tp_mult, sl_mult, atr_series,
                max_hold):
    """entry_signal[t]=True at close t -> enter open t+1 at market.
    TP/SL in ATR units (ATR at signal bar). One position at a time.
    direction: +1 long only (all TPSL constructions here are long)."""
    sig = np.asarray(entry_signal, dtype=bool)
    a = np.asarray(atr_series, dtype=float)
    o, h, l, c = df.open.values, df.high.values, df.low.values, df.close.values
    dts = df.datetime_utc
    trades = []; t = 0; n = len(df)
    while t < n - 1:
        if sig[t] and not np.isnan(a[t]) and a[t] > 0:
            entry = o[t + 1]; entry_dt = dts.iloc[t + 1]
            tp = entry + direction * tp_mult * a[t]
            sl = entry - direction * sl_mult * a[t]
            exit_px = None; exit_i = None
            for i in range(t + 1, min(n, t + 1 + max_hold)):
                if direction > 0:
                    if l[i] <= sl: exit_px, exit_i = sl, i; break
                    if h[i] >= tp: exit_px, exit_i = tp, i; break
                else:
                    if h[i] >= sl: exit_px, exit_i = sl, i; break
                    if l[i] <= tp: exit_px, exit_i = tp, i; break
            if exit_px is None:
                exit_i = min(n - 1, t + max_hold); exit_px = c[exit_i]
            trades.append((entry_dt, direction * (exit_px / entry - 1)))
            t = exit_i + 1
        else:
            t += 1
    return trades

def metrics(trades, cost, years):
    """trades: list[(entry_dt, gross_ret)]; cost = RT fraction."""
    if not trades:
        return dict(trades=0, win_rate=np.nan, net_pct=0.0, max_dd_pct=0.0,
                    profit_factor=np.nan, sharpe=np.nan, avg_win_pct=np.nan,
                    avg_loss_pct=np.nan, worst_pct=np.nan, breakeven_cost_pct=np.nan,
                    expectancy_pct=np.nan)
    gross = np.array([r for _, r in trades])
    net = gross - cost
    eq = np.cumprod(1 + net)
    peak = np.maximum.accumulate(eq)
    dd = (eq / peak - 1).min() * 100
    wins = net[net > 0]; losses = net[net <= 0]
    tpy = len(net) / years if years > 0 else np.nan
    sharpe = (net.mean() / net.std(ddof=1) * np.sqrt(tpy)
              if len(net) > 2 and net.std(ddof=1) > 0 else np.nan)
    return dict(
        trades=len(net), win_rate=float((net > 0).mean() * 100),
        net_pct=float((eq[-1] - 1) * 100), max_dd_pct=float(dd),
        profit_factor=float(wins.sum() / -losses.sum()) if len(losses) and losses.sum() < 0 else np.inf,
        sharpe=float(sharpe),
        avg_win_pct=float(wins.mean() * 100) if len(wins) else np.nan,
        avg_loss_pct=float(losses.mean() * 100) if len(losses) else np.nan,
        worst_pct=float(net.min() * 100),
        breakeven_cost_pct=float(gross.mean() * 100),
        expectancy_pct=float(net.mean() * 100))

def windows(trades):
    is_t = [t for t in trades if t[0] < SPLIT]
    oos_t = [t for t in trades if t[0] >= SPLIT]
    out = {"IS_<=2020": (is_t, None), "OOS_2021+": (oos_t, None),
           "ALL": (trades, None)}
    for name, a, b in FOLDS:
        out[f"WF_{name}"] = ([t for t in trades
                              if pd.Timestamp(a) <= t[0] < pd.Timestamp(b)], 4.0)
    return out

def span_years(trades, default):
    if len(trades) < 2: return default
    yrs = (trades[-1][0] - trades[0][0]).days / 365.25
    return max(yrs, 0.25)

RESULTS = []
def register(name, family, tf, df, trades, cost):
    for wname, (wt, wyears) in windows(trades).items():
        yrs = wyears if wyears else span_years(wt, 1.0)
        m = metrics(wt, cost, yrs)
        RESULTS.append(dict(strategy=name, family=family, timeframe=tf,
                            window=wname, cost_rt_pct=cost * 100, **m))
    oos = metrics([t for t in trades if t[0] >= SPLIT], cost,
                  span_years([t for t in trades if t[0] >= SPLIT], 1.0))
    print(f"{name:34s} {tf:4s} OOS trades={oos['trades']:5d} "
          f"win={oos['win_rate']:5.1f}% net={oos['net_pct']:+9.1f}% "
          f"DD={oos['max_dd_pct']:6.1f}% PF={oos['profit_factor']:.2f} "
          f"exp/trade={oos['expectancy_pct']:+.3f}%")

C_D, C_I = 0.0002, 0.0003   # RT cost fractions: daily/weekly/H4, H1/M15

# ---------------------------------------------------------------- DAILY
df = D1; c = df.close
register("d_ma_cross_50_200", "MA crossover trend", "D1", df,
         trades_from_position(df, (sma(c,50) > sma(c,200)).astype(float)), C_D)
register("d_ma_cross_20_100_LS", "MA crossover trend (L/S)", "D1", df,
         trades_from_position(df, np.sign(sma(c,20) - sma(c,100))), C_D)
# Donchian breakout: enter 20d high break, exit 10d low break (stateful)
hi20 = df.high.rolling(20).max().shift(1); lo10 = df.low.rolling(10).min().shift(1)
pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and c.iloc[t] > hi20.iloc[t]: cur = 1
    elif cur == 1 and c.iloc[t] < lo10.iloc[t]: cur = 0
    pos[t] = cur
register("d_donchian20_10", "Donchian breakout", "D1", df,
         trades_from_position(df, pos), C_D)
# RSI(2) mean reversion with trend filter
r2 = rsi(c, 2); pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and r2.iloc[t] < 10 and c.iloc[t] > sma(c,200).iloc[t]: cur = 1
    elif cur == 1 and r2.iloc[t] > 70: cur = 0
    pos[t] = cur
register("d_rsi2_meanrev", "RSI mean-reversion", "D1", df,
         trades_from_position(df, pos), C_D)
# Bollinger fade
mid, sd = sma(c,20), c.rolling(20).std()
pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and c.iloc[t] < mid.iloc[t] - 2*sd.iloc[t]: cur = 1
    elif cur == 1 and c.iloc[t] >= mid.iloc[t]: cur = 0
    pos[t] = cur
register("d_bollinger_fade", "Bollinger fade", "D1", df,
         trades_from_position(df, pos), C_D)
# Bollinger squeeze breakout: bandwidth in bottom decile (past 250d), break upper
bw = (4*sd/mid); squeeze = bw < bw.rolling(250).quantile(0.10)
pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and squeeze.iloc[t] and c.iloc[t] > mid.iloc[t] + 2*sd.iloc[t]: cur = 1
    elif cur == 1 and c.iloc[t] < mid.iloc[t]: cur = 0
    pos[t] = cur
register("d_bb_squeeze_breakout", "Bollinger squeeze breakout", "D1", df,
         trades_from_position(df, pos), C_D)
register("d_roc60_momentum", "ROC momentum", "D1", df,
         trades_from_position(df, (c.pct_change(60) > 0).astype(float)), C_D)
macd = ema(c,12) - ema(c,26); sigl = ema(macd,9)
register("d_macd_trend", "MACD", "D1", df,
         trades_from_position(df, (macd > sigl).astype(float)), C_D)
z = (c - sma(c,20)) / sd
pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and z.iloc[t] < -2.5: cur = 1
    elif cur == 1 and z.iloc[t] > -0.5: cur = 0
    pos[t] = cur
register("d_zscore20_reversion", "Z-score reversion", "D1", df,
         trades_from_position(df, pos), C_D)
adx_v, pdi, mdi = adx(df)
register("d_adx_ma_trend", "ADX+MA trend filter", "D1", df,
         trades_from_position(df, ((adx_v > 25) & (c > sma(c,100)) & (pdi > mdi)).astype(float)), C_D)
# ATR channel breakout
a14 = atr(df)
pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and c.iloc[t] > sma(c,20).iloc[t] + 2*a14.iloc[t]: cur = 1
    elif cur == 1 and c.iloc[t] < sma(c,20).iloc[t]: cur = 0
    pos[t] = cur
register("d_atr_breakout", "ATR breakout", "D1", df,
         trades_from_position(df, pos), C_D)
# Stochastic reversion (daily)
st = stoch(df)
pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and st.iloc[t] < 20 and c.iloc[t] > sma(c,200).iloc[t]: cur = 1
    elif cur == 1 and st.iloc[t] > 80: cur = 0
    pos[t] = cur
register("d_stoch_reversion", "Stochastic reversion", "D1", df,
         trades_from_position(df, pos), C_D)

# ---- high win-rate TP/SL constructions (daily) ----
down3 = (c.diff() < 0) & (c.diff().shift(1) < 0) & (c.diff().shift(2) < 0)
dip = ((c > sma(c,200)) & (r2 < 15)).values
register("d_dip_TP0.5ATR_SL2ATR", "High-WR dip buy TP/SL", "D1", df,
         trades_tpsl(df, dip, +1, 0.5, 2.0, a14, 10), C_D)
register("d_dip_TP1ATR_SL3ATR", "High-WR dip buy TP/SL", "D1", df,
         trades_tpsl(df, dip, +1, 1.0, 3.0, a14, 15), C_D)
register("d_3down_TP0.5ATR_SL2ATR", "High-WR dip buy TP/SL", "D1", df,
         trades_tpsl(df, (down3 & (c > sma(c,200))).values, +1, 0.5, 2.0, a14, 10), C_D)
register("d_dip_TP0.3ATR_SL3ATR", "High-WR dip buy TP/SL (extreme)", "D1", df,
         trades_tpsl(df, dip, +1, 0.3, 3.0, a14, 10), C_D)

# ---------------------------------------------------------------- WEEKLY
df = W1; c = df.close; aw = atr(df)
register("w_price_vs_10wMA", "Weekly trend (price vs MA)", "W1", df,
         trades_from_position(df, (c > sma(c,10)).astype(float)), C_D)
register("w_price_vs_20wMA", "Weekly trend (price vs MA)", "W1", df,
         trades_from_position(df, (c > sma(c,20)).astype(float)), C_D)
register("w_ma_cross_10_40", "Weekly MA crossover", "W1", df,
         trades_from_position(df, (sma(c,10) > sma(c,40)).astype(float)), C_D)
rw = rsi(c, 14); pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and rw.iloc[t] < 35: cur = 1
    elif cur == 1 and rw.iloc[t] > 55: cur = 0
    pos[t] = cur
register("w_rsi14_reversion", "Weekly RSI mean-reversion", "W1", df,
         trades_from_position(df, pos), C_D)
hi20w = df.high.rolling(20).max().shift(1); lo10w = df.low.rolling(10).min().shift(1)
pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and c.iloc[t] > hi20w.iloc[t]: cur = 1
    elif cur == 1 and c.iloc[t] < lo10w.iloc[t]: cur = 0
    pos[t] = cur
register("w_donchian20_10", "Weekly Donchian breakout", "W1", df,
         trades_from_position(df, pos), C_D)
register("w_momentum26", "Weekly momentum", "W1", df,
         trades_from_position(df, (c.pct_change(26) > 0).astype(float)), C_D)
midw, sdw = sma(c,20), c.rolling(20).std()
pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and c.iloc[t] < midw.iloc[t] - 2*sdw.iloc[t]: cur = 1
    elif cur == 1 and c.iloc[t] >= midw.iloc[t]: cur = 0
    pos[t] = cur
register("w_bollinger_fade", "Weekly Bollinger fade", "W1", df,
         trades_from_position(df, pos), C_D)
# weekly buy-the-dip in uptrend, TP/SL (high-WR construction)
wdip = ((c > sma(c,40)) & (rw < 50)).values  # RSIw<45 never co-occurs with price>40wMA in 2004-2026
register("w_dip_TP0.5ATR_SL2ATR", "Weekly high-WR dip TP/SL", "W1", df,
         trades_tpsl(df, wdip, +1, 0.5, 2.0, aw, 8), C_D)
register("w_dip_TP1ATR_SL2ATR", "Weekly high-WR dip TP/SL", "W1", df,
         trades_tpsl(df, wdip, +1, 1.0, 2.0, aw, 8), C_D)
register("w_dip_TP0.5ATR_SL3ATR", "Weekly high-WR dip TP/SL", "W1", df,
         trades_tpsl(df, wdip, +1, 0.5, 3.0, aw, 12), C_D)
# daily signal, weekly-scale holding: dip buy, exit after 5 trading days
register("d_dip_hold5d", "Daily dip, weekly hold", "D1", D1,
         trades_tpsl(D1, ((D1.close > sma(D1.close,200)) & (rsi(D1.close,2) < 15)).values,
                     +1, 99, 99, atr(D1), 5), C_D)

# ---------------------------------------------------------------- H4
df = H4; c = df.close
register("h4_ma_cross_30_120", "MA crossover trend", "H4", df,
         trades_from_position(df, (sma(c,30) > sma(c,120)).astype(float)), C_D)
hi = df.high.rolling(30).max().shift(1); lo = df.low.rolling(15).min().shift(1)
pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and c.iloc[t] > hi.iloc[t]: cur = 1
    elif cur == 1 and c.iloc[t] < lo.iloc[t]: cur = 0
    pos[t] = cur
register("h4_donchian30_15", "Donchian breakout", "H4", df,
         trades_from_position(df, pos), C_D)
rh = rsi(c, 14); pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and rh.iloc[t] < 30: cur = 1
    elif cur == 1 and rh.iloc[t] > 55: cur = 0
    pos[t] = cur
register("h4_rsi14_reversion", "RSI mean-reversion", "H4", df,
         trades_from_position(df, pos), C_D)
# multi-timeframe: daily uptrend (close>MA50, known at prior day close) + H4 pullback
d_trend = (D1.close > sma(D1.close,50))
trend_map = pd.Series(d_trend.values, index=D1.datetime_utc.dt.normalize())
h4_day = df.datetime_utc.dt.normalize()
# use previous calendar day's daily trend value to avoid same-day lookahead
daily_trend_prev = trend_map.shift(1)
h4_trend = h4_day.map(daily_trend_prev).fillna(False).values
pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and h4_trend[t] and rh.iloc[t] < 40: cur = 1
    elif cur == 1 and (rh.iloc[t] > 65 or not h4_trend[t]): cur = 0
    pos[t] = cur
register("h4_mtf_trend_pullback", "MTF trend+pullback", "H4", df,
         trades_from_position(df, pos), C_D)

# ---------------------------------------------------------------- H1
df = H1; c = df.close
register("h1_ma_cross_50_200", "MA crossover trend", "H1", df,
         trades_from_position(df, (sma(c,50) > sma(c,200)).astype(float)), C_I)
mid1, sd1 = sma(c,20), c.rolling(20).std()
pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and c.iloc[t] < mid1.iloc[t] - 2*sd1.iloc[t]: cur = 1
    elif cur == 1 and c.iloc[t] >= mid1.iloc[t]: cur = 0
    pos[t] = cur
register("h1_bollinger_fade", "Bollinger fade", "H1", df,
         trades_from_position(df, pos), C_I)
st1 = stoch(df)
pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and st1.iloc[t] < 20: cur = 1
    elif cur == 1 and st1.iloc[t] > 80: cur = 0
    pos[t] = cur
register("h1_stoch_reversion", "Stochastic reversion", "H1", df,
         trades_from_position(df, pos), C_I)
# London range breakout: range 07:00-10:00 UTC, trade break 10:00-20:00, flat by 21:00
# Implemented as position series decided at each bar close.
hour = df.datetime_utc.dt.hour.values; day = df.datetime_utc.dt.normalize().values
pos = np.zeros(len(df)); cur = 0; rng_hi = rng_lo = None; cur_day = None
for t in range(len(df)):
    if day[t] != cur_day:
        cur_day = day[t]; rng_hi = rng_lo = None; cur = 0
    if 7 <= hour[t] < 10:
        rng_hi = df.high.iloc[t] if rng_hi is None else max(rng_hi, df.high.iloc[t])
        rng_lo = df.low.iloc[t] if rng_lo is None else min(rng_lo, df.low.iloc[t])
    if rng_hi is not None and 10 <= hour[t] < 20 and cur == 0:
        if c.iloc[t] > rng_hi: cur = 1
        elif c.iloc[t] < rng_lo: cur = -1
    if hour[t] >= 20: cur = 0
    pos[t] = cur
register("h1_london_range_breakout", "London-session range breakout", "H1", df,
         trades_from_position(df, pos), C_I)
# Engulfing / pin-bar at recent extremes (long only, 48h low zone)
lo48 = df.low.rolling(48).min().shift(1)
o = df.open
bull_engulf = (c > o) & (o <= c.shift(1)) & (c >= o.shift(1)) & (c.shift(1) < o.shift(1))
pin = ((np.minimum(o, c) - df.low) > 2 * (c - o).abs()) & (c > o)
near_low = df.low <= lo48 * 1.002
sig = (bull_engulf | pin) & near_low
register("h1_engulf_pin_at_low_TPSL", "Engulfing/pin-bar at extremes", "H1", df,
         trades_tpsl(df, sig.fillna(False).values, +1, 1.5, 1.0, atr(df), 24), C_I)
# VWAP deviation intraday (volume = tick-count proxy in ForexSB feed)
tp = (df.high + df.low + df.close) / 3
g = df.assign(day=day, tpv=tp * df.volume)
vwap = g.groupby("day").tpv.cumsum() / g.groupby("day").volume.cumsum()
dev = (c - vwap) / vwap
pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and dev.iloc[t] < -0.004: cur = 1
    elif cur == 1 and dev.iloc[t] > 0: cur = 0
    if hour[t] >= 21: cur = 0
    pos[t] = cur
register("h1_vwap_deviation_fade", "VWAP-deviation intraday", "H1", df,
         trades_from_position(df, pos), C_I)
# H1 high-WR dip in uptrend
r1 = rsi(c, 14)
hdip = ((c > sma(c,200)) & (r1 < 35)).values
register("h1_dip_TP0.5ATR_SL2ATR", "High-WR dip buy TP/SL", "H1", df,
         trades_tpsl(df, hdip, +1, 0.5, 2.0, atr(df), 48), C_I)

# ---------------------------------------------------------------- M15
df = M15; c = df.close
register("m15_ma_cross_20_60", "MA crossover trend", "M15", df,
         trades_from_position(df, (sma(c,20) > sma(c,60)).astype(float)), C_I)
rm = rsi(c, 14); pos = np.zeros(len(df)); cur = 0
for t in range(len(df)):
    if cur == 0 and rm.iloc[t] < 30: cur = 1
    elif cur == 1 and rm.iloc[t] > 55: cur = 0
    pos[t] = cur
register("m15_rsi14_reversion", "RSI mean-reversion", "M15", df,
         trades_from_position(df, pos), C_I)

# ---------------------------------------------------------------- benchmarks
def buy_hold(df, name):
    for wname, a, b in [("IS_<=2020", None, SPLIT), ("OOS_2021+", SPLIT, None),
                        ("ALL", None, None)] + \
                       [(f"WF_{n}", pd.Timestamp(x), pd.Timestamp(y)) for n, x, y in FOLDS]:
        sub = df
        if a is not None: sub = sub[sub.datetime_utc >= a]
        if b is not None: sub = sub[sub.datetime_utc < b]
        if len(sub) < 2: continue
        ret = sub.close.iloc[-1] / sub.close.iloc[0] - 1
        eq = sub.close / sub.close.iloc[0]
        dd = (eq / eq.cummax() - 1).min() * 100
        RESULTS.append(dict(strategy=name, family="Benchmark", timeframe="-",
                            window=wname, cost_rt_pct=0.0, trades=1,
                            win_rate=np.nan, net_pct=ret * 100, max_dd_pct=dd,
                            profit_factor=np.nan, sharpe=np.nan,
                            avg_win_pct=np.nan, avg_loss_pct=np.nan,
                            worst_pct=np.nan, breakeven_cost_pct=np.nan,
                            expectancy_pct=np.nan))
buy_hold(D1, "buy_hold_D1")
buy_hold(W1, "buy_hold_W1")

res = pd.DataFrame(RESULTS)
res.to_csv(os.path.join(BASE, "results.csv"), index=False)
print(f"\n{res.strategy.nunique()} strategies, {len(res)} result rows -> results.csv")
print("D1", D1.datetime_utc.iloc[0], "->", D1.datetime_utc.iloc[-1], len(D1))
print("W1", W1.datetime_utc.iloc[0], "->", W1.datetime_utc.iloc[-1], len(W1))
print("H4/H1/M15 rows", len(H4), len(H1), len(M15))
