import unittest
from budget import Meter,BudgetExceeded
class Tests(unittest.TestCase):
    def test_call(self):
        m=Meter(100,2); self.assertEqual(m.run(worst_case_cost=60,transport=lambda x:x+1,payload=2),3);self.assertEqual((m.remaining,m.calls_left),(40,1))
    def test_fail_closed(self):
        m=Meter(10,1)
        with self.assertRaises(BudgetExceeded): m.run(worst_case_cost=11,transport=lambda _:self.fail("called"),payload=None)
        self.assertEqual(m.remaining,10)
    def test_failed_call_reserved(self):
        def fail(_):raise OSError()
        m=Meter(100,2)
        with self.assertRaises(OSError):m.run(worst_case_cost=50,transport=fail,payload=None)
        self.assertEqual((m.remaining,m.calls_left),(50,1))
    def test_call_cap(self):
        with self.assertRaises(BudgetExceeded):Meter(100,0).run(worst_case_cost=1,transport=lambda _:self.fail("called"),payload=None)
    def test_invalid(self):
        for v in (0,-1,True,1.2):
            with self.assertRaises(ValueError):Meter(100,1).run(worst_case_cost=v,transport=lambda _:None,payload=None)
    def test_invalid_cap(self):
        with self.assertRaises(ValueError):Meter(-1,1)
if __name__=="__main__":unittest.main()
