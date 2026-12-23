from functools import lru_cache
from typing import List, Protocol

from app.utils.logger import get_logger

logger = get_logger("research_radar.embeddings")

DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


class EmbeddingProvider(Protocol):
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        ...

    def embed_query(self, text: str) -> List[float]:
        ...


class SentenceTransformerEmbedder:
    """Lazy-loaded local Sentence Transformers embedding provider."""

    def __init__(self, model_name: str = DEFAULT_EMBEDDING_MODEL):
        self.model_name = model_name
        self._model = None

    def _get_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            logger.info("Loading SentenceTransformer model: %s", self.model_name)
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        model = self._get_model()
        vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return vectors.tolist()

    def embed_query(self, text: str) -> List[float]:
        model = self._get_model()
        vector = model.encode([text], normalize_embeddings=True, show_progress_bar=False)[0]
        return vector.tolist()


@lru_cache(maxsize=1)
def get_default_embedder() -> SentenceTransformerEmbedder:
    return SentenceTransformerEmbedder()
