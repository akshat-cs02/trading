"""Canonical data loading — mirrors validate_data.load_canonical read-only.

Primary CSV + 2026-12-10 refresh gap file merged (dedupe keep-last);
XAUUSD D1 2025-09/10 hole patched from ForexSB H1-aggregated D1 and the
8 surrounding W1 weeks rebuilt from canonical D1. Prices never altered.
XAUUSD is SPOT only (never GC=F futures). Timestamps UTC, bar-open.
"""
import os
import pandas as pd

FG = "/home/hatch/workspace/forex-gold"
TP = "/home/hatch/workspace/trading-platform"
SYMS = ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD", "XAUUSD",
        "BTC", "ETH", "SOL"]
FILE = {"BTC": "BTCUSDT", "ETH": "ETHUSDT", "SOL": "SOLUSDT"}
TFS = ["W1", "D1", "H4", "H1", "M15"]
CRYPTO = {"BTC", "ETH", "SOL"}


def primary_path(sym, tf):
    if sym == "XAUUSD":
        name = {"W1": "XAUUSD_W1_from_D1", "D1": "XAUUSD_D1_long",
                "H4": "XAUUSD_H4_merged", "H1": "XAUUSD_H1_merged",
                "M15": "XAUUSD_M15_merged"}[tf]
        return f"{FG}/spot-max/{name}.csv"
    return f"{FG}/multi-asset/data/{FILE.get(sym, sym)}_{tf}.csv"


def load_canonical(sym, tf):
    """Return DataFrame[datetime_utc, open, high, low, close, volume, source]."""
    df = pd.read_csv(primary_path(sym, tf), parse_dates=["datetime_utc"])
    df["source"] = "primary"
    refresh = f"{TP}/data/{FILE.get(sym, sym)}_{tf}_refresh_2026-12-10.csv"
    if os.path.exists(refresh):
        r = pd.read_csv(refresh, parse_dates=["datetime_utc"])
        r["source"] = "refresh"
        df = pd.concat([df, r], ignore_index=True)
    if sym == "XAUUSD" and tf in ("D1", "W1"):
        alt = pd.read_csv(f"{FG}/spot-max/forexsb_XAUUSD_D1_from_H1.csv",
                          parse_dates=["datetime_utc"])
        if tf == "D1":
            have = set(df.datetime_utc)
            add = alt[(alt.datetime_utc >= "2025-09-01") &
                      (alt.datetime_utc <= "2025-10-31") &
                      (~alt.datetime_utc.isin(have))].copy()
            add["source"] = "hole_patch_forexsb_d1"
            df = pd.concat([df, add], ignore_index=True)
        else:
            d1 = load_canonical("XAUUSD", "D1")
            agg = (d1.set_index("datetime_utc")
                   .resample("W-FRI", label="right", closed="right")
                   .agg(open=("open", "first"), high=("high", "max"),
                        low=("low", "min"), close=("close", "last"))
                   .dropna().reset_index())
            add = agg[(agg.datetime_utc >= "2025-09-12") &
                      (agg.datetime_utc <= "2025-10-31")].copy()
            old_vol = df.set_index("datetime_utc")["volume"]
            add["volume"] = [float(old_vol.get(t, 0.0)) for t in add.datetime_utc]
            add["source"] = "hole_patch_w1_from_d1"
            df = pd.concat([df, add], ignore_index=True)
    df = df.sort_values("datetime_utc", kind="stable")
    df = df.drop_duplicates("datetime_utc", keep="last").reset_index(drop=True)
    return df


def cost_frac(sym, tf):
    """Round-trip cost fraction of notional (same as prior multi-asset work):
    forex/gold 0.02% W1/D1/H4, 0.03% H1/M15; crypto 0.20% all TFs.
    No slippage/swap/funding — optimistic, esp. intraday."""
    if sym in CRYPTO:
        return 0.0020
    return 0.0002 if tf in ("W1", "D1", "H4") else 0.0003
