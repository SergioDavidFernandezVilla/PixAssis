from datetime import datetime
import json
import os
from crawl4ai import AsyncWebCrawler
from system_RAG.ingest.llm.llm_ingest import LLmIngestion
from system_RAG.utils.functions.datasets.source_index.func_source_index import SourceIndexManager
import PyPDF2

# Crear un objeto similar a result de crawler
class PDFResult:
    def __init__(self, texto, pdf_path):
        self.markdown = texto
        self.url = pdf_path

class PDFIngestion():
    def __init__(self):
        pass 
        
    def query_pdf(self): 
        """Solicita rutas de PDFs al usuario hasta que escriba 'salir'"""
        print("\n" + "="*50)
        print("📄 Ruta del PDF que deseas extraer. Escribe 'salir' para terminar")
        print("="*50 + "\n")
        
        pdfs = []
        
        while True:
            query_pdf = input("💬 Ruta del PDF: ").strip()
            
            if query_pdf.lower() in ['salir','quit', 'exit']:
                print("👋 ¡Terminado!")
                break
        
            if not query_pdf:
                continue
            
            if not os.path.exists(query_pdf):
                print(f"❌ El archivo no existe: {query_pdf}\n")
                continue
            
            if not query_pdf.lower().endswith('.pdf'):
                print(f"⚠️ El archivo debe ser un PDF\n")
                continue
                
            pdfs.append(query_pdf)
            print(f"✅ PDF agregado: {query_pdf}")
            print("   (Escribe otra ruta o 'salir' para continuar)\n")
        
        return pdfs
    
    def extract_text_from_pdf(self, path_pdf):
        """Extrae todo el texto de un PDF"""
        texto_completo = ""
        
        with open(path_pdf, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            total_pages = len(reader.pages)
            
            print(f"📖 Extrayendo texto de {total_pages} páginas...")
            
            for i, pagina in enumerate(reader.pages, 1):
                texto = pagina.extract_text()
                
                if texto:
                    texto_completo += texto + "\n\n"
                
                if i % 10 == 0:
                    print(f"   Procesadas {i}/{total_pages} páginas...")
                    
        return texto_completo

    @staticmethod
    def _update_index(metadata):
        """Actualiza el índice de fuentes PDF"""
        SourceIndexManager.update_source_index('pdf', metadata)
    
    @staticmethod
    async def generate_dataset_from_pdf(model_key=None):
        """
        Genera datasets separados por PDF
        
        Args:
            model_key: 'fast', 'balanced', o 'quality' (opcional)
        """
        pdf_instance = PDFIngestion()
        urls_pdf = pdf_instance.query_pdf()
        
        if not urls_pdf:
            print("⚠️ No se ingresaron PDFs")
            return []
        
        # Preguntar qué modelo usar para procesar PDFs
        if model_key is None:
            print("\n" + "=" * 60)
            print("🤖 ¿Qué modelo usar para procesar los PDFs?")
            print("=" * 60)
            print("  1. ⚡ Fast (rápido, menos preciso)")
            print("  2. ⚖️  Balanced (recomendado)")
            print("  3. 🎯 Quality (más lento, mejor calidad)")
            print("=" * 60 + "\n")
            
            choice = input("💬 Elige (1-3) [default: 2]: ").strip() or "2"
            models = {"1": "fast", "2": "balanced", "3": "quality"}
            model_key = models.get(choice, "balanced")
            print(f"✅ Usando modelo: {model_key}\n")
        
        datasets_dir = "datasets/pdfs/sources"
        os.makedirs(datasets_dir, exist_ok=True)
        
        all_sources_metadata = []
        
        for i, pdf_path in enumerate(urls_pdf, 1):
            print(f"\n📄 Procesando PDF {i}/{len(urls_pdf)}: {pdf_path}")
            
            try:
                # Extraer texto del PDF
                texto = pdf_instance.extract_text_from_pdf(pdf_path)
                
                if not texto.strip():
                    print(f"⚠️ No se pudo extraer texto del PDF: {pdf_path}")
                    continue
                
                result = PDFResult(texto, pdf_path)
                print("\n🤖 Procesando con LLM...")
                
                ingestion = LLmIngestion(result, model_key=model_key)
                dataset = ingestion.create_dataset_LLm()
                
                # Crear metadata
                pdf_name = os.path.basename(pdf_path).replace(".pdf", "").replace(" ", "_")
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                source_id = f"{pdf_name}_{timestamp}"
                filename = f"{datasets_dir}/{source_id}.json"
                
                # ✅ SOLUCIÓN: Agregar metadata directamente a los dicts
                for doc in dataset:
                    doc['source_id'] = source_id
                    doc['source_path'] = pdf_path
                    doc['source_name'] = pdf_name
                    doc['source_type'] = 'pdf'
                    doc['ingested_at'] = timestamp
                
                # ✅ Guardar directamente los dicts (sin EntityPDF)
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(dataset, f, ensure_ascii=False, indent=2)
                
                source_metadata = {
                    'source_id': source_id,
                    'path': pdf_path,
                    'name': pdf_name,
                    'type': 'pdf',
                    'filename': filename,
                    'doc_count': len(dataset),
                    'ingested_at': timestamp,
                    'processed_with': model_key  # ← Guardar qué modelo se usó
                }
                
                all_sources_metadata.append(source_metadata)
                print(f"✅ {len(dataset)} documentos guardados en: {filename}")
                
            except Exception as e:
                print(f"❌ Error procesando {pdf_path}: {str(e)}")
                import traceback
                traceback.print_exc()  # Para ver el error completo
                continue
        
        SourceIndexManager.update_source_index("pdf", source_metadata)        
        print(f"\n✅ Procesamiento completado. {len(all_sources_metadata)} fuentes indexadas")
        
        return all_sources_metadata