# PixAssis architecture

## Ingestion and persistence

The administration CLI accepts URLs and PDFs. `WEBIngestion` extracts Markdown
through Crawl4AI and `PDFIngestion` extracts page text through PyPDF2.
`LLmIngestion` splits text at word boundaries with a 7,000-character target and
asks Groq to return structured documents. Sentence Transformers embeds the
result. The CLI writes source content, vectors, and metadata to JSON and updates
the per-type catalog and master index. A multi-input invocation registers only
the last successful source in the current implementation.

At startup `RAGService` reads the web and PDF catalogs and reconstructs a FAISS
`IndexFlatL2` from referenced JSON files. The master catalog aggregates sources.
`HybridFaissStore.save()` can also write a FAISS index and Python metadata. Only
load metadata generated locally or obtained from a trusted source. FastAPI
builds from JSON at startup.

MongoDB stores application records separately. The Motor conversation collection
has indexes for user ID, timestamp, user plus descending timestamp, and session
ID. The `expires_at` field lacks a TTL index. Query routes do not persist their
results in that collection. NextAuth uses database sessions through MongoDB
and the React client stores visible history in browser local storage.

## Retrieval and streaming

1. Embed the query with `all-MiniLM-L6-v2`. The starter corpus has 384-dimensional vectors.
2. Search all vectors by L2 distance. The service requests 12 candidates.
3. Rerank candidates with `cross-encoder/ms-marco-MiniLM-L-6-v2` and return up to three by default.
4. Return retrieved chunks at `/api/search`. The answer routes compose context for
   generation. `/api/ask/streaming` emits plain-text HTTP chunks that the UI reads
   using `ReadableStream` and `TextDecoder`.

The answer routes accept `use_reranker=false`. That mode preserves FAISS order
and uses `1 / (1 + distance)` as the displayed score. The response structure
stays consistent and the reranker counter tracks requests that used the model.

## Concurrency and lifecycle

The FastAPI lifespan initializes one RAG service per process. Synchronous query
operations are dispatched to the thread pool. Streaming first constructs a
generator through the pool. ASGI subsequently consumes the synchronous
iterator. The two stages contend for CPU and thread resources, and cancellation
may leave ongoing native inference to finish.

Restart the API to load a new snapshot. The reload route currently returns
HTTP 501. Dataset and catalog publishing involves multiple JSON writes, so
finish ingestion before restarting readers. Workers each hold their own
models, index, request limits, and metrics. The health endpoint confirms RAG
availability. A failed MongoDB startup ping is logged, so use a separate
database check for conversation storage.

## Observability

Request middleware measures to response start. It reports p95 and p99 from
the process-local window, which defaults to 60 minutes and up to 1,000 requests.
It counts HTTP statuses at or above 400 as errors. The streaming middleware
measurement ends before the body has finished. It does not report dedicated
post-header failures or disconnects. Internal averages approximate retrieved
count using the requested `top_k`; stage timing remains incomplete.

## Operating limits

Run PixAssis inside a trusted development environment. Web sessions and the
development API have separate identity boundaries. The demo does not provide a
production authorization layer for conversation routes. History cleared in the
web UI is local to that browser. Bulk conversation deletion returns HTTP 501.

Ingest only public or authorized documents. Sources are sent to the configured
generation provider, and arbitrary sources should be processed in an isolated
environment with egress and resource limits. Retrieved text can contain
untrusted instructions. Review generated answers and their sources.

The flat index scans all stored vectors and the CrossEncoder adds per-candidate
inference work. Review the [benchmark scope](BENCHMARKS.md) before extrapolating
memory, latency, or retrieval quality to larger corpora and multiple workers.
