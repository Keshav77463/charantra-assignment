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
from evals.metrics import answerability_metrics, document_retrieval_metrics, ratio


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().replace(",", "").replace("-participating", " participating"))


def contains(text: str, fact: str) -> bool:
    value = normalize(fact)
    if re.fullmatch(r"-?\d+(?:\.\d+)?", value):
        return bool(re.search(r"(?<![\w.\d-])" + re.escape(value) + r"(?!\w|\.\d)", normalize(text)))
    return bool(re.search(r"(?<!\w)" + re.escape(value) + r"(?!\w)", normalize(text)))


def evaluate(predictions: list, expected: list, source_locators: set[tuple[str, str]],
             retrieved_documents: dict | None = None, retrieval_k: int = 5) -> dict:
    actual = {p["id"]: p for p in predictions}
    if len(actual) != len(predictions) or len({e["id"] for e in expected}) != len(expected):
        raise ValueError("Prediction and expected IDs must each be unique")
    results = []
    fact_hits = fact_total = citation_total = valid_citations = 0
    answered = answered_with_valid_citations = reference_cases = reference_hits = 0
    for label in expected:
        p = actual.get(label["id"], {})
        reasons = []
        citations = p.get("citations", [])
        citations = citations if isinstance(citations, list) else []
        pairs = list(dict.fromkeys((c.get("doc"), c.get("locator")) if isinstance(c, dict) else (None, None) for c in citations))
        valid = [pair for pair in pairs if pair in source_locators]
        citation_total += len(pairs)
        valid_citations += len(valid)
        if p.get("answerable") is True:
            answered += 1
            answered_with_valid_citations += bool(valid)
        if p.get("answerable") != label["answerable"]:
            reasons.append("answerability")
        if label["answerable"]:
            groups = label.get("key_facts", [])
            matched = [any(contains(p.get("answer", ""), alias) for alias in group) for group in groups]
            fact_total += len(groups)
            fact_hits += sum(matched) if p.get("answerable") is True else 0
            if not all(matched):
                reasons.append("key facts")
            if not pairs or len(valid) != len(pairs):
                reasons.append("source locator")
            if label.get("expected_docs"):
                reference_cases += 1
                supported = bool(set(label["expected_docs"]) & {doc for doc, _ in valid}) and p.get("answerable") is True
                reference_hits += supported
                if not supported:
                    reasons.append("expected supporting document")
            if label.get("conflict") and not re.search(r"earlier|older|previous|superseded", p.get("answer", ""), re.I):
                reasons.append("conflict acknowledgement")
        elif citations:
            reasons.append("refusal should not cite restricted or irrelevant documents")
        if label["id"] not in actual:
            reasons.append("missing prediction")
        elif type(p.get("answerable")) is not bool:
            reasons.append("invalid answerability decision")
        results.append({"id": label["id"], "pass": not reasons, "reasons": reasons})
    passed = sum(r["pass"] for r in results)
    pass_rate = ratio(passed, len(results))
    return {"passed": passed, "total": len(results), "accuracy":pass_rate,
            "strict_check_pass_rate":pass_rate,
            "scoring_note": "Answerability, required fact strings, allowed locator existence, expected source and conflict language. This does not prove semantic entailment or test all possible leaks.",
            "metrics":{
                "answerability":answerability_metrics(actual, expected),
                "required_fact_recall":{"value":ratio(fact_hits, fact_total), "matched_groups":fact_hits, "total_groups":fact_total,
                    "note":"Micro recall of required fact-string groups on expected-answerable questions; additional unsupported claims are not measured."},
                "citation_locator_validity":{"value":ratio(valid_citations, citation_total), "valid":valid_citations, "total":citation_total,
                    "note":"References exist in the permitted index; this does not establish claim support."},
                "citation_coverage":{"value":ratio(answered_with_valid_citations, answered), "answered_with_valid_citation":answered_with_valid_citations, "answered_questions":answered},
                "cited_reference_document_hit_rate":{"value":ratio(reference_hits, reference_cases), "hits":reference_hits, "annotated_questions":reference_cases},
                "retrieval":document_retrieval_metrics(expected, retrieved_documents, retrieval_k)},
            "results": results}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--docs", type=Path, default=ROOT / "data/deal_pack")
    parser.add_argument("--questions", type=Path, default=ROOT / "evals/questions.json")
    parser.add_argument("--expected", type=Path, default=ROOT / "evals/expected.json")
    parser.add_argument("--output", type=Path, default=ROOT / "output/evaluation.json")
    parser.add_argument("--storage", type=Path, default=ROOT / "storage")
    parser.add_argument("--backend", choices=["local", "openai", "groq"], default="local")
    parser.add_argument("--retrieval-k", type=int, default=5, help="Number of distinct retrieved documents to score")
    args = parser.parse_args()
    if args.retrieval_k < 1:
        parser.error("--retrieval-k must be positive")
    predictions, stats = run(args.docs, read_questions(args.questions), args.storage, args.backend)
    # The scorer reads labels only AFTER the service has finished answering.
    from dealqa.index import DealIndex
    from dealqa.retrieval import Retriever
    index = DealIndex(args.docs, args.storage).build()
    locators = {(c.metadata["document"], c.metadata["locator"]) for c in index.chunks}
    expected = json.loads(args.expected.read_text(encoding="utf8"))
    retriever = Retriever(index)
    # Separate retrieval-component evaluation, after all answers are generated.
    # Expected labels never enter the production answer-generation call.
    questions = {q["id"]:q["question"] for q in read_questions(args.questions)}
    retrieved = {label["id"]:[e.chunk.metadata["document"] for e in retriever.retrieve(questions[label["id"]])]
                 for label in expected if label["answerable"] and label.get("expected_docs") and label["id"] in questions}
    report = evaluate(predictions, expected, locators, retrieved, args.retrieval_k)
    report["metrics"]["retrieval"]["measurement"] = "Separate retrieval pass over up to 16 chunks, deduplicated into document ranks; not a trace of the generation context."
    report["run"] = stats
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf8")
    predictions_path = args.output.with_name(args.output.stem + "_predictions.json")
    predictions_path.write_text(json.dumps(predictions, indent=2, ensure_ascii=False), encoding="utf8")
    percent = lambda value: f"{value:.1%}" if value is not None else "N/A"
    print(f"Strict checks: {report['passed']}/{report['total']} ({percent(report['strict_check_pass_rate'])})")
    a = report["metrics"]["answerability"]
    print(f"Answerability precision: {percent(a['precision'])}; recall: {percent(a['recall'])}; F1: {percent(a['f1'])}")
    print(f"Answerability confusion matrix: {a['confusion_matrix']}")
    print(f"Required-fact recall: {percent(report['metrics']['required_fact_recall']['value'])}")
    print(f"Citation locator validity: {percent(report['metrics']['citation_locator_validity']['value'])}")
    r = report["metrics"]["retrieval"]
    print(f"Document Hit@{r['k']}: {percent(r['hit_rate_at_k'])}; MRR@{r['k']}: {r['mrr_at_k']}; annotated questions: {r['evaluated_questions']}")
    for result in report["results"]:
        if not result["pass"]:
            print(result["id"] + ": " + ", ".join(result["reasons"]))
    print(f"Report: {args.output}")


if __name__ == "__main__":
    main()
