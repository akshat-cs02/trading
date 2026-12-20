#!/usr/bin/env python3
"""Build maximum-history XAUUSD SPOT datasets in spot-max/.

Sources (spot only, NO futures):
1. ForexSB/Dukascopy XAUUSD bars: existing ~/workspace/forex-gold/forexsb/
   (downloaded 27 Nov 2026) UNION fresh refresh in spot-max/ (2 Dec 2026).
   The 200k-bar cap shifts the start forward on refresh, so the union keeps
   both the earliest start and the latest end.
2. Kaggle "XAUUSD Gold Price Tracker: 2004-Present"
   (novandraanugrah/xauusd-gold-price-historical-data-2004present),
   MetaTrader 4 XAUUSD M1, 2004-06-11 -> 2026-02-27, timezone = broker
   server time (not stated; treated as naive, cross-checked vs ForexSB UTC).
   Aggregated here to H1 and D1.

Outputs:
  XAUUSD_{M1,M5,M15,M30,H1,H2,H4}_merged.csv  (ForexSB union, UTC)
  kaggle_XAUUSD_M1_2004_2026.zip              (raw Kaggle archive, kept as-is)
  kaggle_XAUUSD_H1.csv / kaggle_XAUUSD_D1.csv (aggregated from Kaggle M1)
  XAUUSD_D1_long.csv   Kaggle D1 (2004-06-11..2026-02-27) spliced with
                       ForexSB H1-aggregated D1 after that -> 2026-12-02
  crosscheck.txt       overlap comparisons
"""
import os, shutil, subprocess, sys
import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.expanduser("~/workspace/forex-gold/forexsb")
KAGGLE_ZIP_SRC = "/tmp/kaggle.zip"
log = []

def load(path):
    df = pd.read_csv(path, parse_dates=["datetime_utc"])
    return df

# ---- 1. ForexSB union merge -------------------------------------------------
merged = {}
for tf in ["M1", "M5", "M15", "M30", "H1", "H2", "H4"]:
    frames = []
    for d in (OLD, BASE):
        p = os.path.join(d, f"XAUUSD_{tf}.csv")
        if os.path.exists(p):
            frames.append(load(p))
    df = (pd.concat(frames).drop_duplicates("datetime_utc", keep="last")
          .sort_values("datetime_utc").reset_index(drop=True))
    out = os.path.join(BASE, f"XAUUSD_{tf}_merged.csv")
    df.to_csv(out, index=False, date_format="%Y-%m-%d %H:%M:%S")
    merged[tf] = df
    msg = (f"XAUUSD_{tf}_merged.csv: {len(df)} rows "
           f"{df.datetime_utc.iloc[0]} -> {df.datetime_utc.iloc[-1]} "
           f"last close {df.close.iloc[-1]}")
    print(msg); log.append(msg)

# ---- 2. Kaggle M1 -> H1 / D1 ------------------------------------------------
zip_out = os.path.join(BASE, "kaggle_XAUUSD_M1_2004_2026.zip")
if os.path.exists(KAGGLE_ZIP_SRC) and not os.path.exists(zip_out):
    shutil.copy(KAGGLE_ZIP_SRC, zip_out)
print("reading Kaggle M1 (377MB csv inside zip)...")
k = pd.read_csv(zip_out, parse_dates=["Date"])
k.columns = ["datetime", "open", "high", "low", "close", "volume"]
k = k.sort_values("datetime").drop_duplicates("datetime").reset_index(drop=True)
msg = (f"Kaggle M1: {len(k)} rows {k.datetime.iloc[0]} -> {k.datetime.iloc[-1]} "
       f"first close {k.close.iloc[0]} last close {k.close.iloc[-1]}")
print(msg); log.append(msg)

def agg(df, rule, tcol="datetime"):
    g = df.set_index(tcol).resample(rule).agg(
        open=("open", "first"), high=("high", "max"), low=("low", "min"),
        close=("close", "last"), volume=("volume", "sum")).dropna(subset=["close"])
    return g.reset_index().rename(columns={tcol: "datetime_utc"})

k_h1 = agg(k, "1h")
k_d1 = agg(k, "1D")
k_h1.to_csv(os.path.join(BASE, "kaggle_XAUUSD_H1.csv"), index=False,
            date_format="%Y-%m-%d %H:%M:%S")
k_d1.to_csv(os.path.join(BASE, "kaggle_XAUUSD_D1.csv"), index=False,
            date_format="%Y-%m-%d %H:%M:%S")
