# Phase 3 Report — 13 Dec 2026

Plain verdict pehle: **zero charges se numbers thode better hote hain, story nahi badalti. Koi naya filter/indicator/variant OOS survive nahi kiya. Paper tracker jaisa hai waisa hi sahi hai — kuch change karne ka basis nahi mila.** Demo/paper only, month-end profit ki guarantee kisi par nahi. Charges/swap/funding user ke instruction par calculate nahi kiye gaye (small accounts). Paper tracker rules/params/state touch nahi hue (read-only reference).

Verification: Track 1 cost-included rerun prior reports exact reproduce karta hai (94/94 checks, trade files row-for-row). Track 2 combined OOS reconstruction tracker file se Δ=0 match. Track 3 base re-simulation research trades exact (362/1,920/1,838). Coordinator ne headline numbers result CSVs se dobara verify kiye.

## 1. Gross (zero-cost) vs cost-included — Track 1
OOS trade expectancy cost→gross: W1 fixed_3r (108 trades) +0.463R→+0.471R; D1 atr_trail (654) +0.088→+0.111R; D1 fixed_3r (616) +0.136→+0.159R; combined pooled (762) +0.141→+0.162R. IS bhi similar chhota delta (+0.007–0.017R).
Portfolio OOS (10,000 fresh, 71 months, 0.5% risk): W1 final 12,159→12,200, pos-months 59.2%→59.2%, worst −1.87%→−1.87%, daily DD −4.7%→−4.6%. D1 atr_trail 13,185→13,992, pos 52.1%→53.5%, worst −4.40%→−4.25%. D1 fixed_3r 12,562→13,259, pos 53.5%, worst −5.12%→−5.07%. **Combined tracker pair: 12,758→13,315, pos 52.1%→53.5% (sirf 1 month), worst −3.27%→−3.21%, daily DD −10.9%→−10.0%.** Pos-months kisi cell me 1 month se zyada nahi badla; ~41–48% OOS months ab bhi non-positive. Gross upper bound hai, executable quote nahi.

### Shadow variant (weekly shorts skip jinka TP >50% drop maange) — own numbers
31 signals skipped (sab crypto). OOS 101 trades, exp +0.478R cost/+0.487R gross (main +0.463/+0.471) lekin total R kam (48.3 vs 50.0) — removed trades OOS me profitable the (avg +0.383R, timeouts se). Single portfolio OOS pos-months 62.0% vs 59.2% lekin worst month −3.60% vs −1.87%, daily DD −6.3% vs −4.7%. Combined shadow pair OOS final kam: 12,649 vs 12,758 cost (13,178 vs 13,315 gross), worst −3.86% vs −3.27%. **Verdict: clearly better nahi; shadow-log hi rakho, tracker change ka basis nahi.** Variant post-hoc design hai usi OOS sample par.

## 2. Monte Carlo / bootstrap — Track 2
100k paths, combined pair 0.5% risk. P(positive month) 52.1% OOS / 51.0% pooled; expected 6.3/12 positive months; P(majority positive in 12m) 42–45%.
Equity median: 6m ≈10,200 OOS / 10,150 pooled; 12m ≈10,410–10,460 / 10,300–10,320 (p5 ≈9,370–9,520). P(below start): 12m 20–27% OOS, 32–33% pooled; 24m 11–18% / 25–26%.
Kill-1 (3 consecutive months < −2.09%): honest range ~0.5–1.4% within 12m, 1–3% within 24m (OOS block-bootstrap 0% structural artifact hai — OOS me do adjacent below-kill months hi nahi, safety nahi). Zero-mean stress: 2.4–3.6% (12m).
**Kill-2 asal risk hai:** P(mean of first 30 closed trades < 0) = 33% even if OOS distribution exactly true ho; har close par check karo to P(cumulative mean kabhi <0) 51% by trade 60. Rules change nahi kiye — sirf report.
Trade-R bootstrap: OOS taken mean +0.126R, 95% CI [−0.017, +0.274], P(mean≤0) ≈4%; pooled CI [+0.005, +0.227]. 30 closed trades expected ~5–7 months me.
Limits: resampling unseen regime nahi bana sakta; OOS crypto/gold bull hai; pooled IS+OOS conservative planning basis hai.

