"""Measure PixAssis retrieval and in-process ASGI streaming on a fixed corpus."""

import argparse
import asyncio
import io
import json
import os
import platform
from collections import defaultdict
from contextlib import redirect_stdout
from importlib.metadata import version
from pathlib import Path
from statistics import mean
from threading import Event, get_ident
from time import perf_counter
from urllib.parse import urlencode

import httpx
import numpy as np

MODEL_REVISIONS = {
    "sentence-transformers/all-MiniLM-L6-v2": "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
    "cross-encoder/ms-marco-MiniLM-L-6-v2": "233902d25c440f23af6f7d6e94d2946bac0bee0a",
}
QUERIES = (
    "What is the difference between supervised and unsupervised learning?",
    "¿Qué es la inteligencia artificial?",
    "How does a neural network learn from data?",
    "¿Cuáles son las aplicaciones del aprendizaje automático?",
)
MOCK_CHUNKS = ("mock ", "answer")
RELEVANCE_JUDGMENTS = Path("scripts/fixtures/relevance.json")


def elapsed_ms(start):
    return (perf_counter() - start) * 1000


def percentiles(samples):
    return {
        "samples": len(samples),
        **{
            f"p{p}_ms": round(float(np.percentile(samples, p)), 3)
            for p in (50, 95, 99)
        },
        "max_ms": round(max(samples), 3),
    }


class MockProvider:
    model_name = "mock"

    def generate(self, context, question, stream=False):
        return iter(MOCK_CHUNKS) if stream else "".join(MOCK_CHUNKS)


def without_progress(callback):
    def run(*args, **kwargs):
        kwargs["show_progress_bar"] = False
        return callback(*args, **kwargs)

    return run


def make_service(corpus_index, embedding_path, reranker_path):
    from system_RAG.embeddings.embedder import Embedder
    from system_RAG.rag.pipeline.func_pipeline import RAGPipeline
    from system_RAG.services.llm_user.rag_user import (
        RAGMetrics,
        RAGService,
        RAGServiceConfig,
    )
    from system_RAG.utils.functions.datasets.load_selected.func_load_selected import (
        load_selected_datasets,
    )
    from system_RAG.vectorstore.databases import HybridFaissStore

    sources = json.loads(corpus_index.read_text(encoding="utf-8"))
    docs, vectors = load_selected_datasets(sources)
    expected_chunks = sum(
        len(json.loads(Path(source["filename"]).read_text(encoding="utf-8")))
        for source in sources
    )
    if not docs or len(docs) != expected_chunks or len(vectors) != expected_chunks:
        raise ValueError("Corpus is empty or a source was only partially loaded")

    service = RAGService.__new__(RAGService)
    service.config = RAGServiceConfig()
    service.metrics = RAGMetrics()
    service.embedder = Embedder(embedding_path)
    service.embedder.model.encode = without_progress(service.embedder.model.encode)
    service.llm = MockProvider()
    service.docs = [doc["content"] for doc in docs]
    service.store = HybridFaissStore(len(vectors[0]), reranker_path)
    service.store.reranker.predict = without_progress(service.store.reranker.predict)
    service.store.add_db_vector(vectors, list(range(len(docs))), docs)
    service.rag = RAGPipeline(service.embedder, service.store, service.llm, service.docs)
    return service, len(sources)


class TimedIndex:
    def __init__(self, index, time_call):
        self.index = index
        self.search = time_call("faiss", index.search)

    @property
    def ntotal(self):
        return self.index.ntotal


