from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.gaps_solutions import (
    RankedSolutionsResponse,
    SolutionResponse,
    UpdateFeasibilityRatingsRequest,
)
from app.services.research_pipeline_service import (
    evaluate_all_solutions,
    get_ranked_solutions,
    update_solution_feasibility,
)

router = APIRouter(prefix="/feasibility", tags=["Feasibility Scoring & Ranking"])


@router.get("/ranked", response_model=RankedSolutionsResponse, summary="Get all solutions ranked by deterministic feasibility score")
def read_ranked_solutions(db: Session = Depends(get_db)) -> RankedSolutionsResponse:
    return get_ranked_solutions(db)


@router.post("/evaluate-all", response_model=RankedSolutionsResponse, summary="Evaluate any unscored solutions and rank all")
def evaluate_and_rank(db: Session = Depends(get_db)) -> RankedSolutionsResponse:
    return evaluate_all_solutions(db)


@router.put("/{solution_id}", response_model=SolutionResponse, summary="Edit criterion ratings and deterministically recalculate feasibility score")
def recalculate_solution_score(
    solution_id: int,
    payload: UpdateFeasibilityRatingsRequest,
    db: Session = Depends(get_db),
) -> SolutionResponse:
    try:
        return update_solution_feasibility(solution_id=solution_id, payload=payload, db=db)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
