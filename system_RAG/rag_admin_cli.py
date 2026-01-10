"""
Sistema RAG Administrativo con Hybrid Search
Integra búsqueda vectorial FAISS + Re-Ranker para máxima precisión
"""

import asyncio
import numpy as np
from typing import List, Dict, Optional
from dataclasses import dataclass

from system_RAG.config.settings import Settings
from system_RAG.embeddings.embedder import Embedder
from system_RAG.llm.groq.groq_client import GroqLLM
from system_RAG.rag.pipeline.func_pipeline import RAGPipeline
from system_RAG.vectorstore.databases import HybridFaissStore  # Tu nueva clase

from system_RAG.utils.functions.datasets.select_format.func_select_format import (
    select_formats_to_ingestion
)
from system_RAG.utils.functions.datasets.selected_source.func_selected_source import (
    selected_source
)
from system_RAG.utils.functions.datasets.load_selected.func_load_selected import (
    load_selected_datasets
)
from system_RAG.utils.functions.datasets.source_index.func_source_index import (
    SourceIndexManager
)
from system_RAG.utils.functions.initial.verifier_keys import load_key


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATACLASSES PARA CONFIGURACIÓN
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class RAGConfig:
    """Configuración central del sistema RAG"""
    use_reranker: bool = True
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    top_k_results: int = 3
    initial_k_candidates: int = 15
    score_threshold: float = 0.3


