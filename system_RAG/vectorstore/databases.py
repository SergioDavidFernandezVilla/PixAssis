
import pickle
import faiss
import numpy as np
from typing import List, Dict, Optional
from sentence_transformers import CrossEncoder

class HybridFaissStore:
    """
    Vector Store con búsqueda híbrida:
    1. FAISS para búsqueda vectorial rápida
    2. Re-Ranker para precisión
    """
    
    def __init__(self, dimension, reranker_model=None):
        """
        Args:
            dimension: Dimensión de los embeddings
            reranker_model: Modelo de re-ranking (None = solo FAISS)
        """
        self.dimension = dimension
        self.index = faiss.IndexFlatL2(dimension)
        self.doc_ids = [] 
        self.metadata = []
        
        # Inicializar re-ranker si se proporciona
        if reranker_model:
            print(f"🔄 Inicializando re-ranker: {reranker_model}")
            self.reranker = CrossEncoder(reranker_model)
            print("✅ Re-ranker listo")
        else:
            self.reranker = None
            print("ℹ️ Modo solo FAISS (sin re-ranking)")
    
    def add_db_vector(self, embeddings_docs, docs_ids=None, metadata=None):
        """Agregar documentos con sus IDs y metadata"""
        embeddings_array = np.array(embeddings_docs).astype("float32")
        
        # Validar dimensiones
        if embeddings_array.shape[1] != self.dimension:
            raise ValueError(f"Embeddings deben ser de dimensión {self.dimension}")
        
        self.index.add(embeddings_array)
        
        # Guardar IDs
        if docs_ids:
            self.doc_ids.extend(docs_ids)
        else:
            start_id = len(self.doc_ids)
            self.doc_ids.extend(range(start_id, start_id + len(embeddings_docs)))
        
        # Guardar metadata
        if metadata:
            self.metadata.extend(metadata)
        else:
            self.metadata.extend([{}] * len(embeddings_docs))
    
    def search_query_db_vector(
        self, 
        query_vectors, 
        k=5,
        initial_k=None,
        use_reranker=True,
        query_text=None,
        score_threshold=None
    ):
        """
        Búsqueda híbrida con FAISS + Re-Ranker
        
        Args:
            query_vectors: Embedding de la query
            k: Número de resultados finales
            initial_k: Candidatos iniciales (solo si use_reranker=True)
            use_reranker: Si usar re-ranking
            query_text: Texto de la query (REQUERIDO si use_reranker=True)
            score_threshold: Filtrar resultados con score < threshold
        
        Returns:
            Lista de resultados ordenados por relevancia
        """
        query_array = np.array(query_vectors).astype("float32")
        
        # FASE 1: Búsqueda vectorial FAISS
        if use_reranker and self.reranker:
            # Obtener más candidatos para re-ranking
            search_k = initial_k or min(k * 4, self.index.ntotal)
            
            if not query_text:
                raise ValueError("query_text es requerido cuando use_reranker=True")
        else:
            search_k = min(k, self.index.ntotal)
        
        distances, indices = self.index.search(query_array, search_k)
        
        # Construir resultados iniciales
        results = []
        for dist_row, idx_row in zip(distances, indices):
            query_results = []
            
            for dist, idx in zip(dist_row, idx_row):
                if idx != -1:  # FAISS retorna -1 para slots vacíos
                    query_results.append({
                        "id": self.doc_ids[idx],
                        "distance": float(dist),
                        "vector_score": 1 / (1 + float(dist)),  # Score vectorial
                        "metadata": self.metadata[idx],
                        "content": self.metadata[idx].get('content', '')  # Para re-ranking
                    })
            
            results.append(query_results)
        
        # FASE 2: Re-Ranking (si está habilitado)
        if use_reranker and self.reranker and query_text:
            results = self._rerank_results(
                query_text=query_text,
                results=results,
                top_k=k,
                score_threshold=score_threshold
            )
            print(f"✅ Re-ranking completado: {len(results[0])} resultados finales")
        else:
            # Sin re-ranking, solo limitar a k
            results = [r[:k] for r in results]
        
        return results
    
    def _rerank_results(
        self, 
        query_text: str, 
        results: List[List[Dict]], 
        top_k: int,
        score_threshold: Optional[float] = None
    ) -> List[List[Dict]]:
        """
        Re-ordena resultados usando CrossEncoder
        
        Args:
            query_text: Texto de la query
            results: Resultados de FAISS
            top_k: Número de resultados finales
            score_threshold: Filtrar por score mínimo
        
        Returns:
            Resultados re-ordenados
        """
        reranked_results = []
        
        for query_results in results:
            if not query_results:
                reranked_results.append([])
                continue
            
            # Crear pares (query, documento)
            pairs = [
                (query_text, doc['content']) 
                for doc in query_results
            ]
            
            # Calcular scores de re-ranking
            print(f"🔍 Re-rankeando {len(pairs)} documentos...")
            rerank_scores = self.reranker.predict(pairs)
            
            # Agregar scores y ordenar
            for doc, score in zip(query_results, rerank_scores):
                doc['rerank_score'] = float(score)
                doc['final_score'] = float(score)  # Score final es el del re-ranker
            
            # Ordenar por rerank_score
            sorted_results = sorted(
                query_results,
                key=lambda x: x['rerank_score'],
                reverse=True
            )
            
            # Filtrar por threshold si existe
            if score_threshold is not None:
                filtered_results = [
                    r for r in sorted_results 
                    if r['rerank_score'] >= score_threshold
                ]
                
                # Si el threshold elimina todo, usar los top 1 al menos
                if not filtered_results and sorted_results:
                    print(f"⚠️ Threshold {score_threshold} filtró todos los resultados")
                    print(f"   Usando el mejor resultado (score: {sorted_results[0]['rerank_score']:.3f})")
                    sorted_results = sorted_results[:1]
                else:
                    sorted_results = filtered_results
            
            # Tomar top_k
            reranked_results.append(sorted_results[:top_k])
            
            # Log de los mejores resultados
            print("\n📊 Top 3 resultados:")
            for i, doc in enumerate(sorted_results[:3], 1):
                title = doc['metadata'].get('title', 'Sin título')[:40]
                print(f"   {i}. Rerank: {doc['rerank_score']:.3f} | Vector: {doc['vector_score']:.3f} | {title}")
        
        return reranked_results
    
    def save(self, file_path):
        """Guardar índice y metadata"""
        faiss.write_index(self.index, f"{file_path}.index")
        with open(f"{file_path}.meta", "wb") as f:
            pickle.dump({
                'doc_ids': self.doc_ids,
                'metadata': self.metadata,
                'dimension': self.dimension
            }, f)
        print(f"💾 Guardado en {file_path}")
    
    def load(self, filepath):
        """Cargar índice y metadata"""
        self.index = faiss.read_index(f"{filepath}.index")
        with open(f"{filepath}.meta", "rb") as f:
            data = pickle.load(f)
            self.doc_ids = data['doc_ids']
            self.metadata = data['metadata']
            self.dimension = data['dimension']
        print(f"📂 Cargado desde {filepath} ({self.total_vectors} vectores)")
    
    @property
    def total_vectors(self):
        return self.index.ntotal