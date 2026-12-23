from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from app.database.models import ResearchPaper
from app.rag.qa_service import index_missing_papers
from app.rag.vector_store import ChromaVectorStore, RetrievedChunk


class RetrievalAgent:
    """Specialized Agent 3: Retrieves evidence excerpts with paper and page references from ChromaDB."""

    name = "retrieval_agent"

    DEFAULT_QUERIES = [
        "limitations constraints challenges drawbacks weaknesses",
        "future work future research directions open problems",
        "dataset evaluation benchmark scalability performance",
    ]

    def run(
        self,
        db: Session,
        vector_store: Optional[ChromaVectorStore] = None,
        paper_ids: Optional[List[int]] = None,
        queries: Optional[List[str]] = None,
        top_k_per_query: int = 4,
    ) -> List[Dict[str, object]]:
        target_queries = queries or self.DEFAULT_QUERIES
        evidence: List[Dict[str, object]] = []
        seen_ids = set()

        if vector_store is not None:
            try:
                index_missing_papers(db, vector_store)
                for q in target_queries:
                    hits: List[RetrievedChunk] = vector_store.query_similar(
                        query_text=q,
                        top_k=top_k_per_query,
                        paper_ids=paper_ids,
                    )
                    for hit in hits:
                        if hit.chunk_id in seen_ids:
                            continue
                        seen_ids.add(hit.chunk_id)
                        evidence.append(
                            {
                                "chunk_id": hit.chunk_id,
                                "paper_id": hit.paper_id,
                                "paper_title": hit.paper_title,
                                "filename": hit.filename,
                                "page_number": hit.page_number,
                                "text": hit.text,
                                "score": hit.score,
                            }
                        )
            except Exception:
                evidence = []

        # Fallback to direct page-text evidence if ChromaDB has no hits or vector store is unavailable
        if not evidence:
            q_papers = db.query(ResearchPaper).filter(ResearchPaper.is_scanned.is_(False))
            if paper_ids:
                q_papers = q_papers.filter(ResearchPaper.id.in_(paper_ids))
            for paper in q_papers.all():
                for page in (paper.raw_page_texts or [])[:3]:
                    text = str(page.get("text", "") or "").strip()
                    if text:
                        evidence.append(
                            {
                                "chunk_id": f"direct_{paper.id}_p{page.get('page_number', 1)}",
                                "paper_id": paper.id,
                                "paper_title": paper.title or paper.filename,
                                "filename": paper.filename,
                                "page_number": int(page.get("page_number", 1)),
                                "text": text[:600],
                                "score": 0.5,
                            }
                        )

        return evidence