def retrieval(service, samples):
    durations = defaultdict(list)

    def time_call(stage, callback):
        def timed(*args, **kwargs):
            start = perf_counter()
            result = callback(*args, **kwargs)
            durations[stage].append(elapsed_ms(start))
            return result

        return timed

    service.embedder.get_embeddings = time_call("embedding", service.embedder.get_embeddings)
    service.store.index = TimedIndex(service.store.index, time_call)
    service.store.reranker.predict = time_call("cross_encoder", service.store.reranker.predict)
    search = time_call("retrieval_two_stage", service.search_only)
    warm_ranks = {}
    for question in QUERIES:
        warm_ranks[question] = [doc["content"] for doc in search(question)]
    durations.clear()
    for sample in range(samples):
        question = QUERIES[sample % len(QUERIES)]
        documents = search(question)
        if not documents or [doc["content"] for doc in documents] != warm_ranks[question]:
            raise RuntimeError("Rankings changed between warm-up and replay")

    # Compare the isolated embedding + native FAISS stages as well as the full pipeline.
    dense = defaultdict(list)
    for sample in range(samples):
        question = QUERIES[sample % len(QUERIES)]
        start = perf_counter()
        vector = service.embedder.get_embeddings([question])
        service.store.index.search(np.asarray(vector, dtype=np.float32), service.config.top_k)
        dense["embedding_plus_faiss"].append(elapsed_ms(start))
        dense["embedding"].append(durations["embedding"].pop())
        dense["faiss"].append(durations["faiss"].pop())
    return {
        "two_stage": {name: percentiles(values) for name, values in durations.items()},
        "dense_only_components": {name: percentiles(values) for name, values in dense.items()},
        "reranked_order_replayed": True,
    }


def relevance(service):
    def chunk_id(metadata):
        return f"{metadata['source_id']}/{metadata['id']}"

    judgments = json.loads(RELEVANCE_JUDGMENTS.read_text(encoding="utf-8"))
    corpus_ids = {chunk_id(metadata) for metadata in service.store.metadata}
    if len(corpus_ids) != len(service.store.metadata):
        raise ValueError("The relevance corpus contains duplicate chunk identities")
    if not judgments or len({item['id'] for item in judgments}) != len(judgments):
        raise ValueError("Relevance judgments must have distinct query IDs")

    rows = []
    for item in judgments:
        expected = set(item["relevant"])
        if not expected or not expected <= corpus_ids or len(expected) != len(item["relevant"]):
            raise ValueError(f"Invalid relevance labels for {item['id']}")
        row = dict(item)
        for mode, enabled in (("faiss", False), ("cross_encoder", True)):
            results = service.rag.search_only(
                item["query"], k=3, use_reranker=enabled, initial_k=service.config.initial_k,
            )
            ranking = [chunk_id(result["metadata"]) for result in results]
            if len(ranking) != 3 or len(set(ranking)) != 3:
                raise RuntimeError(f"Expected three distinct results for {item['id']} in {mode}")
            row[mode] = {
                "ranking": ranking,
                "recall_at_3": len(expected.intersection(ranking)) / len(expected),
                "reciprocal_rank_at_3": next(
                    (1 / rank for rank, doc_id in enumerate(ranking, 1) if doc_id in expected), 0.0,
                ),
            }
        rows.append(row)

    return {
        "judgments": RELEVANCE_JUDGMENTS.as_posix(),
        "queries": len(rows),
        "aggregate": {
            mode: {
                "recall_at_3": mean(row[mode]["recall_at_3"] for row in rows),
                "mrr_at_3": mean(row[mode]["reciprocal_rank_at_3"] for row in rows),
            }
            for mode in ("faiss", "cross_encoder")
        },
        "per_query": rows,
    }


def benchmark_app(service):
    from fastapi import FastAPI

    from backend.auth.dependencies import get_current_user
    from backend.core import state
    from backend.middleware.metrics_middleware import MetricsMiddleware
    from backend.routes.chat.chat_router import router

    # Dedicated process, real route and middleware, no database lifespan.
    state.rag_service = service
    app = FastAPI()
    app.add_middleware(MetricsMiddleware)
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: {
        "id": "benchmark",
        "type": "authenticated",
        "rate_limit": 100_000,
    }
    return app


