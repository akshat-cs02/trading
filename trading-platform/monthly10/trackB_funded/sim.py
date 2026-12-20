#!/usr/bin/env python3
"""Track B funded-firm simulation. Bootstrap actual OOS trade R series.
Rules (main, per task): 1-phase target +10%, static max loss -10% of initial,
daily loss -5% of initial (closed-trade basis, 1 trade/day intraday; meta
sequential approx), min 4 trading days, no time limit (cap 2000 trades).
Sensitivity: 2-phase 10%+5%. Funded: same loss limits, monthly payout
80% of profit above initial, balance reset to initial after payout,
bust forfeits that month's profit. Risk = fixed % of INITIAL balance.
Charges excluded per user instruction. Demo/paper only."""
import os, json
import numpy as np, pandas as pd

rng = np.random.default_rng(20261213)
B = os.path.expanduser("~/workspace/trading-platform")
OUT = os.path.dirname(os.path.abspath(__file__))
N = 50_000          # MC paths per config (>=20k required)
RISKS = [0.01, 0.02, 0.03, 0.05]
FEE = 100.0         # ~FTMO $10k 2-step US$99 / EUR89 (Nov-Dec 2026 checks)
SPLIT = 0.80

# ---------- load actual OOS trade series ----------
orb = pd.read_csv(f"{B}/micro100/trackB_backtest/top5_trades.csv", parse_dates=["entry_dt"])
orb = orb[(orb.config == "or_london_m15_fix30_rr3") & (orb.scope == "COMBINED") & (orb.window == "oos")].sort_values("entry_dt")
ml = pd.read_csv(f"{B}/finsight_v2/trades_final.csv", parse_dates=["entry_time"])
ml = ml[ml.entry_time >= "2021-01-01"].sort_values("entry_time")
mlf = ml[ml.symbol != "XAUUSD"]
meta = pd.read_csv(f"{B}/phase4_github_ml/trackB_ml/trades_meta_combined_logreg_oos.csv", parse_dates=["entry_time", "exit_time"]).sort_values("entry_time")
metafg = pd.read_csv(f"{B}/micro100/trackC_meta_mc/trades_meta_fg_oos_taken.csv", parse_dates=["entry_time"]).sort_values("entry_time")
metai = pd.read_csv(f"{OUT}/meta_intraday_xgb_1perday_trades.csv", parse_dates=["entry_time"]).sort_values("entry_time")
metaih = pd.read_csv(f"{OUT}/meta_intraday_histgb_maxp_forex_trades.csv", parse_dates=["entry_time"]).sort_values("entry_time")

