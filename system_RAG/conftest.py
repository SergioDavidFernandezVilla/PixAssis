import pytest

@pytest.fixture(scope="session")
def test_data_dir(tmp_path_factory):
    """Directorio temporal para todos los tests"""
    return tmp_path_factory.mktemp("test_data")

@pytest.fixture
def cleanup_datasets():
    """Limpia datasets después de cada test"""
    yield