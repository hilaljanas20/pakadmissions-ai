"""
PakAdmissions AI — FastAPI Backend
"""

import os
import shutil
import tempfile
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Optional, List

from fastapi import FastAPI, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from rag_pipeline import RAGSystem

load_dotenv()

# ── Startup / Shutdown ──────────────────────────────────────────────────────────
rag: Optional[RAGSystem] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global rag
    print("🚀 PakAdmissions AI starting…")
    rag = RAGSystem()
    data_dir = Path("../data")
    if data_dir.exists() and rag.store.total_chunks == 0:
        print("[Startup] Indexing sample data folder…")
        rag.load_all_data(str(data_dir))
    print(f"✅ Ready — {rag.store.total_chunks} chunks in FAISS")
    yield
    print("🛑 Shutting down.")


# ── App ─────────────────────────────────────────────────────────────────────────
app = FastAPI(
    title       = "PakAdmissions AI",
    description = "RAG-powered university admissions assistant for Pakistani students",
    version     = "1.0.0",
    lifespan    = lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins     = ["*"],
    allow_credentials = True,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)


# ── Schemas ─────────────────────────────────────────────────────────────────────
class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=600,
                          example="What is the merit formula for NUST CS?")

class Citation(BaseModel):
    number:  int
    source:  str
    score:   float
    excerpt: str

class QueryResponse(BaseModel):
    question:        str
    answer:          str
    citations:       List[Citation]
    chunks_searched: int

class UploadResponse(BaseModel):
    filename:     str
    chunks_added: int
    total_chunks: int
    message:      str

class StatsResponse(BaseModel):
    total_chunks:    int
    embedding_model: str
    llm_model:       str
    chunk_size:      int
    top_k:           int
    index_loaded:    bool
    status:          str


# ── Routes ──────────────────────────────────────────────────────────────────────
@app.get("/health", tags=["System"])
async def health():
    return {
        "status":       "ok",
        "service":      "PakAdmissions AI",
        "chunks_ready": rag.store.total_chunks if rag else 0,
    }


@app.get("/stats", response_model=StatsResponse, tags=["System"])
async def stats():
    if not rag:
        raise HTTPException(503, "Not initialised")
    s = rag.stats
    s["status"] = "ready" if s["total_chunks"] > 0 else "empty"
    return s


@app.post("/query", response_model=QueryResponse, tags=["RAG"])
async def query(req: QueryRequest):
    if not rag:
        raise HTTPException(503, "Not initialised")
    result = rag.query(req.question)
    return QueryResponse(
        question        = req.question,
        answer          = result["answer"],
        citations       = result["citations"],
        chunks_searched = result["chunks_searched"],
    )


@app.post("/upload-docs", response_model=UploadResponse, tags=["Knowledge Base"])
async def upload_docs(file: UploadFile = File(...)):
    if not rag:
        raise HTTPException(503, "Not initialised")

    allowed = {".pdf", ".txt", ".json"}
    ext = Path(file.filename).suffix.lower()
    if ext not in allowed:
        raise HTTPException(400, f"Unsupported file type '{ext}'. Allowed: {allowed}")

    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        chunks_added = rag.index_file(tmp_path)
        # Fix source name to original filename
        for m in rag.store.metadata[-chunks_added:]:
            m["source"] = file.filename
        rag.store.save()
    finally:
        os.unlink(tmp_path)

    return UploadResponse(
        filename     = file.filename,
        chunks_added = chunks_added,
        total_chunks = rag.store.total_chunks,
        message      = f"Indexed {chunks_added} chunks from '{file.filename}'",
    )


@app.post("/index-data", tags=["Knowledge Base"])
async def index_data(background_tasks: BackgroundTasks, data_dir: str = "../data"):
    if not rag:
        raise HTTPException(503, "Not initialised")

    def run():
        rag.load_all_data(data_dir)

    background_tasks.add_task(run)
    return {"message": "Indexing started in background. Check /stats to monitor progress."}


# ── Entry ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)