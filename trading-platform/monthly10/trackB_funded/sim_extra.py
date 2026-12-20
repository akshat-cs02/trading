#!/usr/bin/env python3
"""Calibration: reference traders with expR shifted to 0 / -0.05 / -0.10 using
ORB R shape; 4% risk sensitivity (daily-limit cliff); funded payout median
conditional on account alive that month."""
import os, numpy as np, pandas as pd
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sim.py")).read().split("# ---------- challenge MC")[0])
# rebuild challenge/funded from sim.py definitions without rerunning main
src = open(os.path.join(OUT, "sim.py")).read()
exec(src.split("# ---------- challenge MC")[1].split("rows_ch")[0].replace("(vectorised over paths) ----------", ""))

rows = []
orbR = STRAT["ORB_London_M15_RR3"]["R"]
for label, shift in [("ORB_shape_expR_0", -orbR.mean()), ("ORB_shape_expR_-0.05", -orbR.mean() - 0.05),
                     ("ORB_shape_expR_-0.10", -orbR.mean() - 0.10)]:
    R = orbR + shift
    for risk in RISKS:
        out, te, bd = challenge(R, risk)
        pay, bm = funded(R, risk, 21.67)
        rows.append(dict(reference=label, exp_R=round(R.mean(), 3), risk_pct=risk * 100,
            pass_pct=round(100 * (out == 1).mean(), 2), bust_pct=round(100 * (out == -1).mean(), 2),
            median_trades_to_pass=float(np.median(te[out == 1])) if (out == 1).any() else None,
            exp_payout_mo_usd_10k_yr1=round(10000 * pay[:, :12].mean(), 0),
            ev_per_attempt_fee100_usd=round(-100 + (out == 1).mean() * 10000 * pay.sum(axis=1).mean(), 0)))
pd.DataFrame(rows).to_csv(f"{OUT}/reference_traders.csv", index=False)
print(pd.DataFrame(rows).to_string())

rows4 = []
for name in MAIN:
    R, tpm = STRAT[name]["R"], STRAT[name]["tpm"]
    for risk in (0.04, 0.049):
        out, te, bd = challenge(R, risk)
        pay, bm = funded(R, risk, tpm)
        rows4.append(dict(strategy=name, risk_pct=risk * 100, pass_pct=round(100 * (out == 1).mean(), 2),
            bust_pct=round(100 * (out == -1).mean(), 2),
            surv_12mo_pct=round(100 * ((bm == 0) | (bm > 12)).mean(), 1),
            exp_payout_mo_usd_10k_yr1=round(10000 * pay[:, :12].mean(), 0),
            p_payout_mo_ge10pct=round(100 * (pay[:, :12] >= 0.10).mean(), 2)))
pd.DataFrame(rows4).to_csv(f"{OUT}/risk_cliff_sensitivity.csv", index=False)
print(pd.DataFrame(rows4).to_string())

# conditional-on-alive monthly payout (yr1)
rows_c = []
for name in MAIN:
    R, tpm = STRAT[name]["R"], STRAT[name]["tpm"]
    for risk in RISKS:
        pay, bm = funded(R, risk, tpm)
        alive_mask = np.array([((bm == 0) | (bm > m + 1)) for m in range(12)]).T
        vals = pay[:, :12][alive_mask]
        rows_c.append(dict(strategy=name, risk_pct=risk * 100,
            median_payout_mo_usd_alive=round(10000 * np.median(vals), 0),
            mean_payout_mo_usd_alive=round(10000 * vals.mean(), 0),
            p_zero_payout_month_alive_pct=round(100 * (vals == 0).mean(), 1)))
pd.DataFrame(rows_c).to_csv(f"{OUT}/funded_conditional.csv", index=False)
print(pd.DataFrame(rows_c).to_string())
