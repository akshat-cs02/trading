"""Validate canonical chart data: primary CSV + refresh merge, OHLC invariants,
aggregation checks. Writes VALIDATION_REPORT.md + validation.json.
Bad rows are reported, never silently altered; platform excludes invariant-
violating rows (count reported). XAUUSD D1 2025-09/10 hole patched from
forexsb_XAUUSD_D1_from_H1.csv (flagged, same spot source family)."""
import json
import os

import numpy as np
import pandas as pd

FG = "/home/hatch/workspace/forex-gold"
TP = "/home/hatch/workspace/trading-platform"
SYMS = ["EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD", "XAUUSD", "BTC", "ETH", "SOL"]
FILE = {"BTC": "BTCUSDT", "ETH": "ETHUSDT", "SOL": "SOLUSDT"}
TFS = ["W1", "D1", "H4", "H1", "M15"]


def primary_path(sym, tf):
    if sym == "XAUUSD":
        name = {"W1": "XAUUSD_W1_from_D1", "D1": "XAUUSD_D1_long",
                "H4": "XAUUSD_H4_merged", "H1": "XAUUSD_H1_merged",
                "M15": "XAUUSD_M15_merged"}[tf]
        return f"{FG}/spot-max/{name}.csv"
    return f"{FG}/multi-asset/data/{FILE.get(sym, sym)}_{tf}.csv"


def load_canonical(sym, tf):
    df = pd.read_csv(primary_path(sym, tf), parse_dates=["datetime_utc"])
    df["source"] = "primary"
    # All gap-refresh files in date order (2026-12-10, 2026-12-13, ...);
    # later files win on duplicate timestamps (dedupe keep-last below).
    import glob as _glob
    for refresh in sorted(_glob.glob(
            f"{TP}/data/{FILE.get(sym, sym)}_{tf}_refresh_*.csv")):
        r = pd.read_csv(refresh, parse_dates=["datetime_utc"])
        r["source"] = "refresh_" + refresh.rsplit("_", 1)[-1].replace(".csv", "")
        df = pd.concat([df, r], ignore_index=True)
    patched = 0
    if sym == "XAUUSD" and tf in ("D1", "W1"):
        # fill 2025-09-13..2025-10-14 hole from ForexSB H1-aggregated D1
        alt = pd.read_csv(f"{FG}/spot-max/forexsb_XAUUSD_D1_from_H1.csv",
                          parse_dates=["datetime_utc"])
        if tf == "D1":
            have = set(df.datetime_utc)
            add = alt[(alt.datetime_utc >= "2025-09-01") &
                      (alt.datetime_utc <= "2025-10-31") &
                      (~alt.datetime_utc.isin(have))].copy()
            add["source"] = "hole_patch_forexsb_d1"
            patched = len(add)
            df = pd.concat([df, add], ignore_index=True)
        elif tf == "W1":
            # Rebuild the 8 Friday-anchored weeks around the D1 hole
            # (2025-09-12..2025-10-31: 4 missing + 4 partial) by aggregating
            # canonical D1 (incl. hole patch). Convention verified 2026-12-11:
            # W-FRI aggregation of canonical D1 reproduces 1166/1170 existing
            # W1 bars exactly; the 4 exceptions are these partial weeks.
            # Volume: patch D1 volume is a bar count, not tick volume, so keep
            # the existing W1 volume where present and 0 for inserted weeks.
            d1, _, _ = load_canonical("XAUUSD", "D1")
            agg = (d1.set_index("datetime_utc")
                     .resample("W-FRI", label="right", closed="right")
                     .agg(open=("open", "first"), high=("high", "max"),
                          low=("low", "min"), close=("close", "last"))
                     .dropna().reset_index())
            add = agg[(agg.datetime_utc >= "2025-09-12") &
                      (agg.datetime_utc <= "2025-10-31")].copy()
            old_vol = df.set_index("datetime_utc")["volume"]
            add["volume"] = [float(old_vol.get(t, 0.0))
                             for t in add.datetime_utc]
            add["source"] = "hole_patch_w1_from_d1"
            patched = len(add)
            df = pd.concat([df, add], ignore_index=True)
    # stable sort: dedupe keep-last must prefer refresh/patch rows appended later
    df = df.sort_values("datetime_utc", kind="stable")
    dup = int(df.duplicated("datetime_utc").sum())
    df = df.drop_duplicates("datetime_utc", keep="last").reset_index(drop=True)
    return df, dup, patched


