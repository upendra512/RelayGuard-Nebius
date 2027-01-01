"""Validate a recent private operator attestation before a bounded live pilot.

Not a provider-side billing check. Never infer credit approval from enrollment.
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path

from evaluation import unique_object
from paired_live import compare
from token_factory import send_incident

MAX_GRANT = 25_000_000


def parse_attestation(text):
    def invalid_constant(_):
        raise ValueError("non-finite receipt field")
    return json.loads(text, object_pairs_hook=unique_object, parse_constant=invalid_constant)


def validate(receipt, now=None):
    if now is None:
        now = datetime.now(timezone.utc)
    if not isinstance(now, datetime) or now.utcoffset() is None:
        raise ValueError("timezone-aware clock required")
    now = now.astimezone(timezone.utc)
    if (not isinstance(receipt, dict) or receipt.get("source") != "token-factory-account-console"
            or receipt.get("verified_zero_paid_overage") is not True
            or receipt.get("promotional_only") is not True):
        raise PermissionError("confirmed free-only provider console required")
    balance = receipt.get("remaining_microdollars")
    if type(balance) is not int or not 0 < balance <= MAX_GRANT:
        raise ValueError("invalid promotional balance")
    def parse(field):
        if not isinstance(receipt.get(field), str):
            raise ValueError(f"missing or invalid {field}")
        value = datetime.fromisoformat(receipt[field])
        if value.tzinfo is None:
            raise ValueError("timezone required")
        return value.astimezone(timezone.utc)
    verified, expires = parse("verified_at"), parse("expires_at")
    if not now - timedelta(minutes=15) <= verified <= now < expires:
        raise PermissionError("stale, future or expired console verification")
    if expires - verified > timedelta(days=90):
        raise ValueError("invalid grant expiry")
    return balance


def private_path(path, *, fresh=False):
    path = Path(path).resolve()
    repo = Path(__file__).resolve().parent
    if path == repo or repo in path.parents or (fresh and path.exists()):
        raise ValueError("private path outside repository required")
    return path


def checked_sender(receipt, *, sender=send_incident, clock=lambda: datetime.now(timezone.utc)):
    """Do not issue later requests after the console check or grant expires."""
    def dispatch(*args, **kwargs):
        validate(receipt, now=clock())
        return sender(*args, **kwargs)
    return dispatch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", action="append", nargs=4, required=True)
    parser.add_argument("--region", choices=("global", "eu-south1"), default="global")
    parser.add_argument("--execute-free-only", action="store_true", required=True)
    args = parser.parse_args()
    receipt, ledger, output = private_path(args.receipt), private_path(args.ledger), private_path(args.output, fresh=True)
    if len({receipt, ledger, output}) != 3:
        parser.error("three distinct private paths required")
    attestation = parse_attestation(receipt.read_text(encoding="utf-8"))
    balance = validate(attestation)
    result = compare(models=[(m, i, o, int(r)) for m, i, o, r in args.model],
                     api_key=os.getenv("NEBIUS_API_KEY"), free_credit_microdollars=balance,
                     confirmed=True, ledger_path=ledger, region=args.region,
                     sender=checked_sender(attestation))
    with output.open("x") as f:
        json.dump({"provenance": "live Token Factory request", **result}, f, indent=2, allow_nan=False)
    return 0 if result["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
