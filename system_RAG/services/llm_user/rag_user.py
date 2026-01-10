"""
RAG Service con Hybrid Search
Servicio RAG limpio, inicializado en startup (FastAPI friendly)
"""

from datetime import datetime
import time
from typing import Any, Dict, Generator, Optional, List
import numpy as np
from dataclasses import dataclass, field

from system_RAG.embeddings.embedder import Embedder
from system_RAG.llm.groq.groq_client import GroqLLM
from system_RAG.rag.pipeline.func_pipeline import RAGPipeline
from system_RAG.vectorstore.databases import HybridFaissStore
from system_RAG.utils.functions.datasets.load_selected.func_load_selected import (
    load_selected_datasets
)
from system_RAG.utils.functions.datasets.source_index.func_source_index import (
    SourceIndexManager
)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CONFIG
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class RAGServiceConfig:
    use_reranker: bool = True
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    top_k: int = 3
    initial_k: int = 12
    score_threshold: Optional[float] = None
    llm_model: Optional[str] = None

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Metrics
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
@dataclass
class RAGMetrics:
    """Métricas del RAG"""
    total_queries: int = 0
    total_tokens_used: int = 0
    avg_retrieval_time_ms: float = 0.0
    avg_generation_time_ms: float = 0.0
    avg_total_time_ms: float = 0.0
    avg_retrieved_docs: float = 0.0
    reranker_usage_count: int = 0
    queries_by_hour: Dict[int, int] = field(default_factory=dict)
    
    # Métricas recientes (últimas 100 queries)
    recent_retrieval_times: List[float] = field(default_factory=list)
    recent_generation_times: List[float] = field(default_factory=list)
    recent_total_times: List[float] = field(default_factory=list)
    recent_doc_counts: List[int] = field(default_factory=list)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# RAG SERVICE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class RAGService:
    """
    Servicio RAG con Hybrid Search
    Inicializar UNA vez en startup
    """

    def __init__(self, config: Optional[RAGServiceConfig] = None):
        self.config = config or RAGServiceConfig()
        
        # ✅ Agregar sistema de métricas
        self.metrics = RAGMetrics()
        
        print("✅ RAG Service listo con sistema de métricas")

        print("🚀 Inicializando RAG Service...")
        print(f"   Re-ranker: {'✅ Activo' if self.config.use_reranker else '❌ Desactivado'}")

        # ── Embeddings & LLM ─────────────────────────────
        self.embedder = Embedder()
        self.llm = GroqLLM(model_key=self.config.llm_model)

        # ── Load sources ────────────────────────────────
        print("📚 Cargando fuentes de datos...")
        sources_metadata = SourceIndexManager.load_all_sources()

        if not sources_metadata:
            raise RuntimeError("No se encontraron fuentes de datos")

        raw_docs, vectors = load_selected_datasets(sources_metadata)

        if not raw_docs or not vectors:
            raise RuntimeError("No se pudieron cargar documentos o embeddings")

        self.docs: List[str] = []
        metadata: List[Dict[str, Any]] = []

        for doc in raw_docs:
            self.docs.append(doc["content"])
            metadata.append({
                "content": doc["content"],
                "title": doc["title"],
                "section": doc["section"],
                "source_url": doc.get("source_url", ""),
                "source_domain": doc.get("source_domain", "")
            })

        print(f"✅ Cargados {len(self.docs)} documentos")

        # ── Vector Store ────────────────────────────────
        dimension = len(vectors[0])
        reranker_model = self.config.reranker_model if self.config.use_reranker else None

        self.store = HybridFaissStore(
            dimension=dimension,
            reranker_model=reranker_model
        )

        self.store.add_db_vector(
            embeddings_docs=np.array(vectors, dtype=np.float32),
            docs_ids=list(range(len(self.docs))),
            metadata=metadata
        )

        # ── Pipeline ────────────────────────────────────
        self.rag = RAGPipeline(
            embedder=self.embedder,
            store=self.store,
            llm=self.llm,
            docs=self.docs
        )

        print("✅ RAG Service listo")


    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # API
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def ask(
        self,
        question: str,
        stream: bool = False,
        use_reranker: Optional[bool] = None,
        top_k: Optional[int] = None,
        **kwargs
    ) -> str | Generator[str, None, None]:

        if not question.strip():
            raise ValueError("La pregunta está vacía")
        
        # ✅ Métricas: inicio
        start_time = time.time()
        retrieval_start = time.time()

    
        result = self.rag.run(
            question=question,
            k=top_k or self.config.top_k,
            use_reranker=(
                use_reranker
                if use_reranker is not None
                else self.config.use_reranker
            ),
            initial_k=self.config.initial_k,
            score_threshold=self.config.score_threshold,
            stream=stream,
            **kwargs
        )
        
        # ✅ Métricas: finalización
        total_time = (time.time() - start_time) * 1000  # ms
        
        # Actualizar métricas
        self._update_metrics(
            total_time_ms=total_time,
            used_reranker=use_reranker or self.config.use_reranker,
            doc_count=top_k or self.config.top_k
        )

        return result
    
    def _update_metrics(
        self,
        total_time_ms: float,
        used_reranker: bool,
        doc_count: int
    ):
        """Actualiza las métricas del RAG"""
        
        self.metrics.total_queries += 1
        
        # Tracking de tiempos recientes (últimas 100)
        self.metrics.recent_total_times.append(total_time_ms)
        if len(self.metrics.recent_total_times) > 100:
            self.metrics.recent_total_times.pop(0)
        
        # Tracking de docs recuperados
        self.metrics.recent_doc_counts.append(doc_count)
        if len(self.metrics.recent_doc_counts) > 100:
            self.metrics.recent_doc_counts.pop(0)
        
        # Calcular promedios
        if self.metrics.recent_total_times:
            self.metrics.avg_total_time_ms = sum(self.metrics.recent_total_times) / len(self.metrics.recent_total_times)
        
        if self.metrics.recent_doc_counts:
            self.metrics.avg_retrieved_docs = sum(self.metrics.recent_doc_counts) / len(self.metrics.recent_doc_counts)
        
        # Contador de uso de reranker
        if used_reranker:
            self.metrics.reranker_usage_count += 1
        
        # Queries por hora
        current_hour = datetime.now().hour
        self.metrics.queries_by_hour[current_hour] = self.metrics.queries_by_hour.get(current_hour, 0) + 1

    def search_only(self, question: str, top_k: Optional[int] = None) -> List[Dict]:
        return self.rag.search_only(
            question=question,
            k=top_k or self.config.top_k,
            use_reranker=self.config.use_reranker,
            initial_k=self.config.initial_k
        )


    def get_stats(self) -> Dict[str, Any]:
        """Retorna estadísticas completas del RAG"""
        base_stats = {
            "documents": len(self.docs),
            "dimension": self.store.dimension,
            "reranker": self.config.use_reranker,
            "reranker_model": self.config.reranker_model,
            "llm": self.llm.model_name,
            "top_k": self.config.top_k,
            "initial_k": self.config.initial_k,
        }
        
     # ✅ Agregar métricas de uso
        metrics_stats = {
            "total_queries": self.metrics.total_queries,
            "avg_response_time_ms": round(self.metrics.avg_total_time_ms, 2),
            "avg_retrieved_docs": round(self.metrics.avg_retrieved_docs, 1),
            "reranker_usage_rate": round(
                (self.metrics.reranker_usage_count / self.metrics.total_queries * 100)
                if self.metrics.total_queries > 0 else 0,
                2
            ),
            "queries_by_hour": dict(self.metrics.queries_by_hour),
        }
        
        return {**base_stats, **metrics_stats}