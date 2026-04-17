# 🎓 PakAdmissions AI

> RAG-powered AI chatbot for Pakistani university admissions

A production-grade Retrieval-Augmented Generation system
that helps students find merit formulas, scholarship info,
and HEC guidelines instantly — with source citations.

## ✨ Features
- Natural language Q&A about university admissions
- Source citations with relevance scores
- Document upload to expand knowledge base
- NUST, FAST, UET, GIKI, COMSATS data included
- PEEF, Ehsaas, Fulbright scholarship info

## 🛠 Tech Stack
- **Backend:** FastAPI + Python
- **Vector DB:** FAISS (local)
- **Embeddings:** sentence-transformers
- **LLM:** Groq API (Llama 3.1)
- **Frontend:** React + Framer Motion

## 🚀 Quick Start

### Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
# Add your GROQ_API_KEY to backend/.env
python main.py
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

## 📸 Screenshots
(Add screenshots here)

## 👨‍💻 Built by
Hilal — Artificial intelligence and data analytics Intern @ Systems Limited