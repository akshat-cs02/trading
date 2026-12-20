"""Unit tests: hand-computed indicator values, synthetic structure cases,
and replay-safety (truncation invariance) on real canonical data.
Run: cd structure && python3 -m pytest tests/ -q   (or unittest discover)
"""
import os
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from indicators import (sma, ema, atr, rsi, macd, bollinger, donchian,
                        session_vwap, relative_volume)
from structure_detect import (find_swings, sr_levels, trendlines,
                              structure_events, fair_value_gaps, order_blocks)
from data_loader import load_canonical


def df_from(closes, highs=None, lows=None, opens=None):
    c = np.array(closes, float)
    h = np.array(highs, float) if highs is not None else c + 0.1
    l = np.array(lows, float) if lows is not None else c - 0.1
    o = np.array(opens, float) if opens is not None else c.copy()
    return pd.DataFrame(dict(
        datetime_utc=pd.date_range("2020-01-01", periods=len(c), freq="D"),
        open=o, high=h, low=l, close=c, volume=np.ones(len(c))))


class TestIndicatorsHandComputed(unittest.TestCase):
    def test_sma_ema(self):
        x = [1, 2, 3, 4, 5]
        np.testing.assert_allclose(sma(x, 3)[2:], [2, 3, 4])
        # EMA3: seed SMA(1,2,3)=2 at idx2, k=0.5 -> 4*.5+2*.5=3, 5*.5+3*.5=4
        e = ema(x, 3)
        self.assertTrue(np.isnan(e[1]))
        np.testing.assert_allclose(e[2:], [2, 3, 4])

    def test_atr(self):
        h = [10, 11, 10.5, 12]; l = [9, 9.5, 9, 10]; c = [9.5, 10.5, 10, 11]
        # TR1=max(1.5,1.5,0)=1.5 TR2=max(1.5,0,1.5)=1.5 seed(n=2)=1.5@idx2
        # TR3=max(2,2,0)=2 -> ATR=(1.5+2)/2=1.75
        a = atr(h, l, c, 2)
        self.assertTrue(np.isnan(a[1]))
        np.testing.assert_allclose(a[2:], [1.5, 1.75])

    def test_rsi(self):
        # diffs +1,-1,+1,-1, n=2: seed ag=al=.5 ->50; ag=.75,al=.25 ->75;
        # ag=.375, al=.625 -> 100-100/1.6=37.5
        np.testing.assert_allclose(rsi([10, 11, 10, 11, 10], 2)[2:],
                                   [50, 75, 37.5])
        self.assertEqual(rsi(list(range(20)), 14)[-1], 100.0)

    def test_macd(self):
        line, sig, hist = macd([1, 2, 3, 4, 5, 6], 2, 3, 2)
        # EMA2 from idx1: 1.5,2.5,3.5,4.5,5.5 ; EMA3 from idx2: 2,3,4,5
        np.testing.assert_allclose(line[2:], [0.5, 0.5, 0.5, 0.5])
        np.testing.assert_allclose(sig[3:], [0.5, 0.5, 0.5])
        np.testing.assert_allclose(hist[3:], [0, 0, 0])

    def test_bollinger(self):
        mid, up, lo = bollinger([2, 4, 6], 2, 2.0)
        # window [2,4]: mid3 pop-sd1 -> [1,5]; [4,6]: mid5 sd1 -> [3,7]
        np.testing.assert_allclose([mid[1], up[1], lo[1]], [3, 5, 1])
        np.testing.assert_allclose([mid[2], up[2], lo[2]], [5, 7, 3])

    def test_donchian_prior(self):
        up, lo = donchian([1, 3, 2, 5], [0, 1, 0.5, 2], 2)
        # prior-2: idx2 max(1,3)=3 min(0,1)=0; idx3 max(3,2)=3 min(1,.5)=.5
        np.testing.assert_allclose(up[2:], [3, 3])
        np.testing.assert_allclose(lo[2:], [0, 0.5])

    def test_session_vwap(self):
        t = pd.to_datetime(["2020-01-01 10:00", "2020-01-01 11:00",
                            "2020-01-02 10:00"])
        # tp = 10, 12 with v 1,3 -> 10, (10+36)/4=11.5 ; reset -> 20
        v = session_vwap(t, [10, 12, 20], [10, 12, 20], [10, 12, 20],
                         [1, 3, 5])
        np.testing.assert_allclose(v, [10, 11.5, 20])

    def test_relative_volume(self):
        # prior-2 mean at idx2 = (10+20)/2=15 -> 30/15=2
        np.testing.assert_allclose(relative_volume([10, 20, 30], 2)[2], 2.0)


