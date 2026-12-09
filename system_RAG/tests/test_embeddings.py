import numpy as np
import pytest

from system_RAG.embeddings.embedder import Embedder


@pytest.fixture(scope="module")
def embedder():
    return Embedder()


def test_embedding_model_initializes(embedder):
    assert embedder.model.get_sentence_embedding_dimension() == 384


def test_single_embedding(embedder):
    result = embedder.get_embeddings(["Este es un nuevo texto"])
    assert result.shape == (1, 384)
    assert np.issubdtype(result.dtype, np.floating)
    assert np.isfinite(result).all()


def test_empty_text_is_rejected(embedder):
    with pytest.raises(ValueError, match="No hay documentos válidos"):
        embedder.get_embeddings([""])


def test_long_text(embedder):
    assert embedder.get_embeddings(["palabra " * 1000]).shape == (1, 384)


def test_special_characters(embedder):
    assert embedder.get_embeddings(["Texto con emojis y símbolos @#$%"]).shape == (1, 384)


def test_embedding_consistency(embedder):
    texts = ["Texto de prueba consistente"]
    np.testing.assert_allclose(
        embedder.get_embeddings(texts), embedder.get_embeddings(texts), rtol=1e-5, atol=1e-7
    )
