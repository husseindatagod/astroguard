# AstroGuard 🛰️
### Autonomous Space Weather Mission Risk Intelligence System

AstroGuard is a production-grade, multi-agent AI system that monitors real-time solar weather events and translates them into actionable mission risk assessments for satellite operators. It ingests live NOAA data, reasons over mission parameters using a LangGraph pipeline with 5 specialized agents, and delivers natural language risk advisories with source citations.

---

## Tech Stack

### Backend
- **FastAPI** — async REST API
- **LangGraph** — multi-agent orchestration pipeline
- **LangChain** — LLM tooling, prompt management
- **Groq (LLaMA 3.3 70B)** — primary reasoning model
- **pgvector + PostgreSQL** — vector store for RAG
- **BM25 (rank_bm25)** — keyword search for hybrid RAG
- **NOAA Space Weather API** — live solar wind, flare, geomagnetic data
- **NASA DONKI API** — coronal mass ejection events
- **Sentence Transformers** — embedding model (all-MiniLM-L6-v2)
- **APScheduler** — background data ingestion every 15 minutes
- **Redis** — caching and pub/sub for live updates
- **Pydantic** — data validation and schemas

### Frontend
- **Next.js 14** (App Router)
- **TypeScript**
- **Tailwind CSS**
- **Framer Motion** — animations
- **Recharts** — solar activity charts
- **Socket.io-client** — real-time updates

### Deployment
- **Backend**: Render (Docker)
- **Frontend**: Vercel
- **Database**: Render PostgreSQL
- **Cache**: Render Redis

---

## Architecture

```
NOAA/NASA APIs ──► Data Ingestion Service ──► PostgreSQL + pgvector
                                                      │
                                              Hybrid RAG (BM25 + pgvector)
                                                      │
User Query ──► FastAPI ──► LangGraph Pipeline
                              │
                    ┌─────────┴──────────┐
                    │   5-Agent System   │
                    ├────────────────────┤
                    │ 1. Planner Agent   │
                    │ 2. Retriever Agent │
                    │ 3. Solar Analyst   │
                    │ 4. Risk Assessor   │
                    │ 5. Synthesizer     │
                    └─────────┬──────────┘
                              │
                    Mission Risk Report ──► Frontend
```

---

## Agents

| Agent | Role |
|-------|------|
| **Planner** | Breaks down the mission query into retrieval + analysis subtasks |
| **Retriever** | Hybrid RAG over space weather docs, mission manuals, historical events |
| **Solar Analyst** | Interprets current NOAA solar wind, flare, and Kp index data |
| **Risk Assessor** | Scores risks across 5 dimensions: radiation, drag, comms, navigation, power |
| **Synthesizer** | Produces the final mission advisory with citations and confidence score |

---

## Setup & Installation

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL 15+ with pgvector extension
- Redis
- Groq API key (free at console.groq.com)
- NOAA and NASA APIs are free, no key needed

### 1. Clone and install backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Fill in your GROQ_API_KEY and DATABASE_URL
```

### 3. Initialize database

```bash
python -m core.database init
python -m data.ingest_documents  # Seeds RAG knowledge base
```

### 4. Run backend

```bash
uvicorn api.main:app --reload --port 8000
```

### 5. Install and run frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local
# Set NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev
```

---

## Deployment

### Backend (Render)
1. Push to GitHub
2. Create new Web Service on Render, point to `/backend`
3. Set `DOCKER_BUILDPATH=backend/Dockerfile`
4. Add all env vars from `.env.example`
5. Add PostgreSQL and Redis add-ons

### Frontend (Vercel)
1. Import GitHub repo on Vercel
2. Set root directory to `frontend`
3. Add `NEXT_PUBLIC_API_URL` pointing to your Render URL
4. Deploy

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/api/v1/solar/current` | Current solar conditions |
| GET | `/api/v1/solar/forecast` | 3-day solar forecast |
| POST | `/api/v1/assess` | Run mission risk assessment |
| GET | `/api/v1/alerts` | Active space weather alerts |
| GET | `/api/v1/history` | Historical assessments |
| WebSocket | `/ws/live` | Live solar data stream |

---

## Environment Variables

See `.env.example` for all required variables.

---

## Evaluation

The system includes a built-in evaluation suite in `backend/evaluation/`:
- **Retrieval quality** — NDCG, MRR on 50 annotated queries
- **Risk accuracy** — compared against historical NOAA event outcomes
- **LLM faithfulness** — citation grounding checks
- **Latency benchmarks** — p50/p95/p99 response times

Run with: `python -m evaluation.run_evals`

---

## License

MIT
