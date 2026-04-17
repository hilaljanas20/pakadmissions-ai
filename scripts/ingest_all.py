#!/usr/bin/env python
"""
scripts/ingest_all.py
────────────────────────────────────────────────────────────────────
Run this ONCE before starting the FastAPI server to build the FAISS index.
It reads every .txt / .pdf / .json file from the data/ folder, chunks them,
embeds them with sentence-transformers, and saves the FAISS index to vectorstore/.

Usage:
    cd pakadmissions-ai/         (project root)
    python scripts/ingest_all.py

    # Re-index from scratch (wipes old index):
    python scripts/ingest_all.py --reset

    # Index a custom data folder:
    python scripts/ingest_all.py --data-dir /path/to/my/docs
────────────────────────────────────────────────────────────────────
"""

import sys
import time
import argparse
from pathlib import Path

# ── Path setup so we can import from project root ───────────────────────────
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

from ingest import Ingestor


def main():
    parser = argparse.ArgumentParser(description="PakAdmissions AI — document ingestion")
    parser.add_argument(
        "--data-dir", default=str(ROOT / "data"),
        help="Folder containing .txt / .pdf / .json files (default: data/)"
    )
    parser.add_argument(
        "--reset", action="store_true",
        help="Wipe existing FAISS index before re-indexing"
    )
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    if not data_dir.exists():
        print(f"[ERROR] Data directory not found: '{data_dir}'")
        print("  Create the folder and add your .txt / .pdf / .json files, then run again.")
        sys.exit(1)

    print("=" * 58)
    print("  PakAdmissions AI — Ingestion Script")
    print("=" * 58)
    print(f"  Data dir   : {data_dir}")
    print(f"  Vector store: {ROOT / 'vectorstore'}")
    print(f"  Reset index: {args.reset}")
    print("=" * 58)

    ingestor = Ingestor()
    t0       = time.time()

    if args.reset:
        print("\n[Step 1/2] Resetting existing index…")
        total = ingestor.reset_and_reindex(data_dir)
    else:
        print("\n[Step 1/2] Loading existing index (if any)…")
        ingestor.load_existing()
        print("\n[Step 2/2] Ingesting files…")
        total = ingestor.ingest_directory(data_dir)

    elapsed = time.time() - t0

    print("\n" + "=" * 58)
    print(f"  ✅ Done in {elapsed:.1f}s")
    print(f"  📦 Chunks indexed : {total}")
    print(f"  📁 Sources        : {ingestor.stats['unique_sources']}")
    for src in ingestor.stats["sources"]:
        print(f"       · {src}")
    print("\n  Run the backend now:")
    print("  cd backend && python main.py")
    print("=" * 58)


if __name__ == "__main__":
    main()