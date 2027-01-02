"""Two-model evaluation using one shared, persistent free-credit reservation ledger."""
import argparse
import json
import os
from pathlib import Path
from time import perf_counter
from live_benchmark import CASES
from evaluation import score_response
from ledger import Ledger
from pilot_cost import PilotBudget
from token_factory import send_incident, ENDPOINTS
from usage_guard import validate_usage
from pilot_report import summarize


def compare(*, models, api_key, free_credit_microdollars, confirmed, ledger_path,
            region="global", sender=send_incident):
    if confirmed is not True:
        raise PermissionError("verified free credits and zero paid overage required")
    if not isinstance(api_key,str) or not api_key.strip():
        raise ValueError("missing API key")
    if region not in ENDPOINTS or len(models)!=2 or len(set(m[0] for m in models))!=2:
        raise ValueError("two distinct models and known region required")
    budgets=[]
    for model,input_rate,output_rate,reasoning_bound in models:
        if "/" not in model or len(model)>200 or any(c.isspace() for c in model):
            raise ValueError("public catalog model id required")
        b=PilotBudget(input_rate,output_rate,1024,256,reasoning_bound,2)
        budgets.append((model,b,b.reservation_microdollars()))
    total=sum(2*cost for _,_,cost in budgets)
    if type(free_credit_microdollars) is not int or total*2>free_credit_microdollars:
        raise ValueError("combined reservations exceed half of verified free credits")
    ledger=Ledger(ledger_path,cap=total,calls=4)
    results=[]

    def report():
        status = ledger.status()
        paired = summarize(results, [m for m,_,_ in budgets], [c.case_id for c in CASES[:2]])
        usage = {"planned_calls": 4, "reserved_calls": 4 - status["calls_left"],
                 "planned_microdollars": total, "reserved_microdollars": total - status["remaining"],
                 "verified_usage_rows": sum("usage" in r and "guard" not in r for r in results),
                 "scope": "Local reservations only. Provider billing must be checked separately."}
        complete = paired["complete"] and status == {"remaining": 0, "calls_left": 0}
        return {"complete": complete, "results": results, "ledger": status,
                "reservations": usage, "paired_metrics": paired,
                "summary": [{"model": m["model"], "correct": m["correct"], "cases": m["paired_cases"]}
                            for m in paired["models"]]}

    for case in CASES[:2]:
        for model,b,cost in budgets:
            before = ledger.status()
            started=perf_counter()
            try:
                r=sender(case,model=model,api_key=api_key,ledger=ledger,reservation_id=model+":"+case.case_id,
                         worst_case_microdollars=cost,free_credit_only_confirmed=confirmed,region=region)
                expected = {"calls_left": before["calls_left"] - 1, "remaining": before["remaining"] - cost}
                if ledger.status() != expected:
                    raise ValueError("reservation mismatch")
                score=score_response(case,r["content"])
                usage=r.get("usage")
                score["usage"],usage_ok=validate_usage(usage,b)
                score["model"]=model
                score["latency_ms"]=round((perf_counter()-started)*1000)
                results.append(score)
                # Unknown or unexpectedly large usage is not safe for further inference.
                if not usage_ok:
                    score["guard"]="unverified or excessive usage; further requests stopped"
                    return report()
            except Exception as exc:
                results.append({"model":model,"case_id":case.case_id,"error_type":type(exc).__name__})
                return report()
    return report()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",action="append",nargs=4,required=True,metavar=("ID","IN_USD_PER_M","OUT_USD_PER_M","REASONING_BOUND"))
    p.add_argument("--free-credit-microdollars",type=int,required=True)
    p.add_argument("--region",choices=ENDPOINTS,default="global")
    p.add_argument("--ledger",type=Path,required=True)
    p.add_argument("--confirmed-zero-paid-overage",action="store_true",required=True)
    a=p.parse_args()
    result=compare(models=[(m,i,o,int(r)) for m,i,o,r in a.model],api_key=os.getenv("NEBIUS_API_KEY"),
                   free_credit_microdollars=a.free_credit_microdollars,confirmed=a.confirmed_zero_paid_overage,
                   ledger_path=a.ledger,region=a.region)
    print(json.dumps({"provenance":"live Token Factory request",**result},indent=2))
    return 0 if result["complete"] else 1

if __name__=="__main__":
    raise SystemExit(main())
