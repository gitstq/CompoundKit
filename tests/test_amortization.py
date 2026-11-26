"""Tests for the loan amortisation engine."""

import unittest
from decimal import Decimal

from compoundkit import amortization as mod


class TestAnnuityPayment(unittest.TestCase):
    def test_zero_interest(self):
        self.assertEqual(mod.annuity_payment(12000, 0, 1, 12), Decimal(1000))

    def test_known_annuity(self):
        # $100k at 6% for 30 years monthly => ~$599.55
        pmt = mod.annuity_payment(100000, 0.06, 30, 12)
        self.assertAlmostEqual(float(pmt), 599.55, places=2)

    def test_invalid_term(self):
        with self.assertRaises(ValueError):
            mod.annuity_payment(1000, 0.05, 0)


class TestAmortize(unittest.TestCase):
    def test_annuity_fully_paid(self):
        result = mod.amortize(100000, 0.06, 30)
        self.assertGreater(result.periods, 0)
        self.assertLessEqual(result.periods, 360)
        self.assertEqual(result.schedule[-1].balance, Decimal("0.00"))
        self.assertGreater(result.total_interest, 0)

    def test_linear_equal_principal(self):
        result = mod.amortize(12000, 0.0, 1, method="linear")
        self.assertEqual(len(result.schedule), 12)
        for period in result.schedule:
            self.assertEqual(period.principal, Decimal("1000.00"))
        self.assertEqual(result.total_interest, 0)

    def test_extra_payment_shortens_term(self):
        base = mod.amortize(300000, 0.049, 30)
        extra = mod.amortize(300000, 0.049, 30, extra_payment=1000)
        self.assertLess(extra.periods, base.periods)
        self.assertLess(extra.total_interest, base.total_interest)

    def test_extra_window(self):
        result = mod.amortize(100000, 0.05, 10, extra_payment=500,
                              extra_start_period=1, extra_end_period=12)
        extras = [p.extra_payment for p in result.schedule]
        self.assertTrue(any(e > 0 for e in extras[:12]))
        self.assertTrue(all(e == 0 for e in extras[12:]))

    def test_balloon_payment(self):
        result = mod.amortize(100000, 0.05, 10, balloon_period=60, balloon_payment=20000)
        balloon = result.schedule[59].extra_payment
        self.assertGreaterEqual(float(balloon), 19000)

    def test_invalid_method(self):
        with self.assertRaises(ValueError):
            mod.amortize(1000, 0.05, 1, method="bad")

    def test_nonpositive_principal(self):
        with self.assertRaises(ValueError):
            mod.amortize(0, 0.05, 1)


class TestRemainingBalance(unittest.TestCase):
    def test_after_full_term(self):
        self.assertEqual(mod.remaining_balance(100000, 0.06, 30, 360), 0)

    def test_zero_rate(self):
        self.assertAlmostEqual(float(mod.remaining_balance(12000, 0, 1, 6)), 6000, places=2)

    def test_matches_schedule(self):
        schedule = mod.amortize(200000, 0.055, 20)
        expected = schedule.schedule[23].balance
        actual = mod.remaining_balance(200000, 0.055, 20, 24)
        self.assertAlmostEqual(float(actual), float(expected), places=2)


if __name__ == "__main__":
    unittest.main()
