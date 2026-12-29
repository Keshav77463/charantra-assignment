"""Small local interview demo. The required batch entry point remains ask.py."""
import argparse
from pathlib import Path

from dealqa.answers import LocalAnswerer, OpenAIAnswerer, GroqAnswerer
from dealqa.index import DealIndex
from dealqa.retrieval import Retriever

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="Ask questions interactively about the deal pack")
    parser.add_argument("--docs", type=Path, default=ROOT / "data/deal_pack")
    parser.add_argument("--storage", type=Path, default=ROOT / "storage")
    parser.add_argument("--backend", choices=["local", "openai", "groq"], default="local")
    parser.add_argument("--question", help="Answer one question and exit")
    args = parser.parse_args()
    index = DealIndex(args.docs, args.storage).build()
    retriever = Retriever(index)
    answerer = {"openai":OpenAIAnswerer, "groq":GroqAnswerer}[args.backend](retriever) if args.backend != "local" else LocalAnswerer(retriever)
    print(f"Deal Q&A | {args.backend} backend | {index.summary['indexed']} permitted documents")
    if not args.question:
        print("Enter a question. Type exit to stop.")
    while True:
        try:
            question = args.question or input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if question.lower() in {"exit", "quit"}:
            break
        if not question:
            continue
        result = answerer.answer(question)
        print("\n" + result.answer)
        for c in result.citations:
            print(f"  Source: {c['doc']} | {c['locator']}")
        if args.question:
            break


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        import sys
        if exc.__class__.__module__.startswith("openai"):
            print("Provider request failed. Check your local provider configuration and retry.", file=sys.stderr)
        else:
            print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1)
