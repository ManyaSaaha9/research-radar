from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.analysis import BatchAnalysisResponse, PaperAnalysisReport
from app.services.analysis_service import (
    analyze_all_papers,
    analyze_paper,
    get_analysis_for_paper,
    list_analyses,
)

router = APIRouter(prefix="/analysis", tags=["Paper Analysis"])


@router.get("", response_model=List[PaperAnalysisReport], summary="List all structured paper analyses")
def get_all_analyses(db: Session = Depends(get_db)) -> List[PaperAnalysisReport]:
    return list_analyses(db)


@router.get("/paper/{paper_id}", response_model=PaperAnalysisReport, summary="Get analysis report for a specific paper")
def read_paper_analysis(paper_id: int, db: Session = Depends(get_db)) -> PaperAnalysisReport:
    report = get_analysis_for_paper(paper_id, db)
    if not report:
        raise HTTPException(status_code=404, detail=f"No analysis found for paper {paper_id}.")
    return report


@router.post("/paper/{paper_id}", response_model=PaperAnalysisReport, summary="Analyze a specific research paper")
def run_paper_analysis(
    paper_id: int,
    force_refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> PaperAnalysisReport:
    try:
        return analyze_paper(paper_id, db, force_refresh=force_refresh)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/all", response_model=BatchAnalysisResponse, summary="Analyze all uploaded non-scanned papers")
def run_all_analyses(
    force_refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> BatchAnalysisResponse:
    return analyze_all_papers(db, force_refresh=force_refresh)
