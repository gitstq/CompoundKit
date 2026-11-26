"""Tests for investment return metrics."""

import unittest
from decimal import Decimal

from compoundkit import metrics as mod


class TestNPV(unittest.TestCase):
    def test_simple(self):
        self.assertAlmostEqual(float(mod.npv(0.1, [-1000, 1100])), 0, places=6)

    def test_negative(self):
        self.assertLess(float(mod.npv(0.1, [-1000, 300, 400, 500])), 0)

    def test_irregular_periods(self):
        value = mod.npv(0.1, [(0, -1000), (2, 1210)])
        self.assertAlmostEqual(float(value), 0, places=4)

    def test_invalid_rate(self):
        with self.assertRaises(ValueError):
            mod.npv(-1, [1, 2])


class TestIRR(unittest.TestCase):
    def test_known_irr(self):
        self.assertAlmostEqual(float(mod.irr([-1000, 300, 400, 500])), 0.088963, places=5)

    def test_ten_percent(self):
        self.assertAlmostEqual(float(mod.irr([-1000, 1100])), 0.10, places=5)

    def test_no_sign_change(self):
        with self.assertRaises(ValueError):
            mod.irr([100, 200, 300])

    def test_npv_at_irr_is_zero(self):
        flows = [-5000, 1500, 1500, 1500, 1500]
        rate = mod.irr(flows)
        self.assertAlmostEqual(float(mod.npv(rate, flows)), 0, places=4)


class TestXIRR(unittest.TestCase):
    def test_one_year(self):
        value = mod.xirr([("2024-01-01", -1000), ("2025-01-01", 1100)])
        self.assertAlmostEqual(float(value), 0.10, places=3)

    def test_two_years(self):
        value = mod.xirr([("2024-01-01", -1000), ("2026-01-01", 1210)])
        self.assertAlmostEqual(float(value), 0.10, places=3)

    def test_too_few_flows(self):
        with self.assertRaises(ValueError):
            mod.xirr([("2024-01-01", -1000)])


class TestCAGR(unittest.TestCase):
    def test_doubling_in_10_years(self):
        self.assertAlmostEqual(float(mod.cagr(100, 200, 10)), 0.07177, places=4)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            mod.cagr(0, 100, 5)


class TestSharpe(unittest.TestCase):
    def test_zero_variance(self):
        self.assertEqual(mod.sharpe_ratio([0.01, 0.01, 0.01]), 0)

    def test_positive(self):
        self.assertGreater(mod.sharpe_ratio([0.01, 0.03, 0.02, 0.04]), 0)

    def test_too_short(self):
        with self.assertRaises(ValueError):
            mod.sharpe_ratio([0.01])


class TestPayback(unittest.TestCase):
    def test_fractional(self):
        self.assertAlmostEqual(float(mod.payback_period([-1000, 500, 600])), 1.8333, places=3)

    def test_never(self):
        with self.assertRaises(ValueError):
            mod.payback_period([-1000, 100, 100])


if __name__ == "__main__":
    unittest.main()
