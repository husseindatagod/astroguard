# AstroGuard — Complete Deployment Guide

## Local Development (15 min setup)

### 1. Prerequisites
```bash
# Required
python --version   # 3.11+
node --version     # 18+
psql --version     # PostgreSQL 15+
redis-cli ping     # Redis running
```

### 2. PostgreSQL setup
```sql
-- In psql
CREATE DATABASE astroguard;
CREATE USER astroguard_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE astroguard TO astroguard_user;

-- Enable pgvector extension (after connecting to astroguard db)
\c astroguard
CREATE EXTENSION IF NOT EXISTS vector;
```

### 3. Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# Edit .env — set:
#   GROQ_API_KEY=gsk_...           (get free at console.groq.com)
#   DATABASE_URL=postgresql+asyncpg://astroguard_user:your_password@localhost:5432/astroguard
#   DATABASE_URL_SYNC=postgresql://astroguard_user:your_password@localhost:5432/astroguard

# Initialize database and seed knowledge base
python -m core.database init      # Creates tables
python -m data.ingest_documents   # Seeds 8 documents into RAG

# Start
uvicorn api.main:app --reload --port 8000
# → http://localhost:8000/docs (Swagger UI)
```

### 4. Frontend
```bash
cd frontend
npm install

cp .env.local.example .env.local
# NEXT_PUBLIC_API_URL=http://localhost:8000
# NEXT_PUBLIC_WS_URL=ws://localhost:8000

npm run dev
# → http://localhost:3000
```

### 5. Run evaluations
```bash
cd backend
python -m evaluation.run_evals
```

---

## Production Deployment

### Backend → Render

1. Push repo to GitHub
2. Go to https://render.com → New → Blueprint
3. Connect repo → Render detects `render.yaml` automatically
4. Set these environment variables manually in Render dashboard:
   - `GROQ_API_KEY` → your Groq API key
   - `CORS_ORIGINS` → `https://your-app.vercel.app`
   - `SECRET_KEY` → any random 32-char string
5. Click **Deploy** — Render provisions PostgreSQL + Redis automatically
6. After deploy, open Shell in Render dashboard and run:
   ```bash
   python -m data.ingest_documents
   ```

### Frontend → Vercel

1. Go to https://vercel.com → Import Project → your GitHub repo
2. Set **Root Directory** to `frontend`
3. Add environment variables:
   - `NEXT_PUBLIC_API_URL` → `https://your-render-service.onrender.com`
   - `NEXT_PUBLIC_WS_URL` → `wss://your-render-service.onrender.com`
4. Deploy

---

## Architecture Notes

### Why these tech choices?

| Choice | Reason |
|--------|--------|
| **LangGraph** | Stateful agent orchestration — retry, conditional edges, parallel fan-out |
| **Groq LLaMA 3.3 70B** | Free tier, fastest inference available (~500 tokens/s), quality matches GPT-4 |
| **pgvector** | Keeps vector store co-located with relational data, no extra infra |
| **BM25 hybrid** | Pure dense search misses exact term matches (Kp values, flare classes, acronyms) |
| **NOAA APIs** | Real, free, no auth — demo always shows live data |
| **APScheduler** | Lightweight scheduler, no Celery/Redis queue needed for this workload |

### Agent parallelism
The Retriever and Solar Analyst run in parallel (both depend on Planner, not on each other).
Risk Assessor waits for both before scoring. This cuts total latency by ~40%.

### RAG document strategy
8 curated documents cover all critical domains. In production, extend with:
- NASA Technical Reports Server documents
- ESA Space Weather Service bulletins (scraped weekly)
- NOAA historical event database (auto-ingested)
- Operator-uploaded mission-specific manuals

---

## API Reference

### POST /api/v1/assess
```json
{
  "mission_name": "Sentinel-3A",
  "orbit_type": "LEO",
  "altitude_km": 814,
  "inclination_deg": 98.65,
  "spacecraft_type": "Earth observation satellite",
  "notes": "Orbit raise maneuver planned in 48 hours"
}
```

Response: Full assessment with advisory, risk scores, citations, agent trace.

### GET /api/v1/solar/current
Returns real-time: solar wind speed/density, Kp index, X-ray flux, magnetic field Bz, active alerts, CME events.

### WebSocket /ws/live
Connect to receive live solar data pushes every 30 seconds.

---

## Fine-tuning (optional)

Prepare training data:
```bash
python -m utils.prepare_finetune --output data/finetune_dataset.jsonl
```

This generates 4 high-quality expert examples. To build a production dataset:
1. Pull historical NOAA event records (go back 10+ years)
2. Match events to documented satellite anomalies from published papers
3. Have a domain expert label risk levels
4. Target 100-500 examples for meaningful fine-tuning

---

## Interview Talking Points

**"Walk me through the architecture"**
> "It's a 5-agent LangGraph DAG. The Planner decomposes the mission query into subtasks and generates RAG search queries. Retriever and Solar Analyst run in parallel — one doing hybrid pgvector+BM25 retrieval over our knowledge base, the other interpreting live NOAA API data. Risk Assessor synthesizes both into structured JSON scores across 5 dimensions. Synthesizer produces the natural language advisory with citations. Total latency is around 8-15 seconds."

**"Why LangGraph over a simple chain?"**
> "Because we need true parallelism — retrieval and solar analysis are independent and both slow, so running them concurrently cuts latency 40%. LangGraph also gives us typed state, conditional routing if we want to add a verification step, and easy observability through the agent_trace field."

**"How does the RAG work?"**
> "Hybrid retrieval — dense cosine similarity via pgvector, plus sparse BM25 keyword matching. Merged with Reciprocal Rank Fusion using a configurable alpha weight. The hybrid approach matters here because space weather terminology has very specific numeric values and acronyms that dense embedding models underweight."

**"What would you improve?"**
> "Real-time fine-tuning on confirmed anomaly reports. Active learning loop where operators flag incorrect assessments, which automatically become training examples. And a streaming response endpoint so the frontend shows each agent completing in real time."
