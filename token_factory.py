"""Bounded real Nebius transport, disabled until free-credit billing is verified.

No keys in code, no retry, no redirects, no automatic execution. The ledger is
a secondary local cap, not a substitute for provider-side zero-paid-overage.
"""
import json
from urllib.request import Request, build_opener, HTTPRedirectHandler
from evaluation import API_BASE, prepare_request, unique_object
from ledger import Ledger


ENDPOINTS = {"global": API_BASE, "eu-south1": "https://api.tokenfactory.eu-south1.nebius.com/v1/"}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def send_incident(case, *, model, api_key, ledger: Ledger, reservation_id,
                  worst_case_microdollars, free_credit_only_confirmed=False,
                  opener=None, region="global"):
    if free_credit_only_confirmed is not True:
        raise PermissionError("provider-side zero-paid-overage not confirmed")
    if not isinstance(api_key,str) or not api_key.strip():
        raise ValueError("missing API credential")
    if len(case.symptom.encode("utf-8"))>4096:
        raise ValueError("input too long")
    if region not in ENDPOINTS:
        raise ValueError("unverified regional endpoint")
    payload=prepare_request(case,model,max_tokens=256)
    body=json.dumps(payload).encode("utf-8")
    req=Request(ENDPOINTS[region].rstrip("/")+"/chat/completions",data=body,
                headers={"Authorization":"Bearer "+api_key,"Content-Type":"application/json"},method="POST")
    ledger.reserve(reservation_id,worst_case_microdollars)
    client=opener if opener is not None else build_opener(NoRedirect())
    with client.open(req,timeout=30) as response:
        raw=response.read(65537)
        if len(raw)>65536:
            raise ValueError("oversize response")
    record=json.loads(raw,object_pairs_hook=unique_object)
    if record.get("model") != model:
        raise ValueError("provider model identity missing or unexpected")
    choices=record.get("choices")
    if not isinstance(choices,list) or len(choices)!=1 or choices[0].get("finish_reason")!="stop":
        raise ValueError("incomplete or ambiguous provider response")
    content=choices[0]["message"]["content"]
    if not isinstance(content,str):
        raise ValueError("non-text response")
    return {"content":content,"usage":record.get("usage"),"model":record.get("model")}

