from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.gaps_solutions import GenerateSolutionsResponse, SolutionResponse
from app.services.research_pipeline_service import (
    generate_solutions_for_all_gaps,
    generate_solutions_for_gap,
    list_solutions,
)

router = APIRouter(prefix="/solutions", tags=["Solution Explorer"])


@router.get("", response_model=List[SolutionResponse], summary="List all generated candidate solutions")
def get_solutions(db: Session = Depends(get_db)) -> List[SolutionResponse]:
    return list_solutions(db)


@router.post("/generate/{gap_id}", response_model=GenerateSolutionsResponse, summary="Generate at least 3 solutions for a research gap")
def generate_for_gap(gap_id: int, db: Session = Depends(get_db)) -> GenerateSolutionsResponse:
    try:
        return generate_solutions_for_gap(gap_id=gap_id, db=db)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/generate-all", response_model=List[SolutionResponse], summary="Generate solutions for all detected gaps missing solutions")
def generate_all(db: Session = Depends(get_db)) -> List[SolutionResponse]:
    try:
        return generate_solutions_for_all_gaps(db=db)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
