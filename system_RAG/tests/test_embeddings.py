import pytest
import numpy as np
from embeddings.embedder import Embedder


class TestEmbedder():
    
    @pytest.fixture
    def embedder(self):
        """Crea una instancia del embedder para usarla en test"""
        return Embedder()
    
    
    def test_embedded_initialization(self, embedder):
        """Verificar que el embedder se inicialize correctamente"""
        assert embedder is not None
        
    def test_embedded_single_test(self, embedder):
        """Prueba embedding de un texto simple"""
        text = "Este es un nuevo texto"
        embeddings = embedder.embed(text)
        
        assert embeddings is not None
        assert isinstance(embeddings, (list, np.ndarray()))
        assert len(embeddings) > 0
        
        # Verificar que sea un vector numerico
        assert all(isinstance(x, (int, float, np.number)) for x in embeddings)
        
    def test_embed_empty_text(self, embedder):
        """Prueba qué pasa con texto vacío"""
        text = ""
        embedding = embedder.embed(text)
        
        # Dependiendo de tu implementación, debería manejar esto
        assert embedding is not None
    
    def test_embed_long_text(self, embedder):
        """Prueba con texto largo"""
        text = "palabra " * 1000  # Texto muy largo
        embedding = embedder.embed(text)
        
        assert embedding is not None
        assert len(embedding) > 0
        
    def test_embed_special_characters(self, embedder):
        """Prueba con caracteres especiales"""
        text = "Texto con émojis 🚀🤖 y símbolos @#$%"
        embedding = embedder.embed(text)
        
        assert embedding is not None
        assert len(embedding) > 0
        
    def test_embedding_consistency(self, embedder):
        """Verifica que el mismo texto produce el mismo embedding"""
        text = "Texto de prueba consistente"
        
        embedding1 = embedder.embed(text)
        embedding2 = embedder.embed(text)
        
        # Convertir a numpy arrays para comparar
        emb1 = np.array(embedding1)
        emb2 = np.array(embedding2)
        
        # Deberían ser muy similares (casi idénticos)
        assert np.allclose(emb1, emb2, rtol=1e-5)