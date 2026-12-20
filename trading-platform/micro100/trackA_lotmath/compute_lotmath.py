"""Track A: micro-account lot math. $100 capital, 0.01 lot, target ~$5.50/week.
Demo/paper framing. Charges/swap NOT calculated (user instruction).
Prices: canonical loader (research/engine.py load_canonical) extended with the
2026-12-13 refresh files in trading-platform/data (keep-last merge), because
engine.py itself only merges the 2026-12-10 refresh.
"""
import os, sys, math
import numpy as np
import pandas as pd

sys.path.insert(0, "/home/hatch/workspace/trading-platform/research")
from engine import load_canonical

OUT = os.path.dirname(os.path.abspath(__file__))
TP = "/home/hatch/workspace/trading-platform"
SYMS = ["EURUSD", "GBPUSD", "AUDUSD", "USDJPY", "USDCAD", "XAUUSD"]
CAPITAL = 100.0
TARGET_WEEK = 5.50


def load(sym, tf):
    df = load_canonical(sym, tf)
    p = f"{TP}/data/{sym}_{tf}_refresh_2026-12-13.csv"
    if os.path.exists(p):
        r = pd.read_csv(p, parse_dates=["datetime_utc"])
        df = pd.concat([df, r], ignore_index=True)
    df = df.sort_values("datetime_utc", kind="stable")
    df = df.drop_duplicates("datetime_utc", keep="last").reset_index(drop=True)
    return df


# pip size in price units; gold quoted in $/oz, "pip" convention varies -> use $1
PIP = {"EURUSD": 0.0001, "GBPUSD": 0.0001, "AUDUSD": 0.0001,
       "USDJPY": 0.01, "USDCAD": 0.0001, "XAUUSD": 1.0}
CONTRACT = {s: ("100,000 units" if s != "XAUUSD" else "100 oz") for s in SYMS}
AT_001 = {"EURUSD": "1,000 EUR", "GBPUSD": "1,000 GBP", "AUDUSD": "1,000 AUD",
          "USDJPY": "1,000 USD", "USDCAD": "1,000 USD", "XAUUSD": "1 oz"}


def usd_per_pip(sym, price):
    if sym in ("EURUSD", "GBPUSD", "AUDUSD"):
        return 0.10                      # 1000 units x 0.0001, quote = USD
    if sym == "USDJPY":
        return 10.0 / price              # 1000 x 0.01 = 10 JPY -> USD
    if sym == "USDCAD":
        return 0.1 / price               # 1000 x 0.0001 = 0.1 CAD -> USD
    return 1.0                           # gold: $1 move x 1 oz


def usd_per_1move(sym, price):
    return usd_per_pip(sym, price) / PIP[sym]


def notional_usd(sym, price):
    if sym in ("EURUSD", "GBPUSD", "AUDUSD"):
        return 1000.0 * price
    if sym in ("USDJPY", "USDCAD"):
        return 1000.0                    # base currency is USD
    return 1.0 * price                   # 1 oz


def atr14(df):
    """Same as engine.Series: TR, EWM alpha=1/14 (Wilder-style)."""
    pc = df.close.shift(1).fillna(df.close.iloc[0])
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(),
                    (df.low - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / 14, adjust=False).mean()


