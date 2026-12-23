from pathlib import Path
import fitz
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.session import Base, get_db
from app.main import app
from app.pdf_processing.extractor import extract_pdf_content
from app.rag.dependencies import get_vector_store
from app.utils.config import settings


def _build_research_pdf(path: Path) -> None:
    doc = fitz.open()
    page1 = doc.new_page()
    page1.insert_text((72, 60), "Adaptive RAG Systems for Academic Literature", fontsize=18)
    page1.insert_text((72, 90), "Alice Rao, Bob Verma", fontsize=11)
    page1.insert_text(
        (72, 125),
        (
            "Abstract\n"
            "This paper studies retrieval-augmented generation over scientific PDFs.\n\n"
            "Keywords: RAG, Research Gaps, Feasibility Scoring\n\n"
            "1. Introduction\n"
            "Researchers spend significant effort synthesizing multiple scholarly papers.\n\n"
            "2. Methodology\n"
            "We combine PyMuPDF chunking with dense vector embeddings and ChromaDB."
        ),
        fontsize=11,
    )

    page2 = doc.new_page()
    page2.insert_text(
        (72, 72),
        (
            "3. Results\n"
            "Our prototype achieved 89% citation precision on benchmark queries.\n\n"
            "4. Limitations\n"
            "Current evaluation uses a small corpus of 25 computer science papers.\n\n"
            "5. Conclusion\n"
            "Evidence-grounded RAG improves literature review workflows.\n\n"
            "6. Future Work\n"
            "Future work will integrate OCR for scanned archival documents."
        ),
        fontsize=11,
    )
    doc.save(str(path))
    doc.close()


def _build_scanned_pdf(path: Path) -> None:
    doc = fitz.open()
    page = doc.new_page()
    # Draw an opaque rectangle (no selectable text)
    page.draw_rect(fitz.Rect(50, 50, 200, 200), color=(0, 0, 0), fill=(0.8, 0.8, 0.8))
    doc.save(str(path))
    doc.close()


@pytest.fixture()
def papers_client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_papers.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(settings, "upload_dir", str(upload_dir))

    engine = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_vector_store] = lambda: None
    with TestClient(app) as client:
        yield client, upload_dir
    app.dependency_overrides.clear()
    engine.dispose()


def test_extract_pdf_sections_and_pages(tmp_path):
    pdf_path = tmp_path / "adaptive_rag.pdf"
    _build_research_pdf(pdf_path)

    extracted = extract_pdf_content(pdf_path, "adaptive_rag.pdf")
    assert extracted.is_scanned is False
    assert extracted.page_count == 2
    assert "Adaptive RAG Systems" in extracted.title
    assert "Alice Rao" in extracted.authors
    assert "retrieval-augmented generation" in (extracted.abstract or "")
    assert "RAG" in extracted.keywords
    assert "synthesizing multiple scholarly papers" in extracted.sections["introduction"]
    assert "PyMuPDF chunking" in extracted.sections["methodology"]
    assert "89% citation precision" in extracted.sections["results"]
    assert "25 computer science papers" in extracted.sections["limitations"]
    assert "improves literature review" in extracted.sections["conclusion"]
    assert "integrate OCR" in extracted.sections["future_work"]
    assert extracted.section_pages["methodology"] == [1]
    assert extracted.section_pages["results"] == [2]


def test_extract_scanned_pdf_gracefully(tmp_path):
    scanned_path = tmp_path / "scanned.pdf"
    _build_scanned_pdf(scanned_path)

    extracted = extract_pdf_content(scanned_path, "scanned.pdf")
    assert extracted.is_scanned is True
    assert extracted.page_count == 1
    assert "OCR is not enabled" in extracted.status_message


def test_upload_list_detail_and_delete_papers(papers_client, tmp_path):
    client, upload_dir = papers_client
    good_pdf = tmp_path / "paper1.pdf"
    scanned_pdf = tmp_path / "scan1.pdf"
    _build_research_pdf(good_pdf)
    _build_scanned_pdf(scanned_pdf)

    files = [
        ("files", ("paper1.pdf", good_pdf.read_bytes(), "application/pdf")),
        ("files", ("scan1.pdf", scanned_pdf.read_bytes(), "application/pdf")),
        ("files", ("notes.txt", b"not a pdf", "text/plain")),
    ]
    upload_res = client.post("/api/v1/papers/upload", files=files)
    assert upload_res.status_code == 200
    payload = upload_res.json()
    assert payload["uploaded_count"] == 2
    assert payload["failed_count"] == 1
    assert payload["results"][2]["success"] is False
    assert "Only PDF" in payload["results"][2]["error"]

    list_res = client.get("/api/v1/papers")
    assert list_res.status_code == 200
    items = list_res.json()
    assert len(items) == 2

    extracted_item = next(item for item in items if item["filename"] == "paper1.pdf")
    scanned_item = next(item for item in items if item["filename"] == "scan1.pdf")
    assert extracted_item["processing_status"] in ("extracted", "indexed")
    assert scanned_item["processing_status"] == "scanned_no_ocr"
    assert scanned_item["is_scanned"] is True

    detail_res = client.get(f"/api/v1/papers/{extracted_item['id']}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert len(detail["raw_page_texts"]) == 2
    assert "methodology" in detail["sections"]

    dash_res = client.get("/api/v1/dashboard/summary")
    assert dash_res.status_code == 200
    assert dash_res.json()["metrics"]["total_papers"] == 2
    assert dash_res.json()["has_papers"] is True

    stored_files_before = list(upload_dir.glob("*.pdf"))
    assert len(stored_files_before) == 2

    del_res = client.delete(f"/api/v1/papers/{extracted_item['id']}")
    assert del_res.status_code == 200
    assert del_res.json()["deleted_id"] == extracted_item["id"]

    stored_files_after = list(upload_dir.glob("*.pdf"))
    assert len(stored_files_after) == 1
