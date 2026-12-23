from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.models import (
    ActivityLog,
    FeasibilityAssessment,
    GeneratedSolution,
    PaperAnalysis,
    ResearchGap,
    ResearchPaper,
)
from app.schemas.dashboard import (
    ActivityItem,
    DashboardMetrics,
    DashboardSummaryResponse,
    FeasibilityDistributionPoint,
    PipelineStagePoint,
    RecommendedSolutionPreview,
)


def get_dashboard_summary(db: Session) -> DashboardSummaryResponse:
    """Aggregate real workspace metrics and chart series from SQLite."""
    total_papers = db.query(func.count(ResearchPaper.id)).scalar() or 0
    papers_analyzed = db.query(func.count(PaperAnalysis.id)).scalar() or 0
    research_gaps = db.query(func.count(ResearchGap.id)).scalar() or 0
    solutions_generated = db.query(func.count(GeneratedSolution.id)).scalar() or 0
    recommended_solutions = (
        db.query(func.count(FeasibilityAssessment.id))
        .filter(FeasibilityAssessment.is_recommended.is_(True))
        .scalar()
        or 0
    )

    pipeline_overview = [
        PipelineStagePoint(stage="Uploaded", count=total_papers),
        PipelineStagePoint(stage="Analyzed", count=papers_analyzed),
        PipelineStagePoint(stage="Gaps", count=research_gaps),
        PipelineStagePoint(stage="Solutions", count=solutions_generated),
        PipelineStagePoint(stage="Recommended", count=recommended_solutions),
    ]

    categories = [
        "Highly Feasible",
        "Moderately Feasible",
        "Challenging",
        "Low Feasibility",
    ]
    raw_counts = dict(
        db.query(FeasibilityAssessment.category, func.count(FeasibilityAssessment.id))
        .group_by(FeasibilityAssessment.category)
        .all()
    )
    feasibility_distribution = [
        FeasibilityDistributionPoint(category=cat, count=raw_counts.get(cat, 0))
        for cat in categories
    ]

    recent_logs = (
        db.query(ActivityLog)
        .order_by(ActivityLog.created_at.desc(), ActivityLog.id.desc())
        .limit(8)
        .all()
    )
    recent_activity = [
        ActivityItem(
            id=log.id,
            event_type=log.event_type,
            title=log.title,
            description=log.description,
            created_at=log.created_at,
        )
        for log in recent_logs
    ]

    top_rows = (
        db.query(GeneratedSolution, FeasibilityAssessment, ResearchGap)
        .join(FeasibilityAssessment, FeasibilityAssessment.solution_id == GeneratedSolution.id)
        .join(ResearchGap, ResearchGap.id == GeneratedSolution.gap_id)
        .order_by(FeasibilityAssessment.final_score.desc())
        .limit(3)
        .all()
    )
    top_recommended = [
        RecommendedSolutionPreview(
            id=solution.id,
            title=solution.title,
            gap_title=gap.title,
            final_score=assessment.final_score,
            category=assessment.category,
        )
        for solution, assessment, gap in top_rows
    ]

    return DashboardSummaryResponse(
        metrics=DashboardMetrics(
            total_papers=total_papers,
            papers_analyzed=papers_analyzed,
            research_gaps_discovered=research_gaps,
            solutions_generated=solutions_generated,
            recommended_solutions=recommended_solutions,
        ),
        pipeline_overview=pipeline_overview,
        feasibility_distribution=feasibility_distribution,
        recent_activity=recent_activity,
        top_recommended=top_recommended,
        has_papers=total_papers > 0,
    )
