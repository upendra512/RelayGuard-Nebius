import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from benchmark import CASES
from ledger import Ledger
from budget import BudgetExceeded
from token_factory import send_incident


class TokenFactoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ledger=Ledger(Path(self.tmp.name)/"ledger.db",cap=10,calls=2)
        self.opener=Mock()
        self.kw={"model":"synthetic-test-model","api_key":"not-a-real-key","ledger":self.ledger,
                 "reservation_id":"one","worst_case_microdollars":5,"opener":self.opener}

    def test_fail_closed_before_network(self):
        with self.assertRaises(PermissionError):
            send_incident(CASES[0],**self.kw)
        self.opener.open.assert_not_called()
        self.assertEqual(self.ledger.status()["remaining"],10)

    def test_real_request_shape_with_injected_mock(self):
        self.opener.open.return_value=io.BytesIO(json.dumps({"model":self.kw["model"],"choices":[{"message":{"content":"{}"},"finish_reason":"stop"}],"usage":{"total_tokens":10}}).encode())
        response=send_incident(CASES[0],free_credit_only_confirmed=True,**self.kw)
        request=self.opener.open.call_args.args[0]
        self.assertEqual(request.full_url,"https://api.tokenfactory.nebius.com/v1/chat/completions")
        self.assertEqual(json.loads(request.data)["max_tokens"],256)
        self.assertEqual(response["content"],"{}")
        self.assertEqual(self.ledger.status()["remaining"],5)

    def test_ambiguous_failure_reserves_budget(self):
        self.opener.open.side_effect=TimeoutError()
        with self.assertRaises(TimeoutError):
            send_incident(CASES[0],free_credit_only_confirmed=True,**self.kw)
        self.assertEqual(self.ledger.status()["remaining"],5)
        with self.assertRaises(BudgetExceeded):
            send_incident(CASES[0],free_credit_only_confirmed=True,**self.kw)
        self.assertEqual(self.opener.open.call_count,1)

