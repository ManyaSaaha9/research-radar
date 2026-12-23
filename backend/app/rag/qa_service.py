from typing import List, Optional, Tuple
from sqlalchemy.orm import Session

from app.database.models import ResearchPaper
from app.rag.chunker import build_paper_chunks
from app.rag.llm_provider import generate_with_configured_llm, resolve_active_provider
from app.rag.vector_store import ChromaVectorStore, RetrievedChunk
from app.schemas.chat import CitationItem
from app.utils.logger import get_logger

logger = get_logger("research_radar.qa")

MIN_RELEVANCE_SCORE = 0.15

RAG_SYSTEM_PROMPT = """You are Research Radar's evidence-grounded research assistant.
Rules:
1. Answer ONLY using the provided context excerpts from the user's uploaded research papers.
2. Cite supporting statements inline using [Paper Title, p. X].
3. NEVER invent citations, page numbers, authors, datasets, or metrics not present in the context.
4. If the uploaded papers do not contain enough information to answer the question, explicitly say so."""


def index_single_paper(paper: ResearchPaper, vector_store: ChromaVectorStore) -> int:
    """Chunk and index a single extracted ResearchPaper into ChromaDB."""
    if paper.is_scanned or not paper.raw_page_texts:
        return 0
    chunks = build_paper_chunks(
        paper_id=paper.id,
        paper_title=paper.title or paper.filename,
        filename=paper.filename,
        raw_page_texts=paper.raw_page_texts,
    )
    return vector_store.index_paper_chunks(paper.id, chunks)


def index_missing_papers(db: Session, vector_store: ChromaVectorStore) -> Tuple[int, int]:
    """Ensure all non-scanned papers in SQLite are indexed in ChromaDB."""
    papers = db.query(ResearchPaper).filter(ResearchPaper.is_scanned.is_(False)).all()
    indexed_papers = 0
    total_chunks = 0
    for paper in papers:
        existing_count = vector_store.count_chunks(paper.id)
        if existing_count == 0 and paper.raw_page_texts:
            count = index_single_paper(paper, vector_store)
            if count > 0:
                indexed_papers += 1
                total_chunks += count
    return indexed_papers, vector_store.count_chunks()


def _to_citations(chunks: List[RetrievedChunk]) -> List[CitationItem]:
    citations: List[CitationItem] = []
    for chunk in chunks:
        snippet = chunk.text[:260].strip()
        if len(chunk.text) > 260:
            snippet += "..."
        citations.append(
            CitationItem(
                paper_id=chunk.paper_id,
                paper_title=chunk.paper_title,
                filename=chunk.filename,
                page_number=chunk.page_number,
                snippet=snippet,
                score=chunk.score,
            )
        )
    return citations


def _build_demo_grounded_answer(question: str, chunks: List[RetrievedChunk], provider: str) -> str:
    lines = [
        f"**[Demo Mode — Evidence-Grounded Extractive Summary | Active Provider: {provider.upper()} unconfigured/unreachable]**\n",
        f"Based on the retrieved sections from your uploaded papers for *\"{question}\"*, here are the most relevant evidence excerpts:\n",
    ]
    for idx, chunk in enumerate(chunks[:4], start=1):
        excerpt = chunk.text[:320].strip()
        if len(chunk.text) > 320:
            excerpt += "..."
        lines.append(
            f"{idx}. **[{chunk.paper_title}, p. {chunk.page_number}]** (similarity: {chunk.score:.2f})\n"
            f"   > {excerpt}"
        )
    lines.append(
        "\n*Configure `GEMINI_API_KEY` in `backend/.env` or start local Ollama to synthesize full natural-language answers from these retrieved excerpts.*"
    )
    return "\n".join(lines)


def answer_research_question(
    question: str,
    db: Session,
    vector_store: ChromaVectorStore,
    paper_ids: Optional[List[int]] = None,
    history_messages: Optional[List[dict]] = None,
    top_k: int = 5,
) -> dict:
    """Retrieve evidence chunks from ChromaDB and synthesize a citation-backed answer."""
    index_missing_papers(db, vector_store)
    provider = resolve_active_provider(db)

    if vector_store.count_chunks() == 0:
        return {
            "answer": (
                "No text-selectable research papers are currently indexed. "
                "Please upload at least one text-selectable PDF first so I can answer with citations."
            ),
            "citations": [],
            "has_sufficient_evidence": False,
            "is_demo_mode": False,
            "provider": provider,
        }

    retrieved = vector_store.query_similar(query_text=question, top_k=top_k, paper_ids=paper_ids)
    relevant = [c for c in retrieved if c.score >= MIN_RELEVANCE_SCORE]

    if not relevant:
        return {
            "answer": (
                "The currently uploaded research papers do not contain sufficiently relevant evidence "
                "to answer this question. Try rephrasing your question or uploading papers covering this topic."
            ),
            "citations": [],
            "has_sufficient_evidence": False,
            "is_demo_mode": False,
            "provider": provider,
        }

    citations = _to_citations(relevant)
    context_blocks = [
        f"[Source {i}: {c.paper_title} | File: {c.filename} | Page {c.page_number}]\n{c.text}"
        for i, c in enumerate(relevant, start=1)
    ]

    history_block = ""
    if history_messages:
        recent = history_messages[-4:]
        formatted = [f"{m['role'].upper()}: {m['content'][:400]}" for m in recent]
        history_block = "Recent conversation context:\n" + "\n".join(formatted) + "\n\n"

    user_prompt = (
        f"{history_block}"
        f"Uploaded Paper Excerpts:\n"
        + "\n\n---\n\n".join(context_blocks)
        + f"\n\nUser Question: {question}\n\n"
        + "Provide a clear, structured, evidence-based answer citing [Paper Title, p. X]."
    )

    llm_result = generate_with_configured_llm(
        system_prompt=RAG_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        db=db,
        temperature=0.2,
    )

    if llm_result is None:
        return {
            "answer": _build_demo_grounded_answer(question, relevant, provider),
            "citations": citations,
            "has_sufficient_evidence": True,
            "is_demo_mode": True,
            "provider": provider,
        }

    return {
        "answer": llm_result.text,
        "citations": citations,
        "has_sufficient_evidence": True,
        "is_demo_mode": llm_result.is_demo_mode,
        "provider": llm_result.provider,
    }
