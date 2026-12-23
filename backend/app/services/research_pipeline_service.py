from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from app.agents.feasibility_agent import FeasibilityAgent
from app.agents.solution_agent import SolutionGenerationAgent
from app.agents.validation_agent import ValidationAgent
from app.agents.workflow import run_research_radar_workflow
from app.database.models import (
    ActivityLog,
    FeasibilityAssessment,
    GeneratedSolution,
    PaperAnalysis,
    ResearchGap,
    ResearchPaper,
)
from app.rag.vector_store import ChromaVectorStore
from app.schemas.gaps_solutions import (
    FeasibilityAssessmentResponse,
    GapDetectionRunResponse,
    GenerateSolutionsResponse,
    RankedSolutionsResponse,
    ResearchGapResponse,
    SolutionResponse,
    UpdateFeasibilityRatingsRequest,
)
from app.scoring.feasibility_engine import CRITERION_WEIGHTS, calculate_feasibility_score


def _paper_title_map(db: Session) -> Dict[int, str]:
    papers = db.query(ResearchPaper.id, ResearchPaper.title, ResearchPaper.filename).all()
    return {pid: (title or fname) for pid, title, fname in papers}


def _gap_to_schema(gap: ResearchGap, title_map: Dict[int, str]) -> ResearchGapResponse:
    rel_ids = gap.related_paper_ids or []
    return ResearchGapResponse(
        id=gap.id,
        title=gap.title,
        explanation=gap.explanation,
        supporting_evidence=gap.supporting_evidence,
        related_paper_ids=rel_ids,
        related_paper_titles=[title_map.get(pid, f"Paper #{pid}") for pid in rel_ids],
        page_references=gap.page_references or [],
        why_it_matters=gap.why_it_matters,
        origin_type=gap.origin_type,
        confidence_level=gap.confidence_level,
        validation_notes=gap.validation_notes,
        is_demo_mode=gap.is_demo_mode,
        created_at=gap.created_at,
    )


def _assessment_to_schema(assessment: FeasibilityAssessment) -> FeasibilityAssessmentResponse:
    ratings = {
        "technical_feasibility": assessment.technical_feasibility,
        "dataset_availability": assessment.dataset_availability,
        "implementation_time": assessment.implementation_time,
        "cost_and_resources": assessment.cost_and_resources,
        "required_skills": assessment.required_skills,
        "expected_impact": assessment.expected_impact,
    }
    contributions = {
        key: round((CRITERION_WEIGHTS[key] * val) / 5.0, 2)
        for key, val in ratings.items()
    }
    return FeasibilityAssessmentResponse(
        id=assessment.id,
        solution_id=assessment.solution_id,
        **ratings,
        criterion_explanations=assessment.criterion_explanations or {},
        weighted_contributions=contributions,
        strengths=assessment.strengths or [],
        weaknesses=assessment.weaknesses or [],
        final_score=assessment.final_score,
        category=assessment.category,
        is_recommended=assessment.is_recommended,
        recommendation_reason=assessment.recommendation_reason,
    )


def _solution_to_schema(sol: GeneratedSolution, gap_title: str) -> SolutionResponse:
    return SolutionResponse(
        id=sol.id,
        gap_id=sol.gap_id,
        gap_title=gap_title,
        title=sol.title,
        description=sol.description,
        how_it_addresses_gap=sol.how_it_addresses_gap,
        proposed_methodology=sol.proposed_methodology,
        suggested_algorithms=sol.suggested_algorithms or [],
        technologies_required=sol.technologies_required or [],
        dataset_requirements=sol.dataset_requirements,
        expected_outcome=sol.expected_outcome,
        potential_challenges=sol.potential_challenges or [],
        is_demo_mode=sol.is_demo_mode,
        created_at=sol.created_at,
        feasibility=_assessment_to_schema(sol.feasibility) if sol.feasibility else None,
    )


def _refresh_recommended_flag(db: Session) -> None:
    assessments = (
        db.query(FeasibilityAssessment)
        .order_by(FeasibilityAssessment.final_score.desc(), FeasibilityAssessment.id.asc())
        .all()
    )
    for idx, item in enumerate(assessments):
        item.is_recommended = idx == 0


def _persist_analysis_if_missing(db: Session, analyses: List[dict]) -> None:
    for a in analyses:
        pid = int(a["paper_id"])
        existing = db.query(PaperAnalysis).filter(PaperAnalysis.paper_id == pid).first()
        if not existing:
            db.add(
                PaperAnalysis(
                    paper_id=pid,
                    research_objective=a["research_objective"],
                    problem_addressed=a["problem_addressed"],
                    research_methodology=a["research_methodology"],
                    technologies_used=a["technologies_used"],
                    dataset_used=a["dataset_used"],
                    key_findings=a["key_findings"],
                    strengths=a["strengths"],
                    limitations=a["limitations"],
                    future_research_directions=a["future_research_directions"],
                    is_demo_mode=bool(a.get("is_demo_mode", False)),
                )
            )
            paper = db.query(ResearchPaper).filter(ResearchPaper.id == pid).first()
            if paper:
                paper.processing_status = "analyzed"


