# CareerPilot AI

**Hybrid RAG Interview Intelligence, Deterministic ATS Scoring & Tailored Resume Workbench**

CareerPilot AI is a full-stack application built with **Python FastAPI**, **SQLite (`SQLAlchemy` + `aiosqlite`)**, **ChromaDB**, **Google Gemini**, and **React**. Given a candidate's resume (`PDF` or `DOCX`) and a target job description, it indexes and retrieves relevant knowledge and resume chunks from ChromaDB to produce grounded technical/behavioral questions, a day-by-day preparation roadmap, transparent ATS match diagnostics, rubric-scored mock answer feedback, and a deterministic single-page ATS resume PDF.

---

## Core Features

- **SQLite Relational Storage (`SQLAlchemy` async + `aiosqlite`):** Stores `users`, `blacklist_tokens`, and `interview_reports` with UUID primary keys, foreign-key constraints, and JSON report fields.
- **ChromaDB Vector Store (`PersistentClient`):** Stores chunked interview knowledge (`careerpilot_knowledge`) and candidate resume sections (`careerpilot_resumes`) with cosine distance indexing (`hnsw:space = cosine`) and metadata filtering.
- **Hybrid RAG Retrieval (RRF):** Combines dense embeddings (`text-embedding-004` with deterministic 384-d local fallback) from ChromaDB with lexical/skill overlap fused via Reciprocal Rank Fusion (`k = 60`).
- **Section-Aware Resume Chunking:** Extracts candidate `Summary`, `Experience`, `Projects`, `Skills`, and `Self Description` sections from `PDF` (`pypdf`) and `DOCX` (`python-docx`).
- **Transparent Hybrid ATS Match Score:** Computes `matchScore` deterministically (`60%` canonical JD skill coverage + `40%` semantic embedding similarity) alongside `matchedSkills`, `missingSkills`, and severity-ranked `skillGaps`.
- **Interactive Mock Practice & Rubric Feedback:** Evaluates candidate answers inside each question card and persists `1–10` scores, strengths, missing points, and improved sample responses in SQLite.
- **Deterministic ATS Resume PDF Export:** Gemini produces strict Pydantic-validated JSON (`StructuredResumeSchema`), rendered via **ReportLab** into a clean single-column vector PDF with XML-escaped text.
- **Security & Auth Hardening:** `bcrypt` password hashing, `PyJWT` `HttpOnly` cookie sessions, SQLite token revocation table, `slowapi` rate limiting, 5 MB file upload validation, and user-scoped SQL queries across every read, evaluation, and PDF export route.

---

## Tech Stack

### Backend (`CareerPilot_Ai_Backend`)
- **API & Validation:** Python 3.12, FastAPI, Uvicorn, Pydantic v2, `pydantic-settings`, `slowapi`
- **Relational Database:** SQLite via `SQLAlchemy[asyncio]` + `aiosqlite`
- **Vector Database:** ChromaDB (`chromadb` `PersistentClient`)
- **AI & Retrieval:** `google-genai` (`gemini-2.5-flash`, `text-embedding-004`), `numpy`
- **Document Processing:** `pypdf`, `python-docx`, `reportlab`
- **Auth & Testing:** `PyJWT`, `bcrypt`, `pytest`, `pytest-asyncio`, `httpx`

### Frontend (`CareerPilot_Ai_Frontend`)
- **UI & Routing:** React 19, Vite, React Router v7 (`React.lazy` + `Suspense` route splitting)
- **Styling & Animation:** Plain CSS design tokens, `motion` (Framer Motion), `lucide-react`, `clsx`
- **HTTP Client:** Axios with cookie credentials and Vite `/api` proxy

---

## Architecture & RAG Pipeline

```text
Resume (PDF / DOCX) + Job Description
        │
        ├──► Resume Parser (pypdf / python-docx) ──► Section Chunker ──► ChromaDB (careerpilot_resumes)
        │
        ├──► Skill Extractor & Embeddings ─────────► Hybrid ATS Score (60% Keyword + 40% Semantic)
        │
        └──► Hybrid Retriever (ChromaDB Cosine Search + Lexical RRF)
                    │
                    ▼
        Top-K Knowledge Chunks + Resume Chunks + ATS Breakdown
                    │
                    ├──► Gemini (Structured JSON + Pydantic v2) ──► SQLite (interview_reports)
                    ├──► Mock Answer Evaluator ────────────────────► Updated JSON in SQLite
                    └──► StructuredResumeSchema ──► ReportLab ─────► Deterministic ATS PDF
```

---

## Project Structure

