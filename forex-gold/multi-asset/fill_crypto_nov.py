#!/usr/bin/env python3
"""Fill Nov-2026 crypto gap: Binance monthly archive ends 2026-10, so merge
daily-archive files 2026-11-01..2026-12-01 into existing crypto CSVs and
rebuild H4/W1. Run after download_data.py."""
import os
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from download_data import CRYPTO, DATA, agg, crypto_file, save, weekly

if __name__ == "__main__":
    days = [f"2026-11-{d:02d}" for d in range(1, 31)] + ["2026-12-01"]
    for sym in CRYPTO:
        jobs = [(sym, iv, d) for iv in ["1d", "1h", "15m"] for d in days]
        with ThreadPoolExecutor(max_workers=16) as ex:
            parts = list(ex.map(crypto_file, jobs))
        by_iv = {"1d": [], "1h": [], "15m": []}
        for (s, iv, d), df in zip(jobs, parts):
            if df is not None and len(df):
                by_iv[iv].append(df)
        merged = {}
        for iv, tf in [("1d", "D1"), ("1h", "H1"), ("15m", "M15")]:
            old = pd.read_csv(os.path.join(DATA, f"{sym}_{tf}.csv"),
                              parse_dates=["datetime_utc"])
            merged[tf] = save(pd.concat([old] + by_iv[iv], ignore_index=True),
                              f"{sym}_{tf}.csv")
        save(agg(merged["H1"], "4h"), f"{sym}_H4.csv")
        save(weekly(merged["D1"]), f"{sym}_W1.csv")
    print("fill done")
