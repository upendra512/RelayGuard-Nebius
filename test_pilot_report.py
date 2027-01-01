import unittest
from pilot_report import summarize
from evaluation import Incident,score_response
from token_factory import send_incident
from unittest.mock import Mock
import io,json

class PilotReportTests(unittest.TestCase):
    def row(self,m,c,correct):
        return {"model":m,"case_id":c,"correct":correct,"valid":True,"latency_ms":20,
                "usage":{"prompt_tokens":5,"completion_tokens":3}}
    def test_matched_only(self):
        a,b="fixture/a","fixture/b"
        result=summarize([self.row(a,"one",True),self.row(b,"one",False),self.row(a,"two",True)],[a,b],["one","two"])
        self.assertFalse(result["complete"])
        self.assertEqual(result["paired_cases"],1)
        self.assertEqual([r["correct"] for r in result["models"]],[1,0])
    def test_duplicate_is_not_independent_evidence(self):
        row=self.row("a","one",True)
        with self.assertRaises(ValueError):summarize([row,row],["a","b"],["one"])
    def test_unknown_category_invalid(self):
        case=Incident("x","fictional", "low","ui")
        self.assertFalse(score_response(case,'{"severity":"low","category":"unknown"}')["valid"])
    def test_mismatched_or_truncated_provider_response(self):
        case=Incident("x","fictional","low","ui")
        for model,reason in [("other","stop"),("a","length")]:
            ledger=Mock(); opener=Mock()
            opener.open.return_value=io.BytesIO(json.dumps({"model":model,"choices":[{"finish_reason":reason,"message":{"content":"{}"}}]}).encode())
            with self.assertRaises(ValueError):
                send_incident(case,model="a",api_key="fake",ledger=ledger,reservation_id="x",worst_case_microdollars=1,free_credit_only_confirmed=True,opener=opener)
            ledger.reserve.assert_called_once()

    def test_paired_outcomes_and_latency_use_same_cases(self):
        rows = []
        for i, (a, b) in enumerate([(True, False), (False, True), (True, True), (False, False)]):
            rows += [dict(self.row("a", i, a), latency_ms=[1, 2, 100, 200][i]),
                     dict(self.row("b", i, b), latency_ms=[11, 12, 200, 100][i])]
        report = summarize(rows[::-1], ["a", "b"], list(range(4)))["head_to_head"]
        for field in ("first_only_correct", "second_only_correct", "both_correct", "neither_correct"):
            self.assertEqual(report[field], 1)
        self.assertEqual(report["median_second_minus_first_ms"], 10)

    def test_guarded_pair_never_counts_as_a_tie(self):
        rows = [self.row("a", "x", False), {"case_id": "x", "model": "b", "guard": "stopped"}]
        report = summarize(rows, ["a", "b"], ["x"])["head_to_head"]
        self.assertEqual(report["excluded_cases"], 1)
        self.assertEqual(report["neither_correct"], 0)
        self.assertIsNone(report["median_second_minus_first_ms"])

    def test_malformed_scores_and_token_counts_rejected(self):
        a, b = self.row("a", 1, True), self.row("b", 1, True)
        for patch in ({"valid": False}, {"correct": 1}, {"usage": {}},
                      {"usage": {**a["usage"], "completion_tokens": -1}},
                      {"usage": {**a["usage"], "total_tokens": 10}}):
            with self.assertRaises(ValueError):
                summarize([{**a, **patch}, b], ["a", "b"], [1])
        with self.assertRaises(ValueError):
            summarize([a, b], ["a", "b", "b"], [1])
