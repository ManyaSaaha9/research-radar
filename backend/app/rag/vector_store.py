from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import chromadb

from app.rag.chunker import TextChunk
from app.rag.embeddings import EmbeddingProvider, get_default_embedder
from app.utils.config import settings
from app.utils.logger import get_logger

logger = get_logger("research_radar.vector_store")


@dataclass
class RetrievedChunk:
    chunk_id: str
    paper_id: int
    paper_title: str
    filename: str
    page_number: int
    text: str
    score: float


class ChromaVectorStore:
    """Persistent ChromaDB vector store for research paper chunks."""

    def __init__(
        self,
        persist_dir: Optional[str] = None,
        collection_name: str = "research_radar_chunks",
        embedder: Optional[EmbeddingProvider] = None,
    ):
        target_dir = persist_dir or settings.chroma_persist_dir
        Path(target_dir).mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=target_dir)
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        self.embedder = embedder or get_default_embedder()

    def index_paper_chunks(self, paper_id: int, chunks: List[TextChunk]) -> int:
        """Replace any previous chunks for paper_id and upsert new embedded chunks."""
        self.delete_paper_chunks(paper_id)
        if not chunks:
            return 0

        texts = [c.text for c in chunks]
        embeddings = self.embedder.embed_documents(texts)
        ids = [c.chunk_id for c in chunks]
        metadatas = [
            {
                "paper_id": c.paper_id,
                "paper_title": c.paper_title,
                "filename": c.filename,
                "page_number": c.page_number,
                "chunk_index": c.chunk_index,
            }
            for c in chunks
        ]

        self.collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )
        logger.info("Indexed %d chunks for paper_id=%d into ChromaDB", len(chunks), paper_id)
        return len(chunks)

    def delete_paper_chunks(self, paper_id: int) -> None:
        try:
            self.collection.delete(where={"paper_id": paper_id})
        except Exception as exc:
            logger.warning("Could not delete chunks for paper_id=%d: %s", paper_id, exc)

    def count_chunks(self, paper_id: Optional[int] = None) -> int:
        if paper_id is None:
            return self.collection.count()
        existing = self.collection.get(where={"paper_id": paper_id}, include=[])
        return len(existing.get("ids", []))

    def query_similar(
        self,
        query_text: str,
        top_k: int = 5,
        paper_ids: Optional[List[int]] = None,
    ) -> List[RetrievedChunk]:
        total = self.collection.count()
        if total == 0:
            return []

        query_embedding = self.embedder.embed_query(query_text)
        where_filter = None
        if paper_ids:
            if len(paper_ids) == 1:
                where_filter = {"paper_id": paper_ids[0]}
            else:
                where_filter = {"paper_id": {"$in": paper_ids}}

        n_results = min(top_k, total)
        raw = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        ids = (raw.get("ids") or [[]])[0]
        docs = (raw.get("documents") or [[]])[0]
        metas = (raw.get("metadatas") or [[]])[0]
        dists = (raw.get("distances") or [[]])[0]

        results: List[RetrievedChunk] = []
        for chunk_id, doc_text, meta, dist in zip(ids, docs, metas, dists):
            # Chroma cosine distance is in [0, 2]; similarity = 1 - distance
            similarity = max(0.0, round(1.0 - float(dist), 4))
            results.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    paper_id=int(meta["paper_id"]),
                    paper_title=str(meta.get("paper_title", "Untitled")),
                    filename=str(meta.get("filename", "")),
                    page_number=int(meta.get("page_number", 1)),
                    text=doc_text,
                    score=similarity,
                )
            )

        results.sort(key=lambda item: item.score, reverse=True)
        return results
