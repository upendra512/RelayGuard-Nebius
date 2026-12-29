import tempfile
import unittest
from pathlib import Path
from live_benchmark import run
from pilot_cost import PilotBudget


class PilotTest(unittest.TestCase):
    def test_unconfirmed_no_dispatch(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(PermissionError):
                run(model="fixture",api_key="fixture",budget=PilotBudget("1","1",1024,256,0,2),
                    free_credit_microdollars=10000,confirmed=False,ledger_path=Path(d)/"ledger",sender=lambda *a,**kw: self.fail())

    def test_reservation_and_failure_stop(self):
        calls=[]
        def sender(case, **kw):
            kw["ledger"].reserve(kw["reservation_id"],kw["worst_case_microdollars"])
            calls.append(case.case_id)
            raise RuntimeError("sensitive details")
        with tempfile.TemporaryDirectory() as d:
            r=run(model="fixture",api_key="fixture",budget=PilotBudget("1","1",1024,256,0,2),
                  free_credit_microdollars=10000,confirmed=True,ledger_path=Path(d)/"ledger",sender=sender)
            self.assertEqual(calls,["database"])
            self.assertFalse(r["complete"])
            self.assertEqual(r["ledger"]["calls_left"],1)
            self.assertEqual(r["cases"][0]["error_type"],"RuntimeError")