async def event_loop(service, samples, concurrency):
    app = benchmark_app(service)
    fixed_question = {"question": QUERIES[0]}
    probes = ("/api/health", "/api/metrics")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://benchmark") as client:
        loop_thread = get_ident()
        entered, release = Event(), Event()
        original_encode = service.embedder.get_embeddings
        observed_threads = []

        def gated_encode(documents):
            observed_threads.append(get_ident())
            entered.set()
            if get_ident() != loop_thread and not release.wait(5):
                raise TimeoutError("HTTP probes did not release the retrieval worker")
            return original_encode(documents)

        # Hold the real embedding call until both probes complete. A route that
        # runs it on the event loop cannot pass the thread or overlap assertions.
        service.embedder.get_embeddings = gated_encode
        stream_task = asyncio.create_task(
            client.post("/api/ask/streaming", params=fixed_question)
        )
        try:
            async with asyncio.timeout(5):
                while not entered.is_set():
                    await asyncio.sleep(0.001)
                if observed_threads[0] == loop_thread or stream_task.done():
                    raise RuntimeError("Streaming retrieval ran on the event loop")
                for path in probes:
                    (await client.get(path)).raise_for_status()
                if stream_task.done():
                    raise RuntimeError("Probe did not overlap streaming retrieval")
        finally:
            release.set()
            response = await stream_task
            service.embedder.get_embeddings = original_encode
        response.raise_for_status()

        async def measure_load(route=None):
            timings = defaultdict(list)
            requests = []

            async def background_request(question):
                start = perf_counter()
                response = await client.post(route, params={"question": question})
                response.raise_for_status()
                timings["background_requests"].append(elapsed_ms(start))

            for sample in range(samples):
                if route and sample % concurrency == 0:
                    count = min(concurrency, samples - sample)
                    requests = [
                        asyncio.create_task(background_request(QUERIES[(sample + i) % len(QUERIES)]))
                        for i in range(count)
                    ]
                    await asyncio.sleep(0)
                for path in probes:
                    start = perf_counter()
                    (await client.get(path)).raise_for_status()
                    timings[path].append(elapsed_ms(start))
                before_yield = perf_counter()
                await asyncio.sleep(0.001)
                timings["event_loop_sleep_overshoot"].append(max(0, elapsed_ms(before_yield) - 1))
                if requests and ((sample + 1) % concurrency == 0 or sample + 1 == samples):
                    await asyncio.gather(*requests)
                    requests = []
            return {name: percentiles(values) for name, values in timings.items()}

        # Give both routes a warm request before collecting latency samples.
        (await client.post("/api/search", params=fixed_question)).raise_for_status()
        return {
            "stream_retrieval_off_event_loop": True,
            "both_probes_completed_while_retrieval_held": True,
            "concurrency": concurrency,
            "idle": await measure_load(),
            "under_search": await measure_load("/api/search"),
            "under_streaming": await measure_load("/api/ask/streaming"),
        }


async def stream_mock(service, samples):
    app = benchmark_app(service)

    async def capture(question, use_reranker):
        start = perf_counter()
        stamps = []
        body = bytearray()
        request_received = False
        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.4"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/api/ask/streaming",
            "query_string": urlencode({
                "question": question, "use_reranker": str(use_reranker).lower(),
            }).encode(),
            "headers": [],
            "client": ("127.0.0.1", 10000),
            "server": ("benchmark", 80),
        }

        async def receive():
            nonlocal request_received
            if request_received:
                await asyncio.Future()
            request_received = True
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message):
            if message["type"] == "http.response.start" and message["status"] != 200:
                raise RuntimeError(f"Unexpected status {message['status']}")
            if message["type"] == "http.response.body" and message.get("body"):
                stamps.append(elapsed_ms(start))
                body.extend(message["body"])

        await app(scope, receive, send)
        if body.decode() != "".join(MOCK_CHUNKS) or len(stamps) != len(MOCK_CHUNKS):
            raise RuntimeError("Mock stream did not transmit the expected fragments")
        return stamps[0], elapsed_ms(start)

    for question in QUERIES:
        await capture(question, True)
        await capture(question, False)

    timings = {True: ([], []), False: ([], [])}
    reranked_before = service.metrics.reranker_usage_count
    for sample in range(samples):
        question = QUERIES[sample % len(QUERIES)]
        modes = (True, False) if sample % 2 == 0 else (False, True)
        for use_reranker in modes:
            first, complete = await capture(question, use_reranker)
            first_body, total = timings[use_reranker]
            first_body.append(first)
            total.append(complete)

    if service.metrics.reranker_usage_count - reranked_before != samples:
        raise RuntimeError("Unexpected number of reranked streaming requests")
    return {
        "with_reranking" if enabled else "without_reranking": {
            "first_asgi_body": percentiles(first_body),
            "asgi_completion": percentiles(total),
        }
        for enabled, (first_body, total) in timings.items()
    }