## 3. Forex diagnosis + pre-registered filters — Track 3
Forex trades ka 52–57% hai lekin OOS total R me hissa ~zero/negative: W1 +4.6R of +50.9R, D1 atr_trail −15.6R of +72.5R, D1 fixed_3r −4.5R of +97.7R. Forex-only OOS portfolios (0.5%): 10,170 / 9,166 / 9,500, pos-months 49.3/36.6/42.3%. Gold+crypto-only: 12,565 / 15,260 / 16,316, pos 56–59%. Wajah beta hai, timing nahi: OOS buy-hold gold +91%, BTC +103%, ETH +128%, SOL +3,840%, forex median −4.5% (sirf USDJPY +54.6% — wahi ek pair teeno candidates me positive). Longs ~saara R dete hain, shorts ≈0/negative har jagah; forex longs bhi D1 OOS fail. Regime mix classes me almost identical — payoff regime ke andar differ karta hai. Forex decay 2021 break nahi, pre-2015-driven hai.
**4 pre-registered filters (HTF alignment, ATR percentile band, channel-width minimum, ER20≥0.30) — chaaro KILLED** fixed verdict rule par. Pattern: D1 fixed_3r OOS help (+0.09 to +0.16R) lekin W1/atr_trail hurt — candidate-specific selection noise, regime effect nahi. Koi filter tracker me mat add karo.

## 4. Platform / data — Track 4
Data refresh complete: forex/gold complete bars Fri 11 Dec 2026 tak, crypto Sat 12 Dec UTC tak. Canonical 45 series / 3,188,032 bars, 0 invariant errors; overlap 79,826/79,831 exact — 5 mismatches pre-existing partial H4 bucket the, ab fixed. XAUUSD spot only. Standalone rebuild (4,957,942 bytes), saare tests pass (scale-math, overlays, interactions 6 suites, platform spot-checks, structure 17/17). Visual QA: headless browser available nahi (chrome binary hai lekin startup policy-blocked, bypass nahi kiya) — screenshot nahi ho paya, ye limitation plain hai. DOM/CSS audit 46/46 pass (replay bar order, tap targets, mobile wrap). Pehla visual check standalone kholne par hi hoga.

## 5. Indicator iteration 2 — Track 5
- **Vol-compression Donchian: gold+crypto-beta artifact, adopt mat karo.** Compressed OOS +0.093R lekin gold = 74% of total R, ex-gold +0.026R, forex-only −0.099R, 0/5 forex symbols positive, sensitivity 9/9 me forex negative. Portfolio pos-months all-Donchian se worse (47.9% vs 54.9% OOS) — month-end objective fail.
- **Level freshness: killed, closed.** OOS DiD +5.3pp lekin CI [−3.5, +14.5]pp, IS sign opposite, sensitivity flip. No re-fishing.
- **Peak-R Giveback Guard (naya concept): dono bases par killed.** D1 atr_trail worst month sirf −4.25%→−4.04%, DD unchanged, expectancy down, IS worse. W1 par expectancy 0.471→0.267R — tail amputation, ladder/BE wala hi lesson. Smaller risk + capped target hi demonstrated worst-month levers hain.

## Caveats (sab tracks)
Selection inflation (182 configs, median OOS −0.091R) har top number par laagu; OOS 2021–26 crypto+gold bull regime, paisa zyadatar long beta; W1 OOS n=108 chhota; gross numbers upper bound; daily DD daily-close lower bound; Monte Carlo unseen regime nahi bana sakta. Kuch proven nahi — demo/paper only.

## Files
- Track reports: phase3/track1_gross/TRACK1.md, track2_montecarlo/TRACK2.md, track3_forex/TRACK3.md (+PREREGISTRATION.md), track4_platform/TRACK4.md, track5_indicators/TRACK5.md (+HYPOTHESES.md)
- Result CSVs har track dir me (portfolio/trade summaries, mc_summary, filter_verdicts, validation outputs)
- Standalone: platform/standalone.html (refreshed data, 4,957,942 bytes)
