from typing import List
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.proposals import GenerateProposalRequest, ProjectProposalResponse
from app.services.proposal_pdf import build_proposal_pdf_bytes
from app.services.proposal_service import generate_proposal, get_proposal, list_proposals

router = APIRouter(prefix="/proposals", tags=["Project Proposals"])


@router.get("", response_model=List[ProjectProposalResponse], summary="List generated project proposals")
def get_all_proposals(db: Session = Depends(get_db)) -> List[ProjectProposalResponse]:
    return list_proposals(db)


@router.post("/generate", response_model=ProjectProposalResponse, summary="Generate a project proposal from a gap and solution")
def create_proposal(
    payload: GenerateProposalRequest,
    db: Session = Depends(get_db),
) -> ProjectProposalResponse:
    try:
        return generate_proposal(payload=payload, db=db)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{proposal_id}/pdf", summary="Download a generated project proposal as PDF")
def download_proposal_pdf(proposal_id: int, db: Session = Depends(get_db)):
    proposal = get_proposal(proposal_id, db)
    if not proposal:
        raise HTTPException(status_code=404, detail=f"Proposal {proposal_id} not found.")
    pdf_bytes = build_proposal_pdf_bytes(proposal)
    safe_name = f"research_radar_proposal_{proposal_id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
    )