STRAT = {
    "ORB_London_M15_RR3": dict(R=(orb.pnl / orb.risk_usd).values, pnl100=orb.pnl.values,
                               risk100=orb.risk_usd.values, tpm=1543 / 71.2,
                               src="micro100/trackB_backtest/top5_trades.csv config=or_london_m15_fix30_rr3 COMBINED oos"),
    "ML55_ICT_M15": dict(R=ml.r_multiple.values, pnl100=ml.pnl_usd.values,
                         risk100=ml.risk_usd.values, tpm=len(ml) / 71.0,
                         src="finsight_v2/trades_final.csv OOS 2021+ (ML p>=0.55 final config, incl gold)"),
    "ML55_ICT_M15_forex": dict(R=mlf.r_multiple.values, pnl100=mlf.pnl_usd.values,
                               risk100=mlf.risk_usd.values, tpm=len(mlf) / 71.0,
                               src="finsight_v2/trades_final.csv OOS forex-only subset (re-selected variant in report: 831 trades/+0.088R; subset here 827/+0.083R)"),
    "MetaIntraday_XGB_1perday": dict(R=metai.R.values, pnl100=metai.pnl.values,
                               risk100=metai.pnl_risk_usd.values, tpm=len(metai) / 71.0,
                               src="finsight_v2 meta_oos_xgb.pkl, p>=0.399069 IS threshold, first filtered signal/day, forex+gold, same-day exit (extracted meta_intraday_xgb_1perday_trades.csv)"),
    "MetaIntraday_HistGB_maxp_forex": dict(R=metaih.R.values, pnl100=metaih.pnl.values,
                               risk100=metaih.pnl_risk_usd.values, tpm=len(metaih) / 71.0,
                               src="finsight_v2 meta_oos_histgb.pkl, max-p signal/day forex-only (same-day selection, mild hindsight), same-day exit (extracted meta_intraday_histgb_maxp_forex_trades.csv)"),
    "MetaDonchian_logreg_REFERENCE_D1W1": dict(R=meta.R.values, pnl100=None, risk100=None, tpm=len(meta) / 71.4,
                                src="phase4_github_ml/trackB_ml/trades_meta_combined_logreg_oos.csv (W1+D1, 9 symbols, overlapping positions in original)"),
    "MetaDonchian_fg_D1": dict(R=metafg.R.values, pnl100=metafg.pnl_usd.values,
                               risk100=metafg.sl_usd.values, tpm=len(metafg) / 71.0,
                               src="micro100/trackC_meta_mc/trades_meta_fg_oos_taken.csv (forex+gold D1 taken, $100/0.01 sizing)"),
}
MAIN = ["ORB_London_M15_RR3", "ML55_ICT_M15", "ML55_ICT_M15_forex",
        "MetaIntraday_XGB_1perday", "MetaIntraday_HistGB_maxp_forex"]  # headline: intraday forex+gold only
REF = ["MetaDonchian_logreg_REFERENCE_D1W1"]  # reference only, not headline

dist = []
for k, s in STRAT.items():
    R = s["R"]
    dist.append(dict(strategy=k, n=len(R), trades_per_month=round(s["tpm"], 2),
                     win_pct=round(100 * (R > 0).mean(), 1), exp_R=round(R.mean(), 4),
                     median_R=round(np.median(R), 3), sd_R=round(R.std(), 3),
                     avg_win_R=round(R[R > 0].mean(), 3), avg_loss_R=round(R[R <= 0].mean(), 3),
                     min_R=round(R.min(), 2), max_R=round(R.max(), 2),
                     risk100_median_usd=(round(float(np.median(s["risk100"])), 2) if s["risk100"] is not None else None),
                     source=s["src"]))
pd.DataFrame(dist).to_csv(f"{OUT}/distributions.csv", index=False)
print(pd.DataFrame(dist).to_string())

# ---------- challenge MC (vectorised over paths) ----------
def challenge(R, risk, phases=(0.10,), max_trades=2000, n=N):
    """Return pass/bust/timeout, trades-to-event, daily-breach share."""
    eq = np.zeros(n)               # P&L in fraction of initial
    phase = np.zeros(n, dtype=int)
    alive = np.ones(n, dtype=bool)
    outcome = np.zeros(n, dtype=int)   # 1 pass, -1 bust, 0 timeout
    t_event = np.full(n, max_trades)
    bust_daily = np.zeros(n, dtype=bool)
    days_in_phase = np.zeros(n, dtype=int)
    for t in range(1, max_trades + 1):
        if not alive.any():
            break
        r = rng.choice(R, size=n, replace=True)
        step = risk * r
        eq_new = eq + np.where(alive, step, 0.0)
        days_in_phase += alive
        daily_breach = alive & (step <= -0.05 + 1e-12)
        total_breach = alive & (eq_new <= -0.10 + 1e-12)
        bust = daily_breach | total_breach
        eq = eq_new
        # phase pass: target reached, min 4 days, not busted same trade
        tgt = np.array(phases)[np.minimum(phase, len(phases) - 1)]
        hit = alive & ~bust & (eq >= tgt - 1e-12) & (days_in_phase >= 4)
        last = hit & (phase == len(phases) - 1)
        outcome[last] = 1; t_event[last] = t; alive[last] = False
        adv = hit & ~last
        phase[adv] += 1; eq[adv] = 0.0; days_in_phase[adv] = 0
        outcome[bust] = -1; t_event[bust] = t; bust_daily[bust] = daily_breach[bust]
        alive[bust] = False
    return outcome, t_event, bust_daily

