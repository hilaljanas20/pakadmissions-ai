"""
utils/retriever.py
FAISS vector store — handles indexing, persistence, and retrieval.
Works alongside utils/embedder.py.
"""

import pickle
from pathlib import Path
from typing import List, Dict, Optional

import faiss
import numpy as np

DEFAULT_VS_DIR    = Path("vectorstore")
DEFAULT_INDEX_FILE = DEFAULT_VS_DIR / "faiss.index"
DEFAULT_META_FILE  = DEFAULT_VS_DIR / "metadata.pkl"
DEFAULT_TOP_K      = 5
DEFAULT_MIN_SCORE  = 0.25   # discard chunks with cosine similarity below this


class VectorStore:
    """
    FAISS IndexFlatIP (inner product = cosine on unit-normalised vectors).

    Workflow:
        vs = VectorStore(dim=384)
        loaded = vs.load()           # returns True if index exists on disk
        vs.add(chunks, source, vecs) # index new chunks
        vs.save()                    # persist to disk
        results = vs.search(q_vec)   # retrieve top-k
    """

    def __init__(
        self,
        dim:        int,
        vs_dir:     Path = DEFAULT_VS_DIR,
        min_score:  float = DEFAULT_MIN_SCORE,
    ):
        self.dim       = dim
        self.vs_dir    = Path(vs_dir)
        self.min_score = min_score
        self.index_file = self.vs_dir / "faiss.index"
        self.meta_file  = self.vs_dir / "metadata.pkl"

        self.metadata: List[Dict] = []     # [{chunk_id, source, text}, …]
        self.index    = faiss.IndexFlatIP(dim)
        self.vs_dir.mkdir(parents=True, exist_ok=True)

    # ── Persistence ───────────────────────────────────────────────────────────

    def save(self) -> None:
        """Write FAISS index + metadata to disk."""
        faiss.write_index(self.index, str(self.index_file))
        with open(self.meta_file, "wb") as f:
            pickle.dump(self.metadata, f)
        print(f"[VectorStore] Saved — {self.index.ntotal} vectors at '{self.vs_dir}'")

    def load(self) -> bool:
        """Load from disk. Returns True if successful, False if no index found."""
        if self.index_file.exists() and self.meta_file.exists():
            self.index = faiss.read_index(str(self.index_file))
            with open(self.meta_file, "rb") as f:
                self.metadata = pickle.load(f)
            print(f"[VectorStore] Loaded — {self.index.ntotal} vectors from '{self.vs_dir}'")
            return True
        print("[VectorStore] No existing index found. Starting fresh.")
        return False

    def reset(self) -> None:
        """Delete all vectors and metadata (resets to empty state)."""
        self.index    = faiss.IndexFlatIP(self.dim)
        self.metadata = []
        if self.index_file.exists(): self.index_file.unlink()
        if self.meta_file.exists():  self.meta_file.unlink()
        print("[VectorStore] Reset — index cleared.")

    # ── Indexing ──────────────────────────────────────────────────────────────

    def add(
        self,
        chunks:     List[str],
        source:     str,
        embeddings: np.ndarray,
    ) -> None:
        """
        Add pre-embedded chunks to the index.
        embeddings must be L2-normalised float32, shape (len(chunks), dim).
        """
        if len(chunks) != len(embeddings):
            raise ValueError(f"chunks ({len(chunks)}) and embeddings ({len(embeddings)}) must match")
        if embeddings.dtype != np.float32:
            embeddings = embeddings.astype("float32")

        start = len(self.metadata)
        for i, chunk in enumerate(chunks):
            self.metadata.append({
                "chunk_id": start + i,
                "source":   source,
                "text":     chunk,
            })
        self.index.add(embeddings)

    # ── Retrieval ─────────────────────────────────────────────────────────────

    def search(
        self,
        query_vec: np.ndarray,
        k:         int = DEFAULT_TOP_K,
    ) -> List[Dict]:
        """
        Retrieve top-k most similar chunks.
        Returns list of dicts: {chunk_id, source, text, score}.
        Results with score < min_score are filtered out.
        """
        if self.index.ntotal == 0:
            return []

        k = min(k, self.index.ntotal)
        scores, indices = self.index.search(query_vec.reshape(1, -1), k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            if float(score) < self.min_score:
                continue
            entry = self.metadata[idx].copy()
            entry["score"] = round(float(score), 4)
            results.append(entry)

        return results

    # ── Info ──────────────────────────────────────────────────────────────────

    @property
    def total_chunks(self) -> int:
        return self.index.ntotal

    def sources(self) -> List[str]:
        """Return unique source file names in the index."""
        return sorted(set(m["source"] for m in self.metadata))

    def stats(self) -> Dict:
        return {
            "total_chunks": self.total_chunks,
            "unique_sources": len(self.sources()),
            "sources": self.sources(),
            "dim": self.dim,
            "min_score_threshold": self.min_score,
        }


# ── Smoke test ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    from utils.embedder import Embedder

    emb = Embedder()
    vs  = VectorStore(dim=emb.dim)

    # index a few sentences
    sentences = [
        "NUST merit formula: NET 75%, FSc 15%, Matric 10%.",
        "FAST NUAT test covers Math, English, and IQ.",
        "PEEF scholarship requires Punjab domicile and 70% marks.",
    ]
    vecs = emb.encode(sentences)
    vs.add(sentences, source="test", embeddings=vecs)

    q     = "How is NUST merit calculated?"
    q_vec = emb.encode_one(q)
    hits  = vs.search(q_vec, k=2)

    print(f"\nQuery: {q!r}")
    for h in hits:
        print(f"  [{h['score']:.3f}] {h['text']}")