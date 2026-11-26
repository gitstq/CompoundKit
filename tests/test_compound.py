"""Tests for compound interest and DCA simulation."""

import unittest
from decimal import Decimal

from compoundkit import compound as mod


class TestFV(unittest.TestCase):
    def test_lump_sum_zero_rate(self):
        self.assertEqual(mod.fv_lump_sum(1000, 0, 10), Decimal(1000))

    def test_lump_sum_known(self):
        # 1000 at 7% for 10 years annually ~= 1967.15
        self.assertAlmostEqual(float(mod.fv_lump_sum(1000, 0.07, 10, 1)), 1967.15, places=2)

    def test_annuity_ordinary(self):
        # 100/yr at 5% for 10 years ~= 1257.79
        self.assertAlmostEqual(float(mod.fv_annuity(100, 0.05, 10, 1)), 1257.79, places=2)

    def test_annuity_due_higher(self):
        ordinary = mod.fv_annuity(100, 0.05, 10, 1, due=False)
        due = mod.fv_annuity(100, 0.05, 10, 1, due=True)
        self.assertGreater(due, ordinary)

    def test_annuity_zero_rate(self):
        self.assertEqual(mod.fv_annuity(100, 0, 5, 1), Decimal(500))

    def test_invalid_frequency(self):
        with self.assertRaises(ValueError):
            mod.fv_lump_sum(1000, 0.05, 5, 0)


class TestRealValue(unittest.TestCase):
    def test_inflation_discount(self):
        self.assertAlmostEqual(float(mod.real_value(121, 0.1, 2)), 100, places=2)


class TestDCA(unittest.TestCase):
    def test_zero_return_total_contributed(self):
        result = mod.simulate_dca(initial=1000, monthly_contribution=100, annual_rate=0, years=2)
        self.assertEqual(result.final_balance, Decimal("3400.00"))
        self.assertEqual(result.total_growth, 0)

    def test_growth_positive(self):
        result = mod.simulate_dca(monthly_contribution=1000, annual_rate=0.07, years=10)
        self.assertGreater(result.final_balance, result.total_contributed)
        self.assertGreater(result.total_growth, 0)

    def test_inflation_reduces_real(self):
        no_infl = mod.simulate_dca(monthly_contribution=500, years=5, inflation_rate=0)
        with_infl = mod.simulate_dca(monthly_contribution=500, years=5, inflation_rate=0.03)
        self.assertEqual(no_infl.final_balance, with_infl.final_balance)
        self.assertLess(with_infl.final_real_balance, with_infl.final_balance)

    def test_fee_reduces_balance(self):
        a = mod.simulate_dca(monthly_contribution=1000, years=3, fee_rate=0)
        b = mod.simulate_dca(monthly_contribution=1000, years=3, fee_rate=0.01)
        self.assertGreater(a.final_balance, b.final_balance)

    def test_yearly_snapshots(self):
        result = mod.simulate_dca(monthly_contribution=100, years=3)
        self.assertEqual(len(result.points), 3)
        self.assertEqual([p.year for p in result.points], [1, 2, 3])

    def test_invalid_years(self):
        with self.assertRaises(ValueError):
            mod.simulate_dca(years=0)


if __name__ == "__main__":
    unittest.main()
