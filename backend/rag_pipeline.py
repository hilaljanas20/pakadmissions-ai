"""
PakAdmissions AI - RAG Pipeline
LLM priority:  Groq (free, fast) → HF InferenceClient → HF requests fallback
Embeddings:    sentence-transformers (always local, always free)
Vector DB:     FAISS (always local, always free)
"""

import os
import json
import pickle
import time
import requests
from pathlib import Path
from typing import List, Dict, Tuple

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from dotenv import load_dotenv
import urllib3

load_dotenv()

# Fix SSL certificate errors on Windows corporate/university networks
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
VERIFY_SSL = False  # set to True if your network has valid certificates

# ── Config ───────────────────────────────────────────────────────────────────
EMBED_MODEL   = "all-MiniLM-L6-v2"
CHUNK_SIZE    = 500
CHUNK_OVERLAP = 60
TOP_K         = 5

# Tokens from .env
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
HF_TOKEN     = os.getenv("HF_TOKEN", "")

# Paths — always absolute regardless of where Python is run from
_BACKEND_DIR  = Path(__file__).resolve().parent
_PROJECT_ROOT = _BACKEND_DIR.parent
VS_DIR        = _PROJECT_ROOT / "vectorstore"
INDEX_FILE    = VS_DIR / "faiss.index"
META_FILE     = VS_DIR / "metadata.pkl"
DATA_DIR      = _PROJECT_ROOT / "data"


# ── Embedder ─────────────────────────────────────────────────────────────────
class Embedder:
    def __init__(self):
        print("[Embedder] Loading '" + EMBED_MODEL + "' (downloads ~80MB first time)...")
        self.model = SentenceTransformer(EMBED_MODEL)
        self.dim   = self.model.get_sentence_embedding_dimension()
        print("[Embedder] Ready. Dim=" + str(self.dim))

    def encode(self, texts: List[str]) -> np.ndarray:
        vecs  = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        return (vecs / np.maximum(norms, 1e-10)).astype("float32")


# ── Vector Store ─────────────────────────────────────────────────────────────
class VectorStore:
    def __init__(self, dim: int):
        VS_DIR.mkdir(parents=True, exist_ok=True)
        self.dim      = dim
        self.metadata: List[Dict] = []
        self.index    = faiss.IndexFlatIP(dim)

    def save(self):
        tmp_index = INDEX_FILE.with_suffix(".tmp")
        tmp_meta  = META_FILE.with_suffix(".tmp")
        try:
            faiss.write_index(self.index, str(tmp_index))
            with open(tmp_meta, "wb") as f:
                pickle.dump(self.metadata, f)
            tmp_index.replace(INDEX_FILE)
            tmp_meta.replace(META_FILE)
            print("[VectorStore] Saved " + str(self.index.ntotal) + " vectors.")
        except Exception as e:
            tmp_index.unlink(missing_ok=True)
            tmp_meta.unlink(missing_ok=True)
            raise RuntimeError("[VectorStore] Save failed: " + str(e)) from e

    def load(self) -> bool:
        if not (INDEX_FILE.exists() and META_FILE.exists()):
            return False
        if INDEX_FILE.stat().st_size == 0 or META_FILE.stat().st_size == 0:
            print("[VectorStore] WARNING: index files empty — deleting and starting fresh.")
            INDEX_FILE.unlink(missing_ok=True)
            META_FILE.unlink(missing_ok=True)
            return False
        try:
            self.index = faiss.read_index(str(INDEX_FILE))
            with open(META_FILE, "rb") as f:
                self.metadata = pickle.load(f)
            if len(self.metadata) != self.index.ntotal:
                print("[VectorStore] WARNING: metadata mismatch — resetting.")
                self.index    = faiss.IndexFlatIP(self.dim)
                self.metadata = []
                INDEX_FILE.unlink(missing_ok=True)
                META_FILE.unlink(missing_ok=True)
                return False
            print("[VectorStore] Loaded " + str(self.index.ntotal) + " existing vectors.")
            return True
        except Exception as e:
            print("[VectorStore] ERROR: " + str(e) + " — deleting corrupted files.")
            INDEX_FILE.unlink(missing_ok=True)
            META_FILE.unlink(missing_ok=True)
            self.index    = faiss.IndexFlatIP(self.dim)
            self.metadata = []
            return False

    def add(self, chunks: List[str], source: str, embeddings: np.ndarray):
        start = len(self.metadata)
        for i, chunk in enumerate(chunks):
            self.metadata.append({"chunk_id": start + i, "source": source, "text": chunk})
        self.index.add(embeddings)

    def search(self, query_vec: np.ndarray, k: int = TOP_K) -> List[Dict]:
        if self.index.ntotal == 0:
            return []
        k = min(k, self.index.ntotal)
        scores, indices = self.index.search(query_vec, k)
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx >= 0:
                m = self.metadata[idx].copy()
                m["score"] = float(score)
                results.append(m)
        return results

    @property
    def total_chunks(self) -> int:
        return self.index.ntotal