def run_gap_detection(
    db: Session,
    vector_store: Optional[ChromaVectorStore] = None,
    paper_ids: Optional[List[int]] = None,
    run_full_pipeline: bool = False,
) -> GapDetectionRunResponse:
    target_stage = "full" if run_full_pipeline else "gaps"
    state = run_research_radar_workflow(
        db=db,
        vector_store=vector_store,
        paper_ids=paper_ids,
        target_stage=target_stage,
    )

    _persist_analysis_if_missing(db, state.get("analyses") or [])

    # Replace previous gaps/solutions for a clean workspace run when running full or re-detecting
    db.query(ResearchGap).delete()
    db.flush()

    created_gaps: List[ResearchGap] = []
    solutions_by_gap = state.get("solutions_by_gap") or {}
    feasibility_map = state.get("feasibility_by_solution") or {}

    for gap_idx, gap_data in enumerate(state.get("gaps") or []):
        gap_row = ResearchGap(
            title=gap_data["title"],
            explanation=gap_data["explanation"],
            supporting_evidence=gap_data["supporting_evidence"],
            related_paper_ids=gap_data["related_paper_ids"],
            page_references=gap_data["page_references"],
            why_it_matters=gap_data["why_it_matters"],
            origin_type=gap_data["origin_type"],
            confidence_level=gap_data["confidence_level"],
            validation_notes=gap_data.get("validation_notes"),
            is_demo_mode=bool(gap_data.get("is_demo_mode", False)),
        )
        db.add(gap_row)
        db.flush()
        created_gaps.append(gap_row)

        for sol_idx, sol_data in enumerate(solutions_by_gap.get(gap_idx, [])):
            sol_row = GeneratedSolution(
                gap_id=gap_row.id,
                title=sol_data["title"],
                description=sol_data["description"],
                how_it_addresses_gap=sol_data["how_it_addresses_gap"],
                proposed_methodology=sol_data["proposed_methodology"],
                suggested_algorithms=sol_data["suggested_algorithms"],
                technologies_required=sol_data["technologies_required"],
                dataset_requirements=sol_data["dataset_requirements"],
                expected_outcome=sol_data["expected_outcome"],
                potential_challenges=sol_data["potential_challenges"],
                is_demo_mode=bool(sol_data.get("is_demo_mode", False)),
            )
            db.add(sol_row)
            db.flush()

            f_key = f"{gap_idx}:{sol_idx}"
            if f_key in feasibility_map:
                f_data = feasibility_map[f_key]
                db.add(FeasibilityAssessment(solution_id=sol_row.id, **f_data))

    db.flush()
    _refresh_recommended_flag(db)

    db.add(
        ActivityLog(
            event_type="gaps_detected",
            title=f"Discovered {len(created_gaps)} potential research gap(s)",
            description=f"LangGraph Supervisor completed ({target_stage} mode)",
        )
    )
    db.commit()

    title_map = _paper_title_map(db)
    for g in created_gaps:
        db.refresh(g)

    return GapDetectionRunResponse(
        gaps_detected=len(created_gaps),
        gaps=[_gap_to_schema(g, title_map) for g in created_gaps],
        workflow_trace=state.get("trace") or [],
        validation_summary=state.get("validation_report"),
    )


def list_gaps(db: Session) -> List[ResearchGapResponse]:
    title_map = _paper_title_map(db)
    gaps = db.query(ResearchGap).order_by(ResearchGap.id.asc()).all()
    return [_gap_to_schema(g, title_map) for g in gaps]


def generate_solutions_for_gap(gap_id: int, db: Session) -> GenerateSolutionsResponse:
    gap = db.query(ResearchGap).filter(ResearchGap.id == gap_id).first()
    if not gap:
        raise ValueError(f"Research gap {gap_id} not found.")

    # Remove existing solutions for this gap so regeneration stays clean
    db.query(GeneratedSolution).filter(GeneratedSolution.gap_id == gap_id).delete()
    db.flush()

    sol_agent = SolutionGenerationAgent()
    feas_agent = FeasibilityAgent()
    val_agent = ValidationAgent()

    gap_dict = {
        "title": gap.title,
        "explanation": gap.explanation,
        "supporting_evidence": gap.supporting_evidence,
        "related_paper_ids": gap.related_paper_ids or [],
        "page_references": gap.page_references or [],
        "why_it_matters": gap.why_it_matters,
        "origin_type": gap.origin_type,
    }
    generated = sol_agent.run(gap_dict, db=db)

    valid_pids = [p[0] for p in db.query(ResearchPaper.id).all()]
    val_agent.run([gap_dict], {0: generated}, valid_pids)

    created_solutions: List[GeneratedSolution] = []
    for sol_data in generated:
        sol_row = GeneratedSolution(gap_id=gap.id, **sol_data)
        db.add(sol_row)
        db.flush()
        f_data = feas_agent.run(sol_data, db=db)
        db.add(FeasibilityAssessment(solution_id=sol_row.id, **f_data))
        created_solutions.append(sol_row)

    db.flush()
    _refresh_recommended_flag(db)
    db.add(
        ActivityLog(
            event_type="solutions_generated",
            title=f"Generated {len(created_solutions)} solutions for gap #{gap.id}",
            description=gap.title,
        )
    )
    db.commit()

    for s in created_solutions:
        db.refresh(s)

    return GenerateSolutionsResponse(
        gap_id=gap.id,
        solutions_generated=len(created_solutions),
        solutions=[_solution_to_schema(s, gap.title) for s in created_solutions],
    )


