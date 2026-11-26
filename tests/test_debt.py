"""Tests for the debt payoff strategy engine."""

import unittest

from compoundkit import debt as mod
from compoundkit.models import Debt


DEBTS = [
    Debt("card", 5000, 0.18, 100),
    Debt("loan", 15000, 0.06, 200),
]


class TestPayoff(unittest.TestCase):
    def test_avalanche_reaches_zero(self):
        result = mod.simulate_payoff(DEBTS, 1000, "avalanche")
        self.assertTrue(result.reached)
        self.assertEqual(len(result.payoff_order), 2)

    def test_snowball_reaches_zero(self):
        result = mod.simulate_payoff(DEBTS, 1000, "snowball")
        self.assertTrue(result.reached)

    def test_avalanche_less_interest_when_rates_differ(self):
        # High-rate small balance vs low-rate large balance: avalanche wins.
        debts = [
            Debt("high", 10000, 0.24, 200),
            Debt("low", 10000, 0.03, 200),
        ]
        a = mod.simulate_payoff(debts, 1500, "avalanche")
        s = mod.simulate_payoff(debts, 1500, "snowball")
        self.assertLessEqual(float(a.total_interest), float(s.total_interest))

    def test_snowball_order_low_balance_first(self):
        debts = [
            Debt("big", 20000, 0.05, 300),
            Debt("small", 2000, 0.10, 50),
        ]
        result = mod.simulate_payoff(debts, 1500, "snowball")
        self.assertEqual(result.payoff_order[0], "small")

    def test_invalid_strategy(self):
        with self.assertRaises(ValueError):
            mod.simulate_payoff(DEBTS, 1000, "bad")

    def test_budget_below_minimums(self):
        with self.assertRaises(ValueError):
            mod.simulate_payoff(DEBTS, 250)

    def test_dict_input(self):
        result = mod.simulate_payoff(
            [{"name": "x", "balance": 1000, "annual_rate": 0.1, "minimum_payment": 50}],
            500,
        )
        self.assertTrue(result.reached)

    def test_reached_timeline_last_zero(self):
        result = mod.simulate_payoff(DEBTS, 1000)
        self.assertEqual(float(result.timeline[-1]["remaining"]), 0.0)


class TestCompare(unittest.TestCase):
    def test_both_keys(self):
        result = mod.compare_strategies(DEBTS, 1000)
        self.assertIn("avalanche", result)
        self.assertIn("snowball", result)


if __name__ == "__main__":
    unittest.main()
