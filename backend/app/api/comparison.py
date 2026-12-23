from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.comparison import ComparePapersRequest, ComparisonMatrixResponse
from app.services.comparison_service import compare_papers

router = APIRouter(prefix="/comparison", tags=["Cross-Paper Comparison"])


@router.post("/compare", response_model=ComparisonMatrixResponse, summary="Compare multiple research papers")
def run_paper_comparison(
    payload: ComparePapersRequest,
    db: Session = Depends(get_db),
) -> ComparisonMatrixResponse:
    try:
        return compare_papers(db=db, paper_ids=payload.paper_ids)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
