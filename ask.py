"""Required batch interface. See PROJECT_README.md for setup and limitations."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path


def read_questions(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, list) or len(data) > 60:
        raise ValueError("Questions must be a JSON list with at most 60 items")
    ids = set()
    for item in data:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not isinstance(item.get("question"), str):
            raise ValueError("Each question needs string id and question fields")
        if item["id"] in ids or not item["question"].strip() or len(item["question"]) > 12000:
            raise ValueError("Question IDs must be unique and questions must be nonempty and under 12000 characters")
        ids.add(item["id"])
    return data


def run(docs_folder: Path, questions: list[dict], storage: Path, backend: str = "local", budget: float = .9):
    from dealqa.index import DealIndex
    from dealqa.retrieval import Retriever
    from dealqa.answers import LocalAnswerer, OpenAIAnswerer, GroqAnswerer
    started = time.perf_counter()
    index = DealIndex(docs_folder, storage).build()
    retriever = Retriever(index)
    answerer = {"openai":OpenAIAnswerer, "groq":GroqAnswerer}[backend](retriever, budget) if backend != "local" else LocalAnswerer(retriever)
    answers = []
    for item in questions:
        if time.perf_counter() - started > 1750:
            raise RuntimeError("Run is approaching the 30 minute limit")
        answer = answerer.answer(item["question"])
        answers.append(answer.output(item["id"]))
    usage = getattr(answerer, "usage", {"input_tokens": 0, "output_tokens": 0, "estimated_usd": 0.0})
    stats = {"backend": backend, "embedding": "local all-MiniLM-L6-v2 (384 dimensions)",
             "index": index.summary, "questions": len(questions),
             "elapsed_seconds": round(time.perf_counter() - started, 3),
             "usage": usage, "errors": []}
    if backend in {"openai", "groq"}:
        stats.update(model=answerer.model, input_usd_per_million=answerer.input_rate,
                     output_usd_per_million=answerer.output_rate,
                     cost_note="Estimate using configured rates, not a provider billing receipt")
    return answers, stats


def main():
    parser = argparse.ArgumentParser(description="Answer investor questions from permitted deal documents")
    parser.add_argument("docs_folder", type=Path)
    parser.add_argument("questions_json", type=Path)
    parser.add_argument("output_json", type=Path)
    parser.add_argument("--backend", choices=["local", "openai", "groq"], default="local")
    parser.add_argument("--storage", type=Path, default=Path(__file__).parent / "storage")
    parser.add_argument("--budget", type=float, default=.9)
    args = parser.parse_args()
    try:
        questions = read_questions(args.questions_json)
        docs = args.docs_folder.resolve()
        if args.output_json.resolve().is_relative_to(docs):
            raise ValueError("Write output outside the source documents folder")
        answers, stats = run(docs, questions, args.storage, args.backend, args.budget)
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output_json.with_suffix(args.output_json.suffix + ".tmp")
        temporary.write_text(json.dumps(answers, indent=2, ensure_ascii=False), encoding="utf8")
        temporary.replace(args.output_json)
        report = args.output_json.with_suffix(".run.json")
        report.write_text(json.dumps(stats, indent=2), encoding="utf8")
        print(json.dumps(stats, indent=2))
        print(f"Wrote {len(answers)} answers to {args.output_json}")
    except Exception as exc:
        # Avoid printing request objects or credentials in provider errors.
        if exc.__class__.__module__.startswith("openai"):
            print(f"ERROR: provider request failed ({type(exc).__name__}); check local configuration", file=sys.stderr)
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
