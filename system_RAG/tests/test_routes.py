from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.auth.dependencies import get_current_user
from backend.core import state
from backend.routes.chat.chat_router import router
from system_RAG.rag.pipeline.func_pipeline import RAGPipeline
from system_RAG.services.llm_user.rag_user import (
    RAGMetrics,
    RAGService,
    RAGServiceConfig,
)
from system_RAG.vectorstore.databases import HybridFaissStore


def test_reload_requires_identity_and_reports_disabled(monkeypatch):
    app = FastAPI()
    app.include_router(router)
    monkeypatch.setattr(state, "rag_service", object())

    with TestClient(app) as client:
        assert client.post("/api/reload").status_code == 403
        app.dependency_overrides[get_current_user] = lambda: {"type": "authenticated"}
        response = client.post("/api/reload")

    assert response.status_code == 501
    assert "Reinicia la API" in response.json()["detail"]


def test_bulk_delete_is_disabled_without_writing_to_database(monkeypatch):
    monkeypatch.setenv("MONGO_URI", "mongodb://127.0.0.1:27017")
    monkeypatch.setenv("DB_NAME", "pixassis_test")
    from backend.routes.chat.crud import chat_crud

    delete_one = AsyncMock(side_effect=AssertionError("Unexpected database delete"))
    monkeypatch.setattr(chat_crud, "func_delete_conversation_by_id", delete_one)
    app = FastAPI()
    app.include_router(chat_crud.router)

    with TestClient(app) as client:
        response = client.delete("/api/conversations/test-user")

    assert response.status_code == 501
    delete_one.assert_not_awaited()


@pytest.mark.parametrize("route", ["/api/ask", "/api/ask/streaming"])
def test_ask_without_reranker_uses_faiss_context(monkeypatch, route):
    docs = ["Distant chunk", "Nearest chunk"]
    store = HybridFaissStore(dimension=2)
    store.add_db_vector([[3, 3], [0, 0]], metadata=[{"title": "Far"}, {"title": "Near"}])
    store.reranker = Mock()
    embedder = Mock()
    embedder.get_embeddings.return_value = [[0, 0]]
    provider = Mock()
    provider.generate.return_value = "mock answer" if route == "/api/ask" else iter(["mock ", "answer"])
    service = RAGService.__new__(RAGService)
    service.config = RAGServiceConfig()
    service.metrics = RAGMetrics()
    service.rag = RAGPipeline(embedder, store, provider, docs)

    app = FastAPI()
    app.include_router(router)
    monkeypatch.setattr(state, "rag_service", service)
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post(route, params={"question": "Example", "use_reranker": "false"})

    assert response.status_code == 200
    answer = response.json()["answer"] if route == "/api/ask" else response.text
    assert answer == "mock answer"
    context = provider.generate.call_args.args[0]
    assert context.index("Nearest chunk") < context.index("Distant chunk")
    store.reranker.predict.assert_not_called()
    assert service.metrics.total_queries == 1
    assert service.metrics.reranker_usage_count == 0
    results = service.rag.search_only("Example", k=1, use_reranker=False)
    assert [(result["content"], result["score_type"], result["distance"]) for result in results] == [
        ("Nearest chunk", "vector", 0.0)
    ]
    assert results[0]["score"] == 1.0
