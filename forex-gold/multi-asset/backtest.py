#!/usr/bin/env python3
"""Multi-asset spot backtest: 7 forex majors + 7 crypto majors + XAUUSD ref.

All strategy families from spot-max STRATEGY_REPORT.md (40 prior-exit
configurations) and RR_REPORT.md (9 entries x 4 stops x 8 RR exits = 288),
plus RR exits (1.5xATR stop only, trimmed parameter variant) applied to the
remaining 26 entry definitions. 536 configs/symbol, 15 symbols.

Money: $1000 start per symbol/config/window, risk 1% of current equity per
trade, compounding. P&L = equity * 1% * R_net, R_net = (gross_ret - cost) /
risk_frac. Risk distance: RR/TPSL trades use their actual stop distance;
position-state trades use reference risk 1.5xATR(14, signal bar)/entry price.
Costs RT: forex/gold 0.02% W1/D1/H4, 0.03% H1/M15; crypto 0.20% all TFs.
No lookahead (signal close t, entry open t+1), SL-first intrabar, gap fills
at open. IS entries <=2020, OOS >=2021, walk-forward folds as gold reports.
Direction: long-only except d_ma_cross_20_100_LS and London breakout
(both directions, as in the original gold code).
Outputs: results_multi.csv, yearly.csv, best_config_trades.csv.
"""
import os
from multiprocessing import Pool

import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
SPOTMAX = os.path.join(BASE, "..", "spot-max")
SPLIT = pd.Timestamp("2021-01-01")
FOLDS = [("2011-2014", "2011-01-01", "2015-01-01"),
         ("2015-2018", "2015-01-01", "2019-01-01"),
         ("2019-2022", "2019-01-01", "2023-01-01"),
         ("2023-2026", "2023-01-01", "2027-01-01")]
SYMBOLS = ([(s, "forex") for s in
            ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "AUDUSD", "USDCAD", "NZDUSD"]]
           + [(s, "crypto") for s in
              ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT",
               "ADAUSDT", "DOGEUSDT"]]
           + [("XAUUSD", "gold")])
EXITS = {f"fixed_{k}r": [(float(k), 1.0)] for k in range(1, 6)}
EXITS["ladder_1_2"] = [(1.0, 0.5), (2.0, 0.5)]
EXITS["ladder_1_2_3"] = [(1.0, 1 / 3), (2.0, 1 / 3), (3.0, 1 / 3)]
EXITS["ladder_1_to_5"] = [(float(k), 0.2) for k in range(1, 6)]


def load_symbol(sym):
    if sym == "XAUUSD":
        files = {"D1": "XAUUSD_D1_long.csv", "W1": "XAUUSD_W1_from_D1.csv",
                 "H4": "XAUUSD_H4_merged.csv", "H1": "XAUUSD_H1_merged.csv",
                 "M15": "XAUUSD_M15_merged.csv"}
        return {tf: pd.read_csv(os.path.join(SPOTMAX, f),
                                parse_dates=["datetime_utc"])
                .sort_values("datetime_utc").reset_index(drop=True)
                for tf, f in files.items()}
    return {tf: pd.read_csv(os.path.join(DATA, f"{sym}_{tf}.csv"),
                            parse_dates=["datetime_utc"])
            .sort_values("datetime_utc").reset_index(drop=True)
            for tf in ["W1", "D1", "H4", "H1", "M15"]}


def cost_for(asset, tf):
    if asset == "crypto":
        return 0.0020
    return 0.0003 if tf in ("H1", "M15") else 0.0002


# ---------------------------------------------------------------- indicators
def sma(s, n):
    return s.rolling(n).mean()


def ema(s, n):
    return s.ewm(span=n, adjust=False).mean()