# ── Document Processor ───────────────────────────────────────────────────────
class DocumentProcessor:
    def __init__(self):
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP,
            length_function=len, separators=["\n\n", "\n", ".", " ", ""],
        )

    def load_pdf(self, filepath: str) -> List[str]:
        p = Path(filepath)
        if p.stat().st_size == 0:
            print("[DocumentProcessor] WARNING: '" + p.name + "' is empty — skipping.")
            return []
        try:
            docs   = PyPDFLoader(filepath).load()
            chunks = self.splitter.split_documents(docs)
            return [c.page_content for c in chunks if c.page_content.strip()]
        except Exception as e:
            print("[DocumentProcessor] ERROR loading PDF '" + p.name + "': " + str(e))
            return []

    def load_text(self, filepath: str) -> List[str]:
        p = Path(filepath)
        if p.stat().st_size == 0:
            print("[DocumentProcessor] WARNING: '" + p.name + "' is empty — skipping.")
            return []
        try:
            docs   = TextLoader(filepath, encoding="utf-8-sig").load()
            chunks = self.splitter.split_documents(docs)
            return [c.page_content for c in chunks if c.page_content.strip()]
        except Exception as e:
            print("[DocumentProcessor] ERROR loading '" + p.name + "': " + str(e))
            return []

    def load_json(self, filepath: str) -> List[str]:
        p = Path(filepath)
        if p.stat().st_size == 0:
            print("[DocumentProcessor] WARNING: '" + p.name + "' is empty — skipping.")
            return []
        try:
            with open(filepath, "r", encoding="utf-8-sig") as f:
                raw = f.read().strip()
            if not raw:
                print("[DocumentProcessor] WARNING: '" + p.name + "' has no content — skipping.")
                return []
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            print("[DocumentProcessor] ERROR: '" + p.name + "' invalid JSON: " + str(e))
            return []

        texts = []
        if isinstance(data, list):
            for item in data:
                if item:
                    texts.append(json.dumps(item, ensure_ascii=False, indent=2))
        elif isinstance(data, dict):
            for k, v in data.items():
                texts.append(k + ":\n" + json.dumps(v, ensure_ascii=False, indent=2))
        else:
            texts.append(str(data))

        if not texts:
            return []
        chunks = self.splitter.create_documents(texts)
        return [c.page_content for c in chunks if c.page_content.strip()]

    def load_file(self, filepath: str) -> Tuple[List[str], str]:
        p   = Path(filepath)
        ext = p.suffix.lower()
        if ext == ".pdf":
            return self.load_pdf(str(p)), p.name
        elif ext == ".txt":
            return self.load_text(str(p)), p.name
        elif ext == ".json":
            return self.load_json(str(p)), p.name
        raise ValueError("Unsupported file type: " + ext)


# ── LLM Backends ─────────────────────────────────────────────────────────────

def _build_system_prompt() -> str:
    return (
        "You are PakAdmissions AI, an expert assistant for Pakistani students. "
        "Answer ONLY using the provided context. "
        "Be concise, accurate, and student-friendly. "
        "Use bullet points for lists and merit formulas. "
        "If the context does not contain the answer, say so clearly."
    )

def _build_user_message(question: str, context: str) -> str:
    return "Context:\n" + context + "\n\nQuestion: " + question + "\n\nAnswer:"


def _try_groq(question: str, context: str) -> str:
    """
    Groq free tier — fastest option.
    Models: llama-3.1-8b-instant, mixtral-8x7b-32768, gemma-7b-it
    Get FREE key at: https://console.groq.com (takes 60 seconds)
    """
    if not GROQ_API_KEY:
        raise RuntimeError("NO_KEY")

    headers = {
        "Authorization": "Bearer " + GROQ_API_KEY,
        "Content-Type": "application/json",
    }
    payload = {
        "model": "llama-3.1-8b-instant",
        "messages": [
            {"role": "system", "content": _build_system_prompt()},
            {"role": "user",   "content": _build_user_message(question, context)},
        ],
        "temperature": 0.3,
        "max_tokens":  600,
    }
    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers=headers,
        json=payload,
        timeout=30,
        verify=VERIFY_SSL,
    )
    if resp.status_code == 401:
        raise RuntimeError("BAD_KEY: Invalid GROQ_API_KEY")
    if resp.status_code == 429:
        raise RuntimeError("RATE_LIMIT: Groq rate limit hit — retrying with HF")
    resp.raise_for_status()
    result = resp.json()
    return result["choices"][0]["message"]["content"].strip()


