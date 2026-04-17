"""
utils/chunker.py
Handles all document loading and text chunking for the RAG pipeline.
Supports: .txt  .pdf  .json
"""

import json
from pathlib import Path
from typing import List, Tuple

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader, TextLoader

# ── Defaults (override in config/settings.py if needed) ─────────────────────
DEFAULT_CHUNK_SIZE    = 500
DEFAULT_CHUNK_OVERLAP = 60

# Separators try largest breaks first so chunks land on natural boundaries
SEPARATORS = ["\n\n", "\n", "۔", ".", "!", "?", ";", " ", ""]


def make_splitter(
    chunk_size:    int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> RecursiveCharacterTextSplitter:
    """Return a configured LangChain text splitter."""
    return RecursiveCharacterTextSplitter(
        chunk_size        = chunk_size,
        chunk_overlap     = chunk_overlap,
        length_function   = len,
        separators        = SEPARATORS,
    )


# ── Loaders ──────────────────────────────────────────────────────────────────

def load_txt(filepath: str, splitter: RecursiveCharacterTextSplitter) -> List[str]:
    """Load a plain-text file and split into chunks."""
    docs   = TextLoader(filepath, encoding="utf-8").load()
    chunks = splitter.split_documents(docs)
    return [c.page_content.strip() for c in chunks if c.page_content.strip()]


def load_pdf(filepath: str, splitter: RecursiveCharacterTextSplitter) -> List[str]:
    """Load a PDF (page-by-page) and split into chunks."""
    docs   = PyPDFLoader(filepath).load()
    chunks = splitter.split_documents(docs)
    return [c.page_content.strip() for c in chunks if c.page_content.strip()]


def load_json(filepath: str, splitter: RecursiveCharacterTextSplitter) -> List[str]:
    """
    Load a JSON file.
    Supports:
      - list of dicts  → each dict becomes a text block
      - flat dict      → each key:value becomes a text block
    """
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    raw_texts: List[str] = []
    if isinstance(data, list):
        for item in data:
            raw_texts.append(json.dumps(item, ensure_ascii=False, indent=2))
    elif isinstance(data, dict):
        for key, val in data.items():
            raw_texts.append(f"{key}:\n{json.dumps(val, ensure_ascii=False, indent=2)}")
    else:
        raw_texts.append(str(data))

    docs   = splitter.create_documents(raw_texts)
    return [d.page_content.strip() for d in docs if d.page_content.strip()]


# ── Public API ───────────────────────────────────────────────────────────────

def load_file(
    filepath:      str,
    chunk_size:    int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> Tuple[List[str], str]:
    """
    Load any supported file and return (chunks, source_name).
    Raises ValueError for unsupported extensions.
    """
    p       = Path(filepath)
    ext     = p.suffix.lower()
    splitter = make_splitter(chunk_size, chunk_overlap)

    if   ext == ".txt":  chunks = load_txt(str(p), splitter)
    elif ext == ".pdf":  chunks = load_pdf(str(p), splitter)
    elif ext == ".json": chunks = load_json(str(p), splitter)
    else:
        raise ValueError(f"Unsupported file type: {ext!r}. Supported: .txt .pdf .json")

    print(f"[Chunker] '{p.name}' → {len(chunks)} chunks (size={chunk_size}, overlap={chunk_overlap})")
    return chunks, p.name


def load_directory(
    directory:     str,
    chunk_size:    int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> List[Tuple[List[str], str]]:
    """
    Load every supported file in a directory.
    Returns list of (chunks, filename) tuples.
    """
    p       = Path(directory)
    results = []
    for ext in ("*.txt", "*.pdf", "*.json"):
        for f in sorted(p.glob(ext)):
            try:
                chunks, name = load_file(str(f), chunk_size, chunk_overlap)
                results.append((chunks, name))
            except Exception as e:
                print(f"[Chunker] WARNING: skipping '{f.name}' — {e}")
    return results


# ── Smoke test ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        chunks, name = load_file(sys.argv[1])
        print(f"\n{name}: {len(chunks)} chunks")
        for i, c in enumerate(chunks[:3], 1):
            print(f"\n─── Chunk {i} ───\n{c[:200]}…")
    else:
        print("Usage: python -m utils.chunker <filepath>")