def rsi(close, n=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def atr(df, n=14):
    pc = df.close.shift(1)
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(),
                    (df.low - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def adx(df, n=14):
    up = df.high.diff()
    dn = -df.low.diff()
    plus = np.where((up > dn) & (up > 0), up, 0.0)
    minus = np.where((dn > up) & (dn > 0), dn, 0.0)
    a = atr(df, n)
    pdi = 100 * pd.Series(plus, index=df.index).ewm(alpha=1 / n, adjust=False).mean() / a
    mdi = 100 * pd.Series(minus, index=df.index).ewm(alpha=1 / n, adjust=False).mean() / a
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return dx.ewm(alpha=1 / n, adjust=False).mean(), pdi, mdi


def stoch(df, n=14, k=3):
    ll = df.low.rolling(n).min()
    hh = df.high.rolling(n).max()
    raw = 100 * (df.close - ll) / (hh - ll).replace(0, np.nan)
    return raw.rolling(k).mean()


def state_machine(entry_cond, exit_cond):
    entry_cond = np.asarray(entry_cond, dtype=bool)
    exit_cond = np.asarray(exit_cond, dtype=bool)
    pos = np.zeros(len(entry_cond))
    cur = 0
    for t in range(len(entry_cond)):
        if cur == 0 and entry_cond[t]:
            cur = 1
        elif cur == 1 and exit_cond[t]:
            cur = 0
        pos[t] = cur
    return pos


def donchian_pos(df, entry_n, exit_n):
    c = df.close
    hi = df.high.rolling(entry_n).max().shift(1)
    lo = df.low.rolling(exit_n).min().shift(1)
    return state_machine((c > hi).fillna(False).values,
                         (c < lo).fillna(False).values)


# ------------------------------------------------------------------- engines
# trade tuple: (entry_dt, exit_dt, gross_ret, risk_frac)
def trades_from_position(df, pos, atr_arr):
    pos = np.asarray(pos, dtype=float)
    pos[np.isnan(pos)] = 0
    opens, closes = df.open.values, df.close.values
    dts = df.datetime_utc
    trades = []
    cur, entry_px, entry_dt, risk = 0, None, None, None
    for t in range(len(df) - 1):
        want = pos[t]
        if want != cur:
            px = opens[t + 1]
            if cur != 0 and risk and risk > 0:
                trades.append((entry_dt, dts.iloc[t + 1],
                               cur * (px / entry_px - 1), risk))
            cur = want
            entry_px, entry_dt = px, dts.iloc[t + 1]
            risk = (1.5 * atr_arr[t] / px
                    if not np.isnan(atr_arr[t]) and px > 0 else None)
    if cur != 0 and risk and risk > 0:
        trades.append((entry_dt, dts.iloc[-1],
                       cur * (closes[-1] / entry_px - 1), risk))
    return trades


def trades_tpsl(df, signal, direction, tp_mult, sl_mult, atr_arr, max_hold):
    sig = np.asarray(signal, dtype=bool)
    o, h, l, c = df.open.values, df.high.values, df.low.values, df.close.values
    dts = df.datetime_utc
    trades = []
    t, n = 0, len(df)
    while t < n - 1:
        if sig[t] and not np.isnan(atr_arr[t]) and atr_arr[t] > 0:
            entry = o[t + 1]
            tp = entry + direction * tp_mult * atr_arr[t]
            sl = entry - direction * sl_mult * atr_arr[t]
            risk = sl_mult * atr_arr[t] / entry
            exit_px = exit_i = None
            for i in range(t + 1, min(n, t + 1 + max_hold)):
                if direction > 0:
                    if o[i] <= sl:
                        exit_px, exit_i = o[i], i
                        break
                    if o[i] >= tp:
                        exit_px, exit_i = o[i], i
                        break
                    if l[i] <= sl:
                        exit_px, exit_i = sl, i
                        break
                    if h[i] >= tp:
                        exit_px, exit_i = tp, i
                        break
                else:
                    if o[i] >= sl:
                        exit_px, exit_i = o[i], i
                        break
                    if o[i] <= tp:
                        exit_px, exit_i = o[i], i
                        break
                    if h[i] >= sl:
                        exit_px, exit_i = sl, i
                        break
                    if l[i] <= tp:
                        exit_px, exit_i = tp, i
                        break
            if exit_px is None:
                exit_i = min(n - 1, t + max_hold)
                exit_px = c[exit_i]
            trades.append((dts.iloc[t + 1], dts.iloc[exit_i],
                           direction * (exit_px / entry - 1), risk))
            t = exit_i + 1
        else:
            t += 1
    return trades


def simulate_rr(df, events, atr_arr, swing_lo, swing_hi, sl_variant,
                targets, max_hold):
    """events: list[(signal_idx, direction)]. One position at a time."""
    o = df.open.values.tolist()
    h = df.high.values.tolist()
    l = df.low.values.tolist()
    cl = df.close.values.tolist()
    dts = df.datetime_utc
    n = len(df)
    trades = []
    next_ok = 0
    for t, direction in events:
        if t < next_ok or t >= n - 1:
            continue
        a = atr_arr[t]
        if np.isnan(a) or a <= 0:
            continue
        entry_i = t + 1
        entry = o[entry_i]
        if sl_variant == "swing":
            swing = swing_lo[t] if direction > 0 else swing_hi[t]
            if np.isnan(swing):
                continue
            stop_px = swing - direction * 0.1 * a
            risk = direction * (entry - stop_px)
            if risk < 0.5 * a or risk > 3.5 * a:
                continue
        else:
            risk = float(sl_variant[3:]) * a
            stop_px = entry - direction * risk
        if risk <= 0:
            continue
        remaining, gross_ret = 1.0, 0.0
        next_target, stop_r = 0, -1.0
        exit_i = None
        last_i = min(n - 1, entry_i + max_hold - 1)

        def fill(frac, px):
            nonlocal gross_ret, remaining
            gross_ret += frac * direction * (px / entry - 1)
            remaining -= frac

        for i in range(entry_i, last_i + 1):
            # gap through stop at open
            if direction * (o[i] - stop_px) <= 0:
                fill(remaining, o[i])
                exit_i = i
                break
            # gap through target(s) at open
            while (next_target < len(targets) and direction *
                   (o[i] - (entry + direction * targets[next_target][0] * risk)) >= 0):
                fill(targets[next_target][1], o[i])
                next_target += 1
                if remaining <= 1e-12:
                    break
                stop_r = targets[next_target - 2][0] if next_target >= 2 else 0.0
                stop_px = entry + direction * stop_r * risk
            if remaining <= 1e-12:
                exit_i = i
                break
            # intrabar stop first (conservative)
            adverse = l[i] if direction > 0 else h[i]
            if direction * (adverse - stop_px) <= 0:
                fill(remaining, stop_px)
                exit_i = i
                break
            stopped = False
            favourable = h[i] if direction > 0 else l[i]
            while (next_target < len(targets) and direction *
                   (favourable - (entry + direction * targets[next_target][0] * risk)) >= 0):
                k_r, frac = targets[next_target]
                fill(frac, entry + direction * k_r * risk)
                next_target += 1
                if remaining <= 1e-12:
                    break
                stop_r = targets[next_target - 2][0] if next_target >= 2 else 0.0
                stop_px = entry + direction * stop_r * risk
                if direction * (adverse - stop_px) <= 0:
                    fill(remaining, stop_px)
                    stopped = True
                    break
            if remaining <= 1e-12 or stopped:
                exit_i = i
                break
            if i == last_i:
                fill(remaining, cl[i])
                exit_i = i
                break
        if exit_i is None:
            exit_i = last_i
        trades.append((dts.iloc[entry_i], dts.iloc[exit_i], gross_ret,
                       risk / entry))
        next_ok = exit_i
    return trades


def events_from_pos(pos):
    pos = np.asarray(pos, dtype=float)
    pos[np.isnan(pos)] = 0
    ev = []
    prev = 0
    for t, v in enumerate(pos):
        if v != 0 and v != prev:
            ev.append((t, int(np.sign(v))))
        prev = v
    return ev


def events_from_cond(cond, direction=1):
    return [(int(t), direction) for t in np.flatnonzero(np.asarray(cond, dtype=bool))]


# ------------------------------------------------------------------- metrics
def equity_metrics(trades, cost):
    if not trades:
        return dict(trades=0, win_rate=np.nan, expectancy_r=np.nan,
                    profit_usd=0.0, final_balance=1000.0, max_dd_pct=0.0,
                    max_dd_usd=0.0, profit_factor=np.nan, avg_win_r=np.nan,
                    avg_loss_r=np.nan, worst_r=np.nan, period_start=None,
                    period_end=None)
    equity, peak, max_dd_pct, max_dd_usd = 1000.0, 1000.0, 0.0, 0.0
    r_nets, pnls = [], []
    for _, _, gross, risk in trades:
        r_net = (gross - cost) / risk
        pnl = equity * 0.01 * r_net if equity > 0 else 0.0
        equity = max(equity + pnl, 0.0)
        peak = max(peak, equity)
        max_dd_usd = max(max_dd_usd, peak - equity)
        if peak > 0:
            max_dd_pct = min(max_dd_pct, (equity / peak - 1) * 100)
        r_nets.append(r_net)
        pnls.append(pnl)
    r_nets, pnls = np.array(r_nets), np.array(pnls)
    wins, losses = r_nets > 0, r_nets <= 0
    return dict(
        trades=len(trades), win_rate=float(wins.mean() * 100),
        expectancy_r=float(r_nets.mean()),
        profit_usd=float(equity - 1000), final_balance=float(equity),
        max_dd_pct=float(max_dd_pct), max_dd_usd=float(max_dd_usd),
        profit_factor=float(pnls[pnls > 0].sum() / -pnls[pnls <= 0].sum())
        if (pnls <= 0).any() and pnls[pnls <= 0].sum() < 0 else np.inf,
        avg_win_r=float(r_nets[wins].mean()) if wins.any() else np.nan,
        avg_loss_r=float(r_nets[losses].mean()) if losses.any() else np.nan,
        worst_r=float(r_nets.min()),
        period_start=trades[0][0], period_end=trades[-1][1])


def window_trades(trades):
    out = {"IS_<=2020": [t for t in trades if t[0] < SPLIT],
           "OOS_2021+": [t for t in trades if t[0] >= SPLIT],
           "ALL": trades}
    for name, a, b in FOLDS:
        out[f"WF_{name}"] = [t for t in trades
                             if pd.Timestamp(a) <= t[0] < pd.Timestamp(b)]
    return out


# ------------------------------------------------------------- strategy defs
def build_configs(sym, asset, data):
    """Returns list of (config, family, tf, exit_type, trades)."""
    atrs = {tf: atr(df).values for tf, df in data.items()}
    swing_lb = {"W1": 8, "D1": 10, "H4": 20, "H1": 24, "M15": 24}
    swing_lo = {tf: df.low.rolling(swing_lb[tf]).min().values
                for tf, df in data.items()}
    swing_hi = {tf: df.high.rolling(swing_lb[tf]).max().values
                for tf, df in data.items()}
    configs = []          # prior-exit configs
    rr_entries = {}       # name -> (tf, events, max_hold, family, full_grid)

    def add_prior(name, family, tf, trades):
        configs.append((name, family, tf, "prior", trades))

    def add_entry(name, family, tf, events, max_hold, full_grid=False):
        rr_entries[name] = (tf, events, max_hold, family, full_grid)

    # ---- D1
    df, c = data["D1"], data["D1"].close
    a = atrs["D1"]
    pos = (sma(c, 50) > sma(c, 200)).astype(float).values
    add_prior("d_ma_cross_50_200", "MA crossover trend", "D1",
              trades_from_position(df, pos, a))
    add_entry("d_ma50_200", "MA crossover trend", "D1", events_from_pos(pos), 120, True)
    pos_ls = np.sign(sma(c, 20) - sma(c, 100)).values
    add_prior("d_ma_cross_20_100_LS", "MA crossover trend (L/S)", "D1",
              trades_from_position(df, pos_ls, a))
    add_entry("d_ma20_100_ls", "MA crossover trend (L/S)", "D1",
              events_from_pos(pos_ls), 120)
    pos = donchian_pos(df, 20, 10)
    add_prior("d_donchian20_10", "Donchian breakout", "D1",
              trades_from_position(df, pos, a))
    add_entry("d_donchian", "Donchian breakout", "D1", events_from_pos(pos), 120, True)
    r2 = rsi(c, 2)
    pos = state_machine(((r2 < 10) & (c > sma(c, 200))).fillna(False).values,
                        (r2 > 70).fillna(False).values)
    add_prior("d_rsi2_meanrev", "RSI mean-reversion", "D1",
              trades_from_position(df, pos, a))
    add_entry("d_rsi2_rev", "RSI mean-reversion", "D1", events_from_pos(pos), 30, True)
    mid, sd = sma(c, 20), c.rolling(20).std()
    pos = state_machine((c < mid - 2 * sd).fillna(False).values,
                        (c >= mid).fillna(False).values)
    add_prior("d_bollinger_fade", "Bollinger fade", "D1",
              trades_from_position(df, pos, a))
    add_entry("d_bollinger_fade", "Bollinger fade", "D1", events_from_pos(pos), 30)
    bw = 4 * sd / mid
    squeeze = bw < bw.rolling(250).quantile(0.10)
    pos = state_machine((squeeze & (c > mid + 2 * sd)).fillna(False).values,
                        (c < mid).fillna(False).values)
    add_prior("d_bb_squeeze_breakout", "Bollinger squeeze breakout", "D1",
              trades_from_position(df, pos, a))
    add_entry("d_bb_squeeze", "Bollinger squeeze breakout", "D1",
              events_from_pos(pos), 120)
    pos = (c.pct_change(60) > 0).astype(float).values
    add_prior("d_roc60_momentum", "ROC momentum", "D1",
              trades_from_position(df, pos, a))
    add_entry("d_roc60", "ROC momentum", "D1", events_from_pos(pos), 120)
    macd = ema(c, 12) - ema(c, 26)
    pos = (macd > ema(macd, 9)).astype(float).values
    add_prior("d_macd_trend", "MACD", "D1", trades_from_position(df, pos, a))
    add_entry("d_macd", "MACD", "D1", events_from_pos(pos), 120)
    z = (c - mid) / sd
    pos = state_machine((z < -2.5).fillna(False).values,
                        (z > -0.5).fillna(False).values)
    add_prior("d_zscore20_reversion", "Z-score reversion", "D1",
              trades_from_position(df, pos, a))
    add_entry("d_zscore", "Z-score reversion", "D1", events_from_pos(pos), 30)
    adx_v, pdi, mdi = adx(df)
    pos = ((adx_v > 25) & (c > sma(c, 100)) & (pdi > mdi)).astype(float).values
    add_prior("d_adx_ma_trend", "ADX+MA trend filter", "D1",
              trades_from_position(df, pos, a))
    add_entry("d_adx", "ADX+MA trend filter", "D1", events_from_pos(pos), 120)
    a14 = atr(df)
    pos = state_machine((c > mid + 2 * a14).fillna(False).values,
                        (c < mid).fillna(False).values)
    add_prior("d_atr_breakout", "ATR breakout", "D1",
              trades_from_position(df, pos, a))
    add_entry("d_atr_breakout", "ATR breakout", "D1", events_from_pos(pos), 120)
    st = stoch(df)
    pos = state_machine(((st < 20) & (c > sma(c, 200))).fillna(False).values,
                        (st > 80).fillna(False).values)
    add_prior("d_stoch_reversion", "Stochastic reversion", "D1",
              trades_from_position(df, pos, a))
    add_entry("d_stoch_rev", "Stochastic reversion", "D1",
              events_from_pos(pos), 30, True)
    dip = ((c > sma(c, 200)) & (r2 < 15)).fillna(False).values
    add_prior("d_dip_TP0.5ATR_SL2ATR", "High-WR dip buy TP/SL", "D1",
              trades_tpsl(df, dip, 1, 0.5, 2.0, a, 10))
    add_prior("d_dip_TP1ATR_SL3ATR", "High-WR dip buy TP/SL", "D1",
              trades_tpsl(df, dip, 1, 1.0, 3.0, a, 15))
    add_prior("d_dip_TP0.3ATR_SL3ATR", "High-WR dip buy TP/SL (extreme)", "D1",
              trades_tpsl(df, dip, 1, 0.3, 3.0, a, 10))
    add_entry("d_dip_uptrend", "Dip-buy in uptrend", "D1",
              events_from_cond(dip), 30, True)
    down3 = ((c.diff() < 0) & (c.diff().shift(1) < 0)
             & (c.diff().shift(2) < 0) & (c > sma(c, 200))).fillna(False).values
    add_prior("d_3down_TP0.5ATR_SL2ATR", "High-WR dip buy TP/SL", "D1",
              trades_tpsl(df, down3, 1, 0.5, 2.0, a, 10))
    add_entry("d_3down_dip", "3-down dip-buy", "D1", events_from_cond(down3), 30)
    add_prior("d_dip_hold5d", "Daily dip, weekly hold", "D1",
              trades_tpsl(df, dip, 1, 99, 99, a, 5))

    # ---- W1
    df, c = data["W1"], data["W1"].close
    a = atrs["W1"]
    for n, nm in [(10, "w_price_vs_10wMA"), (20, "w_price_vs_20wMA")]:
        pos = (c > sma(c, n)).astype(float).values
        add_prior(nm, "Weekly trend (price vs MA)", "W1",
                  trades_from_position(df, pos, a))
        add_entry(f"w_trend{n}", "Weekly trend (price vs MA)", "W1",
                  events_from_pos(pos), 104, True)
    pos = (sma(c, 10) > sma(c, 40)).astype(float).values
    add_prior("w_ma_cross_10_40", "Weekly MA crossover", "W1",
              trades_from_position(df, pos, a))
    add_entry("w_ma10_40", "Weekly MA crossover", "W1", events_from_pos(pos), 104)
    rw = rsi(c, 14)
    pos = state_machine((rw < 35).fillna(False).values,
                        (rw > 55).fillna(False).values)
    add_prior("w_rsi14_reversion", "Weekly RSI mean-reversion", "W1",
              trades_from_position(df, pos, a))
    add_entry("w_rsi14_rev", "Weekly RSI mean-reversion", "W1",
              events_from_pos(pos), 26)
    pos = donchian_pos(df, 20, 10)
    add_prior("w_donchian20_10", "Weekly Donchian breakout", "W1",
              trades_from_position(df, pos, a))
    add_entry("w_donchian", "Weekly Donchian breakout", "W1",
              events_from_pos(pos), 104)
    pos = (c.pct_change(26) > 0).astype(float).values
    add_prior("w_momentum26", "Weekly momentum", "W1",
              trades_from_position(df, pos, a))
    add_entry("w_momentum26", "Weekly momentum", "W1", events_from_pos(pos), 104)
    midw, sdw = sma(c, 20), c.rolling(20).std()
    pos = state_machine((c < midw - 2 * sdw).fillna(False).values,
                        (c >= midw).fillna(False).values)
    add_prior("w_bollinger_fade", "Weekly Bollinger fade", "W1",
              trades_from_position(df, pos, a))
    add_entry("w_bollinger_fade", "Weekly Bollinger fade", "W1",
              events_from_pos(pos), 26)
    wdip = ((c > sma(c, 40)) & (rw < 50)).fillna(False).values
    add_prior("w_dip_TP0.5ATR_SL2ATR", "Weekly high-WR dip TP/SL", "W1",
              trades_tpsl(df, wdip, 1, 0.5, 2.0, a, 8))
    add_prior("w_dip_TP1ATR_SL2ATR", "Weekly high-WR dip TP/SL", "W1",
              trades_tpsl(df, wdip, 1, 1.0, 2.0, a, 8))
    add_prior("w_dip_TP0.5ATR_SL3ATR", "Weekly high-WR dip TP/SL", "W1",
              trades_tpsl(df, wdip, 1, 0.5, 3.0, a, 12))
    add_entry("w_dip", "Weekly dip-buy", "W1", events_from_cond(wdip), 26)

    # ---- H4
    df, c = data["H4"], data["H4"].close
    a = atrs["H4"]
    pos = (sma(c, 30) > sma(c, 120)).astype(float).values
    add_prior("h4_ma_cross_30_120", "MA crossover trend", "H4",
              trades_from_position(df, pos, a))
    add_entry("h4_ma30_120", "MA crossover trend", "H4", events_from_pos(pos), 120)
    pos = donchian_pos(df, 30, 15)
    add_prior("h4_donchian30_15", "Donchian breakout", "H4",
              trades_from_position(df, pos, a))
    add_entry("h4_donchian", "Donchian breakout", "H4", events_from_pos(pos), 120)
    rh = rsi(c, 14)
    pos = state_machine((rh < 30).fillna(False).values,
                        (rh > 55).fillna(False).values)
    add_prior("h4_rsi14_reversion", "RSI mean-reversion", "H4",
              trades_from_position(df, pos, a))
    add_entry("h4_rsi14_rev", "RSI mean-reversion", "H4", events_from_pos(pos), 120)
    d1 = data["D1"]
    trend_map = pd.Series((d1.close > sma(d1.close, 50)).values,
                          index=d1.datetime_utc.dt.normalize())
    h4_trend = (df.datetime_utc.dt.normalize()
                .map(trend_map.shift(1)).fillna(False).values)
    pos = state_machine(h4_trend & (rh < 40).fillna(False).values,
                        (rh > 65).fillna(False).values | ~h4_trend)
    add_prior("h4_mtf_trend_pullback", "MTF trend+pullback", "H4",
              trades_from_position(df, pos, a))
    add_entry("h4_mtf_pullback", "MTF trend+pullback", "H4",
              events_from_pos(pos), 120, True)

    # ---- H1
    df, c = data["H1"], data["H1"].close
    a = atrs["H1"]
    pos = (sma(c, 50) > sma(c, 200)).astype(float).values
    add_prior("h1_ma_cross_50_200", "MA crossover trend", "H1",
              trades_from_position(df, pos, a))
    add_entry("h1_ma50_200", "MA crossover trend", "H1", events_from_pos(pos), 240)
    mid1, sd1 = sma(c, 20), c.rolling(20).std()
    pos = state_machine((c < mid1 - 2 * sd1).fillna(False).values,
                        (c >= mid1).fillna(False).values)
    add_prior("h1_bollinger_fade", "Bollinger fade", "H1",
              trades_from_position(df, pos, a))
    add_entry("h1_bollinger_fade", "Bollinger fade", "H1", events_from_pos(pos), 72)
    st1 = stoch(df)
    pos = state_machine((st1 < 20).fillna(False).values,
                        (st1 > 80).fillna(False).values)
    add_prior("h1_stoch_reversion", "Stochastic reversion", "H1",
              trades_from_position(df, pos, a))
    add_entry("h1_stoch_rev", "Stochastic reversion", "H1",
              events_from_pos(pos), 72)
    hour = df.datetime_utc.dt.hour.values
    day = df.datetime_utc.dt.normalize().values
    pos = np.zeros(len(df))
    cur, rng_hi, rng_lo, cur_day = 0, None, None, None
    highs, lows, closes = df.high.values, df.low.values, c.values
    for t in range(len(df)):
        if day[t] != cur_day:
            cur_day, rng_hi, rng_lo, cur = day[t], None, None, 0
        if 7 <= hour[t] < 10:
            rng_hi = highs[t] if rng_hi is None else max(rng_hi, highs[t])
            rng_lo = lows[t] if rng_lo is None else min(rng_lo, lows[t])
        if rng_hi is not None and 10 <= hour[t] < 20 and cur == 0:
            if closes[t] > rng_hi:
                cur = 1
            elif closes[t] < rng_lo:
                cur = -1
        if hour[t] >= 20:
            cur = 0
        pos[t] = cur
    add_prior("h1_london_range_breakout", "London-session range breakout", "H1",
              trades_from_position(df, pos, a))
    add_entry("h1_london", "London-session range breakout", "H1",
              events_from_pos(pos), 12)
    lo48 = df.low.rolling(48).min().shift(1)
    o = df.open
    bull_engulf = (c > o) & (o <= c.shift(1)) & (c >= o.shift(1)) & (c.shift(1) < o.shift(1))
    pin = ((np.minimum(o, c) - df.low) > 2 * (c - o).abs()) & (c > o)
    sig = ((bull_engulf | pin) & (df.low <= lo48 * 1.002)).fillna(False).values
    add_prior("h1_engulf_pin_at_low_TPSL", "Engulfing/pin-bar at extremes", "H1",
              trades_tpsl(df, sig, 1, 1.5, 1.0, a, 24))
    add_entry("h1_engulf_pin", "Engulfing/pin-bar at extremes", "H1",
              events_from_cond(sig), 24)
    tp_ = (df.high + df.low + df.close) / 3
    g = df.assign(day=day, tpv=tp_ * df.volume)
    vol_cum = g.groupby("day").volume.cumsum()
    vwap = g.groupby("day").tpv.cumsum() / vol_cum.replace(0, np.nan)
    dev = ((c - vwap) / vwap).values
    pos = np.zeros(len(df))
    cur = 0
    for t in range(len(df)):
        if cur == 0 and dev[t] < -0.004:
            cur = 1
        elif cur == 1 and dev[t] > 0:
            cur = 0
        if hour[t] >= 21:
            cur = 0
        pos[t] = cur
    add_prior("h1_vwap_deviation_fade", "VWAP-deviation intraday", "H1",
              trades_from_position(df, pos, a))
    add_entry("h1_vwap_fade", "VWAP-deviation intraday", "H1",
              events_from_pos(pos), 24)
    r1 = rsi(c, 14)
    hdip = ((c > sma(c, 200)) & (r1 < 35)).fillna(False).values
    add_prior("h1_dip_TP0.5ATR_SL2ATR", "High-WR dip buy TP/SL", "H1",
              trades_tpsl(df, hdip, 1, 0.5, 2.0, a, 48))
    add_entry("h1_dip_uptrend", "Dip-buy in uptrend", "H1",
              events_from_cond(hdip), 72, True)

    # ---- M15
    df, c = data["M15"], data["M15"].close
    a = atrs["M15"]
    pos = (sma(c, 20) > sma(c, 60)).astype(float).values
    add_prior("m15_ma_cross_20_60", "MA crossover trend", "M15",
              trades_from_position(df, pos, a))
    add_entry("m15_ma20_60", "MA crossover trend", "M15",
              events_from_pos(pos), 192)
    rm = rsi(c, 14)
    pos = state_machine((rm < 30).fillna(False).values,
                        (rm > 55).fillna(False).values)
    add_prior("m15_rsi14_reversion", "RSI mean-reversion", "M15",
              trades_from_position(df, pos, a))
    add_entry("m15_rsi14_rev", "RSI mean-reversion", "M15",
              events_from_pos(pos), 96)

    # ---- RR configs
    for name, (tf, events, max_hold, family, full) in rr_entries.items():
        stops = ["atr1.0", "atr1.5", "atr2.0", "swing"] if full else ["atr1.5"]
        for sl in stops:
            for exit_name, targets in EXITS.items():
                trades = simulate_rr(data[tf], events, atrs[tf], swing_lo[tf],
                                     swing_hi[tf], sl, targets, max_hold)
                configs.append((f"{name}__{sl}__{exit_name}", family, tf,
                                exit_name, trades))
    return configs


def buy_hold_rows(sym, asset, d1):
    rows = []
    for wname, a, b in [("IS_<=2020", None, SPLIT), ("OOS_2021+", SPLIT, None),
                        ("ALL", None, None)] + \
                       [(f"WF_{n}", pd.Timestamp(x), pd.Timestamp(y))
                        for n, x, y in FOLDS]:
        sub = d1
        if a is not None:
            sub = sub[sub.datetime_utc >= a]
        if b is not None:
            sub = sub[sub.datetime_utc < b]
        if len(sub) < 2:
            m = equity_metrics([], 0)
        else:
            eq = 1000 * sub.close / sub.close.iloc[0]
            dd = (eq / eq.cummax() - 1)
            m = dict(trades=1, win_rate=np.nan, expectancy_r=np.nan,
                     profit_usd=float(eq.iloc[-1] - 1000),
                     final_balance=float(eq.iloc[-1]),
                     max_dd_pct=float(dd.min() * 100),
                     max_dd_usd=float((eq.cummax() - eq).max()),
                     profit_factor=np.nan, avg_win_r=np.nan, avg_loss_r=np.nan,
                     worst_r=np.nan, period_start=sub.datetime_utc.iloc[0],
                     period_end=sub.datetime_utc.iloc[-1])
        rows.append(dict(symbol=sym, asset=asset, config="buy_hold_D1",
                         family="Benchmark", timeframe="D1", exit_type="hold",
                         window=wname, cost_rt_pct=0.0, **m))
    return rows


def run_symbol(args):
    sym, asset = args
    data = load_symbol(sym)
    configs = build_configs(sym, asset, data)
    rows = buy_hold_rows(sym, asset, data["D1"])
    best = None  # (oos_exp, config, trades, cost, tf, family)
    for name, family, tf, exit_type, trades in configs:
        cost = cost_for(asset, tf)
        for wname, wt in window_trades(trades).items():
            m = equity_metrics(wt, cost)
            rows.append(dict(symbol=sym, asset=asset, config=name,
                             family=family, timeframe=tf, exit_type=exit_type,
                             window=wname, cost_rt_pct=cost * 100, **m))
            if wname == "OOS_2021+" and m["trades"] >= 10:
                key = m["expectancy_r"]
                if best is None or key > best[0]:
                    best = (key, name, trades, cost, tf, family)
    if best is None:  # fallback: any OOS trades
        for name, family, tf, exit_type, trades in configs:
            cost = cost_for(asset, tf)
            m = equity_metrics([t for t in trades if t[0] >= SPLIT], cost)
            if m["trades"] > 0 and (best is None or m["expectancy_r"] > best[0]):
                best = (m["expectancy_r"], name, trades, cost, tf, family)
    # yearly breakdown for best config (ALL window, profit by exit year)
    yearly, best_trades = [], []
    if best is not None:
        _, bname, btrades, bcost, btf, bfamily = best
        equity = 1000.0
        by_year = {}
        for entry_dt, exit_dt, gross, risk in btrades:
            r_net = (gross - bcost) / risk
            pnl = equity * 0.01 * r_net if equity > 0 else 0.0
            equity = max(equity + pnl, 0.0)
            y = exit_dt.year
            rec = by_year.setdefault(y, dict(trades=0, profit=0.0, balance=equity))
            rec["trades"] += 1
            rec["profit"] += pnl
            rec["balance"] = equity
            best_trades.append(dict(symbol=sym, config=bname, entry_dt=entry_dt,
                                    exit_dt=exit_dt, r_net=r_net, pnl_usd=pnl,
                                    equity_after=equity))
        if by_year:
            bal = 1000.0
            for y in range(min(by_year), max(by_year) + 1):
                rec = by_year.get(y)
                if rec:
                    bal = rec["balance"]
                    yearly.append(dict(symbol=sym, config=bname, timeframe=btf,
                                       year=y, trades=rec["trades"],
                                       profit_usd=rec["profit"],
                                       year_end_balance=bal))
                else:
                    yearly.append(dict(symbol=sym, config=bname, timeframe=btf,
                                       year=y, trades=0, profit_usd=0.0,
                                       year_end_balance=bal))
    ranges = {tf: (str(df.datetime_utc.iloc[0]), str(df.datetime_utc.iloc[-1]),
                   len(df)) for tf, df in data.items()}
    print(f"{sym}: {len(configs)} configs, best OOS {best[1] if best else None} "
          f"expR={best[0]:+.3f}" if best else f"{sym}: no best", flush=True)
    return rows, yearly, best_trades, ranges


if __name__ == "__main__":
    with Pool(4) as pool:
        out = pool.map(run_symbol, SYMBOLS)
    rows = [r for o in out for r in o[0]]
    yearly = [r for o in out for r in o[1]]
    best_trades = [r for o in out for r in o[2]]
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(BASE, "results_multi.csv"), index=False)
    pd.DataFrame(yearly).to_csv(os.path.join(BASE, "yearly.csv"), index=False)
    pd.DataFrame(best_trades).to_csv(
        os.path.join(BASE, "best_config_trades.csv"), index=False)
    print(f"\n{res.symbol.nunique()} symbols, {res.config.nunique()} config names, "
          f"{len(res)} result rows")
    for (sym, _), o in zip(SYMBOLS, out):
        print(sym, o[3])
