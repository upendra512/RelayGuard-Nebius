import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from credit_preflight import validate, private_path


class CreditPreflightTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 31, 8, tzinfo=timezone.utc)
        self.receipt = dict(source="token-factory-account-console", verified_zero_paid_overage=True,
                            promotional_only=True, remaining_microdollars=25_000_000,
                            verified_at=self.now.isoformat(),
                            expires_at=(self.now + timedelta(days=89)).isoformat())

    def test_valid(self):
        self.assertEqual(validate(self.receipt, self.now), 25_000_000)

    def test_overage_or_unknown(self):
        for key in ("verified_zero_paid_overage", "promotional_only"):
            with self.assertRaises(PermissionError):
                validate({**self.receipt, key: False}, self.now)

    def test_bounds(self):
        for balance in (True, 0, -1, 25_000_001):
            with self.assertRaises(ValueError):
                validate({**self.receipt, "remaining_microdollars": balance}, self.now)

    def test_stale_expired_future(self):
        for entries in (
            {"verified_at": (self.now - timedelta(minutes=16)).isoformat()},
            {"expires_at": self.now.isoformat()},
            {"verified_at": (self.now + timedelta(seconds=1)).isoformat()},
        ):
            with self.assertRaises(PermissionError):
                validate({**self.receipt, **entries}, self.now)

    def test_private_repo_exclusion(self):
        with self.assertRaises(ValueError):
            private_path(Path(__file__).parent / "receipt.json")

    def test_expiry_mid_pilot_stops_dispatch(self):
        from credit_preflight import checked_sender
        sent = []
        times = iter([self.now, self.now + timedelta(minutes=16)])
        dispatch = checked_sender(self.receipt, sender=sent.append, clock=lambda: next(times))
        dispatch("first")
        with self.assertRaises(PermissionError):
            dispatch("second")
        self.assertEqual(sent, ["first"])

    def test_ambiguous_attestation_never_reaches_dispatch(self):
        from credit_preflight import parse_attestation
        for text in ('{"promotional_only":false,"promotional_only":true}',
                     '{"balance":NaN}', '{"nested":{"x":1,"x":2}}'):
            with self.assertRaises(ValueError):
                parse_attestation(text)

    def test_malformed_receipt_time_or_clock(self):
        for invalid in (None, False, 1, "2026-12-01"):
            with self.assertRaises(ValueError):
                validate({**self.receipt, "verified_at": invalid}, self.now)
        with self.assertRaises(ValueError):
            validate(self.receipt, self.now.replace(tzinfo=None))

    def test_offset_aware_fifteen_minute_cutoff(self):
        india = timezone(timedelta(hours=5, minutes=30))
        verified = (self.now - timedelta(minutes=15)).astimezone(india)
        receipt = {**self.receipt, "verified_at": verified.isoformat()}
        self.assertEqual(validate(receipt, self.now), 25_000_000)
        with self.assertRaises(PermissionError):
            validate(receipt, self.now + timedelta(microseconds=1))