def funded(R, risk, tpm, months=36, n=N):
    """Monthly payout cycles. Returns per-path monthly payout matrix (fraction
    of initial, after split), bust month (0=survived horizon)."""
    tpm_i = max(1, int(round(tpm)))
    eq = np.zeros(n); alive = np.ones(n, dtype=bool)
    pay = np.zeros((n, months)); bust_month = np.zeros(n, dtype=int)
    for m in range(months):
        for _ in range(tpm_i):
            if not alive.any():
                break
            step = risk * rng.choice(R, size=n, replace=True)
            eq = eq + np.where(alive, step, 0.0)
            breach = alive & ((step <= -0.05 + 1e-12) | (eq <= -0.10 + 1e-12))
            bust_month[breach] = m + 1; alive[breach] = False; eq[breach] = 0.0
        profit = np.where(alive, np.maximum(eq, 0.0), 0.0)
        pay[:, m] = SPLIT * profit
        eq = np.where(alive & (eq > 0), 0.0, eq)   # withdraw profit, keep deficit
    return pay, bust_month

rows_ch, rows_fu, rows_ev = [], [], []
for name in MAIN + REF:
    R, tpm = STRAT[name]["R"], STRAT[name]["tpm"]
    for risk in RISKS:
        out, te, bd = challenge(R, risk)
        out2, te2, _ = challenge(R, risk, phases=(0.10, 0.05))
        p_pass, p_bust = (out == 1).mean(), (out == -1).mean()
        rows_ch.append(dict(strategy=name, risk_pct=risk * 100, paths=N,
            pass_pct=round(100 * p_pass, 2), bust_pct=round(100 * p_bust, 2),
            timeout_pct=round(100 * (out == 0).mean(), 2),
            pass_2phase_pct=round(100 * (out2 == 1).mean(), 2),
            bust_daily_share_pct=round(100 * bd[out == -1].mean(), 1) if (out == -1).any() else None,
            median_trades_to_pass=float(np.median(te[out == 1])) if (out == 1).any() else None,
            mean_trades_to_pass=round(float(te[out == 1].mean()), 1) if (out == 1).any() else None,
            median_months_to_pass=round(float(np.median(te[out == 1])) / tpm, 2) if (out == 1).any() else None,
            median_trades_to_bust=float(np.median(te[out == -1])) if (out == -1).any() else None,
            median_months_to_bust=round(float(np.median(te[out == -1])) / tpm, 2) if (out == -1).any() else None,
            exp_attempts_to_pass=round(1 / p_pass, 2) if p_pass > 0 else None))
        pay, bm = funded(R, risk, tpm)
        alive_m = np.array([((bm == 0) | (bm > m + 1)).mean() for m in range(36)])
        lifetime = pay.sum(axis=1)          # fraction of initial, 36mo cap
        rows_fu.append(dict(strategy=name, risk_pct=risk * 100, trades_per_month=round(tpm, 1),
            surv_1mo_pct=round(100 * alive_m[0], 1), surv_3mo_pct=round(100 * alive_m[2], 1),
            surv_6mo_pct=round(100 * alive_m[5], 1), surv_12mo_pct=round(100 * alive_m[11], 1),
            exp_payout_mo_pct_acct_yr1=round(100 * pay[:, :12].mean(), 3),
            exp_payout_mo_usd_10k_yr1=round(10000 * pay[:, :12].mean(), 0),
            median_payout_mo_usd_10k_yr1=round(10000 * np.median(pay[:, :12]), 0),
            p_payout_mo_ge10pct=round(100 * (pay[:, :12] >= 0.10).mean(), 2),
            p_payout_mo_ge15pct=round(100 * (pay[:, :12] >= 0.15).mean(), 2),
            p_any_payout_12mo_pct=round(100 * (pay[:, :12].sum(axis=1) > 0).mean(), 1),
            exp_lifetime_payout_usd_10k_36mocap=round(10000 * lifetime.mean(), 0),
            median_lifetime_payout_usd_10k=round(10000 * np.median(lifetime), 0)))
        # EV per attempt incl fee; fee refunded on first payout (2-step style) as sensitivity
        p_any = (pay.sum(axis=1) > 0).mean()
        ev = -FEE + p_pass * 10000 * lifetime.mean()
        ev_refund = ev + FEE * p_pass * p_any
        ev_500 = -500 + p_pass * 10000 * lifetime.mean()
        rows_ev.append(dict(strategy=name, risk_pct=risk * 100, fee_usd=FEE,
            pass_pct=round(100 * p_pass, 2),
            exp_lifetime_payout_if_funded_usd=round(10000 * lifetime.mean(), 0),
            ev_per_attempt_usd=round(ev, 0), ev_per_attempt_fee_refunded_usd=round(ev_refund, 0),
            ev_per_attempt_fee500_usd=round(ev_500, 0),
            exp_fees_to_first_funded_usd=round(FEE / p_pass, 0) if p_pass > 0 else None,
            breakeven_pass_pct_at_fee100=round(100 * FEE / (10000 * lifetime.mean()), 2) if lifetime.mean() > 0 else None))
        print(name, risk, rows_ch[-1]["pass_pct"], rows_fu[-1]["exp_payout_mo_usd_10k_yr1"], rows_ev[-1]["ev_per_attempt_usd"])

