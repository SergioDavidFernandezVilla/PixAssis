PixAssis RAG API

Sistema RAG (Retrieval-Augmented Generation) listo para producción con búsqueda híbrida, re-ranker, métricas, streaming y un CLI administrativo para ingestión de datasets.

Diseñado para casos reales: chat privado con documentos, soporte interno y bases de conocimiento empresariales.

✨ Features clave
🎯 Core RAG

🔎 Búsqueda híbrida (FAISS + semántica)

🎯 Re-ranker con Cross-Encoder

⚡ Streaming en tiempo real

📚 Múltiples fuentes de datos

🧠 Respuestas contextuales con embeddings

🔐 Seguridad & Control

🔑 OAuth opcional (Google / GitHub)

🚦 Rate limiting

Anónimos: 10 req/hora

Autenticados: 100 req/hora

🛡️ Manejo robusto de errores

📊 Observabilidad

Métricas de latencia

Uso de re-ranker

Queries por hora

Listo para Prometheus / Grafana

🛠️ CLI Administrativo (Ingestión)

Agregar datasets sin redeploy

Crawling de sitios con CrawlerAI + LLM

Ingestión de PDFs y webs

Reconstrucción de índices vectoriales

🧱 Arquitectura
API
Cliente (UI)
└── API (FastAPI)
├── Routers (ask, search, metrics, health)
├── RAGService (singleton)
│ ├── Embedder
│ ├── HybridFaissStore (+ re-ranker)
│ └── LLM Client
└── Metrics / State

Core RAG
system_rag/
├── config/
├── embeddings/
├── ingest/
├── llm/
├── rag/
├── services/
│ └── rag_user (RAGService)
├── vectorstore/
├── tests/
├── utils/
└── rag_admin_cli.py

▶️ Ejecución local
Backend

⚠️ Es obligatorio usar entorno virtual

python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

Desde la carpeta raíz app/:

python -m backend.main

CLI Administrativo

Desde la raíz del proyecto con venv activo:

python -m system_rag.rag_admin_cli

🧪 Casos de uso

Chat privado con documentos

Soporte interno

Base de conocimiento empresarial

Demos públicas controladas

Auditoría y optimización de RAG

🧊 Estado del proyecto

Estable y listo para producción, demos y freelancing.
