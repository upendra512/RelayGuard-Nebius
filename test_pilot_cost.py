import unittest
from pilot_cost import PilotBudget


class PilotCostTests(unittest.TestCase):
    def test_rounds_up_and_counts_reasoning(self):
        plan = PilotBudget("0.13", "0.77", 5, 2, 3, 4)
        self.assertEqual(plan.reservation_microdollars(), 5)
        self.assertEqual(plan.check_free_credit_cap(40, verified_zero_paid_overage=True)["pilot_microdollars"], 20)

    def test_unverified_overage_and_insufficient_free_credit(self):
        plan = PilotBudget("0.1", "0.2", 100, 10, 0, 2)
        with self.assertRaises(PermissionError):
            plan.check_free_credit_cap(100000)
        with self.assertRaises(ValueError):
            plan.check_free_credit_cap(47, verified_zero_paid_overage=True)

    def test_invalid_prices_and_counts(self):
        for rate in ("NaN", "-1", "Infinity", 0.1):
            with self.subTest(rate=rate), self.assertRaises(ValueError):
                PilotBudget(rate, "1", 10, 10, 10, 1).reservation_microdollars()
        with self.assertRaises(ValueError):
            PilotBudget("1", "1", 10, 10, -1, 1).reservation_microdollars()

    def test_zero_rates_still_reserve(self):
        self.assertEqual(PilotBudget("0", "0", 1, 1, 0, 1).reservation_microdollars(), 1)

if __name__ == "__main__":
    unittest.main()