@dataclass
class RAGStats:
    """Estadísticas del sistema"""
    num_documents: int
    num_sources: int
    vector_dimension: int
    model_name: str
    reranker_enabled: bool
    
    def display(self):
        print("\n" + "=" * 60)
        print("📊 ESTADÍSTICAS DEL SISTEMA")
        print("=" * 60)
        print(f"  📄 Documentos: {self.num_documents}")
        print(f"  📚 Fuentes activas: {self.num_sources}")
        print(f"  🔢 Dimensión vectores: {self.vector_dimension}")
        print(f"  🤖 Modelo LLM: {self.model_name}")
        print(f"  🔄 Re-ranker: {'✅ Activo' if self.reranker_enabled else '❌ Desactivado'}")
        print("=" * 60 + "\n")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SISTEMA DE MENÚS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class MenuSystem:
    """Sistema de menús interactivos"""
    
    @staticmethod
    def show_welcome():
        print("\n" + "=" * 60)
        print("🚀 SISTEMA RAG - Retrieval Augmented Generation")
        print("   Con Hybrid Search (FAISS + Re-Ranker)")
        print("=" * 60)
    
    @staticmethod
    def show_commands():
        print("\n" + "=" * 60)
        print("🤖 COMANDOS DISPONIBLES")
        print("=" * 60)
        print("  📝 Consultas:")
        print("     • <tu pregunta>  - Consultar al RAG")
        print()
        print("  📚 Gestión de fuentes:")
        print("     • 'fuentes'      - Ver fuentes activas")
        print("     • 'agregar'      - Agregar nuevas fuentes")
        print("     • 'cambiar'      - Cambiar fuentes activas")
        print()
        print("  🤖 Configuración:")
        print("     • 'modelo'       - Cambiar modelo LLM")
        print("     • 'info-modelo'  - Info del modelo actual")
        print("     • 'reranker'     - Activar/desactivar re-ranker")
        print()
        print("  📊 Información:")
        print("     • 'stats'        - Estadísticas del sistema")
        print("     • 'ayuda'        - Mostrar este menú")
        print()
        print("  🚪 Salida:")
        print("     • 'salir'        - Salir del programa")
        print("=" * 60 + "\n")
    
    @staticmethod
    def select_model() -> Optional[str]:
        """Selector interactivo de modelo LLM"""
        print("\n" + "=" * 60)
        print("🤖 SELECCIÓN DE MODELO LLM")
        print("=" * 60)
        
        models_info = Settings.list_models()
        options = {"1": "fast", "2": "balanced", "3": "quality"}
        
        for num, key in options.items():
            info = models_info[key]
            print(f"  {num}. [{key.upper()}]")
            print(f"     📦 {info['name']}")
            print(f"     💡 {info['description']}\n")
        
        print("  0. Usar default del .env")
        print("=" * 60)
        
        choice = input("\n💬 Elige (0-3) [Enter = 0]: ").strip() or "0"
        
        if choice == "0":
            return None  # Usar default
        
        return options.get(choice, None)
    
    @staticmethod
    def show_model_info(llm: GroqLLM):
        """Muestra información del modelo actual"""
        info = llm.get_current_model_info()
        print("\n" + "=" * 60)
        print("🤖 MODELO ACTUAL")
        print("=" * 60)
        print(f"  🔑 Clave: {info['key']}")
        print(f"  📦 Nombre: {info['name']}")
        print(f"  💡 Info: {info['description']}")
        print("=" * 60 + "\n")
    
    @staticmethod
    def change_model(llm: GroqLLM) -> bool:
        """Permite cambiar el modelo en tiempo de ejecución"""
        print("\n" + "=" * 60)
        print("🔄 CAMBIAR MODELO LLM")
        print("=" * 60)
        
        models_info = Settings.list_models()
        
        for key, info in models_info.items():
            current = "✓" if key == llm.model_key else " "
            print(f"  [{current}] {key.upper()}")
            print(f"      📦 {info['name']}")
            print(f"      💡 {info['description']}\n")
        
        print("  0. Cancelar")
        print("=" * 60)
        
        choice = input("\n💬 Cambiar a (fast/balanced/quality/0): ").strip().lower()
        
        if choice == "0" or not choice:
            print("❌ Operación cancelada\n")
            return False
        
        if choice in Settings.models:
            llm.set_model(choice)
            print(f"✅ Modelo cambiado a: {choice.upper()}\n")
            return True
        else:
            print(f"⚠️ Modelo '{choice}' no válido\n")
            return False


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GESTOR DEL SISTEMA RAG
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class RAGSystem:
    """Gestor principal del sistema RAG con Hybrid Search"""
    
    def __init__(self, config: RAGConfig):
        self.config = config
        self.embedder: Optional[Embedder] = None
        self.llm: Optional[GroqLLM] = None
        self.store: Optional[HybridFaissStore] = None
        self.rag: Optional[RAGPipeline] = None
        self.docs: List[Dict] = []
        self.selected_sources: List[Dict] = []
        self.dimension: int = 0
    
    async def initialize(self, model_key: Optional[str] = None):
        """Inicializa los componentes del sistema"""
        print("\n🔧 Inicializando sistema...")
        
        # Cargar fuentes
        sources_metadata = SourceIndexManager.load_all_sources()
        
        if not sources_metadata:
            await self._handle_no_sources()
            sources_metadata = SourceIndexManager.load_all_sources()
            
            if not sources_metadata:
                raise RuntimeError("No se pudieron cargar fuentes")
        
        print(f"✅ Encontradas {len(sources_metadata)} fuentes")
        
        # Seleccionar fuentes activas
        self.selected_sources = selected_source()
        
        if not self.selected_sources:
            raise RuntimeError("No se seleccionaron fuentes")
        
        # Inicializar embedder y LLM
        self.embedder = Embedder()
        self.llm = GroqLLM(model_key)
        
        print(f"✅ Modelo LLM: {self.llm.model_name}")
        
        # Cargar documentos y crear RAG
        await self.reload_rag()
        
        print(f"✅ Sistema listo con {len(self.docs)} documentos")
    
    async def reload_rag(self):
        """Recarga documentos, vectores y RAG"""
        print("\n🔄 Recargando RAG...")
        
        # Cargar datasets (ahora retorna dicts completos)
        raw_docs, vectors = load_selected_datasets(self.selected_sources)
        
        vectors_array = np.array(vectors, dtype=np.float32)
        self.dimension = vectors_array.shape[1]
        
        # Crear store híbrido
        reranker_model = self.config.reranker_model if self.config.use_reranker else None
        
        self.store = HybridFaissStore(
            dimension=self.dimension,
            reranker_model=reranker_model
        )
        
        # Procesar documentos
        self.docs = []
        metadata = []
        doc_ids = []
        
        for doc in raw_docs:
            # raw_docs ahora son dicts completos
            self.docs.append(doc['content'])  # Solo content para el pipeline
            
            # Metadata completa para re-ranking
            metadata.append({
                'content': doc['content'],      # ← CRÍTICO para re-ranker
                'title': doc['title'],
                'section': doc['section'],
                'source_url': doc.get('source_url', ''),
                'source_domain': doc.get('source_domain', '')
            })
            
            doc_ids.append(doc['id'])
        
        print(f"📊 Procesados {len(self.docs)} documentos")
        if metadata:
            print(f"   Ejemplo: {metadata[0]['title']}")
        
        # Agregar vectores CON metadata
        self.store.add_db_vector(
            embeddings_docs=vectors_array,
            docs_ids=doc_ids,
            metadata=metadata
        )
        
        # Crear pipeline RAG
        self.rag = RAGPipeline(
            self.embedder, 
            self.store, 
            self.llm, 
            self.docs
        )
        
        print("✅ RAG recargado exitosamente")
    
    async def _handle_no_sources(self):
        """Maneja el caso cuando no hay fuentes disponibles"""
        print("\n📥 No hay fuentes disponibles.")
        generate_new = input("¿Deseas generar nuevas fuentes? (s/n): ").strip().lower()
        
        if generate_new == "s":
            await select_formats_to_ingestion(num_label=1)
        else:
            raise RuntimeError("No se pueden cargar fuentes")
    
    async def add_sources(self):
        """Agrega nuevas fuentes al sistema"""
        print("\n➕ Agregando nuevas fuentes...")
        
        all_sources = SourceIndexManager.load_all_sources()
        await select_formats_to_ingestion(num_label=len(all_sources) + 1)
        
        # Recargar todo
        all_sources = SourceIndexManager.load_all_sources()
        self.selected_sources = selected_source(all_sources)
        
        await self.reload_rag()
        print("✅ Fuentes agregadas y RAG actualizado\n")
    
    async def change_sources(self):
        """Cambia las fuentes activas"""
        print("\n🔄 Cambiando fuentes activas...")
        
        all_sources = SourceIndexManager.load_all_sources()
        self.selected_sources = selected_source(all_sources)
        
        await self.reload_rag()
        print("✅ Fuentes cambiadas y RAG recargado\n")
    
    def show_sources(self):
        """Muestra las fuentes activas"""
        print("\n" + "=" * 60)
        print("📚 FUENTES ACTIVAS")
        print("=" * 60)
        
        for i, src in enumerate(self.selected_sources, 1):
            name = src.get("domain", src.get("file", "Unknown"))
            src_type = src.get("type", "unknown")
            print(f"  {i}. [{src_type.upper()}] {name}")
        
        print("=" * 60 + "\n")
    
    def get_stats(self) -> RAGStats:
        """Obtiene estadísticas del sistema"""
        return RAGStats(
            num_documents=len(self.docs),
            num_sources=len(self.selected_sources),
            vector_dimension=self.dimension,
            model_name=self.llm.model_name,
            reranker_enabled=self.config.use_reranker
        )
    
    def toggle_reranker(self):
        """Activa/desactiva el re-ranker"""
        self.config.use_reranker = not self.config.use_reranker
        status = "✅ ACTIVADO" if self.config.use_reranker else "❌ DESACTIVADO"
        print(f"\n🔄 Re-ranker: {status}")
        print("⚠️ Los cambios se aplicarán en la próxima búsqueda\n")
    
    def query(self, query_text: str) -> str:
        """Ejecuta una consulta en el RAG"""
        if not query_text:
            return ""
        
        print("\n🔍 Buscando respuesta...")
        
        # Configurar búsqueda
        response = self.rag.run(
            query_text,
            use_reranker=self.config.use_reranker,
            k=self.config.top_k_results,
            initial_k=self.config.initial_k_candidates,
            score_threshold=self.config.score_threshold
        )
        
        return response


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LOOP PRINCIPAL
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def main():
    """Función principal del sistema RAG"""
    
    # Verificar keys
    load_key()
    
    # Mostrar bienvenida
    MenuSystem.show_welcome()
    
    # Configuración
    config = RAGConfig(
        use_reranker=True,
        reranker_model="cross-encoder/ms-marco-MiniLM-L-6-v2",
        top_k_results=3,
        initial_k_candidates=15,
        score_threshold=None  # ← CAMBIO: Desactivar filtrado por score
    )
    
    # Seleccionar modelo
    model_key = MenuSystem.select_model()
    
    # Inicializar sistema
    try:
        rag_system = RAGSystem(config)
        await rag_system.initialize(model_key)
    except RuntimeError as e:
        print(f"❌ Error: {e}")
        return
    
    # Mostrar comandos
    MenuSystem.show_commands()
    
    # Loop interactivo
    while True:
        query = input("💬 Tu pregunta: ").strip()
        query_lower = query.lower()
        
        # ─────────────────────────────────────────────────────
        # COMANDOS DE SALIDA
        # ─────────────────────────────────────────────────────
        if query_lower in ["salir", "exit", "quit"]:
            print("\n👋 ¡Hasta luego!")
            break
        
        # ─────────────────────────────────────────────────────
        # COMANDOS DE INFORMACIÓN
        # ─────────────────────────────────────────────────────
        if query_lower in ["ayuda", "help", "comandos"]:
            MenuSystem.show_commands()
            continue
        
        if query_lower == "stats":
            rag_system.get_stats().display()
            continue
        
        if query_lower == "fuentes":
            rag_system.show_sources()
            continue
        
        if query_lower == "debug":
            debug_query = input("Query de prueba: ").strip()
            if debug_query:
                results = rag_system.rag.search_only(
                    question=debug_query,
                    k=5,
                    use_reranker=True,
                    initial_k=15
                )
                
                print("\n" + "=" * 60)
                print("🔍 RESULTADOS DE DEBUG")
                print("=" * 60)
                for doc in results:
                    print(f"\nRank {doc['rank']}: {doc['score']:.3f} ({doc['score_type']})")
                    print(f"   Título: {doc.get('metadata', {}).get('title', 'N/A')}")
                    print(f"   Content: {doc['content'][:100]}...")
                print("=" * 60 + "\n")
            continue
        
        # ─────────────────────────────────────────────────────
        # COMANDOS DE CONFIGURACIÓN
        # ─────────────────────────────────────────────────────
        if query_lower == "modelo":
            MenuSystem.change_model(rag_system.llm)
            continue
        
        if query_lower == "info-modelo":
            MenuSystem.show_model_info(rag_system.llm)
            continue
        
        if query_lower in ["reranker", "toggle-reranker"]:
            rag_system.toggle_reranker()
            continue
        
        # ─────────────────────────────────────────────────────
        # COMANDOS DE GESTIÓN DE FUENTES
        # ─────────────────────────────────────────────────────
        if query_lower == "agregar":
            await rag_system.add_sources()
            continue
        
        if query_lower == "cambiar":
            await rag_system.change_sources()
            continue
        
        # ─────────────────────────────────────────────────────
        # CONSULTA AL RAG
        # ─────────────────────────────────────────────────────
        if not query:
            continue
        
        try:
            response = rag_system.query(query)
            
            print("\n" + "=" * 60)
            print("💡 RESPUESTA")
            print("=" * 60)
            print(response)
            print("=" * 60 + "\n")
            
        except Exception as e:
            print(f"\n❌ Error al procesar consulta: {e}\n")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENTRY POINT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 Interrumpido por el usuario. ¡Hasta luego!")
    except Exception as e:
        print(f"\n❌ Error fatal: {e}")