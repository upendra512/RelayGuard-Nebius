"""Opt-in bounded synthetic benchmark using the actual Token Factory transport."""
import argparse
import json
import os
from pathlib import Path
from time import perf_counter
from evaluation import Incident, score_response
from ledger import Ledger
from pilot_cost import PilotBudget
from token_factory import send_incident
from usage_guard import validate_usage

CASES = (
    Incident("database", "Fictional production system: all requests fail because the database is unavailable.", "critical", "database"),
    Incident("cosmetic", "Fictional app: a typo in a help label; all functions work.", "low", "ui"),
    Incident("network", "Fictional regional network outage: a subset of customers cannot connect.", "high", "network"),
    Incident("storage", "Fictional storage quota warning: service works, capacity will run out soon.", "medium", "storage"),
)


def run(*, model, api_key, budget, free_credit_microdollars, confirmed, ledger_path, sender=send_incident):
    if not 1 <= budget.requests <= len(CASES) or budget.max_output_tokens != 256 or budget.max_input_tokens < 1024:
        raise ValueError("one to four cases, 256 output tokens and conservative input bound required")
    allowance = budget.check_free_credit_cap(free_credit_microdollars, verified_zero_paid_overage=confirmed)
    ledger = Ledger(ledger_path, cap=allowance["pilot_microdollars"], calls=budget.requests)
    results = []
    for case in CASES[:budget.requests]:
        started = perf_counter()
        try:
            response = sender(case, model=model, api_key=api_key, ledger=ledger,
                              reservation_id=case.case_id, worst_case_microdollars=allowance["per_request_microdollars"],
                              free_credit_only_confirmed=confirmed)
            score = score_response(case, response["content"])
            usage = response.get("usage")
            score["usage"],usage_ok=validate_usage(usage,budget)
            score["elapsed_ms"] = round((perf_counter() - started)*1000)
            results.append(score)
            if not usage_ok:
                score["guard"]="unverified or excessive usage; further requests stopped"
                break
        except Exception as exc:
            results.append({"case_id": case.case_id, "error_type": type(exc).__name__})
            break  # no retry, reservation retained
    return {"model_requested":model, "cases":results, "requested":budget.requests,
            "correct":sum(r.get("correct",False) for r in results), "ledger":ledger.status(),
            "complete":len(results)==budget.requests and all("error_type" not in r and "guard" not in r for r in results)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", required=True)
    p.add_argument("--input-rate", required=True)
    p.add_argument("--output-rate", required=True)
    p.add_argument("--reasoning-bound", type=int, required=True)
    p.add_argument("--free-credit-microdollars", type=int, required=True)
    p.add_argument("--requests", type=int, default=2)
    p.add_argument("--ledger", type=Path, required=True)
    p.add_argument("--confirmed-zero-paid-overage", action="store_true", required=True)
    a = p.parse_args()
    budget = PilotBudget(a.input_rate,a.output_rate,1024,256,a.reasoning_bound,a.requests)
    result = run(model=a.model, api_key=os.environ.get("NEBIUS_API_KEY"), budget=budget,
                 free_credit_microdollars=a.free_credit_microdollars, confirmed=a.confirmed_zero_paid_overage,
                 ledger_path=a.ledger)
    print(json.dumps(result, indent=2))
    return 0 if result["complete"] else 1

if __name__=="__main__":
    raise SystemExit(main())
