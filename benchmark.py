"""Offline synthetic incident benchmark. Never calls a hosted model."""
from evaluation import Incident, score_response


CASES = (
    Incident("availability","Fictional production checkout fails for all customers with HTTP 503","critical","availability"),
    Incident("latency","Fictional noncritical reporting dashboard is slow for some internal users","medium","latency"),
    Incident("quota","Fictional staging-only API request reaches its test quota","low","quota"),
    Incident("data","Fictional production import corrupts some customer records; imports paused","high","data_integrity"),
)


def evaluate_batch(responses: dict[str,str]) -> dict:
    expected={case.case_id for case in CASES}
    if set(responses)-expected:
        raise ValueError("unknown synthetic case ID")
    rows=[score_response(case,responses.get(case.case_id,"")) for case in CASES]
    return {"source":"synthetic_offline_evaluation","total":len(rows),
            "valid":sum(r["valid"] for r in rows),"correct":sum(r["correct"] for r in rows),
            "missing":sorted(expected-set(responses)),"results":rows}
