import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from ledger import Ledger
from budget import BudgetExceeded


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"ledger.sqlite"

    def test_reopen_preserves_reservations(self):
        Ledger(self.path,cap=10,calls=2).reserve("x",6)
        other=Ledger(self.path,cap=10,calls=2)
        self.assertEqual(other.status(),{"remaining":4,"calls_left":1})
        with self.assertRaises(BudgetExceeded): other.reserve("y",5)

    def test_duplicate_id(self):
        ledger=Ledger(self.path,cap=10,calls=3)
        ledger.reserve("x",1)
        with self.assertRaises(BudgetExceeded): ledger.reserve("x",1)

    def test_zero_cap(self):
        ledger=Ledger(self.path,cap=0,calls=10)
        with self.assertRaises(BudgetExceeded): ledger.reserve("x",1)

    def test_concurrent_limit(self):
        ledger=Ledger(self.path,cap=5,calls=5)
        def attempt(i):
            try: ledger.reserve(str(i),1);return True
            except BudgetExceeded:return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(attempt,range(20))),5)
        self.assertEqual(ledger.status(),{"remaining":0,"calls_left":0})

    def test_cap_cannot_change(self):
        Ledger(self.path,cap=10,calls=2)
        with self.assertRaises(ValueError): Ledger(self.path,cap=20,calls=2)
