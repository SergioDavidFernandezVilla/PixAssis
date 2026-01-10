# PixAssis RAG API

Backend RAG (Retrieval-Augmented Generation) listo para producción, con **Hybrid Search**, **re-ranker**, **métricas**, **streaming** y **observabilidad**.

> Enfocado a resolver casos reales: chat privado con documentos, soporte interno y bases de conocimiento empresariales.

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

Crea un archivo `.env` basado en el siguiente ejemplo:

```env
# ── LLM / RAG ─────────────────────────────
GROQ_API_KEY=your_groq_api_key
DEFAULT_MODEL=fast
RERANKER_MODEL=cross-encoder/ms-marco-MiniLM-L-6-v2

# ── Runtime ───────────────────────────────
MAX_RETRIES=3
TIMEOUT=30.0
DEBUG=true

# ── Database (MongoDB) ────────────────────
MONGO_URI=mongodb://localhost:27017
DB_NAME=database
USER=user
PASSWORD=password
```

> ⚠️ **Nota:** nunca subas el archivo `.env` al repositorio. Usa `.env.example` para compartir configuración.

---

## ▶️ Ejecución local

### Backend

> 📦 **Requisito:** se recomienda usar un entorno virtual (`venv`).

Crear y activar el entorno virtual:

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate
```

Instalar dependencias:

```bash
pip install -r requirements.txt
```

Desde la **carpeta raíz `app/`** ejecuta:

```bash
python -m backend.main
```

El backend se levantará en:

```
http://localhost:8000
```

Swagger / OpenAPI:

```
http://localhost:8000/docs
```

### Frontend

En una terminal separada, entra a la carpeta `frontend-rag-ui/` y ejecuta:

```bash
npm install
npm run dev
```

El frontend estará disponible en:

```
http://localhost:3000
```

---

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
