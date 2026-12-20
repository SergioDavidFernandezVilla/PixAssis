# PixAssis benchmarks

## Environment and reproduction

The reference was `9e8cf70` with the benchmark working-tree changes. The web
corpus has two cataloged sources, 58 chunks and 384-dimensional vectors.
The pipeline requests 12 candidates and returns up to three. The harness runs
on CPU, sets one intra-operation thread for PyTorch and FAISS, and fixes
question order. The local numbers use no Groq credits.

The December 9, 2026 measurements used Windows x64, AMD Ryzen 7 8700G,
16 logical processors and 55.7 GiB visible RAM. Software versions were Python
3.12.16, FastAPI 0.166.0, Starlette 1.10.0, FAISS CPU 1.16.1, NumPy 2.5.5,
Sentence Transformers 5.7.0, Transformers 4.57.6, PyTorch 2.8.0+cpu and HTTPX 0.29.0.

Install the Python requirements and CPU torch wheel in the [README](../readme.md).
Install HTTPX for ASGI transport and pytest with coverage for the test suite.

```sh
python -m pip install httpx==0.29.0 pytest==9.2.0 pytest-cov==7.1.0
```

Download these model revisions before running offline. Keep the same `HF_HOME`
for download and measurement. Sequential fetching supports Windows environments
where the process cannot create symlinks.

```python
from huggingface_hub import snapshot_download

models = {
    "sentence-transformers/all-MiniLM-L6-v2": "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
    "cross-encoder/ms-marco-MiniLM-L-6-v2": "233902d25c440f23af6f7d6e94d2946bac0bee0a",
}
for name, revision in models.items():
    snapshot_download(
        name,
        revision=revision,
        allow_patterns=("*.json", "*.txt", "model.safetensors", "1_Pooling/config.json"),
        max_workers=1,
    )
```

For offline pytest, also cache the default
`sentence-transformers/all-MiniLM-L6-v2` reference with the same call and no
revision argument. Run the commands from the repository root. For a JSON report
use `--output` with an existing parent directory. NumPy computes percentiles
using warmed samples.

```sh
python -m scripts.benchmark retrieval --samples 40
python -m scripts.benchmark event-loop --samples 40 --concurrency 2
python -m scripts.benchmark stream-mock --samples 40
python -m pytest -q -c system_RAG/pytest.ini system_RAG/tests --cov=backend --cov=system_RAG --cov-report=term
```

## Method and results

### Local retrieval

The test separates query embedding, FAISS search, CrossEncoder prediction and
total `RAGService.search_only` time. It verifies that reranked order matches
warm-up. The isolated dense path times embedding and FAISS.

All latency figures are in milliseconds. Each row uses 40 samples. The p99
estimates the tail of a small local sample.

| Retrieval | p50 | p95 | p99 |
| --- | ---: | ---: | ---: |
| End-to-end two-stage retrieval | 878.891 | 1234.793 | 1259.433 |
| Embedding | 10.280 | 14.531 | 15.411 |
| FAISS search | 0.029 | 0.072 | 0.081 |
| CrossEncoder prediction | 867.781 | 1219.445 | 1249.097 |
| Dense path, embedding and FAISS | 9.981 | 12.881 | 13.813 |

Service initialization with cached models took 4880.535 ms in the retrieval
process. CrossEncoder inference dominated latency on this corpus.

### Event loop

The test mounts the real router and middleware in an ASGI app with real retrieval
and a mocked generator. It verifies that health and metrics both respond while
retrieval is paused in its worker thread. Separate timed samples run without
that pause, at idle and with concurrent batches of two. Excess time over
`asyncio.sleep(0.001)` is a scheduling proxy.

| Event loop and ASGI requests | p50 | p95 | p99 |
| --- | ---: | ---: | ---: |
| Idle health | 1.000 | 1.453 | 1.834 |
| Idle metrics | 1.260 | 1.799 | 2.161 |
| Idle timer overhead | 12.043 | 12.816 | 14.267 |
| Health during concurrent search | 0.957 | 1.620 | 1.912 |
| Metrics during concurrent search | 1.659 | 2.161 | 2.563 |
| Timer overhead during search | 11.367 | 13.853 | 15.785 |
| Concurrent search, full request | 1180.171 | 1505.188 | 1535.344 |
| Health during concurrent streams | 0.841 | 1.461 | 1.569 |
| Metrics during concurrent streams | 1.654 | 2.829 | 12.753 |
| Timer overhead during streams | 11.480 | 14.892 | 16.432 |
| Concurrent streams, full request | 1158.645 | 1497.095 | 1515.949 |

