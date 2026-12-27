"""Score a local JSON object containing synthetic case IDs and model responses."""
import argparse
import json
from pathlib import Path
from benchmark import evaluate_batch


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("responses",type=Path)
    args=parser.parse_args()
    try:
        data=json.loads(args.responses.read_text(encoding="utf-8"))
        if not isinstance(data,dict) or any(not isinstance(value,str) for value in data.values()):
            raise ValueError("expected object mapping synthetic case ID to response string")
        result=evaluate_batch(data)
    except (OSError,ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
