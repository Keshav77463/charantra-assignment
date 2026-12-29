"""Run the service and print a reproducible, deliberately limited fact score."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ask import run, read_questions


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().replace(",", "").replace("-participating", " participating"))


def contains(text: str, fact: str) -> bool:
    value = normalize(fact)
    if re.fullmatch(r"-?\d+(?:\.\d+)?", value):
        return bool(re.search(r"(?<![\w.\d-])" + re.escape(value) + r"(?!\w|\.\d)", normalize(text)))
    return bool(re.search(r"(?<!\w)" + re.escape(value) + r"(?!\w)", normalize(text)))


def evaluate(predictions: list, expected: list, source_locators: set[tuple[str, str]]) -> dict:
    actual = {p["id"]: p for p in predictions}
    results = []
    for label in expected:
        p = actual.get(label["id"], {})
        reasons = []
        if p.get("answerable") != label["answerable"]:
            reasons.append("answerability")
        if label["answerable"]:
            if not all(any(contains(p.get("answer", ""), alias) for alias in group) for group in label.get("key_facts", [])):
                reasons.append("key facts")
            citations = p.get("citations", [])
            if not citations or not all((c.get("doc"), c.get("locator")) in source_locators for c in citations):
                reasons.append("source locator")
            if label.get("expected_docs") and not set(label["expected_docs"]) & {c.get("doc") for c in citations}:
                reasons.append("expected supporting document")
            if label.get("conflict") and not re.search(r"earlier|older|previous|superseded", p.get("answer", ""), re.I):
                reasons.append("conflict acknowledgement")
        elif p.get("citations"):
            reasons.append("refusal should not cite restricted or irrelevant documents")
        results.append({"id": label["id"], "pass": not reasons, "reasons": reasons})
    passed = sum(r["pass"] for r in results)
    return {"passed": passed, "total": len(results), "accuracy": round(passed / max(1, len(results)), 4),
            "scoring_note": "Answerability, required fact strings, allowed locator existence, expected source and conflict language. This does not prove semantic entailment or test all possible leaks.",
            "results": results}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--docs", type=Path, default=ROOT / "data/deal_pack")
    parser.add_argument("--questions", type=Path, default=ROOT / "evals/questions.json")
    parser.add_argument("--expected", type=Path, default=ROOT / "evals/expected.json")
    parser.add_argument("--output", type=Path, default=ROOT / "output/evaluation.json")
    parser.add_argument("--storage", type=Path, default=ROOT / "storage")
    parser.add_argument("--backend", choices=["local", "openai", "groq"], default="local")
    args = parser.parse_args()
    predictions, stats = run(args.docs, read_questions(args.questions), args.storage, args.backend)
    # The scorer reads labels only AFTER the service has finished answering.
    from dealqa.index import DealIndex
    index = DealIndex(args.docs, args.storage).build()
    locators = {(c.metadata["document"], c.metadata["locator"]) for c in index.chunks}
    report = evaluate(predictions, json.loads(args.expected.read_text(encoding="utf8")), locators)
    report["run"] = stats
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf8")
    predictions_path = args.output.with_name(args.output.stem + "_predictions.json")
    predictions_path.write_text(json.dumps(predictions, indent=2, ensure_ascii=False), encoding="utf8")
    print(f"Accuracy: {report['passed']}/{report['total']} ({report['accuracy']:.1%})")
    for result in report["results"]:
        if not result["pass"]:
            print(result["id"] + ": " + ", ".join(result["reasons"]))
    print(f"Report: {args.output}")


if __name__ == "__main__":
    main()
