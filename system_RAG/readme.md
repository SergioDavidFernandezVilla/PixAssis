# PixAssis retrieval and ingestion

The [project README](../readme.md) documents API setup and the ingestion CLI.
This directory owns provider-assisted source ingestion, local embeddings, the
FAISS corpus, and optional CrossEncoder reranking.

Run the CLI from the repository root so its relative paths resolve correctly.

```sh
python -m system_RAG.rag_admin_cli
```

The CLI can select models for ingestion and answer generation separately.
Use public or authorized PDFs and URLs. Ingestion sends extracted text to Groq
and writes source metadata and embeddings under `datasets/`. Use one source per
invocation and restart the API after modifying the dataset. The startup index
is reconstructed from cataloged JSON files.

For retrieval checks without provider calls, use the starter corpus and run the
local ASGI and retrieval benchmarks documented in [benchmarks](../docs/BENCHMARKS.md).
The [architecture guide](../docs/ARCHITECTURE.md) explains data handling, the query
pipeline, and operational limits.
