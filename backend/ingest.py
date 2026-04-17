"""
backend/ingest.py
Used by main.py and by scripts/ingest_all.py.
Orchestrates: load → chunk → embed → store in FAISS.
"""

import sys
import os
from pathlib import Path

# Allow running from both backend/ and project root
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from utils.chunker  import load_file, load_directory
from utils.embedder import Embedder
from utils.retriever import VectorStore

VS_DIR   = ROOT / "vectorstore"
DATA_DIR = ROOT / "data"


class Ingestor:
    """
    Thin orchestrator that wires chunker → embedder → vector store.
    Re-uses the same Embedder singleton so the model loads only once.
    """

    def __init__(self, vs_dir: Path = VS_DIR):
        self.embedder = Embedder()
        self.store    = VectorStore(dim=self.embedder.dim, vs_dir=vs_dir)

    def load_existing(self) -> bool:
        """Load a pre-built FAISS index from disk. Returns True if found."""
        return self.store.load()

    # ── Index a single file ───────────────────────────────────────────────────

    def ingest_file(self, filepath: str | Path) -> int:
        """
        Chunk, embed, and index one file.
        Returns number of chunks added.
        """
        chunks, source = load_file(str(filepath))
        if not chunks:
            print(f"[Ingestor] '{source}' produced 0 chunks — skipping.")
            return 0

        embeddings = self.embedder.encode(chunks)
        self.store.add(chunks, source, embeddings)
        self.store.save()
        print(f"[Ingestor] '{source}' → {len(chunks)} chunks indexed. Total: {self.store.total_chunks}")
        return len(chunks)

    # ── Index an entire directory ─────────────────────────────────────────────

    def ingest_directory(self, data_dir: str | Path = DATA_DIR) -> int:
        """
        Ingest every .txt / .pdf / .json in data_dir.
        Returns total chunks added.
        """
        total   = 0
        entries = load_directory(str(data_dir))

        if not entries:
            print(f"[Ingestor] No supported files found in '{data_dir}'")
            return 0

        for chunks, source in entries:
            if not chunks:
                continue
            embeddings = self.embedder.encode(chunks)
            self.store.add(chunks, source, embeddings)
            total += len(chunks)
            print(f"[Ingestor] '{source}' → {len(chunks)} chunks")

        self.store.save()
        print(f"\n[Ingestor] Done. Total chunks: {self.store.total_chunks}")
        return total

    # ── Reset ────────────────────────────────────────────────────────────────

    def reset_and_reindex(self, data_dir: str | Path = DATA_DIR) -> int:
        """Wipe the index and rebuild from scratch."""
        print("[Ingestor] Resetting index…")
        self.store.reset()
        return self.ingest_directory(data_dir)

    # ── Info ─────────────────────────────────────────────────────────────────

    @property
    def stats(self):
        return self.store.stats()

    @property
    def total_chunks(self) -> int:
        return self.store.total_chunks