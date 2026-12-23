from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.database.models import (
    ActivityLog,
    GeneratedSolution,
    ProjectProposal,
    ResearchGap,
    ResearchPaper,
)
from app.rag.llm_provider import generate_json_with_llm
from app.schemas.proposals import GenerateProposalRequest, ProjectProposalResponse

PROPOSAL_SYSTEM_PROMPT = """You are generating an academic student project proposal for Research Radar.
Return a single JSON object with exact keys:
- project_title (string)
- abstract (string)
- problem_statement (string)
- existing_system (string)
- existing_limitations (string)
- proposed_system (string)
- objectives (array of strings)
- proposed_methodology (string)
- technology_stack (array of strings)
- expected_outcomes (array of strings)
- implementation_roadmap (array of strings, e.g. Week 1-2..., Week 3-4...)
- future_scope (string)
- references (array of paper citation strings from the provided papers)"""


def _to_proposal_schema(p: ProjectProposal) -> ProjectProposalResponse:
    return ProjectProposalResponse(
        id=p.id,
        gap_id=p.gap_id,
        solution_id=p.solution_id,
        project_title=p.project_title,
        abstract=p.abstract,
        problem_statement=p.problem_statement,
        existing_system=p.existing_system,
        existing_limitations=p.existing_limitations,
        proposed_system=p.proposed_system,
        objectives=p.objectives or [],
        proposed_methodology=p.proposed_methodology,
        technology_stack=p.technology_stack or [],
        expected_outcomes=p.expected_outcomes or [],
        implementation_roadmap=p.implementation_roadmap or [],
        future_scope=p.future_scope,
        references=p.references or [],
        is_demo_mode=p.is_demo_mode,
        created_at=p.created_at,
    )


def _demo_proposal(
    gap: ResearchGap,
    solution: GeneratedSolution,
    papers: List[ResearchPaper],
) -> Dict[str, Any]:
    references = [
        f"{p.title or p.filename} ({p.filename}, {p.page_count} pages)"
        + (f" — Authors: {', '.join(p.authors)}" if p.authors else "")
        for p in papers
    ] or [f"Uploaded corpus references: {', '.join(gap.page_references or [])}"]

    feas_note = ""
    if solution.feasibility:
        feas_note = f" (Feasibility Score: {solution.feasibility.final_score}/100 — {solution.feasibility.category})"

    return {
        "project_title": f"{solution.title}: Addressing {gap.title[:60]}",
        "abstract": (
            f"This project addresses the research gap '{gap.title}' identified across the analyzed literature. "
            f"{solution.description} The proposed system follows a practical, open-source architecture{feas_note}."
        ),
        "problem_statement": f"{gap.explanation} Supporting evidence: {gap.supporting_evidence}",
        "existing_system": (
            "Existing approaches documented in the analyzed papers rely on isolated evaluation pipelines and fixed experimental conditions."
        ),
        "existing_limitations": gap.supporting_evidence,
        "proposed_system": f"{solution.description} {solution.how_it_addresses_gap}",
        "objectives": [
            f"Analyze and reproduce key baseline constraints related to: {gap.title}",
            f"Design and implement: {solution.title}",
            f"Evaluate performance on {solution.dataset_requirements}",
            "Document reproducible findings and implementation trade-offs.",
        ],
        "proposed_methodology": solution.proposed_methodology,
        "technology_stack": solution.technologies_required or ["Python", "FastAPI", "React", "SQLite"],
        "expected_outcomes": [
            solution.expected_outcome,
            "Reproducible evaluation benchmarks and clean documentation.",
        ],
        "implementation_roadmap": [
            "Weeks 1–2: Literature validation, dataset acquisition, and environment setup",
            "Weeks 3–4: Core pipeline & baseline algorithm implementation",
            "Weeks 5–6: Proposed module integration and REST/UI development",
            "Weeks 7–8: Benchmarking, ablation checks, and final report preparation",
        ],
        "future_scope": (
            "Extend the prototype with larger cross-domain datasets, automated hyperparameter sweeps, and longitudinal user evaluation."
        ),
        "references": references,
        "is_demo_mode": True,
    }


