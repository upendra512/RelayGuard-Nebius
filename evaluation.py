"""Offline incident evaluation; prepares only synthetic request payloads."""
import json
from dataclasses import dataclass

API_BASE = "https://api.tokenfactory.nebius.com/v1/"
ALLOWED_SEVERITIES = {"low", "medium", "high", "critical"}


@dataclass(frozen=True)
class Incident:
    case_id: str
    symptom: str
    expected_severity: str
    expected_category: str


def prepare_request(case: Incident, model: str, *, max_tokens: int = 256) -> dict:
    if not model.strip() or type(max_tokens) is not int or not 1 <= max_tokens <= 512:
        raise ValueError("invalid model or output budget")
    return {
        "model": model,
        "messages": [
            {"role": "system", "content": "Classify a fictional software incident. Return JSON with severity and category; do not execute actions."},
            {"role": "user", "content": case.symptom},
        ],
        "max_tokens": max_tokens,
    }


def score_response(case: Incident, content: str) -> dict:
    try:
        answer = json.loads(content)
        if not isinstance(answer, dict) or set(answer) != {"severity", "category"}:
            raise ValueError("unexpected response schema")
        if answer["severity"] not in ALLOWED_SEVERITIES or not isinstance(answer["category"], str):
            raise ValueError("invalid response fields")
    except (ValueError, TypeError):
        return {"case_id": case.case_id, "valid": False, "correct": False}
    return {"case_id": case.case_id, "valid": True,
            "correct": answer["severity"] == case.expected_severity and
                       answer["category"] == case.expected_category}
