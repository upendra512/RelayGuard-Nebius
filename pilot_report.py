"""Summarize matched pilot outcomes; no inference calls, no raw prompts/responses."""
from statistics import median
import math

def summarize(results, models, cases):
    if len(set(models))!=2 or not cases or len(set(cases))!=len(cases):
        raise ValueError("two different models and distinct cases required")
    index={}
    for row in results:
        key=(row.get("model"),row.get("case_id"))
        if key in index or key[0] not in models or key[1] not in cases:
            raise ValueError("unexpected pilot row")
        index[key]=row
    complete_pairs=[c for c in cases if all((m,c) in index and
        "error_type" not in index[m,c] and "guard" not in index[m,c] for m in models)]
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
    return {"complete":len(complete_pairs)==len(cases),"paired_cases":len(complete_pairs),
            "planned_cases":len(cases),"models":summary,
            "limitation":"Small fictional-case pilot; no claims of general model superiority."}
