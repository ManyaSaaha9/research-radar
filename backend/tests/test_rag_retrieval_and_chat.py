import hashlib
import math
from pathlib import Path
from typing import List

import fitz
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.session import Base, get_db
from app.main import app
from app.rag.chunker import build_paper_chunks
from app.rag.dependencies import get_vector_store
from app.rag.vector_store import ChromaVectorStore


class HashTestEmbedder:
    """Deterministic local bag-of-words hash embedder for fast offline retrieval unit tests."""

    DIM = 128

    def _embed(self, text: str) -> List[float]:
        vec = [0.0] * self.DIM
        for token in text.lower().split():
            clean = "".join(ch for ch in token if ch.isalnum())
            if not clean:
                continue
            idx = int(hashlib.md5(clean.encode("utf-8")).hexdigest(), 16) % self.DIM
            vec[idx] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> List[float]:
        return self._embed(text)


def _create_sample_pdf(path: Path, title: str, page1_body: str, page2_body: str) -> None:
    doc = fitz.open()
    p1 = doc.new_page()
    p1.insert_text((72, 60), title, fontsize=16)
    p1.insert_text((72, 100), page1_body, fontsize=11)
    p2 = doc.new_page()
    p2.insert_text((72, 72), page2_body, fontsize=11)
    doc.save(str(path))
    doc.close()


@pytest.fixture()
def rag_client(tmp_path):
    db_file = tmp_path / "test_rag.db"
    chroma_dir = tmp_path / "chroma_test"
    engine = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    test_store = ChromaVectorStore(
        persist_dir=str(chroma_dir),
        collection_name="test_rag_chunks",
        embedder=HashTestEmbedder(),
    )

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_vector_store] = lambda: test_store
    with TestClient(app) as client:
        yield client, test_store
    app.dependency_overrides.clear()
    engine.dispose()


def test_chunker_preserves_page_numbers_and_metadata():
    pages = [
        {"page_number": 1, "text": "Introduction to medical imaging transformers and datasets. " * 25},
        {"page_number": 2, "text": "Experimental evaluation on ChestX-ray14 showed strong AUC scores."},
    ]
    chunks = build_paper_chunks(
        paper_id=7,
        paper_title="Medical Imaging Transformers",
        filename="med_transformers.pdf",
        raw_page_texts=pages,
        chunk_size=300,
        chunk_overlap=50,
    )
    assert len(chunks) >= 2
    assert any(c.page_number == 1 for c in chunks)
    assert any(c.page_number == 2 for c in chunks)
    assert all(c.paper_id == 7 and c.paper_title == "Medical Imaging Transformers" for c in chunks)


def test_chromadb_retrieval_and_missing_evidence_guard(rag_client, tmp_path):
    client, test_store = rag_client

    # Empty corpus check
    empty_ask = client.post("/api/v1/chat/ask", json={"question": "What datasets are used?"})
    assert empty_ask.status_code == 200
    assert empty_ask.json()["has_sufficient_evidence"] is False
    assert empty_ask.json()["citations"] == []

    # Upload a paper and verify automatic indexing + cited answer
    pdf_path = tmp_path / "rag_paper.pdf"
    _create_sample_pdf(
        pdf_path,
        "Federated Learning for Healthcare Diagnostics",
        "1. Introduction\nFederated learning trains diagnostic models across hospitals without sharing raw patient records.",
        "2. Methodology and Datasets\nWe evaluate FedAvg and differential privacy on the MIMIC-III and CheXpert datasets.",
    )
    upload_res = client.post(
        "/api/v1/papers/upload",
        files=[("files", ("rag_paper.pdf", pdf_path.read_bytes(), "application/pdf"))],
    )
    assert upload_res.status_code == 200
    assert test_store.count_chunks() >= 2

    ask_res = client.post(
        "/api/v1/chat/ask",
        json={"question": "What datasets are used for federated learning?"},
    )
    assert ask_res.status_code == 200
    data = ask_res.json()
    assert data["has_sufficient_evidence"] is True
    assert len(data["citations"]) >= 1
    assert any(c["page_number"] == 2 for c in data["citations"])
    assert "Federated Learning" in data["citations"][0]["paper_title"]

    # Unrelated question should explicitly say evidence is missing (never invent citations)
    unrelated_res = client.post(
        "/api/v1/chat/ask",
        json={"question": "quantum entanglement superconductivity cryogenic qubits"},
    )
    assert unrelated_res.status_code == 200
    assert unrelated_res.json()["has_sufficient_evidence"] is False
    assert unrelated_res.json()["citations"] == []

    # Conversation history persistence
    conv_id = data["conversation_id"]
    history_res = client.get(f"/api/v1/chat/conversations/{conv_id}")
    assert history_res.status_code == 200
    assert len(history_res.json()["messages"]) == 2