The maximum observed metrics probe during streams was 18.899 ms.

### Mocked streaming

The test measures first ASGI body fragment and app completion from the real
handler with real retrieval and a mocked provider, in-process without TCP. It
alternates reranking order across paired samples.

| Initial mocked stream with CrossEncoder | p50 | p95 | p99 |
| --- | ---: | ---: | ---: |
| First ASGI body fragment | 898.352 | 1212.190 | 1229.335 |
| ASGI completion | 898.689 | 1212.706 | 1229.682 |

All three initial processes exited with code 0. The local reports were saved to
`.cache/retrieval.json`, `.cache/event-loop.json` and `.cache/stream-mock.json`.

After fixing `use_reranker=false`, the same handler, corpus and queries were used
with 40 requests per mode. All expected mock fragments arrived and 40 measured
requests were counted as reranked.

| Stream comparison | p50 (ms) | p95 (ms) | p99 (ms) |
| --- | ---: | ---: | ---: |
| With reranking, first ASGI fragment | 896.287 | 1185.563 | 1209.885 |
| With reranking, ASGI completion | 896.685 | 1185.891 | 1210.321 |
| Without reranking, first ASGI fragment | 11.449 | 16.382 | 18.124 |
| Without reranking, ASGI completion | 11.766 | 16.969 | 18.520 |

```sh
python -m scripts.benchmark stream-mock --samples 40 --output .cache/stream-reranker-comparison.json
```

### Optional live provider measurements

This run may consume the configured account's quota. It measures the first
client-visible text and full HTTP stream, including retrieval, transport and
any buffering. Configure the key on the server. The documented benchmark did
not run this mode.

```sh
python -m scripts.benchmark stream-groq --base-url http://localhost:8000 --samples 5
```

### Relevance

The [fixed judgments](../scripts/fixtures/relevance.json) cover ten queries,
five in Spanish and five in English, and 18 relevant query–chunk pairs.
A chunk was relevant if it directly helped answer its query. Use
`source_id/doc_id` because IDs are reused between sources.

The baseline uses the top three FAISS neighbors. The CrossEncoder reranks the
top 12 and returns three. Recall divides retrieved relevant chunks by all
judged relevant chunks. Reciprocal rank is the inverse position of the first
relevant result, or zero if the top three has no hit. Queries have equal weight.

| Retrieval | Recall@3 | MRR@3 |
| --- | ---: | ---: |
| FAISS | 0.5417 | 0.5833 |
| FAISS + CrossEncoder | 0.7667 | 0.8500 |
| CrossEncoder difference | +0.2250 | +0.2667 |

| Query | Relevant chunks | FAISS Recall@3 | Reranked Recall@3 | FAISS RR@3 | Reranked RR@3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| es01 · Computing and information processing | 4 | 0.2500 | 0.5000 | 0.3333 | 1.0000 |
| es02 · Operating system and application | 1 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| es03 · Peripheral classification | 1 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| es04 · Learning and decision making | 2 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| es05 · Text analysis for translation | 1 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| en01 · Adding facts without changing weights | 3 | 0.6667 | 0.6667 | 0.5000 | 1.0000 |
| en02 · Dense and sparse representations | 2 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| en03 · Chunk boundaries in code and HTML | 1 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| en04 · Incorrect answers with factual context | 2 | 0.5000 | 0.5000 | 1.0000 | 0.5000 |
| en05 · RAG authors and original architecture | 1 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |

Three queries improved recall and seven were unchanged. In `en04`, the first
relevant item moved from position one to two. Neither approach found a relevant
item for `es05`. This is a small corpus-specific sample with no independent
labeling. Generated-answer quality remains unmeasured.

```sh
python -m scripts.benchmark relevance --output .cache/relevance.json
```

The JSON records rankings, labels and per-query metrics. Relevance evaluation
used local models and made no generation requests.

## Historical verification and open measurements

The recorded FastAPI check with MongoDB 7.0.50 returned HTTP 200 with 58 chunks
and 384 dimensions. Retrieval returned five results. The suite recorded 10
passing tests and three warnings after the reranking fix, versus eight passing
tests and three warnings before it. The UI passed lint and build with Next.js
16.1.1 and Node.js 24.12.0. These are historical observations.

Open measurements include generated-answer grounding, memory and cold startup
on larger corpora, saturation with multiple workers, live Groq TTFT, provider
failures during a stream, and client cancellation.
