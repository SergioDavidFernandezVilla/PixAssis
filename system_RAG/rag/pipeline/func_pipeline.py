"""
RAG Pipeline con Hybrid Search
Soporta búsqueda vectorial (FAISS) + Re-Ranking opcional + Streaming
"""

import numpy as np
from typing import List, Dict, Optional, Generator


class RAGPipeline:
    """
    Pipeline RAG con soporte para Hybrid Search
    
    Flujo:
    1. Query → Embedding
    2. FAISS → Candidatos iniciales
    3. Re-Ranker (opcional) → Top resultados finales
    4. LLM → Respuesta con contexto (streaming o completo)
    """
    
    def __init__(self, embedder, store, llm, docs):
        """
        Args:
            embedder: Modelo de embeddings
            store: HybridFaissStore (con o sin re-ranker)
            llm: Modelo de lenguaje
            docs: Lista de documentos originales
        """
        self.embedder = embedder
        self.store = store
        self.llm = llm
        self.docs = docs
        
        # Verificar si el store tiene re-ranker
        self.has_reranker = hasattr(store, 'reranker') and store.reranker is not None
        
        if self.has_reranker:
            print("✅ Pipeline con Hybrid Search (FAISS + Re-Ranker)")
        else:
            print("ℹ️ Pipeline con búsqueda vectorial (solo FAISS)")
    
    def run(
        self, 
        question: str, 
        k: int = 3,
        use_reranker: bool = True,
        initial_k: Optional[int] = None,
        score_threshold: Optional[float] = None,
        return_metadata: bool = False,
        stream: bool = False,
    ) -> str | Generator[str, None, None] | Dict:
        """
        Ejecuta el pipeline RAG completo
        
        Args:
            question: Pregunta del usuario
            k: Número de documentos finales para el contexto
            use_reranker: Si usar re-ranking (solo si está disponible)
            initial_k: Candidatos iniciales para re-ranking (default: k*4)
            score_threshold: Filtrar documentos con score < threshold
            return_metadata: Si retornar metadata de los documentos
            stream: Si devolver respuesta en streaming
        Returns:
            Respuesta del LLM, Generator (si stream=True), o dict (si return_metadata=True)
        """
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # FASE 1: Generar embedding de la query
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        query_vector = self.embedder.get_embeddings([question])
        query_vector = np.array(query_vector, dtype=np.float32)
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # FASE 2: Búsqueda (Hybrid o solo FAISS)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        # Decidir si usar re-ranking
        should_rerank = use_reranker and self.has_reranker
        
        if should_rerank:
            # HYBRID SEARCH: FAISS + Re-Ranker
            
            # Si no se especifica initial_k, usar 4x más candidatos
            if initial_k is None:
                initial_k = min(k * 4, len(self.docs))
            
            # Buscar con HybridFaissStore
            results = self.store.search_query_db_vector(
                query_vectors=query_vector,
                k=k,
                initial_k=initial_k,
                use_reranker=True,
                query_text=question,  # Necesario para re-ranker
                score_threshold=score_threshold
            )
            
            # Extraer documentos de los resultados
            retrieved_docs = self._extract_docs_from_hybrid_results(results[0], k)
            
        else:
            # SOLO FAISS (búsqueda vectorial clásica)
            distances, indices = self.store.search_query_db_vector(query_vector, k=k)
            retrieved_docs = self._extract_docs_from_faiss_results(distances, indices, k)
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # FASE 3: Construir contexto
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        context = self._build_context(retrieved_docs)
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # FASE 4: Generar respuesta con LLM
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        if stream:
            # ✅ MODO STREAMING
            return self._generate_stream(context, question, retrieved_docs, should_rerank, return_metadata)
        else:
            # Modo normal (respuesta completa)
            response = self.llm.generate(context, question)
            
            # Retornar respuesta simple o con metadata
            if return_metadata:
                return {
                    'response': response,
                    'context': context,
                    'retrieved_docs': retrieved_docs,
                    'used_reranker': should_rerank
                }
            
            return response
    
    def _generate_stream(
        self,
        context: str,
        question: str,
        retrieved_docs: List[Dict],
        used_reranker: bool,
        return_metadata: bool
    ) -> Generator[str, None, None]:
        """
        Genera respuesta en streaming
        
        Si return_metadata=True, primero envía metadata en formato JSON,
        luego envía los chunks de la respuesta
        """
        # Si se solicita metadata, enviarla primero (opcional)
        if return_metadata:
            import json
            metadata = {
                'context': context,
                'retrieved_docs': retrieved_docs,
                'used_reranker': used_reranker
            }
            # Enviar metadata como primer chunk con un separador especial
            yield f"__METADATA_START__\n{json.dumps(metadata)}\n__METADATA_END__\n"
        
         # ✅ Generar respuesta en streaming usando el método generate con stream=True
        for chunk in self.llm.generate(context, question, stream=True):
            yield chunk
    
    def _extract_docs_from_hybrid_results(
        self, 
        results: List[Dict], 
        k: int
    ) -> List[Dict]:
        """
        Extrae documentos de resultados de HybridFaissStore
        
        Args:
            results: Lista de resultados con formato:
                [{"id": "doc_0", "rerank_score": 0.85, "metadata": {...}}, ...]
            k: Número máximo de documentos
        
        Returns:
            Lista de documentos con metadata
        """
        retrieved_docs = []
        
        for i, result in enumerate(results[:k]):
            # Obtener índice del documento
            doc_id = result.get('id')
            
            # Si el ID es numérico o tiene formato "doc_N"
            if isinstance(doc_id, int):
                idx = doc_id
            elif isinstance(doc_id, str) and doc_id.startswith('doc_'):
                idx = int(doc_id.split('_')[1])
            else:
                idx = i
            
            # Verificar que el índice es válido
            if idx < len(self.docs):
                doc_content = self.docs[idx]
                
                retrieved_docs.append({
                    'rank': i + 1,
                    'content': doc_content,
                    'score': result.get('rerank_score', result.get('final_score', 0)),
                    'score_type': 'rerank' if 'rerank_score' in result else 'vector',
                    'metadata': result.get('metadata', {})
                })
        
        return retrieved_docs
    
    def _extract_docs_from_faiss_results(
        self, 
        distances: np.ndarray, 
        indices: np.ndarray, 
        k: int
    ) -> List[Dict]:
        """
        Extrae documentos de resultados de FAISS clásico
        
        Args:
            distances: Array de distancias [shape: (1, k)]
            indices: Array de índices [shape: (1, k)]
            k: Número máximo de documentos
        
        Returns:
            Lista de documentos con metadata
        """
        retrieved_docs = []
        
        for i, (dist, idx) in enumerate(zip(distances[0], indices[0])):
            # FAISS retorna -1 para slots vacíos
            if idx == -1:
                continue
            
            # Verificar que el índice es válido
            if idx < len(self.docs):
                doc_content = self.docs[idx]
                
                # Convertir distancia L2 a score de similitud
                score = 1 / (1 + float(dist))
                
                retrieved_docs.append({
                    'rank': i + 1,
                    'content': doc_content,
                    'score': score,
                    'score_type': 'vector',
                    'distance': float(dist),
                    'metadata': {}
                })
        
        return retrieved_docs[:k]
    
    def _build_context(self, retrieved_docs: List[Dict]) -> str:
        """
        Construye el contexto para el LLM
        
        Args:
            retrieved_docs: Lista de documentos recuperados
        
        Returns:
            String con el contexto formateado
        """
        if not retrieved_docs:
            return "No se encontraron documentos relevantes."
        
        context_parts = []
        
        for doc in retrieved_docs:
            rank = doc['rank']
            content = doc['content']
            score = doc['score']
            score_type = doc['score_type']
            
            # Formatear con score
            header = f"[Documento {rank} | Score: {score:.3f} ({score_type})]"
            context_parts.append(f"{header}\n{content}")
        
        return "\n\n" + ("-" * 60) + "\n\n".join(context_parts)
    
    def search_only(
        self, 
        question: str, 
        k: int = 5,
        use_reranker: bool = True,
        initial_k: Optional[int] = None
    ) -> List[Dict]:
        """
        Solo búsqueda sin generar respuesta (útil para debugging)
        
        Returns:
            Lista de documentos recuperados con metadata
        """
        query_vector = self.embedder.get_embeddings([question])
        query_vector = np.array(query_vector, dtype=np.float32)
        
        should_rerank = use_reranker and self.has_reranker
        
        if should_rerank:
            if initial_k is None:
                initial_k = min(k * 4, len(self.docs))
            
            results = self.store.search_query_db_vector(
                query_vectors=query_vector,
                k=k,
                initial_k=initial_k,
                use_reranker=True,
                query_text=question
            )
            
            return self._extract_docs_from_hybrid_results(results[0], k)
        else:
            distances, indices = self.store.search_query_db_vector(query_vector, k=k)
            return self._extract_docs_from_faiss_results(distances, indices, k)