def _try_hf_inference_client(question: str, context: str) -> str:
    """
    HuggingFace InferenceClient — works with a free HF token.
    Uses the newer client that handles routing automatically.
    Get FREE token at: https://huggingface.co/settings/tokens
    """
    if not HF_TOKEN:
        raise RuntimeError("NO_KEY")

    try:
        from huggingface_hub import InferenceClient
    except ImportError:
        raise RuntimeError("huggingface_hub not installed")

    # Models that reliably work on HF free tier with a token
    models = [
        "mistralai/Mistral-7B-Instruct-v0.3",
        "HuggingFaceH4/zephyr-7b-beta",
        "microsoft/Phi-3-mini-4k-instruct",
    ]

    client = InferenceClient(token=HF_TOKEN)

    for model in models:
        try:
            print("[LLM] HF InferenceClient trying: " + model)
            messages = [
                {"role": "system", "content": _build_system_prompt()},
                {"role": "user",   "content": _build_user_message(question, context)},
            ]
            result = client.chat_completion(
                messages=messages,
                model=model,
                max_tokens=500,
                temperature=0.3,
            )
            text = result.choices[0].message.content.strip()
            if text:
                print("[LLM] HF InferenceClient success: " + model)
                return text
        except Exception as e:
            print("[LLM] HF model " + model + " failed: " + str(e))
            continue

    raise RuntimeError("All HF models failed")


def _try_hf_requests(question: str, context: str) -> str:
    """
    Direct HF requests fallback using models that reliably work.
    """
    if not HF_TOKEN:
        raise RuntimeError("NO_KEY")

    # These models work on HF free inference with a token
    models = [
        ("mistralai/Mistral-7B-Instruct-v0.3", "mistral"),
        ("HuggingFaceH4/zephyr-7b-beta",        "zephyr"),
        ("microsoft/Phi-3-mini-4k-instruct",     "phi"),
    ]

    system = _build_system_prompt()
    body   = _build_user_message(question, context)

    for model, model_type in models:
        if model_type == "zephyr":
            prompt = "<|system|>\n" + system + "</s>\n<|user|>\n" + body + "</s>\n<|assistant|>"
        elif model_type == "phi":
            prompt = "<|system|>\n" + system + "<|end|>\n<|user|>\n" + body + "<|end|>\n<|assistant|>"
        else:
            prompt = "<s>[INST] " + system + "\n\n" + body + " [/INST]"

        headers = {
            "Authorization": "Bearer " + HF_TOKEN,
            "Content-Type": "application/json",
        }
        payload = {
            "inputs": prompt,
            "parameters": {
                "max_new_tokens":   500,
                "temperature":      0.3,
                "top_p":            0.9,
                "return_full_text": False,
                "do_sample":        True,
            },
        }
        try:
            print("[LLM] HF requests trying: " + model)
            resp = requests.post(
                "https://api-inference.huggingface.co/models/" + model,
                headers=headers,
                json=payload,
                timeout=45,
                verify=VERIFY_SSL,
            )
            if resp.status_code in (404, 503, 401):
                print("[LLM] " + model + " returned " + str(resp.status_code) + " — trying next.")
                if resp.status_code == 503:
                    time.sleep(15)
                continue
            resp.raise_for_status()
            result = resp.json()
            if isinstance(result, list) and result:
                text = result[0].get("generated_text", "").strip()
                for marker in ["[/INST]", "</s>", "<|assistant|>", "<|end|>"]:
                    if marker in text:
                        text = text.split(marker)[-1].strip()
                if text:
                    print("[LLM] HF requests success: " + model)
                    return text
        except Exception as e:
            print("[LLM] " + model + " error: " + str(e))
            continue

    raise RuntimeError("All HF request models failed")