async def stream_groq(base_url, samples):
    first_body, total = [], []
    async with httpx.AsyncClient(base_url=base_url, timeout=60, trust_env=False) as client:
        for sample in range(samples):
            question = QUERIES[sample % len(QUERIES)]
            start = perf_counter()
            first = None
            async with client.stream("POST", "/api/ask/streaming", params={"question": question}) as response:
                response.raise_for_status()
                async for fragment in response.aiter_text():
                    if fragment and first is None:
                        first = elapsed_ms(start)
            if first is None:
                raise RuntimeError("The provider stream returned an empty body")
            first_body.append(first)
            total.append(elapsed_ms(start))
    return {
        "mode": "stream-groq",
        "network_and_provider_dependent": True,
        "first_http_text": percentiles(first_body),
        "http_completion": percentiles(total),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("retrieval", "relevance", "event-loop", "stream-mock", "stream-groq"))
    parser.add_argument("--corpus-index", type=Path, default=Path("datasets/web/sources/web_index.json"))
    parser.add_argument("--samples", type=int, default=40)
    parser.add_argument("--concurrency", type=int, default=2)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--base-url", default="http://localhost:8000")
    args = parser.parse_args()
    if args.samples < 1 or args.concurrency < 1:
        parser.error("--samples and --concurrency must be positive")
    if args.corpus_index.is_absolute():
        parser.error("--corpus-index must be relative to the project root")

    if args.mode == "stream-groq":
        report = asyncio.run(stream_groq(args.base_url, args.samples))
    else:
        report = local_report(args)
    output = json.dumps(report, indent=2)
    if args.output:
        args.output.write_text(output + "\n", encoding="utf-8")
    print(output)


def local_report(args):
    # Set before importing libraries that may initialize native thread pools or
    # contact the model hub. A missing local model makes the run fail explicitly.
    os.environ.update({
        "CUDA_VISIBLE_DEVICES": "",
        "HF_HUB_OFFLINE": "1",
        "TOKENIZERS_PARALLELISM": "false",
        "OMP_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "TQDM_DISABLE": "1",
    })
    import faiss
    import torch
    from huggingface_hub import snapshot_download

    faiss.omp_set_num_threads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    embedding_path, reranker_path = (
        snapshot_download(name, revision=revision, local_files_only=True)
        for name, revision in MODEL_REVISIONS.items()
    )
    # Keep the application's verbose diagnostics out of the JSON output.
    with redirect_stdout(io.StringIO()):
        setup_start = perf_counter()
        service, sources = make_service(args.corpus_index, embedding_path, reranker_path)
        setup_ms = elapsed_ms(setup_start)
        if args.mode == "retrieval":
            measurements = retrieval(service, args.samples)
        elif args.mode == "relevance":
            measurements = relevance(service)
        elif args.mode == "event-loop":
            measurements = asyncio.run(event_loop(service, args.samples, args.concurrency))
        else:
            measurements = asyncio.run(stream_mock(service, args.samples))

    return {
        "mode": args.mode,
        "system": platform.system(),
        "machine": platform.machine(),
        "logical_cpus": os.cpu_count(),
        "python": platform.python_version(),
        "dependencies": {
            name: version(name)
            for name in (
                "fastapi", "starlette", "faiss-cpu", "numpy", "torch",
                "sentence-transformers", "transformers", "httpx",
            )
        },
        "model_revisions": MODEL_REVISIONS,
        "corpus_index": args.corpus_index.as_posix(),
        "sources": sources,
        "chunks": len(service.docs),
        "dimension": service.store.dimension,
        "top_k": service.config.top_k,
        "initial_k": service.config.initial_k,
        "cached_setup_ms": round(setup_ms, 3),
        "measurements": measurements,
    }


if __name__ == "__main__":
    main()
