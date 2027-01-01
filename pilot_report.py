"""Summarize matched pilot outcomes; no inference calls, no raw prompts/responses."""
from statistics import median
import math

def summarize(results, models, cases):
    if len(models)!=2 or len(set(models))!=2 or not cases or len(set(cases))!=len(cases):
        raise ValueError("two different models and distinct cases required")
    index={}
    for row in results:
        key=(row.get("model"),row.get("case_id"))
        if key in index or key[0] not in models or key[1] not in cases:
            raise ValueError("unexpected pilot row")
        index[key]=row
    complete_pairs=[c for c in cases if all((m,c) in index and
        "error_type" not in index[m,c] and "guard" not in index[m,c] for m in models)]
    # Compare the same incidents on both sides. Keep guarded or incomplete pairs out.
    outcomes = {"first_only_correct": 0, "second_only_correct": 0,
                "both_correct": 0, "neither_correct": 0}
    labels = {(True, False): "first_only_correct", (False, True): "second_only_correct",
              (True, True): "both_correct", (False, False): "neither_correct"}
    for case in complete_pairs:
        pair = [index[m, case] for m in models]
        for row in pair:
            if (type(row.get("correct")) is not bool or type(row.get("valid")) is not bool
                    or (row["correct"] and not row["valid"])):
                raise ValueError("contradictory or missing score")
            usage = row.get("usage")
            if not isinstance(usage, dict) or any(type(usage.get(k)) is not int or usage[k] < 0
                                                  for k in ("prompt_tokens", "completion_tokens")):
                raise ValueError("invalid token usage")
            if "total_tokens" in usage and (type(usage["total_tokens"]) is not int or
                    usage["total_tokens"] != usage["prompt_tokens"] + usage["completion_tokens"]):
                raise ValueError("inconsistent token total")
        outcomes[labels[tuple(row["correct"] for row in pair)]] += 1
    summary=[]
    for model in models:
        rows=[index[model,c] for c in complete_pairs]
        times=[r.get("latency_ms") for r in rows]
        if any(type(t) not in (int,float) or not math.isfinite(t) or t<0 for t in times):
            raise ValueError("invalid measured latency")
        summary.append({"model":model,"paired_cases":len(rows),
            "correct":sum(r.get("correct") is True for r in rows),
            "valid":sum(r.get("valid") is True for r in rows),
            "median_latency_ms":median(times) if times else None,
            "prompt_tokens":sum(r["usage"]["prompt_tokens"] for r in rows),
            "completion_tokens":sum(r["usage"]["completion_tokens"] for r in rows)})
    latency_deltas = [index[models[1], c]["latency_ms"] - index[models[0], c]["latency_ms"]
                      for c in complete_pairs]
    paired = {"first": models[0], "second": models[1], **outcomes,
              "excluded_cases": len(cases) - len(complete_pairs),
              "median_second_minus_first_ms": median(latency_deltas) if latency_deltas else None}
    return {"head_to_head": paired, "complete":len(complete_pairs)==len(cases),"paired_cases":len(complete_pairs),
            "planned_cases":len(cases),"models":summary,
            "limitation":"Small fictional-case pilot; no claims of general model superiority."}
