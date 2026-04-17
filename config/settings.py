"""
config/settings.py
──────────────────────────────────────────────────────────────────
Single source of truth for ALL configuration in PakAdmissions AI.
Every other file imports from here — no magic strings scattered around.

Usage:
    from config.settings import settings
    print(settings.EMBED_MODEL)
    print(settings.CHUNK_SIZE)
──────────────────────────────────────────────────────────────────
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# ── Load .env file (backend/.env or project root .env) ───────────────────────
_ROOT = Path(__file__).resolve().parent.parent   # project root
load_dotenv(_ROOT / "backend" / ".env")
load_dotenv(_ROOT / ".env")                      # fallback


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class Settings:
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    # ── Project paths ────────────────────────────────────────────
    ROOT_DIR        : Path = _ROOT
    DATA_DIR        : Path = _ROOT / "data"
    VECTORSTORE_DIR : Path = _ROOT / "vectorstore"
    BACKEND_DIR     : Path = _ROOT / "backend"
    SCRIPTS_DIR     : Path = _ROOT / "scripts"

    # ── Embedding model (sentence-transformers, runs 100% locally) ──
    #    all-MiniLM-L6-v2          → 80 MB,  384-dim, fastest
    #    all-mpnet-base-v2         → 420 MB, 768-dim, more accurate
    #    paraphrase-multilingual-MiniLM-L12-v2  → multilingual (Urdu support)
    EMBED_MODEL : str = "all-MiniLM-L6-v2"
    EMBED_DIM   : int = 384          # must match the model above

    # ── HuggingFace Inference API (free LLM) ─────────────────────
    #    Swap HF_MODEL to change the LLM — no other code changes needed.
    #    Good free options:
    #      mistralai/Mistral-7B-Instruct-v0.2   ← default (best quality)
    #      HuggingFaceH4/zephyr-7b-beta         ← fast alternative
    #      google/flan-t5-large                 ← tiny, works without token
    #      tiiuae/falcon-7b-instruct            ← another option
    HF_TOKEN : str = os.getenv("HF_TOKEN", "")
    HF_MODEL : str = os.getenv(
        "HF_MODEL",
        "mistralai/Mistral-7B-Instruct-v0.2"
    )
    HF_API_URL : str = (
        f"https://api-inference.huggingface.co/models/{HF_MODEL}"
    )

    # ── LLM generation parameters ────────────────────────────────
    LLM_MAX_NEW_TOKENS : int   = 600
    LLM_TEMPERATURE    : float = 0.3    # lower = more factual
    LLM_TOP_P          : float = 0.9
    LLM_TIMEOUT_SEC    : int   = 60     # HF free tier can be slow

    # ── Chunking ─────────────────────────────────────────────────
    CHUNK_SIZE    : int = 500    # characters per chunk
    CHUNK_OVERLAP : int = 60     # overlap between consecutive chunks

    # ── Retrieval ────────────────────────────────────────────────
    TOP_K        : int   = 5     # chunks returned per query
    MIN_SCORE    : float = 0.25  # cosine similarity cutoff (0.0 – 1.0)
                                 # raise to 0.4 for stricter matches
                                 # lower to 0.1 to return more results

    # ── FastAPI server ───────────────────────────────────────────
    HOST : str = "0.0.0.0"
    PORT : int = int(os.getenv("PORT", 8000))

    # ── CORS ─────────────────────────────────────────────────────
    #    In production replace "*" with your frontend URL
    #    e.g. ["https://yourdomain.com"]
    CORS_ORIGINS : list = ["*"]

    # ── Supported file extensions ────────────────────────────────
    ALLOWED_EXTENSIONS : set = {".pdf", ".txt", ".json"}
    MAX_UPLOAD_MB      : int = 20   # reject files larger than this

    # ── Logging ──────────────────────────────────────────────────
    LOG_LEVEL : str = os.getenv("LOG_LEVEL", "INFO")

    # ── Derived helpers ──────────────────────────────────────────
    @property
    def INDEX_FILE(self) -> Path:
        return self.VECTORSTORE_DIR / "faiss.index"

    @property
    def META_FILE(self) -> Path:
        return self.VECTORSTORE_DIR / "metadata.pkl"

    @property
    def hf_headers(self) -> dict:
        """Ready-to-use Authorization header for HF API requests."""
        return {"Authorization": f"Bearer {self.HF_TOKEN}"}

    @property
    def hf_payload_defaults(self) -> dict:
        """Default generation parameters for HF Inference API."""
        return {
            "parameters": {
                "max_new_tokens":   self.LLM_MAX_NEW_TOKENS,
                "temperature":      self.LLM_TEMPERATURE,
                "top_p":            self.LLM_TOP_P,
                "return_full_text": False,
                "do_sample":        True,
            }
        }

    def validate(self) -> None:
        """
        Call on startup to catch missing config early.
        Raises ValueError with a helpful message.
        """
        if not self.HF_TOKEN:
            print(
                "[Settings] WARNING: HF_TOKEN is not set.\n"
                "  → Get a free token at: https://huggingface.co/settings/tokens\n"
                "  → Add it to backend/.env as:  HF_TOKEN=hf_xxxxxxxxxxxx\n"
                "  → Retrieval still works, but LLM calls will fail on gated models."
            )

        if not self.DATA_DIR.exists():
            print(
                f"[Settings] WARNING: data/ folder not found at '{self.DATA_DIR}'.\n"
                f"  → Create it and add your .txt / .pdf / .json files."
            )

        self.VECTORSTORE_DIR.mkdir(parents=True, exist_ok=True)

    def summary(self) -> str:
        """Print a readable config summary — useful on startup."""
        lines = [
            "─" * 52,
            "  PakAdmissions AI — Configuration",
            "─" * 52,
            f"  Embed model   : {self.EMBED_MODEL}",
            f"  LLM model     : {self.HF_MODEL}",
            f"  Chunk size    : {self.CHUNK_SIZE}  (overlap: {self.CHUNK_OVERLAP})",
            f"  Top-K         : {self.TOP_K}",
            f"  Min score     : {self.MIN_SCORE}",
            f"  Server        : {self.HOST}:{self.PORT}",
            f"  Data dir      : {self.DATA_DIR}",
            f"  Vector store  : {self.VECTORSTORE_DIR}",
            f"  HF token set  : {'YES' if self.HF_TOKEN else 'NO  ← add to .env'}",
            "─" * 52,
        ]
        return "\n".join(lines)


# ── Singleton — import this everywhere ───────────────────────────────────────
settings = Settings()


# ── Quick check (python -m config.settings) ──────────────────────────────────
if __name__ == "__main__":
    settings.validate()
    print(settings.summary())