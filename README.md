# Research Radar

**An Agentic RAG-Based Research Paper Analysis, Research Gap Discovery and Feasibility Assessment System**

> *Spot the gaps. Discover what's next.*

---

## Key Capabilities

1. **PDF Upload & Extraction (PyMuPDF)**: Multi-PDF validation, page-number preservation, title/author/abstract/keywords/section extraction, and clear scanned/image-only PDF detection.
2. **Evidence-Grounded RAG Chatbot**: Chunking with paper & page metadata, Sentence Transformers (`all-MiniLM-L6-v2`) local embeddings, ChromaDB vector storage, and citation-backed Q&A via configurable Gemini API or local Ollama (with clearly labelled Demo Mode fallback).
3. **Structured Paper Analysis & Cross-Paper Comparison**: Per-paper analytical reports, multi-paper comparison matrix, repeated limitation highlights, and Recharts technology-overlap charts.
4. **LangGraph Multi-Agent Workflow**: Coordinated by a **Supervisor Agent** across 7 specialized worker agents (`Retrieval`, `Paper Analysis`, `Comparison`, `Research Gap`, `Solution Generation`, `Feasibility`, and `Validation`).
5. **Research Feasibility Scoring Engine**: Deterministic Python weighted scoring:
   - Technical feasibility (25%)
   - Dataset availability (20%)
   - Implementation time (20%)
   - Cost & resources (15%)
   - Required skills & complexity (10%)
   - Expected impact (10%)
   - `Final Score = Σ(Weight × Rating) / 5` (out of 100), transparent and editable in UI.
6. **Project Proposal Generator & PDF Export**: Turns any selected gap and ranked solution into a 12-section academic project proposal downloadable as a multi-page PDF.

---

## Project Structure

```text
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI routers (health, dashboard, papers, chat, analysis, comparison, gaps, solutions, feasibility, proposals, settings)
│   │   ├── agents/         # LangGraph Supervisor + 7 specialized agents
│   │   ├── rag/            # Chunker, Sentence Transformers embeddings, ChromaDB store, LLM provider, QA
│   │   ├── pdf_processing/ # PyMuPDF extraction, text cleaner, section parser
│   │   ├── scoring/        # Deterministic Feasibility Scoring Engine
│   │   ├── database/       # SQLite SQLAlchemy models & session
│   │   ├── schemas/        # Pydantic validation schemas
│   │   ├── services/       # Business logic & proposal PDF builder
│   │   ├── utils/          # Config & logging
│   │   └── main.py
│   ├── tests/
│   ├── Procfile
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── layouts/
│   │   ├── services/
│   │   ├── hooks/
│   │   └── App.jsx
│   ├── vercel.json
│   └── package.json
├── .env.example
├── .gitignore
└── README.md
```

---

## Local Setup & Run

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
# Optional: set GEMINI_API_KEY=... or configure Ollama in .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Swagger API documentation: `http://127.0.0.1:8000/docs`

### 2. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Frontend UI: `http://127.0.0.1:5173`

### 3. Run Unit & Integration Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Deployment Notes

- **Frontend (Vercel)**: Deploy `frontend/` using `frontend/vercel.json` and set `VITE_API_BASE_URL=https://<your-backend-host>/api/v1`.
- **Backend (Render / Railway / Fly.io)**: Deploy `backend/` using `backend/Procfile` (`uvicorn app.main:app --host 0.0.0.0 --port $PORT`) and configure `GEMINI_API_KEY` and `CORS_ORIGINS` in host environment variables.
