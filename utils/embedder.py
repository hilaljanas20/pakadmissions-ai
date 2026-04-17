"""
utils/embedder.py
Wraps sentence-transformers for clean reuse across the project.
Import this wherever you need to embed text — pipeline, scripts, tests.
"""

from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"  # 80 MB, 384-dim, runs on CPU, fully free


class Embedder:
    """
    Local sentence-transformers embedder.
    - Downloads model once (~80 MB), then runs offline forever.
    - Normalises vectors to unit length for cosine similarity via dot product.
    - Thread-safe for read-only encode() calls.
    """

    _instance = None  # singleton so model loads only once per process

    def __new__(cls, model_name: str = MODEL_NAME):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init(model_name)
        return cls._instance

    def _init(self, model_name: str):
        print(f"[Embedder] Loading '{model_name}' — first run downloads ~80 MB…")
        self.model_name = model_name
        self.model      = SentenceTransformer(model_name)
        self.dim        = self.model.get_sentence_embedding_dimension()
        print(f"[Embedder] Ready. dim={self.dim}")

    # ─────────────────────────────────────────────────────────────────────────
    def encode(self, texts: List[str], batch_size: int = 64) -> np.ndarray:
        """
        Encode a list of strings → L2-normalised float32 array (N × dim).
        Normalisation lets FAISS IndexFlatIP behave like cosine similarity.
        """
        if not texts:
            return np.zeros((0, self.dim), dtype="float32")

        vecs  = self.model.encode(
            texts,
            batch_size        = batch_size,
            convert_to_numpy  = True,
            show_progress_bar = len(texts) > 100,
        )
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        vecs  = vecs / np.maximum(norms, 1e-10)
        return vecs.astype("float32")

    def encode_one(self, text: str) -> np.ndarray:
        """Convenience: encode a single string → (1, dim) array."""
        return self.encode([text])

    # ─────────────────────────────────────────────────────────────────────────
    def similarity(self, a: str, b: str) -> float:
        """
        Cosine similarity between two strings (0.0 – 1.0).
        Useful for debugging / unit tests.
        """
        va, vb = self.encode([a, b])
        return float(np.dot(va, vb))

    def top_similar(self, query: str, candidates: List[str], k: int = 5):
        """
        Pure-Python brute-force search over a small list of strings.
        Use only for debugging / small sets — FAISS is faster for production.
        Returns [(score, text), …] sorted descending.
        """
        q_vec = self.encode_one(query)[0]
        c_vecs = self.encode(candidates)
        scores = c_vecs @ q_vec
        ranked = sorted(zip(scores.tolist(), candidates), reverse=True)
        return ranked[:k]


# ── Quick smoke test (run: python -m utils.embedder) ─────────────────────────
if __name__ == "__main__":
    emb = Embedder()
    pairs = [
        ("NUST merit formula",  "How is NUST aggregate calculated?"),
        ("NUST merit formula",  "What is the weather today?"),
    ]
    for a, b in pairs:
        s = emb.similarity(a, b)
        print(f"  similarity({a!r}, {b!r}) = {s:.4f}")