import shutil
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.database.models import ActivityLog, ResearchPaper
from app.pdf_processing.extractor import extract_pdf_content
from app.rag.qa_service import index_single_paper
from app.rag.vector_store import ChromaVectorStore
from app.schemas.papers import (
    MultiPaperUploadResponse,
    PaperDeleteResponse,
    PaperDetailResponse,
    PaperPageText,
    PaperSummaryItem,
    PaperUploadItemResult,
)
from app.utils.config import settings
from app.utils.logger import get_logger

logger = get_logger("research_radar.papers")


def _to_summary(paper: ResearchPaper) -> PaperSummaryItem:
    return PaperSummaryItem(
        id=paper.id,
        filename=paper.filename,
        file_size_bytes=paper.file_size_bytes,
        page_count=paper.page_count,
        upload_status=paper.upload_status,
        processing_status=paper.processing_status,
        status_message=paper.status_message,
        is_scanned=paper.is_scanned,
        title=paper.title,
        authors=paper.authors or [],
        abstract=paper.abstract,
        keywords=paper.keywords or [],
        created_at=paper.created_at,
    )


def _to_detail(paper: ResearchPaper) -> PaperDetailResponse:
    return PaperDetailResponse(
        **_to_summary(paper).model_dump(),
        sections=paper.sections or {},
        section_pages=paper.section_pages or {},
        raw_page_texts=[PaperPageText(**p) for p in (paper.raw_page_texts or [])],
    )


async def upload_and_extract_papers(
    files: List[UploadFile],
    db: Session,
    upload_dir: Path | None = None,
    vector_store: Optional[ChromaVectorStore] = None,
) -> MultiPaperUploadResponse:
    """Validate, store, and extract text/metadata from multiple uploaded PDF files."""
    target_dir = upload_dir or Path(settings.upload_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    max_bytes = settings.max_upload_size_mb * 1024 * 1024

    results: List[PaperUploadItemResult] = []
    uploaded_count = 0
    failed_count = 0

    for file in files:
        original_name = Path(file.filename or "untitled.pdf").name
        if not original_name.lower().endswith(".pdf"):
            failed_count += 1
            results.append(
                PaperUploadItemResult(
                    filename=original_name,
                    success=False,
                    error="Only PDF (.pdf) files are allowed.",
                )
            )
            continue

        content = await file.read()
        file_size = len(content)
        if file_size == 0:
            failed_count += 1
            results.append(
                PaperUploadItemResult(
                    filename=original_name,
                    success=False,
                    error="Uploaded PDF file is empty.",
                )
            )
            continue

        if file_size > max_bytes:
            failed_count += 1
            results.append(
                PaperUploadItemResult(
                    filename=original_name,
                    success=False,
                    error=f"File exceeds maximum upload size of {settings.max_upload_size_mb} MB.",
                )
            )
            continue

        if not content.startswith(b"%PDF"):
            failed_count += 1
            results.append(
                PaperUploadItemResult(
                    filename=original_name,
                    success=False,
                    error="Invalid PDF signature. Please upload a valid PDF document.",
                )
            )
            continue

        unique_name = f"{uuid.uuid4().hex}_{original_name}"
        stored_path = target_dir / unique_name
        stored_path.write_bytes(content)

        try:
            extracted = extract_pdf_content(stored_path, original_name)
            processing_status = "scanned_no_ocr" if extracted.is_scanned else "extracted"
            paper = ResearchPaper(
                filename=original_name,
                stored_path=str(stored_path),
                file_size_bytes=file_size,
                page_count=extracted.page_count,
                upload_status="uploaded",
                processing_status=processing_status,
                status_message=extracted.status_message,
                is_scanned=extracted.is_scanned,
                title=extracted.title,
                authors=extracted.authors,
                abstract=extracted.abstract,
                keywords=extracted.keywords,
                sections=extracted.sections,
                section_pages=extracted.section_pages,
                raw_page_texts=extracted.raw_page_texts,
            )
            db.add(paper)
            db.flush()

            db.add(
                ActivityLog(
                    event_type="paper_uploaded",
                    title=f"Uploaded: {extracted.title or original_name}",
                    description=(
                        f"{extracted.page_count} pages · {processing_status}"
                        + (" (OCR not available)" if extracted.is_scanned else "")
                    ),
                )
            )
            db.commit()
            db.refresh(paper)

            if vector_store is not None and not paper.is_scanned:
                try:
                    chunk_count = index_single_paper(paper, vector_store)
                    if chunk_count > 0:
                        paper.processing_status = "indexed"
                        paper.status_message = (
                            f"Extracted and indexed {chunk_count} chunks into ChromaDB."
                        )
                        db.commit()
                        db.refresh(paper)
                except Exception as idx_exc:
                    logger.warning("PDF extracted but ChromaDB indexing skipped: %s", idx_exc)

            uploaded_count += 1
            results.append(
                PaperUploadItemResult(
                    filename=original_name,
                    success=True,
                    paper=_to_summary(paper),
                )
            )
        except ValueError as exc:
            db.rollback()
            if stored_path.exists():
                stored_path.unlink(missing_ok=True)
            failed_count += 1
            results.append(
                PaperUploadItemResult(
                    filename=original_name,
                    success=False,
                    error=str(exc),
                )
            )
        except Exception as exc:
            db.rollback()
            if stored_path.exists():
                stored_path.unlink(missing_ok=True)
            logger.exception("Unexpected error processing PDF %s", original_name)
            failed_count += 1
            results.append(
                PaperUploadItemResult(
                    filename=original_name,
                    success=False,
                    error=f"Processing failed: {exc}",
                )
            )

    return MultiPaperUploadResponse(
        uploaded_count=uploaded_count,
        failed_count=failed_count,
        results=results,
    )


def list_papers(db: Session) -> List[PaperSummaryItem]:
    papers = db.query(ResearchPaper).order_by(ResearchPaper.created_at.desc(), ResearchPaper.id.desc()).all()
    return [_to_summary(p) for p in papers]


def get_paper_detail(paper_id: int, db: Session) -> PaperDetailResponse | None:
    paper = db.query(ResearchPaper).filter(ResearchPaper.id == paper_id).first()
    if not paper:
        return None
    return _to_detail(paper)


def delete_paper(
    paper_id: int,
    db: Session,
    vector_store: Optional[ChromaVectorStore] = None,
) -> PaperDeleteResponse | None:
    paper = db.query(ResearchPaper).filter(ResearchPaper.id == paper_id).first()
    if not paper:
        return None

    filename = paper.filename
    stored_path = Path(paper.stored_path)
    db.delete(paper)
    db.add(
        ActivityLog(
            event_type="paper_deleted",
            title=f"Deleted: {filename}",
            description="Removed paper record and uploaded PDF file.",
        )
    )
    db.commit()

    if vector_store is not None:
        vector_store.delete_paper_chunks(paper_id)

    if stored_path.exists() and stored_path.is_file():
        try:
            stored_path.unlink()
        except OSError:
            logger.warning("Could not delete stored file %s", stored_path)

    return PaperDeleteResponse(
        deleted_id=paper_id,
        filename=filename,
        message=f"Deleted '{filename}' successfully.",
    )
