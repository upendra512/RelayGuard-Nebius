import tempfile
from pathlib import Path
import unittest
from evaluation import Incident,score_response
from live_benchmark import run
from pilot_cost import PilotBudget
from usage_guard import validate_usage

BUDGET=PilotBudget("1","1",1024,256,0,2)

class UsageTest(unittest.TestCase):
    def test_usage_consistency(self):
        for usage in (None,{"prompt_tokens":1,"completion_tokens":2,"total_tokens":2},
                      {"prompt_tokens":1,"completion_tokens":True},
                      {"prompt_tokens":1,"completion_tokens":257},
                      {"prompt_tokens":1,"completion_tokens":2,"completion_tokens_details":{"reasoning_tokens":1}}):
            self.assertFalse(validate_usage(usage,BUDGET)[1])
        self.assertTrue(validate_usage({"prompt_tokens":30,"completion_tokens":2,"total_tokens":32},BUDGET)[1])
    def test_duplicate_keys_rejected(self):
        c=Incident("fixture","Fictional UI typo","low","ui")
        self.assertFalse(score_response(c,'{"severity":"high","severity":"low","category":"ui"}')["valid"])
        self.assertFalse(score_response(c,'{"severity":"low","category":"ui\nmalformed"}')["valid"])
    def test_single_model_stops_on_unknown_usage(self):
        def sender(case,**kw):
            kw["ledger"].reserve(kw["reservation_id"],kw["worst_case_microdollars"])
            return {"content":'{"severity":"critical","category":"database"}',"usage":{"total_tokens":8}}
        with tempfile.TemporaryDirectory() as d:
            r=run(model="fixture",api_key="fixture",budget=BUDGET,free_credit_microdollars=10000,confirmed=True,
                  ledger_path=Path(d)/"ledger",sender=sender)
            self.assertFalse(r["complete"])
            self.assertEqual(len(r["cases"]),1)
            self.assertEqual(r["ledger"]["calls_left"],1)
