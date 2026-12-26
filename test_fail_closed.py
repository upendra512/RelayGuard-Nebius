"""Regression tests showing a zero-budget default blocks every transport."""
import unittest
from unittest.mock import Mock
from budget import Meter, BudgetExceeded


class FailClosedTests(unittest.TestCase):
    def test_zero_budget_blocks_transport(self):
        transport = Mock()
        with self.assertRaises(BudgetExceeded):
            Meter(0, 10).run(worst_case_cost=1, transport=transport, payload={})
        transport.assert_not_called()

    def test_zero_calls_blocks_transport(self):
        transport = Mock()
        with self.assertRaises(BudgetExceeded):
            Meter(100, 0).run(worst_case_cost=1, transport=transport, payload={})
        transport.assert_not_called()
