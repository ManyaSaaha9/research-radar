from typing import List
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.rag.dependencies import get_vector_store
from app.rag.vector_store import ChromaVectorStore
from app.schemas.papers import (
    MultiPaperUploadResponse,
    PaperDeleteResponse,
    PaperDetailResponse,
    PaperSummaryItem,
)
from app.services.paper_service import (
    delete_paper,
    get_paper_detail,
    list_papers,
    upload_and_extract_papers,
)

router = APIRouter(prefix="/papers", tags=["Research Papers"])


@router.post("/upload", response_model=MultiPaperUploadResponse, summary="Upload one or more research paper PDFs")
async def upload_papers(
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    vector_store: ChromaVectorStore = Depends(get_vector_store),
) -> MultiPaperUploadResponse:
    if not files:
        raise HTTPException(status_code=400, detail="Please select at least one PDF file to upload.")
    return await upload_and_extract_papers(files=files, db=db, vector_store=vector_store)


@router.get("", response_model=List[PaperSummaryItem], summary="List all uploaded research papers")
def get_all_papers(db: Session = Depends(get_db)) -> List[PaperSummaryItem]:
    return list_papers(db)


@router.get("/{paper_id}", response_model=PaperDetailResponse, summary="Get extracted metadata and sections for a paper")
def get_single_paper(paper_id: int, db: Session = Depends(get_db)) -> PaperDetailResponse:
    paper = get_paper_detail(paper_id, db)
    if not paper:
        raise HTTPException(status_code=404, detail=f"Research paper {paper_id} not found.")
    return paper


@router.delete("/{paper_id}", response_model=PaperDeleteResponse, summary="Delete an uploaded research paper")
def remove_paper(
    paper_id: int,
    db: Session = Depends(get_db),
    vector_store: ChromaVectorStore = Depends(get_vector_store),
) -> PaperDeleteResponse:
    deleted = delete_paper(paper_id, db, vector_store=vector_store)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Research paper {paper_id} not found.")
    return deleted