latest, lot_rows, week_rows, margin_rows, atr_rows = {}, [], [], [], []
for sym in SYMS:
    d1 = load(sym, "D1")
    price = float(d1.close.iloc[-1]); date = str(d1.datetime_utc.iloc[-1].date())
    latest[sym] = (price, date)
    upp = usd_per_pip(sym, price)
    lot_rows.append(dict(symbol=sym, latest_close=price, latest_date=date,
                         contract_1lot=CONTRACT[sym], size_0_01lot=AT_001[sym],
                         pip_size=PIP[sym], usd_per_pip=upp,
                         usd_per_1_0_price_move=usd_per_1move(sym, price),
                         usd_per_100pips_or_10usd_gold=upp * (10 if sym == "XAUUSD" else 100)))
    # weekly range: last 156 W1 bars (~3 years)
    w1 = load(sym, "W1").tail(156).copy()
    rng = (w1.high - w1.low) / PIP[sym]              # pips, or $ for gold
    net = w1.close.diff().abs() / PIP[sym]
    need55 = TARGET_WEEK / upp; need5 = 5.0 / upp
    week_rows.append(dict(symbol=sym, weeks=len(w1),
                          w1_from=str(w1.datetime_utc.iloc[0].date()),
                          w1_to=str(w1.datetime_utc.iloc[-1].date()),
                          median_weekly_range_pips_or_usd=float(rng.median()),
                          mean_weekly_range=float(rng.mean()),
                          p25_weekly_range=float(rng.quantile(0.25)),
                          median_abs_weekly_net_move=float(net.median()),
                          pips_or_usd_needed_5usd_week=need5,
                          pips_or_usd_needed_5_50_week=need55,
                          pct_of_median_range_5usd=100 * need5 / rng.median(),
                          pct_of_median_range_5_50=100 * need55 / rng.median(),
                          pct_of_median_net_move_5_50=100 * need55 / net.median()))
    notion = notional_usd(sym, price)
    m100, m500 = notion / 100, notion / 500
    margin_rows.append(dict(symbol=sym, latest_close=price, notional_usd_0_01lot=notion,
                            margin_1_100=m100, margin_1_500=m500,
                            margin_1_50=notion / 50, margin_1_20=notion / 20,
                            pct_of_100_margin_1_100=m100,  # $ on $100 = %
                            max_positions_50pct_equity_free_1_100=int(50 // m100),
                            max_positions_50pct_equity_free_1_500=int(50 // m500),
                            free_margin_after_1pos_1_100=CAPITAL - m100,
                            margin_call_equity_1pos_1_100=m100,          # 100% level
                            stopout_equity_1pos_1_100_50pct_level=0.5 * m100,
                            loss_to_stopout_1pos_1_100=CAPITAL - 0.5 * m100))
    for tf in ["W1", "D1", "H4", "H1"]:
        df = load(sym, tf)
        a = atr14(df)
        m = df.datetime_utc >= "2021-01-01"
        med = float(a[m].median()); last = float(a.iloc[-1])
        atr_rows.append(dict(symbol=sym, timeframe=tf, bars_2021plus=int(m.sum()),
                             median_atr14_price=med,
                             median_atr14_pips_or_usd=med / PIP[sym],
                             usd_risk_sl_1x_median_atr=med / PIP[sym] * upp,
                             usd_risk_sl_1_5x_median_atr=1.5 * med / PIP[sym] * upp,
                             latest_atr14_pips_or_usd=last / PIP[sym],
                             latest_atr_date=str(df.datetime_utc.iloc[-1].date())))

lot = pd.DataFrame(lot_rows); week = pd.DataFrame(week_rows)
margin = pd.DataFrame(margin_rows); atr = pd.DataFrame(atr_rows)

# SL table (long format)
sl_rows = []
for sym in SYMS:
    price, _ = latest[sym]; upp = usd_per_pip(sym, price)
    dists = [2, 3, 5, 10, 15] if sym == "XAUUSD" else [10, 20, 30, 50, 80]
    for d in dists:
        usd = d * upp
        sl_rows.append(dict(symbol=sym, sl_distance=d,
                            unit="$ move" if sym == "XAUUSD" else "pips",
                            usd_per_pip_or_dollar=upp, loss_usd=usd,
                            loss_pct_of_100=usd))
sl = pd.DataFrame(sl_rows)

# Expectancy: E = p*RR*R - (1-p)*R  =>  p = (E/R + 1)/(RR+1)
exp_rows = []
for n in [1, 2, 3, 5, 10]:
    for R in [1, 2, 3, 5]:
        for rr in [1, 1.5, 2, 3]:
            E = TARGET_WEEK / n
            p = (E / R + 1) / (rr + 1)
            exp_rows.append(dict(trades_per_week=n, avg_usd_needed_per_trade=E,
                                 sl_risk_usd=R, rr=rr,
                                 breakeven_win_rate_pct=100 / (1 + rr),
                                 win_rate_needed_pct=100 * p,
                                 feasible=p <= 1.0))
exp = pd.DataFrame(exp_rows)

# Losing streaks: per-sequence prob + exact P(at least one run of k in N trades) via DP
def prob_run_at_least_once(q_loss, k, N):
    # state = current consecutive losses 0..k-1, plus absorbing 'hit'
    state = np.zeros(k); state[0] = 1.0; hit = 0.0
    for _ in range(N):
        new = np.zeros(k)
        new[0] = (1 - q_loss) * state.sum()
        new[1:] = q_loss * state[:-1]
        hit += q_loss * state[-1]
        state = new
    return hit

streak_rows = []
for wr in [0.40, 0.45, 0.50]:
    q = 1 - wr
    for k in [5, 8, 10]:
        row = dict(win_rate_pct=100 * wr, streak_losses=k,
                   prob_this_exact_sequence_pct=100 * q ** k,
                   prob_at_least_once_in_100_trades_pct=100 * prob_run_at_least_once(q, k, 100),
                   prob_at_least_once_in_250_trades_pct=100 * prob_run_at_least_once(q, k, 250))
        for R in [2, 3, 5]:
            row[f"drawdown_usd_at_{R}usd_risk"] = k * R
        streak_rows.append(row)
streak = pd.DataFrame(streak_rows)
halve = {R: math.ceil(50 / R) for R in [1, 2, 3, 5]}

# ---- sanity asserts (independent hand-checks) ----
assert abs(usd_per_pip("USDCAD", 1.43785) - 0.06955) < 1e-4
assert abs(usd_per_pip("USDJPY", 161.357) - 0.06197) < 1e-4
assert abs(usd_per_1move("EURUSD", 1.07825) - 1000) < 1e-9
assert abs(usd_per_1move("XAUUSD", 3730.255) - 1) < 1e-9
assert abs(prob_run_at_least_once(0.5, 5, 5) - 0.5 ** 5) < 1e-12
p_check = exp[(exp.trades_per_week == 5) & (exp.sl_risk_usd == 3) & (exp.rr == 2)]
assert abs(float(p_check.win_rate_needed_pct.iloc[0]) - 45.5556) < 1e-3

for name, df in [("lot_math", lot), ("weekly_target", week), ("margin", margin),
                 ("sl_table", sl), ("atr_context", atr), ("expectancy", exp),
                 ("losing_streak", streak)]:
    df.to_csv(f"{OUT}/{name}.csv", index=False)

pd.set_option("display.width", 250)
for name, df in [("LOT", lot), ("WEEK", week), ("MARGIN", margin),
                 ("ATR", atr), ("STREAK", streak)]:
    print(f"\n== {name} ==\n", df.round(4).to_string(index=False))
print("\nSL pivot $:\n", sl.pivot(index="symbol", columns="sl_distance",
                                 values="loss_usd").round(2).to_string())
print("\nEXP R=3 win% needed:\n", exp[exp.sl_risk_usd == 3].pivot(
    index="trades_per_week", columns="rr", values="win_rate_needed_pct").round(1).to_string())
print("\nTrades (all losses) to halve $100:", halve)
print("Latest:", latest)
