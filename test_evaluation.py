import unittest
from evaluation import Incident, prepare_request, score_response

CASE = Incident("synthetic-1", "Fictional checkout returns HTTP 503", "high", "availability")


class EvaluationTests(unittest.TestCase):
    def test_expected_answer(self):
        self.assertTrue(score_response(CASE, '{"severity":"high","category":"availability"}')["correct"])

    def test_wrong_answer(self):
        result = score_response(CASE, '{"severity":"low","category":"availability"}')
        self.assertTrue(result["valid"])
        self.assertFalse(result["correct"])

    def test_bad_shape(self):
        for text in ("not json", "[]", '{"severity":"high","category":"availability","extra":1}', '{"severity":[],"category":"availability"}'):
            self.assertFalse(score_response(CASE, text)["valid"])

    def test_request_omits_ground_truth(self):
        request = prepare_request(CASE, "example-model")
        self.assertNotIn("expected_severity", str(request))
        self.assertEqual(request["max_tokens"], 256)
        self.assertEqual(request["messages"][1]["content"], CASE.symptom)

    def test_cap(self):
        for size in (0, 513, True):
            with self.assertRaises(ValueError):
                prepare_request(CASE, "example-model", max_tokens=size)
