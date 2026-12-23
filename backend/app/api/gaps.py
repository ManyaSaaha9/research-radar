from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.rag.dependencies import get_vector_store
from app.rag.vector_store import ChromaVectorStore
from app.schemas.gaps_solutions import (
    DetectGapsRequest,
    GapDetectionRunResponse,
    ResearchGapResponse,
)
from app.services.research_pipeline_service import list_gaps, run_gap_detection

router = APIRouter(prefix="/gaps", tags=["Research Gaps & Agentic Workflow"])


@router.get("", response_model=List[ResearchGapResponse], summary="List detected research gaps")
def get_research_gaps(db: Session = Depends(get_db)) -> List[ResearchGapResponse]:
    return list_gaps(db)


@router.post("/detect", response_model=GapDetectionRunResponse, summary="Run LangGraph multi-agent research gap detection")
def detect_research_gaps(
    payload: DetectGapsRequest,
    db: Session = Depends(get_db),
    vector_store: ChromaVectorStore = Depends(get_vector_store),
) -> GapDetectionRunResponse:
    try:
        return run_gap_detection(
            db=db,
            vector_store=vector_store,
            paper_ids=payload.paper_ids,
            run_full_pipeline=payload.run_full_pipeline,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
