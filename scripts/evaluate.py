"""Evaluate only labelled synthetic messages; never access Gmail."""
import argparse
import json
from pathlib import Path
from time import perf_counter
from briefing.core import Source
from briefing.ollama_provider import classify
from briefing.decision import decide

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=["llama3.2:3b","qwen3.5:4b"], action="append")
    args = parser.parse_args()
    cases = json.loads((Path(__file__).resolve().parents[1]/"fixtures/evaluation_dataset.json").read_text())
    for model in args.model or ["llama3.2:3b"]:
        start = perf_counter()
        correct = tp = fp = fn = errors = 0
        for case in cases:
            source = Source(case["id"],"email",case["title"],case["body"],"2026-11-28T08:00:00+05:30","https://example.org")
            try:
                predicted = decide(source,classify(source,model))["status"]
            except (OSError,ValueError,TypeError,KeyError):
                predicted = "error"
                errors += 1
            expected = case["expected"]
            correct += predicted == expected
            tp += predicted == expected == "action_required"
            fp += predicted == "action_required" and expected != predicted
            fn += expected == "action_required" and predicted != expected
            print(f"{model} {case['id']}: expected={expected}, actual={predicted}")
        print(json.dumps({"model":model,"accuracy":correct/len(cases),"action_precision":tp/(tp+fp) if tp+fp else 0,
                          "action_recall":tp/(tp+fn) if tp+fn else 0,"errors":errors,"seconds":round(perf_counter()-start,2)}))
        if errors:
            raise SystemExit(1)
if __name__ == "__main__":
    main()