pd.DataFrame(rows_ch).to_csv(f"{OUT}/mc_challenge.csv", index=False)
pd.DataFrame(rows_fu).to_csv(f"{OUT}/mc_funded.csv", index=False)
pd.DataFrame(rows_ev).to_csv(f"{OUT}/ev_per_attempt.csv", index=False)

# ---------- historical rolling starts (actual order) ----------
def rolling(R, risk, phases=(0.10,)):
    res = []
    for s in range(len(R)):
        eq, ph, days, outcome, t = 0.0, 0, 0, 0, 0
        for j in range(s, len(R)):
            step = risk * R[j]; eq += step; days += 1; t += 1
            if step <= -0.05 + 1e-12 or eq <= -0.10 + 1e-12:
                outcome = -1; break
            if eq >= phases[ph] - 1e-12 and days >= 4:
                if ph == len(phases) - 1:
                    outcome = 1; break
                ph += 1; eq = 0.0; days = 0
        res.append((outcome, t))
    return np.array(res)

rows_roll = []
for name in MAIN + REF:
    R = STRAT[name]["R"]
    for risk in RISKS:
        rr = rolling(R, risk)
        resolved = rr[:, 0] != 0
        rows_roll.append(dict(strategy=name, risk_pct=risk * 100, starts=len(R),
            resolved_starts=int(resolved.sum()),
            pass_pct_of_resolved=round(100 * (rr[resolved, 0] == 1).mean(), 1),
            pass_pct_of_all_starts=round(100 * (rr[:, 0] == 1).mean(), 1),
            bust_pct_of_all_starts=round(100 * (rr[:, 0] == -1).mean(), 1),
            censored_pct=round(100 * (rr[:, 0] == 0).mean(), 1),
            median_trades_to_pass=float(np.median(rr[rr[:, 0] == 1, 1])) if (rr[:, 0] == 1).any() else None,
            median_trades_to_bust=float(np.median(rr[rr[:, 0] == -1, 1])) if (rr[:, 0] == -1).any() else None))
