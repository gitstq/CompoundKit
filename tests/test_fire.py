"""Tests for the FIRE projection engine."""

import unittest
from decimal import Decimal

from compoundkit import fire as mod


class TestFINumber(unittest.TestCase):
    def test_four_percent_rule(self):
        self.assertEqual(mod.fi_number(60000, 0.04), Decimal("1500000.00"))

    def test_invalid_swr(self):
        with self.assertRaises(ValueError):
            mod.fi_number(60000, 0)

    def test_implied_rate(self):
        self.assertAlmostEqual(float(mod.safe_withdrawal_rate(1500000, 60000)), 0.04, places=6)


class TestProjection(unittest.TestCase):
    def test_already_fi(self):
        result = mod.project_fi(current_portfolio=2000000, annual_expense=60000)
        self.assertTrue(result.reached)
        self.assertEqual(result.years_to_fi, 0)

    def test_reaches_target(self):
        result = mod.project_fi(current_portfolio=100000, annual_savings=30000, annual_expense=60000)
        self.assertTrue(result.reached)
        self.assertGreater(result.years_to_fi, 0)
        self.assertLessEqual(result.years_to_fi, 100)

    def test_no_savings_never_reaches(self):
        result = mod.project_fi(current_portfolio=1000, annual_savings=0,
                                annual_expense=100000, annual_return=0, max_years=10)
        self.assertFalse(result.reached)

    def test_trajectory_length(self):
        result = mod.project_fi(current_portfolio=100000, annual_savings=30000, annual_expense=60000)
        self.assertEqual(len(result.trajectory), int(result.years_to_fi) + 1)

    def test_real_balance_below_nominal(self):
        result = mod.project_fi(current_portfolio=100000, annual_savings=30000,
                                annual_expense=60000, inflation_rate=0.03)
        for row in result.trajectory[1:]:
            self.assertLessEqual(float(row["real_balance"]), float(row["balance"]))


class TestCoastNumber(unittest.TestCase):
    def test_less_than_target(self):
        coast = mod.coast_number(0, annual_return=0.05, inflation_rate=0.02,
                                 years_to_retirement=20, annual_expense=60000)
        target = mod.fi_number(60000, 0.04)
        self.assertLess(coast, target)


if __name__ == "__main__":
    unittest.main()
