"""Explicitly scoped evaluation metrics; no LLM judging or label generation."""
from __future__ import annotations


def ratio(numerator: float, denominator: int):
    return round(numerator / denominator, 4) if denominator else None


def answerability_metrics(predictions: dict, expected: list) -> dict:
    counts = {"tp":0, "fp":0, "fn":0, "tn":0}
    missing, invalid = [], []
    for label in expected:
        question_id = label["id"]
        if question_id not in predictions:
            missing.append(question_id)
            continue
        decision = predictions[question_id].get("answerable")
        if type(decision) is not bool:
            invalid.append(question_id)
            continue
        key = ("tp" if decision else "fn") if label["answerable"] else ("fp" if decision else "tn")
        counts[key] += 1
    tp, fp, fn, tn = (counts[k] for k in ["tp","fp","fn","tn"])
    total = tp + fp + fn + tn
    return {"positive_class":"answerable", "confusion_matrix":counts,
            "precision":ratio(tp, tp + fp), "recall":ratio(tp, tp + fn),
            "f1":ratio(2 * tp, 2 * tp + fp + fn),
            "decision_accuracy":ratio(tp + tn, total),
            "unanswerable_rejection_rate":ratio(tn, tn + fp),
            "evaluated_questions":total, "total_questions":len(expected),
            "prediction_coverage":ratio(total, len(expected)),
            "missing_prediction_ids":missing, "invalid_prediction_ids":invalid,
            "note":"Measures whether the system chooses to answer, not whether an answered claim is correct. Missing/invalid decisions are excluded here and fail strict checks."}


def document_retrieval_metrics(expected: list, retrieved_documents: dict | None, k: int = 5) -> dict:
    if k < 1:
        raise ValueError("Retrieval k must be positive")
    eligible = [label for label in expected if label["answerable"] and label.get("expected_docs")]
    rows, missing = [], []
    for label in eligible:
        if retrieved_documents is None or label["id"] not in retrieved_documents:
            missing.append(label["id"])
            continue
        # Source annotations identify documents, not relevant passages. Count a
        # document once so repeated chunks cannot inflate ranking metrics.
        documents = list(dict.fromkeys(retrieved_documents[label["id"]]))[:k]
        references = set(label["expected_docs"])
        hits = references.intersection(documents)
        rank = next((i for i, doc in enumerate(documents, 1) if doc in references), None)
        rows.append({"id":label["id"], "retrieved_documents":documents,
            "listed_source_hits":len(hits), "first_listed_source_rank":rank,
            "hit":int(bool(hits)), "reciprocal_rank":1 / rank if rank else 0,
            "listed_source_precision":len(hits) / len(documents) if documents else 0,
            "listed_source_recall":len(hits) / len(references)})
    count = len(rows)
    return {"k":k, "level":"unique documents", "eligible_questions":len(eligible),
        "evaluated_questions":count, "missing_trace_ids":missing,
        "hit_rate_at_k":ratio(sum(r["hit"] for r in rows), count),
        "mrr_at_k":ratio(sum(r["reciprocal_rank"] for r in rows), count),
        "listed_source_precision_at_k":ratio(sum(r["listed_source_precision"] for r in rows), count),
        "listed_source_recall_at_k":ratio(sum(r["listed_source_recall"] for r in rows), count),
        "note":"Document-level agreement with non-exhaustive expected_docs lists. Listed-source precision/recall are annotation-overlap proxies; unlisted documents may still be relevant. This is not chunk-level relevance or answer correctness.",
        "results":rows}