for name, df in [("kaggle_XAUUSD_H1.csv", k_h1), ("kaggle_XAUUSD_D1.csv", k_d1)]:
    msg = f"{name}: {len(df)} rows {df.datetime_utc.iloc[0]} -> {df.datetime_utc.iloc[-1]}"
    print(msg); log.append(msg)

# ---- 3. ForexSB daily from merged H1 + long splice --------------------------
fx_d1 = agg(merged["H1"].rename(columns={"datetime_utc": "datetime"}), "1D")
fx_d1.to_csv(os.path.join(BASE, "forexsb_XAUUSD_D1_from_H1.csv"), index=False,
             date_format="%Y-%m-%d %H:%M:%S")
cut = k_d1.datetime_utc.max()
long_d1 = pd.concat([k_d1, fx_d1[fx_d1.datetime_utc > cut]]) \
            .sort_values("datetime_utc").reset_index(drop=True)
long_d1.to_csv(os.path.join(BASE, "XAUUSD_D1_long.csv"), index=False,
               date_format="%Y-%m-%d %H:%M:%S")
msg = (f"XAUUSD_D1_long.csv: {len(long_d1)} rows {long_d1.datetime_utc.iloc[0]} "
       f"-> {long_d1.datetime_utc.iloc[-1]} (Kaggle to {cut.date()}, then ForexSB)")
print(msg); log.append(msg)

# ---- 4. Cross-checks ---------------------------------------------------------
lines = []
m = k_d1.merge(fx_d1, on="datetime_utc", suffixes=("_kaggle", "_forexsb"))
m = m[(m.datetime_utc >= "2010-03-01") & (m.datetime_utc <= "2026-02-27")]
diff = (m.close_kaggle / m.close_forexsb - 1) * 100
lines.append(f"Daily close Kaggle(MT4) vs ForexSB(H1-agg UTC), {len(m)} days "
             f"2010-03..2026-02: median diff {diff.median():+.3f}%, "
             f"mean {diff.mean():+.3f}%, p5 {diff.quantile(.05):+.3f}%, "
             f"p95 {diff.quantile(.95):+.3f}%, max|diff| {diff.abs().max():.3f}%")
# same-day close may differ by tz; also compare Kaggle close vs ForexSB close shifted
for shift in (-1, 1):
    fx = fx_d1.copy(); fx["datetime_utc"] = fx.datetime_utc + pd.Timedelta(days=shift)
    mm = k_d1.merge(fx, on="datetime_utc", suffixes=("_k", "_f"))
    mm = mm[(mm.datetime_utc >= "2010-03-01") & (mm.datetime_utc <= "2026-02-27")]
    d = (mm.close_k / mm.close_f - 1) * 100
    lines.append(f"  (forexsb shifted {shift:+d}d: median {d.median():+.3f}%, "
                 f"mean|diff| {d.abs().mean():.3f}%)")
lines.append(f"  same-day mean|diff| {diff.abs().mean():.3f}%")
# H1 overlap sample 2020
kh = k_h1[(k_h1.datetime_utc >= "2020-01-01") & (k_h1.datetime_utc < "2021-01-01")]
fh = merged["H1"][(merged["H1"].datetime_utc >= "2020-01-01") &
                  (merged["H1"].datetime_utc < "2021-01-01")]
mh = kh.merge(fh, on="datetime_utc", suffixes=("_k", "_f"))
if len(mh):
    dh = (mh.close_k / mh.close_f - 1) * 100
    lines.append(f"H1 close Kaggle vs ForexSB 2020, {len(mh)} matched hours: "
                 f"median diff {dh.median():+.3f}%, mean|diff| {dh.abs().mean():.3f}%")
# sanity anchors
for d in ["2004-06-11", "2010-02-16", "2020-08-06", "2026-01-29", "2026-02-27"]:
    row = long_d1[long_d1.datetime_utc.dt.strftime("%Y-%m-%d") == d]
    if len(row):
        lines.append(f"anchor {d}: D1 close {row.close.iloc[0]:.2f}")
lines.append(f"last ForexSB H1 close {merged['H1'].close.iloc[-1]} at "
             f"{merged['H1'].datetime_utc.iloc[-1]} UTC")
txt = "\n".join(log + ["", "CROSS-CHECKS:"] + lines)
open(os.path.join(BASE, "crosscheck.txt"), "w").write(txt + "\n")
print("\n" + txt)
