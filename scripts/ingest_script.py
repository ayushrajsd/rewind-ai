#!/usr/bin/env python3
"""CLI: ingest a class script file into the RAG vector store.

Usage:
    python scripts/ingest_script.py path/to/class4_script.txt
    python scripts/ingest_script.py path/to/class4_script.txt --source "Class 4"
"""
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.parser import parse_script_file
from src.ingestion.embedder import embed_texts
from src.retrieval.vector_store import get_vector_store


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ingest a class script into the Rewind AI vector store."
    )
    parser.add_argument("file", help="Path to the class script (.txt)")
    parser.add_argument("--source", default=None, help="Optional label override")
    args = parser.parse_args()

    file_path = Path(args.file)
    if not file_path.exists():
        print(f"Error: file not found — {file_path}")
        sys.exit(1)

    print(f"Parsing '{file_path.name}'...")
    chunks = parse_script_file(file_path)
    if not chunks:
        print("No chunks extracted. Verify the script has numbered subsections (e.g. '1.1 Title').")
        sys.exit(1)

    class_name = chunks[0].metadata["class_name"]
    print(f"Class: {class_name}")
    print(f"Chunks found: {len(chunks)}")

    print("Generating embeddings...")
    embeddings = embed_texts([c.content for c in chunks])

    print("Saving to vector store...")
    store = get_vector_store()
    added = store.add_chunks(list(zip(chunks, embeddings)))

    skipped = len(chunks) - added
    print(f"Done. Added {added} chunk(s). Skipped {skipped} duplicate(s).")
    print(f"Total in store: {store.total_chunks} chunk(s) across {len(store.list_classes())} class(es).")


if __name__ == "__main__":
    main()
