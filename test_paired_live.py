import tempfile
import unittest
from pathlib import Path
from paired_live import compare

MODELS=[("fixture/a","1","1",0),("fixture/b","1","1",0)]

class PairTest(unittest.TestCase):
    def test_four_matched_calls_one_budget(self):
        calls=[]
        def sender(case,**kw):
            kw["ledger"].reserve(kw["reservation_id"],kw["worst_case_microdollars"])
            calls.append((case.case_id,kw["model"]))
            return {"content":'{"severity":"critical","category":"database"}',"usage":{"prompt_tokens":50,"completion_tokens":15}}
        with tempfile.TemporaryDirectory() as d:
            r=compare(models=MODELS,api_key="fixture",free_credit_microdollars=20000,confirmed=True,ledger_path=Path(d)/"ledger",sender=sender)
            self.assertTrue(r["complete"])
            self.assertEqual(len(calls),4)
            self.assertEqual(r["ledger"],{"remaining":0,"calls_left":0})
            self.assertEqual(calls[0][0],calls[1][0])
    def test_gate_and_unknown_usage(self):
        def sender(case,**kw):
            kw["ledger"].reserve(kw["reservation_id"],kw["worst_case_microdollars"])
            return {"content":"{}"}
        with tempfile.TemporaryDirectory() as d:
            args=dict(models=MODELS,api_key="fixture",free_credit_microdollars=20000,ledger_path=Path(d)/"ledger",sender=sender)
            with self.assertRaises(PermissionError):
                compare(**args,confirmed=False)
            r=compare(**args,confirmed=True)
            self.assertFalse(r["complete"])
            self.assertEqual(len(r["results"]),1)
            self.assertEqual(r["ledger"]["calls_left"],3)
