from datetime import datetime
import os
import json
from groq import Groq
from sentence_transformers import SentenceTransformer
from system_RAG.config.settings import Settings
from system_RAG.ingest.llm.util.promt import SYSTEM_PROMPT

class LLmIngestion:
    def __init__(self, result, model_key=None, embedding_model="all-MiniLM-L6-v2"):
        """
        Inicializa el procesador de ingestión
        
        Args:
            result: Objeto con .markdown y .url del scraper/PDF
            model_key: 'fast', 'balanced', o 'quality' (None = usa default)
            embedding_model: Modelo de sentence-transformers para embeddings
        """
        self.result = result
        self.client = Groq(api_key=Settings.groq_api_key)
        
        # Configurar modelo LLM
        self.model_key = model_key or Settings.default_model
        self.llm_model = Settings.get_model_name(self.model_key)
        
        # Configurar modelo de embeddings
        print(f"📦 Cargando embedding model: {embedding_model}")
        self.embedding_model = SentenceTransformer(embedding_model)
        print(f"✅ LLM: {self.llm_model} | Embeddings: {embedding_model}")
    
    def _chunk_text(self, text, max_chars=7000):
        """Divide texto en chunks seguros para el LLM"""
        if len(text) <= max_chars:
            return [text]
        
        words = text.split()
        chunks = []
        current = []
        current_len = 0
        
        for word in words:
            if current_len + len(word) > max_chars:
                chunks.append(' '.join(current))
                current = [word]
                current_len = len(word)
            else:
                current.append(word)
                current_len += len(word) + 1
        
        if current:
            chunks.append(' '.join(current))
        
        return chunks
    
    def create_dataset_LLm(self, *, max_retries=Settings.MAX_RETRIES):
        """Procesa texto con LLM y genera embeddings"""
        
        # Dividir texto si es muy largo
        text_chunks = self._chunk_text(self.result.markdown, max_chars=7000)
        all_docs = []
        
        for chunk_idx, chunk in enumerate(text_chunks):
            print(f"📄 Procesando chunk {chunk_idx+1}/{len(text_chunks)}")
            
            for attempt in range(max_retries):
                try:
                    response = self.client.chat.completions.create(
                        model=self.llm_model,
                        messages=[
                            {
                                "role": "system",
                                "content": SYSTEM_PROMPT
                            },
                            {
                                "role": "user",
                                "content": chunk 
                            }
                        ],
                        temperature=0.2,
                        max_tokens=8000,
                        response_format={"type": "json_object"}
                    )
                    
                    raw_text = response.choices[0].message.content.strip()
                    
                    # Limpiar markdown
                    if raw_text.startswith("```"):
                        raw_text = raw_text.replace("```json", "").replace("```", "").strip()
                    
                    data = json.loads(raw_text)
                    docs = data.get('documents', [])
                    
                    if not docs:
                        raise ValueError('Sin documentos en respuesta')
                    
                    all_docs.extend(docs)
                    break  # Éxito
                    
                except (json.JSONDecodeError, ValueError) as e:
                    if attempt == max_retries - 1:
                        print(f"❌ Falló después de {max_retries} intentos: {e}")
                        raise
                    print(f"⚠️ Reintentando ({attempt+1}/{max_retries})...")
                    continue
        
        if not all_docs:
            raise ValueError("No se pudieron extraer documentos")
        
        print(f"\n🧮 Generando embeddings para {len(all_docs)} documentos...")
        
        embeddings = self.embedding_model.encode(
            [d['content'] for d in all_docs],
            show_progress_bar=True,
            batch_size=32
        )
        
        # Crear dataset
        dataset = [
            {
                "id": f"doc_{i}",
                "title": d.get('title', 'Sin título'),
                "section": d.get('section', 'General'),
                "content": d['content'],
                "embedding": embeddings[i].tolist()
            }
            for i, d in enumerate(all_docs)
        ]
        
        return dataset