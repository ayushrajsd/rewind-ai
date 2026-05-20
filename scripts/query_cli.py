#!/usr/bin/env python3
"""CLI: ask questions and get answers grounded in class scripts.

Usage:
    # Interactive mode
    python scripts/query_cli.py

    # Single question
    python scripts/query_cli.py "Explain position relative in CSS"

    # Filter to a specific class
    python scripts/query_cli.py "What is position sticky?" --class "Class 4"
"""
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.embedder import embed_query
from src.retrieval.vector_store import get_vector_store
from src.generation.generator import generate_answer


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask questions about class content.")
    parser.add_argument("question", nargs="?", help="Question to ask (omit for interactive mode)")
    parser.add_argument("--class", dest="class_filter", default=None, help="Filter by class name")
    parser.add_argument("--top-k", type=int, default=5, help="Chunks to retrieve (default: 5)")
    args = parser.parse_args()

    store = get_vector_store()
    if store.total_chunks == 0:
        print("No scripts ingested yet.")
        print("Run: python scripts/ingest_script.py path/to/script.txt")
        sys.exit(1)

    classes = store.list_classes()
    if args.question:
        _ask(args.question, args.class_filter, args.top_k)
    else:
        print("Rewind AI — Class Revision System")
        print(f"Loaded {store.total_chunks} chunk(s) from {len(classes)} class(es):")
        for c in classes:
            print(f"  • {c}")
        print("\nType your question and press Enter (Ctrl+C to exit).\n")
        try:
            while True:
                try:
                    question = input("Question: ").strip()
                except EOFError:
                    break
                if not question:
                    continue
                _ask(question, args.class_filter, args.top_k)
                print()
        except KeyboardInterrupt:
            print("\nBye!")


def _ask(question: str, class_filter: str | None, top_k: int) -> None:
    print("\nSearching class scripts...", flush=True)
    q_emb = embed_query(question)
    store = get_vector_store()
    results = store.search(q_emb, top_k=top_k, class_filter=class_filter)

    if not results:
        print("No relevant content found. Try rephrasing or check that the script is ingested.\n")
        return

    print(f"Found {len(results)} relevant excerpt(s). Generating answer...\n", flush=True)
    response = generate_answer(query=question, retrieved_chunks=results, class_name=class_filter)

    print("─" * 64)
    print(response["answer"])
    print("─" * 64)

    print("\nSources:")
    for s in response["sources"]:
        section_label = f"{s['section']}: {s['section_title']}" if s.get("section") else "—"
        print(f"  [{s['class_name']}] {section_label}  (score: {s['relevance_score']:.2f})")

    usage = response.get("usage", {})
    if usage:
        cache_hits = usage.get("cache_read_input_tokens", 0)
        cache_note = f"  cache hits: {cache_hits}" if cache_hits else ""
        print(f"\n  tokens: {usage.get('input_tokens', '?')} in / {usage.get('output_tokens', '?')} out{cache_note}")


if __name__ == "__main__":
    main()
