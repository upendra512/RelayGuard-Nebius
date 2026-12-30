"""Conservative usage validation shared by all live pilots."""
KEYS=("prompt_tokens","completion_tokens","total_tokens")


def validate_usage(usage,budget):
    if not isinstance(usage,dict):
        return {},False
    clean={k:usage[k] for k in KEYS if k in usage and type(usage[k]) is int and usage[k]>=0}
    if not {"prompt_tokens","completion_tokens"}<=clean.keys():
        return clean,False
    a,b=clean["prompt_tokens"],clean["completion_tokens"]
    if a>budget.max_input_tokens or b>budget.max_output_tokens+budget.max_reasoning_tokens:
        return clean,False
    if "total_tokens" in usage and ("total_tokens" not in clean or clean["total_tokens"]!=a+b):
        return clean,False
    details=usage.get("completion_tokens_details")
    if details is not None:
        if not isinstance(details,dict):return clean,False
        if "reasoning_tokens" in details:
            r=details["reasoning_tokens"]
            if type(r) is not int or not 0<=r<=budget.max_reasoning_tokens or r>b:
                return clean,False
    return clean,True
