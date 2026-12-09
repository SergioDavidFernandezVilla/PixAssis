# PixAssis RAG API

PixAssis indexes technical documents and web pages for question answering. It uses **two-stage dense retrieval with FAISS and a CrossEncoder** and can return Groq responses as plain-text HTTP streams. The repository includes a FastAPI service, an interactive ingestion CLI, and a Next.js chat UI.

[Español](README.es.md) · [Architecture and threat model](docs/ARCHITECTURE.md) · [Benchmarks](docs/BENCHMARKS.md)

```mermaid
flowchart LR
    Source[PDF or web page] --> Extract[Text extraction]
    Extract --> Segment[Chunking with Groq]
    Segment --> Embed[Sentence Transformers]
    Embed --> JSON[Local JSON with text and vectors]
    JSON --> FAISS[In-memory FAISS index]
    Question --> QueryEmbed[Query embedding]
    QueryEmbed --> FAISS
    FAISS --> Rank[CrossEncoder reranking]
    Rank --> Context[Retrieved context]
    Context --> Gen[Groq generation]
    Gen --> UI[FastAPI response or text stream]
    NextAuth[NextAuth sessions] --> Mongo[(MongoDB)]
    Conversations[Conversation API] --> Mongo
```

## Run the API locally

Start with Python 3.12 and a local MongoDB instance. Run these commands from the repository root. Use the activation command for your platform, or call the virtual environment’s Python directly.

If you use Docker, keep this MongoDB container running in a separate terminal.

```sh
docker run --rm --publish 127.0.0.1:27017:27017 mongo:7.0
```

```sh
python -m venv .venv
# PowerShell: .venv/Scripts/Activate.ps1
# Bash: source .venv/bin/activate
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env`. Set `MONGO_URI` to your development server’s connection string and set `DB_NAME` to a dedicated database. `GROQ_API_KEY` is needed when constructing the SDK client. For a local smoke check limited to health and retrieval, a throwaway placeholder suffices because these routes never call Groq. Use real credentials only for an authorized generation or ingestion run.

```sh
python -m backend.main
```

In a second terminal, use `curl` (`curl.exe` in PowerShell). The indexed starter corpus is already included. The first boot may download model weights.

```sh
curl --fail --silent --show-error http://localhost:8000/api/health
curl --fail --silent --show-error --request POST --get --data-urlencode "question=What is artificial intelligence?" http://localhost:8000/api/search
```

With authorized provider access, send an answer request with:

```sh
curl --no-buffer --fail --request POST --get --data-urlencode "question=What is artificial intelligence?" http://localhost:8000/api/ask/streaming
```

`/docs` lists the registered API. `/api/reload` returns `501` after its existing request checks. Restart the API to load a changed corpus. Bulk conversation deletion also returns `501`. The frontend’s clear-history action deletes browser-local history.

## Ingest a source

```sh
python -m system_RAG.rag_admin_cli
```

Select a model and active source, enter `agregar`, then choose web or PDF. Enter a public URL or a repository-relative path to one of the sample files in `pdf/` and finish input with `salir`. For web ingestion, first run `crawl4ai-setup` to prepare the browser. Ingestion sends extracted text to Groq and writes datasets under `datasets/`. Ingest one source per command invocation because the current batch code only registers the last successful source. Restart FastAPI to load the new content.

The CLI accepts free-text queries and the commands `fuentes`, `agregar`, `cambiar`, `modelo`, `info-modelo`, `reranker`, `stats`, `ayuda`, `debug`, and `salir`.

## Run the UI

Use Node.js `>=20.9.0`. Copy `frontend/rag-ui/.env.example` to `frontend/rag-ui/.env.local` and configure MongoDB, the NextAuth secret, and the OAuth providers. The streaming hook connects to the local API on port `8000`.

```sh
cd frontend/rag-ui
npm ci
npm run dev
```

The UI defaults to port `3000`. NextAuth handles the web session. FastAPI’s Bearer handling is a demo stub, so keep both services within a trusted development environment.

## Benchmarks

Warmed runs used a 58-chunk corpus, cached models, and 40 samples per measurement on a local CPU. The full [benchmark results and commands](docs/BENCHMARKS.md) include p50, p95, p99, and the concurrent probe methodology.

| Measurement | p95 |
| --- | ---: |
| Two-stage retrieval | 1234.793 ms |
| `/api/health` with two concurrent mock streams | 1.461 ms |
| `/api/metrics` with two concurrent mock streams | 2.829 ms |
| First ASGI body fragment with a mock provider | 1212.190 ms |

The mock stream includes retrieval and ASGI overhead. Provider TTFT and end-to-end network latency remain unmeasured.

The flat FAISS index is simple to rebuild from JSON and performs an exact scan. The CrossEncoder reranks only the retrieved candidates, adding inference cost per query. MongoDB stores application records separately from the vector corpus.
