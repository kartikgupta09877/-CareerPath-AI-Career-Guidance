# CareerPath 2.0 — AI Career Guidance & Application Preparation

CareerPath is an enterprise-grade, production-ready AI application based on Retrieval-Augmented Generation (RAG) and Agentic Workflows. It empowers job seekers and students to upload career materials (Resumes, Job Descriptions, Interview Experiences, DSA Notes, CS Subject Notes) and receive strictly grounded answers with verifiable source citations (`Source: Resume.pdf — Page 2`).

---

## 🌟 Key Features

1. **Dashboard**: High-level placement readiness metric cards, recent documents, chat history, and AI recommendations.
2. **Document Management**: File dropzone supporting PDF, DOCX, TXT, and Markdown files. Automatic text extraction, page-number retention, sliding window chunking, and Qdrant vector indexing.
3. **RAG Grounded Chat**: ChatGPT-style UI with conversation history, Markdown formatting, code block rendering, expandable source citations, copy answer, regenerate, and multi-turn context memory.
4. **Resume AI Analyzer**: Structured parsing into skills, technologies, work experience, projects, education, certifications, and achievements.
5. **Job Description Analyzer**: Extraction of required skills, preferred qualifications, experience requirements, and key responsibilities.
6. **Skill Gap Matrix**: Side-by-side comparison of candidate resume vs job requirements with status badges (`✓ Strong`, `⚠ Moderate`, `✗ Missing`), evidence, and a multi-week prioritized learning plan.
7. **Interview Preparation Engine**: Generates 6 categories of document-grounded questions (HR, Technical, System/Project, DSA, CS Fundamentals, Behavioral) with ideal answer strategies and source links.
8. **Career Recommendations**: Matches candidates with target roles based on technical compatibility.
9. **Admin & Developer Debugger**: Real-time vector chunk breakdown, pipeline health metrics, and retrieval playground showing exact similarity scores and LLM latency.
10. **Job Discovery & Matching**: Save authentic job listings or import them from a configured, authorized JSON feed. Each saved job can be matched against an analyzed resume using explainable skill coverage and semantic similarity.
11. **Application Tracker**: Track saved jobs through preparation, application, assessment, interview, and outcome stages. Cover-letter drafts are explicitly marked for review and are never sent automatically.
12. **AI Career Agent**: Creates auditable career-task plans using the user's saved resume and jobs. It never submits applications, emails anyone, or shares personal data.

---

## 🏗️ Architecture & Tech Stack

- **Frontend**: React 18, Vite, Tailwind CSS, React Router v6, Axios, Lucide Icons, React Markdown.
- **Backend**: Python 3.11+, FastAPI, Pydantic v2, Motor/PyMongo, Passlib/Bcrypt, Python-JOSE (JWT).
- **RAG & Agentic Engine**: LangChain, LangGraph Workflow, Qdrant Vector Store, SentenceTransformers (`all-MiniLM-L6-v2`), Google Gemini API (`gemini-2.5-flash`).

---

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.10 or higher
- Node.js 18 or higher & `npm`

### 1. Backend Setup

```bash
cd backend

# Create Virtual Environment (Optional but recommended)
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
# source venv/bin/activate

# Install Dependencies
pip install -r requirements.txt

# Configure Environment Variables
cp .env.example .env

# Run FastAPI Server
python main.py
# Server will run on http://localhost:8000
```

### 2. Frontend Setup

```bash
cd frontend

# Install Dependencies
npm install

# Start Vite Dev Server
npm run dev
# Frontend will run on http://localhost:5173
```

---

## 🔄 RAG Pipeline Architecture

```
User Document (PDF/DOCX/TXT/MD)
  │
  ▼
Text Extraction (Page-Aware) ──► Text Cleaning ──► Sliding Chunking (600 chars, 120 overlap)
                                                          │
                                                          ▼
Qdrant Vector DB ◄── Vector Embeddings (MiniLM-L6-v2) ◄── Metadata Generation (page, file, user_id)
      │
      ▼
User Query ──► Intent Classifier ──► Vector Search & Hybrid Rerank ──► Grounded LLM Prompt
                                                                           │
                                                                           ▼
                                                               Answer + Verified Citations
```

---

## ⚡ API Endpoint Reference

- `POST /api/auth/register` — Register a new candidate user
- `POST /api/auth/login` — Authenticate and receive JWT access token
- `POST /api/documents/upload` — Upload PDF/DOCX/TXT/MD document for processing & indexing
- `GET /api/documents` — List user documents with processing status
- `POST /api/chat/send` — Submit query to LangGraph RAG workflow
- `POST /api/resume/analyze` — Run AI structured extraction on uploaded resume
- `POST /api/jobs/analyze` — Parse target job description
- `POST /api/skill-gap/analyze` — Generate Skill Gap matrix and learning roadmap
- `POST /api/interview/generate` — Generate 6 categories of document-grounded questions
- `GET /api/admin/status` — Inspect vector index metrics and pipeline health
- `POST /api/career/jobs` — Save an authentic job listing
- `POST /api/career/jobs/search` — Search a user's saved listings
- `POST /api/career/jobs/discover` — Import from the configured authorized feed
- `POST /api/career/jobs/{job_id}/match` — Create an explainable resume/job match
- `GET/POST/PATCH /api/career/applications` — Manage the application tracker
- `POST /api/career/documents/generate` — Create a truthful, review-required application draft
- `POST /api/career/agent/run` — Run an approval-gated career planning task

## CareerPath 2.0 configuration

Copy `backend/.env.example` to `backend/.env`. Keep API keys private and never place them in the frontend.

- `LLM_PROVIDER`, `LLM_API_KEY`, `OPENAI_API_KEY`, `LLM_MODEL`: choose Gemini or OpenAI for LLM-backed features.
- `JOB_FEED_URL`, `JOB_FEED_API_KEY`: optional permitted JSON job-feed integration. When unset, users can save jobs manually; CareerPath does not scrape job sites.
- `MONGODB_URI`: optional MongoDB persistence. When unavailable locally, the development fallback uses JSON storage.
- `QDRANT_URL`, `QDRANT_API_KEY`: optional remote vector store. The application supports a local in-memory index with persisted-document reindexing on restart.

---

## 💡 Example Queries

1. *"What skills am I missing for the Senior Full-Stack Engineer role?"*
2. *"Explain the project architecture mentioned in my resume."*
3. *"Generate 5 DSA questions based on my uploaded DSA notes."*
4. *"What behavioral questions should I prepare for?"*
