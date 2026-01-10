# PixAssis RAG API

Sistema RAG (Retrieval-Augmented Generation) listo para producción con búsqueda híbrida, re-ranking, métricas, streaming y un CLI administrativo para ingestión de datasets.

Diseñado para casos de uso reales: chat privado con documentos, sistemas de soporte interno y bases de conocimiento empresariales.

## ✨ Características Clave

### 🎯 Core RAG

- 🔎 Búsqueda híbrida (FAISS + semántica / palabras clave)
- 🎯 Re-Ranker con Cross-Encoder
- ⚡ Respuestas en streaming en tiempo real
- 📚 Soporte multi-fuente de documentos
- 🧠 Respuestas contextuales vía embeddings

### 🔐 Seguridad & Control

- 🔑 OAuth opcional (Google / GitHub)
- 🚦 Rate limiting
  - Anónimos: 10 req/hora
  - Autenticados: 100 req/hora
- 🛡️ Manejo robusto de errores

### 📊 Observabilidad

- Métricas de latencia
- Uso de re-ranker
- Queries por hora
- Listo para Prometheus / Grafana

### 🛠️ CLI Administrativo (Ingestión de Datos)

- Agregar datasets sin redeploy
- Crawling de sitios web con CrawlerAI + LLM
- Ingestión de PDFs, páginas web y fuentes personalizadas
- Reconstrucción de índices vectoriales de forma interactiva

## 🧱 Arquitectura

### API de Alto Nivel

```
Cliente (Web UI)
└── API (FastAPI)
    ├── Routers (ask, search, metrics, health)
    ├── RAGService (singleton)
    │   ├── Embedder
    │   ├── HybridFaissStore (+ Re-Ranker)
    │   └── LLM Client
    └── Metrics / State
```

### Sistema Core RAG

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

## 🚀 Endpoints de la API

- `GET /api/health`
- `POST /api/ask`
- `POST /api/ask/streaming`
- `POST /api/search`
- `POST /api/reload`
- `GET /api/stats`
- `GET /api/metrics`
- `GET /api/metrics/recent`
- `GET /api/dashboard`

## ⚙️ Configuración del Entorno

Crea un archivo `.env`:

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

## ▶️ Ejecución Local

### Backend

> ⚠️ **Es obligatorio usar entorno virtual**

```bash
python -m venv venv
source venv/bin/activate  # Linux / macOS
venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

Desde la raíz `app/`:

```bash
python -m backend.main
```

**Backend disponible en:**

- http://localhost:8000

**Documentación de la API:**

- http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

**Frontend:**

- http://localhost:3000

## 🧠 CLI Administrativo – Gestión de Datasets

> Debe ejecutarse desde la raíz del proyecto con venv activado

```bash
python -m system_rag.rag_admin_cli
```

**Capacidades:**

- Agregar nuevas fuentes de datos
- Crawling de sitios web con IA
- Reconstruir índices FAISS
- Gestionar datasets activos de forma interactiva

## 🧪 Casos de Uso

- Chat privado con documentos
- Bots de soporte interno
- Bases de conocimiento empresariales
- Demos públicas controladas
- Auditoría y optimización de RAG

## 🧊 Estado del Proyecto

**Estable / Congelado**

Listo para producción, demos, freelancing y despliegues.

## 📬 Contacto

Proyecto de demostración para trabajo freelance y consultoría en RAG.
