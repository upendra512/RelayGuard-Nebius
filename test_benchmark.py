import json
import unittest
from benchmark import CASES,evaluate_batch


class BenchmarkTests(unittest.TestCase):
    def test_all_correct(self):
        responses={c.case_id:json.dumps({"severity":c.expected_severity,"category":c.expected_category}) for c in CASES}
        self.assertEqual(evaluate_batch(responses)["correct"],len(CASES))

    def test_missing_counted_as_failure(self):
        report=evaluate_batch({})
        self.assertEqual(report["correct"],0)
        self.assertEqual(len(report["missing"]),len(CASES))

    def test_unknown_fixture(self):
        with self.assertRaises(ValueError):evaluate_batch({"wrong":"{}"})

    def test_wrong_and_invalid(self):
        result=evaluate_batch({"availability":'{"severity":"low","category":"availability"}',"quota":"invalid"})
        self.assertEqual(result["valid"],1)
        self.assertEqual(result["correct"],0)