def generate_solutions_for_all_gaps(db: Session) -> List[SolutionResponse]:
    gaps = db.query(ResearchGap).order_by(ResearchGap.id.asc()).all()
    if not gaps:
        raise ValueError("No research gaps detected yet. Run Research Gap Detection first.")
    for g in gaps:
        if not g.solutions:
            generate_solutions_for_gap(g.id, db)
    return list_solutions(db)


def list_solutions(db: Session) -> List[SolutionResponse]:
    rows = (
        db.query(GeneratedSolution, ResearchGap.title)
        .join(ResearchGap, ResearchGap.id == GeneratedSolution.gap_id)
        .order_by(GeneratedSolution.id.asc())
        .all()
    )
    return [_solution_to_schema(sol, gap_title) for sol, gap_title in rows]


def evaluate_all_solutions(db: Session) -> RankedSolutionsResponse:
    solutions = db.query(GeneratedSolution).all()
    if not solutions:
        return get_ranked_solutions(db)

    feas_agent = FeasibilityAgent()
    for sol in solutions:
        if sol.feasibility is None:
            f_data = feas_agent.run(
                {
                    "title": sol.title,
                    "description": sol.description,
                    "proposed_methodology": sol.proposed_methodology,
                    "technologies_required": sol.technologies_required,
                    "dataset_requirements": sol.dataset_requirements,
                    "potential_challenges": sol.potential_challenges,
                },
                db=db,
            )
            db.add(FeasibilityAssessment(solution_id=sol.id, **f_data))

    db.flush()
    _refresh_recommended_flag(db)
    db.commit()
    return get_ranked_solutions(db)


def update_solution_feasibility(
    solution_id: int,
    payload: UpdateFeasibilityRatingsRequest,
    db: Session,
) -> SolutionResponse:
    sol = db.query(GeneratedSolution).filter(GeneratedSolution.id == solution_id).first()
    if not sol:
        raise ValueError(f"Solution {solution_id} not found.")

    ratings = {
        "technical_feasibility": payload.technical_feasibility,
        "dataset_availability": payload.dataset_availability,
        "implementation_time": payload.implementation_time,
        "cost_and_resources": payload.cost_and_resources,
        "required_skills": payload.required_skills,
        "expected_impact": payload.expected_impact,
    }
    score_res = calculate_feasibility_score(ratings)

    assessment = sol.feasibility
    if assessment is None:
        assessment = FeasibilityAssessment(
            solution_id=sol.id,
            **ratings,
            criterion_explanations={},
            strengths=[],
            weaknesses=[],
            final_score=score_res.final_score,
            category=score_res.category,
            recommendation_reason=payload.recommendation_reason,
        )
        db.add(assessment)
    else:
        for k, v in ratings.items():
            setattr(assessment, k, v)
        assessment.final_score = score_res.final_score
        assessment.category = score_res.category
        if payload.recommendation_reason is not None:
            assessment.recommendation_reason = payload.recommendation_reason

    db.flush()
    _refresh_recommended_flag(db)
    db.add(
        ActivityLog(
            event_type="feasibility_updated",
            title=f"Recalculated feasibility for '{sol.title[:45]}'",
            description=f"Deterministic score: {score_res.final_score}/100 ({score_res.category})",
        )
    )
    db.commit()
    db.refresh(sol)
    return _solution_to_schema(sol, sol.gap.title)


def get_ranked_solutions(db: Session) -> RankedSolutionsResponse:
    rows = (
        db.query(GeneratedSolution, ResearchGap.title)
        .join(ResearchGap, ResearchGap.id == GeneratedSolution.gap_id)
        .outerjoin(FeasibilityAssessment, FeasibilityAssessment.solution_id == GeneratedSolution.id)
        .order_by(FeasibilityAssessment.final_score.desc(), GeneratedSolution.id.asc())
        .all()
    )
    ranked = [_solution_to_schema(sol, gap_title) for sol, gap_title in rows]
    recommended = next((s for s in ranked if s.feasibility and s.feasibility.is_recommended), ranked[0] if ranked else None)

    return RankedSolutionsResponse(
        total_solutions=len(ranked),
        recommended_solution=recommended,
        ranked_solutions=ranked,
        disclaimer=(
            "Criterion ratings (1–5) are AI-suggested or user-edited estimates and are not experimentally validated facts. "
            "Final scores are computed deterministically in Python via Σ(Weight × Rating) / 5."
        ),
    )
