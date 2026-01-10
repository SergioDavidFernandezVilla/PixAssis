# PixAssis RAG API

Backend RAG (Retrieval-Augmented Generation) listo para producción, con **Hybrid Search**, **re-ranker**, **métricas**, **streaming** y **observabilidad**.

---

## ✨ Features clave

### 🎯 Core RAG

- 🔎 **Hybrid Search** (FAISS + keyword)
- 🎯 **Re-ranker** configurable
- ⚡ **Streaming en tiempo real**
- 📚 **Múltiples fuentes de datos**
- 🧠 **Respuestas contextuales basadas en embeddings**

### 🔐 Seguridad & Control

- 🔑 **Autenticación opcional** (OAuth Google / GitHub)
- 🚦 **Rate limiting diferenciado**

  - Anónimos: **10 requests / hora**
  - Autenticados: **100 requests / hora**

- 🛡️ **Manejo robusto de errores**

### 🧑‍💻 UX & Producto

- 💬 **Interfaz conversacional**
- 🕓 **Historial de conversaciones persistente**
- 🔄 **Streaming de respuestas**
- ⏳ **Estados de carga y error claros**

---

## 🧱 Arquitectura (high-level)

```
Client
  └── API (FastAPI)
        ├── Routers (ask, search, metrics, health)
        ├── RAGService (singleton)
        │     ├── Embedder
        │     ├── HybridFaissStore (+ reranker)
        │     └── LLM client
        └── Metrics / State
```

---

## 🚀 Endpoints principales

- `GET /api/health` — Health check
- `POST /api/ask` — Q&A RAG
- `POST /api/ask/streaming` — Streaming
- `POST /api/search` — Búsqueda sin generación
- `POST /api/reload` — Recarga de fuentes
- `GET /api/stats` — Stats del RAG
- `GET /api/metrics` — Métricas agregadas
- `GET /api/metrics/recent` — Requests recientes
- `GET /api/dashboard` — Dashboard

---

## 🧪 Casos de uso

- Chat privado con PDFs, webs y documentos internos
- Soporte técnico interno para equipos
- Base de conocimiento empresarial
- Demo pública controlada (modo anónimo)
- Optimización y auditoría de RAG existente

---

## ⚙️ Configuración

Crea `.env` basado en:

```
LLM_MODEL=
RERANKER_MODEL=cross-encoder/ms-marco-MiniLM-L-6-v2
TOP_K=3
INITIAL_K=12
```

---

## ▶️ Ejecución local

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

Swagger:

```
http://localhost:8000/docs
```

---

## 📈 Métricas

- Tiempo promedio de respuesta
- Docs recuperados
- Uso de re-ranker
- Queries por hora

Diseñado para extender a Prometheus / Grafana.

---

## 🚀 Modos de operación

### 🧪 Demo Mode (Anónimo)

- Acceso sin registro
- Ideal para pruebas rápidas y demos
- Rate limit: **10 requests / hora**

### 🔐 Full Mode (Autenticado)

- OAuth con Google / GitHub
- Historial persistente
- Rate limit: **100 requests / hora**

---

## 🧊 Estado del proyecto

**Congelado (estable)** — listo para demos, freelancing y despliegue.

Nuevas features se agregan únicamente bajo requerimientos reales de cliente.

---

## 📬 Contacto

Proyecto demostrativo para trabajos freelance y consultoría en sistemas RAG.
