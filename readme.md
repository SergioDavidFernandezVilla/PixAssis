# PixAssis RAG API

Production-ready Retrieval-Augmented Generation (RAG) system with Hybrid Search, re-ranking, metrics, streaming, and an administrative CLI for dataset ingestion.

Designed for real-world use cases: private document chat, internal support systems, and enterprise knowledge bases.

## ✨ Key Features

### 🎯 Core RAG

- 🔎 Hybrid Search (FAISS + semantic / keyword)
- 🎯 Cross-Encoder Re-Ranker
- ⚡ Real-time streaming responses
- 📚 Multi-source document support
- 🧠 Context-aware answers via embeddings

### 🔐 Security & Control

- 🔑 Optional OAuth (Google / GitHub)
- 🚦 Rate limiting
  - Anonymous: 10 req/hour
  - Authenticated: 100 req/hour
- 🛡️ Robust error handling

### 📊 Observability

- Latency metrics
- Re-ranker usage
- Queries per hour
- Ready for Prometheus / Grafana

### 🛠️ Admin CLI (Dataset Ingestion)

- Add datasets without redeploy
- Crawl websites using CrawlerAI + LLM
- Ingest PDFs, web pages, and custom sources
- Rebuild vector indexes interactively

## 🧱 Architecture

### High-Level API

```
Client (Web UI)
└── API (FastAPI)
    ├── Routers (ask, search, metrics, health)
    ├── RAGService (singleton)
    │   ├── Embedder
    │   ├── HybridFaissStore (+ Re-Ranker)
    │   └── LLM Client
    └── Metrics / State
```

### Core RAG System

```
system_rag/
├── config/
├── embeddings/
├── ingest/
├── llm/
├── rag/
├── services/
│   └── rag_user (RAGService singleton)
├── vectorstore/
├── tests/
├── utils/
└── rag_admin_cli.py
```

## 🚀 API Endpoints

- `GET /api/health`
- `POST /api/ask`
- `POST /api/ask/streaming`
- `POST /api/search`
- `POST /api/reload`
- `GET /api/stats`
- `GET /api/metrics`
- `GET /api/metrics/recent`
- `GET /api/dashboard`

## ⚙️ Environment Setup

Create a `.env` file:

```env
GROQ_API_KEY=your_api_key
DEFAULT_MODEL=fast
RERANKER_MODEL=cross-encoder/ms-marco-MiniLM-L-6-v2

MAX_RETRIES=3
TIMEOUT=30.0
DEBUG=true

MONGO_URI=mongodb://localhost:27017
DB_NAME=database
USER=user
PASSWORD=password
```

## ▶️ Run Locally

### Backend

> ⚠️ **Virtual environment required**

```bash
python -m venv venv
source venv/bin/activate  # Linux / macOS
venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

From the `app/` root:

```bash
python -m backend.main
```

**Backend available at:**

- http://localhost:8000

**API Docs:**

- http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

**Frontend:**

- http://localhost:3000

## 🧠 Admin CLI – Dataset Management

> Must be executed from project root with venv activated

```bash
python -m system_rag.rag_admin_cli
```

**Capabilities:**

- Add new data sources
- Crawl websites with AI
- Rebuild FAISS indexes
- Manage active datasets interactively

## 🧪 Use Cases

- Private document chat
- Internal support bots
- Enterprise knowledge bases
- Controlled public demos
- RAG auditing & optimization

## 🧊 Project Status

**Stable / Frozen**

Production-ready for demos, freelancing, and deployments.

## 📬 Contact

Demonstration project for freelance work and RAG consulting.