pd.DataFrame(rows_roll).to_csv(f"{OUT}/historical_rolling.csv", index=False)
print(pd.DataFrame(rows_roll).to_string())

# ---------- $100 / 0.01-lot frame: bootstrap actual $ PnL, same % rules on $100 ----------
def challenge_usd(pnl, scale=1.0, acct=100.0, n=N, max_trades=2000):
    eq = np.zeros(n); alive = np.ones(n, dtype=bool)
    outcome = np.zeros(n, dtype=int); te = np.full(n, max_trades)
    for t in range(1, max_trades + 1):
        if not alive.any():
            break
        step = scale * rng.choice(pnl, size=n, replace=True)
        eq = eq + np.where(alive, step, 0.0)
        bust = alive & ((step <= -0.05 * acct + 1e-9) | (eq <= -0.10 * acct + 1e-9))
        hit = alive & ~bust & (eq >= 0.10 * acct - 1e-9) & (t >= 4)
        outcome[hit] = 1; te[hit] = t; alive[hit] = False
        outcome[bust] = -1; te[bust] = t; alive[bust] = False
    return outcome, te

rows100 = []
for name in ["ORB_London_M15_RR3", "ML55_ICT_M15", "ML55_ICT_M15_forex", "MetaIntraday_XGB_1perday", "MetaIntraday_HistGB_maxp_forex", "MetaDonchian_fg_D1"]:
    s = STRAT[name]; floor = float(np.median(s["risk100"]))
    for req in RISKS:
        eff_usd = max(req * 100, floor)          # min-lot floor binds below it
        scale = eff_usd / floor                  # lot step-up approximation
        out, te = challenge_usd(s["pnl100"], scale=scale)
        rows100.append(dict(strategy=name, requested_risk_pct=req * 100,
            minlot_floor_risk_usd=round(floor, 2), effective_risk_usd=round(eff_usd, 2),
            effective_risk_pct=round(eff_usd, 2), lot_scale_vs_001=round(scale, 2),
            pass_pct=round(100 * (out == 1).mean(), 2), bust_pct=round(100 * (out == -1).mean(), 2),
            median_trades_to_pass=float(np.median(te[out == 1])) if (out == 1).any() else None,
            median_trades_to_bust=float(np.median(te[out == -1])) if (out == -1).any() else None))
pd.DataFrame(rows100).to_csv(f"{OUT}/micro100_frame.csv", index=False)
print(pd.DataFrame(rows100).to_string())

# ---------- claim math: what 10-15%/mo payout requires ----------
rows_claim = []
for name in MAIN + REF:
    s = STRAT[name]; R, tpm = s["R"], s["tpm"]
    for risk in RISKS:
        gross = tpm * risk * R.mean()
        rows_claim.append(dict(strategy=name, risk_pct=risk * 100, trades_per_month=round(tpm, 1),
            exp_R=round(R.mean(), 3), exp_gross_pct_mo=round(100 * gross, 2),
            exp_payout_pct_mo_80split=round(100 * SPLIT * gross, 2),
            exp_payout_usd_mo_10k=round(10000 * SPLIT * gross, 0)))
    for target_payout in (0.10, 0.15):
        need_gross = target_payout / SPLIT
        rows_claim.append(dict(strategy=name, risk_pct=None, trades_per_month=round(tpm, 1),
            exp_R=round(R.mean(), 3), exp_gross_pct_mo=None, exp_payout_pct_mo_80split=target_payout * 100,
            exp_payout_usd_mo_10k=target_payout * 10000,
            required_risk_pct_per_trade=round(100 * need_gross / (tpm * R.mean()), 2) if R.mean() > 0 else None,
            required_exp_R_at_1pct_risk=round(need_gross / (tpm * 0.01), 3)))
pd.DataFrame(rows_claim).to_csv(f"{OUT}/claim_math.csv", index=False)
print(pd.DataFrame(rows_claim).to_string())
print("done")