def generate_proposal(payload: GenerateProposalRequest, db: Session) -> ProjectProposalResponse:
    gap = db.query(ResearchGap).filter(ResearchGap.id == payload.gap_id).first()
    if not gap:
        raise ValueError(f"Research gap {payload.gap_id} not found.")

    solution = db.query(GeneratedSolution).filter(GeneratedSolution.id == payload.solution_id).first()
    if not solution:
        raise ValueError(f"Solution {payload.solution_id} not found.")

    rel_ids = gap.related_paper_ids or []
    papers = (
        db.query(ResearchPaper).filter(ResearchPaper.id.in_(rel_ids)).all()
        if rel_ids
        else db.query(ResearchPaper).filter(ResearchPaper.is_scanned.is_(False)).all()
    )

    fallback = _demo_proposal(gap, solution, papers)
    prompt_context = {
        "gap": {
            "title": gap.title,
            "explanation": gap.explanation,
            "evidence": gap.supporting_evidence,
            "why_it_matters": gap.why_it_matters,
        },
        "solution": {
            "title": solution.title,
            "description": solution.description,
            "methodology": solution.proposed_methodology,
            "algorithms": solution.suggested_algorithms,
            "technologies": solution.technologies_required,
            "datasets": solution.dataset_requirements,
            "expected_outcome": solution.expected_outcome,
        },
        "papers": fallback["references"],
    }

    parsed, is_demo, _ = generate_json_with_llm(
        system_prompt=PROPOSAL_SYSTEM_PROMPT,
        user_prompt=f"Generate a complete student project proposal from:\n{prompt_context}",
        db=db,
        temperature=0.25,
    )

    if not isinstance(parsed, dict) or not parsed.get("project_title"):
        data = fallback
    else:
        data = {
            "project_title": str(parsed.get("project_title") or fallback["project_title"]),
            "abstract": str(parsed.get("abstract") or fallback["abstract"]),
            "problem_statement": str(parsed.get("problem_statement") or fallback["problem_statement"]),
            "existing_system": str(parsed.get("existing_system") or fallback["existing_system"]),
            "existing_limitations": str(parsed.get("existing_limitations") or fallback["existing_limitations"]),
            "proposed_system": str(parsed.get("proposed_system") or fallback["proposed_system"]),
            "objectives": [str(x) for x in (parsed.get("objectives") or fallback["objectives"])],
            "proposed_methodology": str(parsed.get("proposed_methodology") or fallback["proposed_methodology"]),
            "technology_stack": [str(x) for x in (parsed.get("technology_stack") or fallback["technology_stack"])],
            "expected_outcomes": [str(x) for x in (parsed.get("expected_outcomes") or fallback["expected_outcomes"])],
            "implementation_roadmap": [
                str(x) for x in (parsed.get("implementation_roadmap") or fallback["implementation_roadmap"])
            ],
            "future_scope": str(parsed.get("future_scope") or fallback["future_scope"]),
            "references": fallback["references"],  # Always preserve grounded references to actual uploaded papers
            "is_demo_mode": is_demo,
        }

    row = ProjectProposal(gap_id=gap.id, solution_id=solution.id, **data)
    db.add(row)
    db.add(
        ActivityLog(
            event_type="proposal_generated",
            title=f"Generated proposal: {data['project_title'][:55]}",
            description=f"Linked to Gap #{gap.id} and Solution #{solution.id}",
        )
    )
    db.commit()
    db.refresh(row)
    return _to_proposal_schema(row)


def list_proposals(db: Session) -> List[ProjectProposalResponse]:
    rows = db.query(ProjectProposal).order_by(ProjectProposal.created_at.desc(), ProjectProposal.id.desc()).all()
    return [_to_proposal_schema(r) for r in rows]


def get_proposal(proposal_id: int, db: Session) -> Optional[ProjectProposalResponse]:
    row = db.query(ProjectProposal).filter(ProjectProposal.id == proposal_id).first()
    return _to_proposal_schema(row) if row else None