# ── Main LLM Client ──────────────────────────────────────────────────────────
class LLMClient:
    """
    Tries in order:
      1. Groq API      — fastest, best quality, free (needs GROQ_API_KEY)
      2. HF Client     — reliable, free (needs HF_TOKEN)
      3. HF requests   — direct fallback (needs HF_TOKEN)
    """

    def __init__(self):
        if GROQ_API_KEY:
            print("[LLM] Primary: Groq API (llama3-8b) — fastest free option.")
        elif HF_TOKEN:
            print("[LLM] Primary: HuggingFace InferenceClient.")
        else:
            print(
                "[LLM] WARNING: No API keys set.\n"
                "  Option A (RECOMMENDED): Get free Groq key at console.groq.com\n"
                "               Add to backend/.env as: GROQ_API_KEY=gsk_xxxx\n"
                "  Option B: Get free HF token at huggingface.co/settings/tokens\n"
                "               Add to backend/.env as: HF_TOKEN=hf_xxxx\n"
                "  Retrieval works but answers cannot be generated without a key."
            )

    def generate(self, question: str, chunks: List[Dict]) -> Tuple[str, List[Dict]]:
        # Build context and citations
        context_parts = []
        citations     = []
        for i, c in enumerate(chunks, 1):
            context_parts.append(
                "[Source " + str(i) + ": " + c["source"] + "]\n" + c["text"]
            )
            citations.append({
                "number":  i,
                "source":  c["source"],
                "score":   round(c["score"], 3),
                "excerpt": c["text"][:160] + "...",
            })
        context = "\n\n---\n\n".join(context_parts)

        # No keys at all
        if not GROQ_API_KEY and not HF_TOKEN:
            return (
                "No LLM API key configured.\n\n"
                "Add one of these to backend/.env and restart:\n"
                "  GROQ_API_KEY=gsk_xxxx  (get free at console.groq.com)\n"
                "  HF_TOKEN=hf_xxxx       (get free at huggingface.co/settings/tokens)\n\n"
                "The retrieved sources below contain the relevant information.",
                citations,
            )

        # Try Groq first
        if GROQ_API_KEY:
            try:
                print("[LLM] Trying Groq...")
                answer = _try_groq(question, context)
                print("[LLM] Groq success.")
                return answer, citations
            except RuntimeError as e:
                if "BAD_KEY" in str(e):
                    return ("Invalid GROQ_API_KEY. Check console.groq.com", citations)
                print("[LLM] Groq failed: " + str(e) + " — trying HF...")
            except Exception as e:
                print("[LLM] Groq error: " + str(e) + " — trying HF...")

        # Try HF InferenceClient
        if HF_TOKEN:
            try:
                answer = _try_hf_inference_client(question, context)
                return answer, citations
            except Exception as e:
                print("[LLM] HF InferenceClient failed: " + str(e) + " — trying direct requests...")

            # Try HF direct requests
            try:
                answer = _try_hf_requests(question, context)
                return answer, citations
            except Exception as e:
                print("[LLM] HF requests also failed: " + str(e))

        return (
            "All LLM backends unavailable right now.\n"
            "The retrieved sources below contain the relevant information — "
            "you can read the answer directly from the citations.",
            citations,
        )


# ── RAG System ───────────────────────────────────────────────────────────────
class RAGSystem:
    def __init__(self):
        self.embedder  = Embedder()
        self.store     = VectorStore(dim=self.embedder.dim)
        self.processor = DocumentProcessor()
        self.llm       = LLMClient()
        self._ready    = False

        if self.store.load():
            self._ready = True

    def index_file(self, filepath: str) -> int:
        try:
            chunks, source = self.processor.load_file(filepath)
        except Exception as e:
            print("[RAG] ERROR loading '" + filepath + "': " + str(e))
            return 0
        if not chunks:
            print("[RAG] '" + Path(filepath).name + "' produced 0 chunks — skipping.")
            return 0
        try:
            embeddings = self.embedder.encode(chunks)
            self.store.add(chunks, source, embeddings)
            self.store.save()
            print("[RAG] Indexed " + str(len(chunks)) + " chunks from '" + source + "'")
            return len(chunks)
        except Exception as e:
            print("[RAG] ERROR indexing: " + str(e))
            return 0

    def load_all_data(self, data_dir: str = str(DATA_DIR)) -> int:
        total = 0
        p = Path(data_dir)
        for ext in ("*.txt", "*.pdf", "*.json"):
            for f in sorted(p.glob(ext)):
                total += self.index_file(str(f))
        self._ready = True
        print("[RAG] Total chunks: " + str(self.store.total_chunks))
        return total

    def query(self, question: str) -> Dict:
        if not self._ready or self.store.total_chunks == 0:
            return {
                "answer":          "Knowledge base is empty. Please upload or index documents first.",
                "citations":       [],
                "chunks_searched": 0,
            }
        q_vec         = self.embedder.encode([question])
        chunks        = self.store.search(q_vec, k=TOP_K)
        answer, cites = self.llm.generate(question, chunks)
        return {
            "answer":          answer,
            "citations":       cites,
            "chunks_searched": self.store.total_chunks,
        }

    @property
    def stats(self) -> Dict:
        return {
            "total_chunks":    self.store.total_chunks,
            "embedding_model": EMBED_MODEL,
            "llm_model":       "Groq/llama3" if GROQ_API_KEY else "HF/" + os.getenv("HF_MODEL", "zephyr"),
            "chunk_size":      CHUNK_SIZE,
            "top_k":           TOP_K,
            "index_loaded":    self._ready,
        }