#!/usr/bin/env python3
"""Validate merged sub-bar series (base + *_refresh_*.csv keep-last):
invariants, monotonic, dupes, cutoff; M5/M1 -> canonical M15 exactness
for buckets in the refresh era (>=2026-11-27 forex/gold, >=2026-12-10 crypto).
Writes subbar_validation.json next to this script."""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

TP = "/home/hatch/workspace/trading-platform"
sys.path.insert(0, TP)
from validate_data import load_canonical  # noqa: E402

BASE = {}
for s in ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD"]:
    for tf in ["M30", "M5", "M1"]:
        BASE[(s, tf)] = f"/home/hatch/workspace/forex-gold/forexsb/{s}_{tf}.csv"
for tf in ["M30", "M5", "M1"]:
    BASE[("XAUUSD", tf)] = f"/home/hatch/workspace/forex-gold/spot-max/XAUUSD_{tf}_merged.csv"
for s in ["BTCUSDT", "ETHUSDT", "SOLUSDT"]:
    for tf in ["M5", "M1"]:
        BASE[(s, tf)] = f"{TP}/data/{s}_{tf}.csv"


def load_merged(sym, tf):
    parts = [pd.read_csv(BASE[(sym, tf)], parse_dates=["datetime_utc"])]
    for p in sorted(glob.glob(f"{TP}/data/{sym}_{tf}_refresh_*.csv")):
        parts.append(pd.read_csv(p, parse_dates=["datetime_utc"]))
    df = pd.concat(parts, ignore_index=True)
    dup = int(df.duplicated("datetime_utc").sum())
    df = (df.sort_values("datetime_utc", kind="stable")
            .drop_duplicates("datetime_utc", keep="last").reset_index(drop=True))
    return df, dup


def main():
    out = {}
    for (sym, tf), _ in sorted(BASE.items()):
        df, dup = load_merged(sym, tf)
        o, h, l, c = df.open, df.high, df.low, df.close
        bad = dict(
            nan=int(df[["open", "high", "low", "close"]].isna().any(axis=1).sum()),
            nonpositive=int(((df[["open", "high", "low", "close"]] <= 0).any(axis=1)).sum()),
            high_lt_max_oc=int((h < np.maximum(o, c) - 1e-12).sum()),
            low_gt_min_oc=int((l > np.minimum(o, c) + 1e-12).sum()),
            high_lt_low=int((h < l).sum()),
            flat=int((h == l).sum()),
            non_monotonic=int((df.datetime_utc.diff().dt.total_seconds() <= 0).sum()),
            dup_merged=dup)
        out[f"{sym}_{tf}"] = dict(rows=len(df), first=str(df.datetime_utc.iloc[0]),
                                  last=str(df.datetime_utc.iloc[-1]), **bad)
        print(sym, tf, len(df), df.datetime_utc.iloc[0], "->",
              df.datetime_utc.iloc[-1], bad)
    # M5/M1 -> M15 exactness in refresh era
    agg_out = {}
    for sym in ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD", "XAUUSD",
                "BTC", "ETH", "SOL"]:
        file_sym = sym + "USDT" if sym in ("BTC", "ETH", "SOL") else sym
        since = "2026-12-10" if sym in ("BTC", "ETH", "SOL") else "2026-11-27"
        m15, _, _ = load_canonical(sym, "M15")
        m15 = m15[m15.datetime_utc >= since].set_index("datetime_utc")
        for tf, step in [("M5", 5), ("M1", 1)]:
            sub, _ = load_merged(file_sym, tf)
            sub = sub[sub.datetime_utc >= since]
            g = (sub.set_index("datetime_utc").resample("15min")
                 .agg(open=("open", "first"), high=("high", "max"),
                      low=("low", "min"), close=("close", "last"),
                      n=("close", "count")).dropna())
            g = g[g.n == 15 // step]
            common = g.index.intersection(m15.index)
            a, b = g.loc[common], m15.loc[common]
            exact = int(((a.open == b.open) & (a.high == b.high) &
                         (a.low == b.low) & (a.close == b.close)).sum())
            agg_out[f"{sym}_{tf}_to_M15"] = dict(compared=int(len(common)), exact=exact)
            print(f"AGG {sym} {tf}->M15 since {since}: {exact}/{len(common)} exact")
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "subbar_validation.json"), "w") as f:
        json.dump(dict(series=out, aggregation=agg_out), f, indent=1)


if __name__ == "__main__":
    main()
