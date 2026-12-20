#!/usr/bin/env python3
"""Validate crypto M5/M1 sub-bars (data/{BTC,ETH,SOL}USDT_{M5,M1}.csv,
fetched by fetch_crypto_subbars.py): OHLC invariants, monotonic
timestamps, gaps/off-grid stamps, and M5->M15 / M1->M15 aggregation
exactness vs canonical M15 (primary + 2026-12-10 refresh keep-last,
via validate_data.load_canonical). Prices are never altered to force
a match; mismatches are counted and characterised, not fixed."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_data import load_canonical

TP = os.path.dirname(os.path.abspath(__file__))
SYMS = {"BTC": "BTCUSDT", "ETH": "ETHUSDT", "SOL": "SOLUSDT"}


def check_series(sym, tf, step_min):
    path = f"{TP}/data/{SYMS[sym]}_{tf}.csv"
    df = pd.read_csv(path, parse_dates=["datetime_utc"])
    o, h, l, c = df.open, df.high, df.low, df.close
    t = df.datetime_utc
    diffs_min = t.diff().dt.total_seconds() / 60
    off_grid = int(((t.dt.minute % step_min != 0) | (t.dt.second != 0)).sum())
    print(f"{sym} {tf}: {len(df)} bars {t.iloc[0]} -> {t.iloc[-1]} "
          f"({os.path.getsize(path)} bytes)")
    print(f"  nan_ohlc={int(df[['open','high','low','close']].isna().any(axis=1).sum())} "
          f"nonpositive={int(((df[['open','high','low','close']] <= 0).any(axis=1)).sum())} "
          f"high<max(o,c)={int((h < np.maximum(o, c) - 1e-12).sum())} "
          f"low>min(o,c)={int((l > np.minimum(o, c) + 1e-12).sum())} "
          f"high<low={int((h < l).sum())} flat={int((h == l).sum())}")
    print(f"  dup_ts={int(t.duplicated().sum())} "
          f"non_monotonic={int((diffs_min <= 0).sum())} "
          f"gaps>1.5x{step_min}m={int((diffs_min > 1.5 * step_min).sum())} "
          f"max_gap_min={diffs_min.max():.0f} off_grid_ts={off_grid}")
    if off_grid:
        og = t[(t.dt.minute % step_min != 0) | (t.dt.second != 0)]
        print(f"  off-grid range: {og.iloc[0]} -> {og.iloc[-1]}")
    big = df.loc[diffs_min > 60, "datetime_utc"]
    if len(big):
        prev = t.shift(1)[diffs_min > 60]
        for a, b in list(zip(prev, big))[:10]:
            print(f"  gap>60m: {a} -> {b} ({(b - a).total_seconds() / 60:.0f}m)")
    return df


def agg_exactness(sym, sub, tf, step_min):
    """Aggregate sub-bars into canonical M15 buckets [T, T+15m)."""
    canon, _, _ = load_canonical(sym, "M15")
    sub = sub.copy()
    # Replay bucket definition: sub-bars in [T, T+15m) for canonical bar T
    # (matters for the off-grid Feb-2018 outage-recovery M15 bars).
    ct = canon.datetime_utc.values.astype("datetime64[s]").astype(np.int64)
    ts = sub.datetime_utc.values.astype("datetime64[s]").astype(np.int64)
    idx = np.searchsorted(ct, ts, side="right") - 1
    valid = (idx >= 0) & (ts < ct[np.maximum(idx, 0)] + 900)
    sub["bucket_idx"] = np.where(valid, idx, -1)
    orphan = int((~valid).sum())
    g = sub[valid].groupby("bucket_idx").agg(
        n=("close", "size"), o=("open", "first"), h=("high", "max"),
        l=("low", "min"), c=("close", "last"), v=("volume", "sum"),
        first_ts=("datetime_utc", "first"), last_ts=("datetime_utc", "last"))
    g.index = canon.datetime_utc.iloc[g.index].values
    full_n = 15 // step_min
    m = canon.set_index("datetime_utc").join(g, how="left", rsuffix="_agg")
    in_range = m[(m.index >= sub.datetime_utc.iloc[0].floor("15min")) &
                 (m.index <= sub.datetime_utc.iloc[-1])]
    complete = in_range[in_range.n == full_n]
    # on-grid complete: first sub at bucket start, last at bucket end-step
    on_grid = complete[(complete.first_ts == complete.index) &
                       (complete.last_ts == complete.index +
                        pd.Timedelta(minutes=15 - step_min))]
    def exact(df):
        return ((df.o == df.open) & (df.h == df.high) &
                (df.l == df.low) & (df.c == df.close))
    ex = exact(on_grid)
    print(f"{sym} {tf}->M15: canonical M15 in sub-bar range={len(in_range)} "
          f"complete({full_n} subs)={len(complete)} on-grid complete={len(on_grid)} "
          f"exact OHLC={int(ex.sum())} ({100 * ex.mean():.4f}%) "
          f"mismatch={int((~ex).sum())}")
    partial = in_range[in_range.n.notna() & (in_range.n < full_n)]
    none = in_range[in_range.n.isna()]
    over = in_range[in_range.n > full_n]
    print(f"  partial buckets (1..{full_n - 1} subs)={len(partial)} "
          f"no-sub buckets={len(none)} overfull(>{full_n})={len(over)} "
          f"orphan sub-bars (in no canonical bucket)={orphan}")
    if len(partial):
        print(f"  partial n distribution: {partial.n.value_counts().sort_index().to_dict()} "
              f"range {partial.index[0]} -> {partial.index[-1]}")
    if len(none):
        print(f"  no-sub range: {none.index[0]} -> {none.index[-1]}")
    bad = on_grid[~ex]
    if len(bad):
        rel = ((bad[["o", "h", "l", "c"]].values -
                bad[["open", "high", "low", "close"]].values) /
               bad[["open", "high", "low", "close"]].values)
        print(f"  mismatch max |rel diff|={np.abs(rel).max():.3e} "
              f"by year: {bad.index.year.value_counts().sort_index().to_dict()}")
        for ts, r in list(bad.iterrows())[:5]:
            print(f"    {ts} agg={[r.o, r.h, r.l, r.c]} canon={[r.open, r.high, r.low, r.close]}")
    # refresh seam era (canonical M15 from 2026-12-02 is refresh file)
    seam = on_grid[on_grid.index >= "2026-12-02"]
    if len(seam):
        print(f"  refresh-seam era >=2026-12-02: {len(seam)} on-grid complete, "
              f"exact={int(exact(seam).sum())}")
    vol_rel = ((on_grid.v - on_grid.volume).abs() /
               on_grid.volume.replace(0, np.nan))
    print(f"  volume sum vs canonical: exact={int((on_grid.v == on_grid.volume).sum())}"
          f"/{len(on_grid)} rel>1e-6={int((vol_rel > 1e-6).sum())} "
          f"max rel diff={vol_rel.max():.3e} (rest = float epsilon)")


def main():
    for sym in SYMS:
        m5 = check_series(sym, "M5", 5)
        agg_exactness(sym, m5, "M5", 5)
        m1 = check_series(sym, "M1", 1)
        agg_exactness(sym, m1, "M1", 1)


if __name__ == "__main__":
    main()
