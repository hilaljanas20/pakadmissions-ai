#!/usr/bin/env python
"""
scripts/test_rag.py
────────────────────────────────────────────────────────────────────
Quick CLI tool to test your RAG pipeline without the frontend.
Asks a question, shows retrieved chunks, and prints the LLM answer.

Usage:
    cd pakadmissions-ai/
    python scripts/test_rag.py
    python scripts/test_rag.py --question "What is NUST merit formula?"
    python scripts/test_rag.py --chunks-only    (skip LLM, just show retrieval)
    python scripts/test_rag.py --top-k 3
────────────────────────────────────────────────────────────────────
"""

import sys
import time
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

from backend.rag_pipeline import RAGSystem

DEFAULT_QUESTIONS = [
    "What is the merit formula for NUST CS?",
    "Can I get a scholarship with 75% FSc marks?",
    "What are FAST entry test requirements?",
    "How is UET aggregate calculated?",
    "What documents do I need for Ehsaas scholarship?",
]

DIVIDER = "─" * 60


def print_chunk(i: int, chunk: dict):
    score_bar = "█" * int(chunk["score"] * 20) + "░" * (20 - int(chunk["score"] * 20))
    print(f"\n  [{i}] {chunk['source']}  |  score: {chunk['score']:.3f}  {score_bar}")
    preview = chunk["text"][:300].replace("\n", " ")
    print(f"      {preview}{'…' if len(chunk['text']) > 300 else ''}")


def run(question: str, chunks_only: bool = False, top_k: int = 5):
    print(f"\n{DIVIDER}")
    print(f"  Question: {question}")
    print(DIVIDER)

    rag = RAGSystem()

    if not rag._loaded or rag.store.total_chunks == 0:
        print("\n  ⚠ No FAISS index found.")
        print("  Run: python scripts/ingest_all.py")
        return

    print(f"  Vector store: {rag.store.total_chunks} chunks")

    # Retrieval
    t0    = time.time()
    q_vec = rag.embedder.encode([question])
    chunks = rag.store.search(q_vec, k=top_k)
    ret_ms = (time.time() - t0) * 1000

    print(f"\n  Retrieval took {ret_ms:.1f} ms  |  {len(chunks)} chunks found")
    for i, c in enumerate(chunks, 1):
        print_chunk(i, c)

    if chunks_only:
        print(f"\n{DIVIDER}\n")
        return

    # Generation
    print(f"\n{DIVIDER}")
    print("  Generating answer (HF Inference API — may take 10–30s)…")
    t1 = time.time()
    answer, citations = rag.llm.generate(question, chunks)
    gen_s = time.time() - t1

    print(f"\n  Answer (generated in {gen_s:.1f}s):\n")
    for line in answer.strip().split("\n"):
        print(f"  {line}")

    print(f"\n{DIVIDER}")
    print(f"  Sources cited: {len(citations)}")
    for c in citations:
        print(f"    [{c['number']}] {c['source']}  ({round(c['score']*100)}% match)")
    print(f"{DIVIDER}\n")


def interactive():
    print("\n" + "=" * 60)
    print("  PakAdmissions AI — Interactive RAG Tester")
    print("  Type your question, or pick a number (1–5), or 'q' to quit.")
    print("=" * 60)
    print("\n  Sample questions:")
    for i, q in enumerate(DEFAULT_QUESTIONS, 1):
        print(f"  {i}. {q}")

    while True:
        try:
            raw = input("\n  > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n  Bye!")
            break

        if not raw:
            continue
        if raw.lower() in ("q", "quit", "exit"):
            print("  Bye!")
            break

        if raw.isdigit() and 1 <= int(raw) <= len(DEFAULT_QUESTIONS):
            question = DEFAULT_QUESTIONS[int(raw) - 1]
        else:
            question = raw

        run(question)


def main():
    parser = argparse.ArgumentParser(description="PakAdmissions AI — RAG CLI tester")
    parser.add_argument("--question",    "-q",  type=str, help="Question to ask")
    parser.add_argument("--chunks-only", "-c",  action="store_true", help="Skip LLM; show retrieved chunks only")
    parser.add_argument("--top-k",       "-k",  type=int, default=5, help="Number of chunks to retrieve (default: 5)")
    args = parser.parse_args()

    if args.question:
        run(args.question, chunks_only=args.chunks_only, top_k=args.top_k)
    else:
        interactive()


if __name__ == "__main__":
    main()