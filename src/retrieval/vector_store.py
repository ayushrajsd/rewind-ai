from __future__ import annotations
import json
import numpy as np
import faiss
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional
from src.config import VECTOR_STORE_DIR, EMBEDDING_DIM, TOP_K, MIN_SCORE

_INDEX_FILE = VECTOR_STORE_DIR / "index.faiss"
_META_FILE = VECTOR_STORE_DIR / "metadata.json"


@dataclass
class SearchResult:
    chunk_id: str
    content: str
    metadata: dict
    score: float


class VectorStore:
    def __init__(self) -> None:
        self._chunks: List[dict] = []
        self._index: faiss.IndexFlatIP

        if _INDEX_FILE.exists() and _META_FILE.exists():
            self._index = faiss.read_index(str(_INDEX_FILE))
            with open(_META_FILE) as f:
                self._chunks = json.load(f)
        else:
            self._index = faiss.IndexFlatIP(EMBEDDING_DIM)

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    def add_chunks(self, chunks_with_embeddings: list) -> int:
        """Insert chunks that are not already present. Returns count added."""
        existing_ids = {c["chunk_id"] for c in self._chunks}
        new_items = [
            (chunk, emb)
            for chunk, emb in chunks_with_embeddings
            if chunk.chunk_id not in existing_ids
        ]
        if not new_items:
            return 0

        vecs = np.array([emb for _, emb in new_items], dtype=np.float32)
        self._index.add(vecs)

        for chunk, _ in new_items:
            self._chunks.append({
                "chunk_id": chunk.chunk_id,
                "content": chunk.content,
                "metadata": chunk.metadata,
            })

        self._persist()
        return len(new_items)

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = TOP_K,
        class_filter: Optional[str] = None,
    ) -> List[SearchResult]:
        if self._index.ntotal == 0:
            return []

        # Fetch extra candidates when filtering so we still return top_k
        fetch_k = min(top_k * 4 if class_filter else top_k, self._index.ntotal)
        q = query_embedding.reshape(1, -1).astype(np.float32)
        scores, indices = self._index.search(q, fetch_k)

        results: List[SearchResult] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or float(score) < MIN_SCORE:
                continue
            chunk = self._chunks[idx]
            if class_filter:
                cname = chunk["metadata"].get("class_name", "")
                if class_filter.lower() not in cname.lower():
                    continue
            results.append(SearchResult(
                chunk_id=chunk["chunk_id"],
                content=chunk["content"],
                metadata=chunk["metadata"],
                score=float(score),
            ))
            if len(results) >= top_k:
                break

        return results

    def list_classes(self) -> List[str]:
        seen: set = set()
        out: List[str] = []
        for c in self._chunks:
            name = c["metadata"].get("class_name")
            if name and name not in seen:
                seen.add(name)
                out.append(name)
        return out

    @property
    def total_chunks(self) -> int:
        return len(self._chunks)

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _persist(self) -> None:
        faiss.write_index(self._index, str(_INDEX_FILE))
        with open(_META_FILE, "w") as f:
            json.dump(self._chunks, f, indent=2)


# Module-level singleton
_store: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    global _store
    if _store is None:
        _store = VectorStore()
    return _store