def check(df):
    o, h, l, c = df.open, df.high, df.low, df.close
    bad = {}
    bad["nan_ohlc"] = int(df[["open", "high", "low", "close"]].isna().any(axis=1).sum())
    bad["nonpositive"] = int(((df[["open", "high", "low", "close"]] <= 0).any(axis=1)).sum())
    bad["high_lt_max_oc"] = int((h < np.maximum(o, c) - 1e-12).sum())
    bad["low_gt_min_oc"] = int((l > np.minimum(o, c) + 1e-12).sum())
    bad["high_lt_low"] = int((h < l).sum())
    bad["flat_zero_range"] = int((h == l).sum())
    t = df.datetime_utc
    bad["non_monotonic"] = int((t.diff().dt.total_seconds() <= 0).sum())
    gaps = t.diff().dt.total_seconds() / 60
    return bad, gaps


def agg_check(sym):
    """H4 file vs H1 aggregated into same UTC 4h buckets (overlap only)."""
    h1, _, _ = load_canonical(sym, "H1")
    h4, _, _ = load_canonical(sym, "H4")
    h1 = h1.set_index("datetime_utc")
    agg = h1.resample("4h").agg(open=("open", "first"), high=("high", "max"),
                                 low=("low", "min"), close=("close", "last"),
                                 n=("close", "count")).dropna()
    agg = agg[agg.n == 4]
    h4i = h4.set_index("datetime_utc")
    common = agg.index.intersection(h4i.index)
    if len(common) == 0:
        return dict(sym=sym, compared=0)
    a, b = agg.loc[common], h4i.loc[common]
    rel = ((a[["open", "high", "low", "close"]] - b[["open", "high", "low", "close"]]).abs()
           / b[["open", "high", "low", "close"]].abs())
    return dict(sym=sym, compared=int(len(common)),
                exact_rows=int((rel.max(axis=1) == 0).sum()),
                within_0p01pct=int((rel.max(axis=1) <= 0.0001).sum()),
                max_rel_diff=float(rel.max().max()))


def main():
    rows, details = [], {}
    for sym in SYMS:
        for tf in TFS:
            df, dup, patched = load_canonical(sym, tf)
            bad, gaps = check(df)
            exp_min = {"W1": 7 * 1440, "D1": 1440, "H4": 240, "H1": 60, "M15": 15}[tf]
            big_gaps = int((gaps > 1.5 * exp_min).sum())
            max_gap_days = float(gaps.max() / 1440) if len(gaps.dropna()) else 0
            rows.append(dict(symbol=sym, tf=tf, rows=len(df),
                             first=str(df.datetime_utc.iloc[0]),
                             last=str(df.datetime_utc.iloc[-1]),
                             dup_merged=dup, hole_patched=patched,
                             big_gaps=big_gaps, max_gap_days=round(max_gap_days, 2),
                             **bad))
            details[f"{sym}_{tf}"] = rows[-1]
            print(sym, tf, len(df), df.datetime_utc.iloc[0], "->",
                  df.datetime_utc.iloc[-1], bad, "dup", dup, "patched", patched)
    agg = [agg_check(s) for s in SYMS]
    for a in agg:
        print("AGG H1->H4", a)
    with open(f"{TP}/validation.json", "w") as f:
        json.dump(dict(series=rows, aggregation_h1_to_h4=agg), f, indent=1, default=str)
    pd.DataFrame(rows).to_csv(f"{TP}/validation.csv", index=False)


if __name__ == "__main__":
    main()
