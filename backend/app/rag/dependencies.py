from functools import lru_cache

from app.rag.vector_store import ChromaVectorStore


@lru_cache(maxsize=1)
def get_vector_store() -> ChromaVectorStore:
    """FastAPI dependency returning the singleton persistent ChromaVectorStore."""
    return ChromaVectorStore()
