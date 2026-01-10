from sentence_transformers import SentenceTransformer

class Embedder():
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Inicializa el embedder
        
        Args:
            model_name: Nombre del modelo de sentence-transformers
                       Default: "all-MiniLM-L6-v2" (rápido, 384 dim)
                       Alternativas:
                       - "all-mpnet-base-v2" (768 dim, mejor calidad)
                       - "paraphrase-multilingual-MiniLM-L12-v2" (multiidioma)
        """
        print(f"📦 Cargando modelo de embeddings: {model_name}")
        self.model = SentenceTransformer(model_name)
        print(f"✅ Modelo cargado: {model_name} (dim: {self.model.get_sentence_embedding_dimension()})")
        
    def get_embeddings(self, docs):
        """
        Genera embeddings para una lista de documentos
        
        Args:
            docs: Lista de strings (documentos)
            
        Returns:
            numpy array con los embeddings
        """
        if docs is None:
            raise ValueError("docs no puede ser None. Debes pasar una lista de documentos.")
        
        if not isinstance(docs, (list, tuple)):
            raise TypeError(f"docs debe ser una lista o tupla, recibido: {type(docs)}")
        
        valid_docs = [doc for doc in docs if doc is not None and str(doc).strip()]
        
        if not valid_docs:
            raise ValueError("No hay documentos válidos para generar embeddings")
        
        print(f"🧮 Generando embeddings para {len(valid_docs)} documentos...")
        embeddings = self.model.encode(valid_docs, show_progress_bar=True)
        
        return embeddings