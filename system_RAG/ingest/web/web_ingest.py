from datetime import datetime
import json
import os
from crawl4ai import AsyncWebCrawler

from system_RAG.utils.functions.datasets.source_index.func_source_index import SourceIndexManager
from ..llm.llm_ingest import LLmIngestion

class WEBIngestion():
    
    def __init__(self):
        pass
    
    def add_query_url(self):
        """Solicita URLs al usuario hasta que escriba 'salir'"""
        print("\n" + "="*50)
        print("🤖 URL que deseas extraer. Escribe 'salir' para terminar")
        print("="*50 + "\n")
        
        Urls = []
        
        while True:
            query_url = input("💬 URL: ").strip()
            
            if query_url.lower() in ['salir', 'exit', 'quit']:
                print("👋 ¡Terminado!")
                break
                
            if not query_url:
                continue
            
            Urls.append(query_url)
            print(f"✅ URL agregada: {query_url}")
            print("   (Escribe otra URL o 'salir' para continuar)\n")
        
        return Urls

    @staticmethod
    def _update_index(metadata):
        """Actualiza el índice de fuentes web"""
        SourceIndexManager.update_source_index('web', metadata)

    @staticmethod
    async def generate_dataset_from_web(model_key=None):
        """
        Genera datasets separados por fuente
        
        Args:
            model_key: 'fast', 'balanced', o 'quality' (opcional)
        """
        web_instance = WEBIngestion()  # Crear instancia aquí
        urls = web_instance.add_query_url()
        
        if not urls:
            print("⚠️ No se ingresaron URLs")
            return []
        
        # Preguntar qué modelo usar para procesar URLs
        if model_key is None:
            print("\n" + "=" * 60)
            print("🤖 ¿Qué modelo usar para procesar las URLs?")
            print("=" * 60)
            print("  1. ⚡ Fast (rápido, menos preciso)")
            print("  2. ⚖️  Balanced (recomendado)")
            print("  3. 🎯 Quality (más lento, mejor calidad)")
            print("=" * 60 + "\n")
            
            choice = input("💬 Elige (1-3) [default: 2]: ").strip() or "2"
            models = {"1": "fast", "2": "balanced", "3": "quality"}
            model_key = models.get(choice, "balanced")
            print(f"✅ Usando modelo: {model_key}\n")
        
        datasets_dir = "datasets/web/sources"
        os.makedirs(datasets_dir, exist_ok=True)
        
        all_sources_metadata = []
        
        for i, url in enumerate(urls, 1):
            print(f"\n🌐 Procesando URL {i}/{len(urls)}: {url}")
            
            try:
                async with AsyncWebCrawler(verbose=True) as crawler:
                    result = await crawler.arun(
                        url=url,
                        word_count_threshold=10,
                        remove_overlay_elements=True
                    )
                
                print("\n🤖 Procesando con LLM...")
                
                ingestion = LLmIngestion(result, model_key=model_key)
                dataset = ingestion.create_dataset_LLm()
                
                # Crear metadata
                domain = url.split("//")[-1].split("/")[0].replace(".", "_")
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                source_id = f"{domain}_{timestamp}"
                filename = f"{datasets_dir}/{source_id}.json"
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                
                # Agregar metadata a documentos
                for doc in dataset:
                    doc.update({
                        'source_id': source_id,
                        'source_url': url,
                        'source_domain': domain,
                        'ingested_at': timestamp
                    })
                    
                # Guardar dataset
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(dataset, f, ensure_ascii=False, indent=2)
                
                source_metadata = {
                    'source_id': source_id,
                    'url': url,
                    'domain': domain,
                    'filename': filename,
                    'doc_count': len(dataset),
                    'ingested_at': timestamp,
                    'processed_with': model_key  # ← Guardar qué modelo se usó
                }
                
                all_sources_metadata.append(source_metadata)
                print(f"✅ {len(dataset)} documentos guardados en: {filename}")
                
            except Exception as e:
                print(f"❌ Error procesando {url}: {str(e)}")
                continue
        
        # Guardar índice
        SourceIndexManager.update_source_index("web", source_metadata)        
        print(f"\n✅ Procesamiento completado. {len(all_sources_metadata)} fuentes indexadas")
        
        return all_sources_metadata