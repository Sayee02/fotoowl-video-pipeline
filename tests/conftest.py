import os
import shutil

import pytest

# Always run the test suite fully mocked -- no API key required (spec 3.5).
os.environ["FOTOOWL_USE_MOCK_LLM"] = "1"
os.environ.pop("FOTOOWL_FINAL_SUBMISSION", None)
os.environ.pop("FOTOOWL_ATTEMPT_RENDER", None)


@pytest.fixture(autouse=True)
def isolated_chroma_dir(tmp_path, monkeypatch):
    """Give each test its own Chroma persist dir so tests don't share state."""
    chroma_dir = tmp_path / ".chroma"
    monkeypatch.setenv("FOTOOWL_CHROMA_DIR", str(chroma_dir))

    # vector_store caches the client/collection via lru_cache; clear between tests.
    from src.rag import vector_store

    vector_store.get_client.cache_clear()
    vector_store._embedding_fn.cache_clear()
    yield
    vector_store.get_client.cache_clear()
    vector_store._embedding_fn.cache_clear()
    if chroma_dir.exists():
        shutil.rmtree(chroma_dir, ignore_errors=True)


@pytest.fixture
def image_dir():
    return os.path.join(os.path.dirname(__file__), "..", "images")