class TestStructureSynthetic(unittest.TestCase):
    def test_swing_confirmation_lag(self):
        df = df_from([10, 11, 12, 11, 10, 11, 12])
        sw = find_swings(df, k=2)
        hi = [s for s in sw if s["kind"] == "high"]
        lo = [s for s in sw if s["kind"] == "low"]
        self.assertEqual([(s["idx"], s["confirm_idx"]) for s in hi], [(2, 4)])
        self.assertEqual([(s["idx"], s["confirm_idx"]) for s in lo], [(4, 6)])
        # truncated at bar 3: high pivot exists in hindsight but unconfirmed
        self.assertEqual(find_swings(df.iloc[:4], k=2), [])

    def test_bos_then_choch(self):
        df = df_from([10, 11, 12, 11, 10, 11, 12.5, 11.5, 10.5, 9.5])
        events, sweeps = structure_events(df, k=2)
        self.assertEqual([(e["idx"], e["type"]) for e in events],
                         [(6, "BOS_up"), (9, "CHoCH_down")])

    def test_liquidity_sweep_no_bos(self):
        closes = [10, 11, 12, 11, 10, 11, 11.5]
        highs = [c + 0.1 for c in closes]; highs[6] = 12.3  # wick > 12.1
        df = df_from(closes, highs=highs)
        events, sweeps = structure_events(df, k=2)
        self.assertEqual(events, [])
        self.assertEqual([(s["idx"], s["type"]) for s in sweeps],
                         [(6, "sweep_high")])
        self.assertAlmostEqual(sweeps[0]["depth"], 0.2)

    def test_fvg_and_order_block(self):
        # 15 warm-up bars range [9.5,10.5] close 10 (ATR~1), then:
        warm = 15
        closes = [10.0] * warm + [9.8, 11.5, 12.0]
        opens = [10.0] * warm + [10.4, 10.0, 11.6]
        highs = [10.5] * warm + [10.5, 11.6, 12.1]
        lows = [9.5] * warm + [9.7, 9.9, 11.0]
        df = df_from(closes, highs, lows, opens)
        fvgs = fair_value_gaps(df)
        # bar warm+2 low 11.0 > bar warm high 10.5 -> bullish gap [10.5,11]
        bull = [f for f in fvgs if f["idx"] == warm + 2]
        self.assertEqual(len(bull), 1)
        self.assertEqual((bull[0]["zone_low"], bull[0]["zone_high"]),
                         (10.5, 11.0))
        obs = order_blocks(df)
        # bearish candle warm (o10.4 c9.8), displacement warm+1 close 11.5
        # > high 10.5, 11.5-9.7=1.8 >= 1.5*ATR(~1)
        self.assertTrue(any(ob["idx"] == warm and ob["kind"] == "bullish"
                            and ob["knowable_idx"] == warm + 1 for ob in obs))

    def test_trendline_rising_support(self):
        closes = []
        for i in range(45):
            base = 10 + 0.05 * i
            wave = (i % 10) * 0.2 if i % 10 < 5 else (10 - i % 10) * 0.2
            closes.append(base + wave)
        df = df_from(closes)
        lines = trendlines(df, asof=44, k=2)
        sup = [t for t in lines if t["side"] == "support"
               and t["touches"] >= 3 and abs(t["slope_per_bar"] - 0.05) < 0.01]
        self.assertTrue(sup, f"no rising support trendline in {lines}")

    def test_sr_levels_knowable(self):
        # oscillate between ~10 and ~20 several times
        closes = [15, 12, 10, 12, 15, 18, 20, 18, 15, 12, 10, 12, 15, 18,
                  20, 18, 15, 12, 10, 12, 15]
        df = df_from(closes)
        levels = sr_levels(df, asof=20, k=2, lookback=100, tol_atr=0.25)
        near10 = [z for z in levels if abs(z["level"] - 9.9) < 1.0]
        near20 = [z for z in levels if abs(z["level"] - 20.1) < 1.0]
        self.assertTrue(near10 and near10[0]["touches"] >= 2)
        self.assertTrue(near20 and near20[0]["touches"] >= 2)


class TestReplaySafetyRealData(unittest.TestCase):
    """Truncation invariance: objects knowable by T from the full series
    must equal objects detected on bars[:T+1] alone."""

    @classmethod
    def setUpClass(cls):
        cls.df = load_canonical("EURUSD", "D1").iloc[-800:].reset_index(drop=True)
        cls.T = 600

    def test_swings_events_fvg_ob_truncation(self):
        df, T = self.df, self.T
        trunc = df.iloc[:T + 1]
        self.assertEqual([s for s in find_swings(df) if s["confirm_idx"] <= T],
                         find_swings(trunc))
        ev_f, sw_f = structure_events(df)
        ev_t, sw_t = structure_events(trunc)
        self.assertEqual([e for e in ev_f if e["knowable_idx"] <= T], ev_t)
        self.assertEqual([s for s in sw_f if s["knowable_idx"] <= T], sw_t)
        self.assertEqual(
            [f for f in fair_value_gaps(df) if f["knowable_idx"] <= T],
            fair_value_gaps(trunc))
        self.assertEqual(
            [o for o in order_blocks(df) if o["knowable_idx"] <= T],
            order_blocks(trunc))

    def test_sr_trendline_asof(self):
        df, T = self.df, self.T
        self.assertEqual(sr_levels(df, T), sr_levels(df.iloc[:T + 1], T))
        self.assertEqual(trendlines(df, T), trendlines(df.iloc[:T + 1], T))

    def test_indicator_causality(self):
        df, T = self.df, self.T
        c = df.close.values; h = df.high.values; l = df.low.values
        for full, trunc in [(ema(c, 21), ema(c[:T + 1], 21)),
                            (atr(h, l, c), atr(h[:T + 1], l[:T + 1], c[:T + 1])),
                            (rsi(c), rsi(c[:T + 1]))]:
            np.testing.assert_allclose(full[:T + 1], trunc, equal_nan=True)


if __name__ == "__main__":
    unittest.main()