```text
CareerPilot-Ai/
├── CareerPilot_Ai_Backend/
│   ├── app/
│   │   ├── core/            # Settings, async SQLAlchemy SQLite engine, JWT/bcrypt auth
│   │   ├── data/            # Curated 24-doc interview & ATS knowledge corpus
│   │   ├── models/          # SQLAlchemy ORM models (User, BlacklistedToken, InterviewReport)
│   │   ├── routers/         # /api/auth/* and /api/interview/* FastAPI routers
│   │   ├── schemas/         # Pydantic v2 request, AI output, and resume schemas
│   │   ├── scripts/         # ingest_knowledge.py and eval_rag.py benchmark
│   │   ├── services/        # ChromaDB store, embeddings, hybrid RAG, Gemini AI, parser, ReportLab PDF
│   │   └── main.py          # FastAPI app, CORS, rate limiters, exception handlers
│   ├── tests/               # pytest unit & ASGI integration suite
│   ├── .env.example
│   └── pytest.ini
├── CareerPilot_Ai_Frontend/
│   ├── src/
│   │   ├── components/      # AppHeader, SpotlightCard, AnimatedTabs, ScoreGauge, FileDropzone
│   │   ├── feature/auth/    # AuthShowcase, Login, Register, Protected route
│   │   ├── feature/interview/ # Home workbench, Interview report viewer, practice studio
│   │   ├── app.routes.jsx   # Lazy-loaded routes
│   │   └── style.css        # Daylight design tokens and skeleton utilities
│   ├── index.html
│   ├── package.json
│   └── vite.config.js       # /api proxy -> http://localhost:8000
├── requirements.txt         # Python dependencies for the project
└── README.md
```

---

## Local Setup

### 1. Python Environment & Backend (`CareerPilot_Ai_Backend`)

Create and activate the virtual environment at the project root, install dependencies, and copy `.env.example`:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy CareerPilot_Ai_Backend\.env.example CareerPilot_Ai_Backend\.env
```

Configure `CareerPilot_Ai_Backend\.env`:

```env
PORT=8000
NODE_ENV=development
DATABASE_URL=sqlite+aiosqlite:///./careerpilot.db
CHROMA_PERSIST_DIR=./chroma_data
CHROMA_COLLECTION_NAME=careerpilot_knowledge
JWT_SECRET=replace-with-a-32-byte-random-secret
JWT_EXPIRE_SECONDS=86400
GOOGLE_GENAI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
GEMINI_EMBEDDING_MODEL=text-embedding-004
USE_LOCAL_EMBEDDINGS=false
```

> **Note:** Both SQLite (`careerpilot.db`) and ChromaDB (`chroma_data/`) run locally as files with zero external database installation required. Adding `GOOGLE_GENAI_API_KEY` from [Google AI Studio](https://aistudio.google.com/apikey) enables Gemini `gemini-2.5-flash` generation and `text-embedding-004` vectors; without a key, the backend falls back to local deterministic embeddings and retrieved knowledge assembly.

Seed/re-index ChromaDB chunks (also runs automatically on server startup if empty) and start FastAPI:

```powershell
cd CareerPilot_Ai_Backend
..\.venv\Scripts\python.exe -m app.scripts.ingest_knowledge
..\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### 2. Frontend (`CareerPilot_Ai_Frontend`)

```powershell
cd CareerPilot_Ai_Frontend
npm install
npm run dev
```

Vite serves the React app at `http://localhost:5173` and proxies `/api` requests to `http://localhost:8000`.

---

## API Overview

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/api/health` | Public | Service, SQLite, and ChromaDB health check |
| `POST` | `/api/auth/register` | Public | Register user in SQLite and set `HttpOnly` JWT cookie |
| `POST` | `/api/auth/login` | Public | Authenticate user and set JWT cookie |
| `GET` | `/api/auth/logout` | Cookie | Revoke token in SQLite blacklist and clear cookie |
| `GET` | `/api/auth/get-me` | Required | Fetch current authenticated user |
| `POST` | `/api/interview/` | Required | Parse PDF/DOCX, index chunks in ChromaDB, save report to SQLite |
| `GET` | `/api/interview/` | Required | List saved interview reports for current user |
| `GET` | `/api/interview/report/{id}` | Required | Fetch user-owned report with citations and ATS breakdown |
| `POST` | `/api/interview/report/{id}/evaluate-answer` | Required | Evaluate practice answer and persist feedback in SQLite |
| `POST` | `/api/interview/resume/pdf/{id}` | Required | Export deterministic single-page ATS resume PDF via ReportLab |

---

## Testing & RAG Evaluation

Run the backend unit and ASGI integration tests:

```powershell
cd CareerPilot_Ai_Backend
..\.venv\Scripts\pytest.exe -v
```

Run the 15-case RAG retrieval and schema benchmark:

```powershell
..\.venv\Scripts\python.exe -m app.scripts.eval_rag
```

Verify frontend lint and production build:

```powershell
cd CareerPilot_Ai_Frontend
npm run lint
npm run build
```
