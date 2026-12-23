from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from app.agents.comparison_agent import ComparisonAgent
from app.database.models import ActivityLog, ResearchPaper
from app.schemas.comparison import ComparisonMatrixResponse, PaperComparisonRow
from app.services.analysis_service import analyze_paper


def compare_papers(
    db: Session,
    paper_ids: Optional[List[int]] = None,
) -> ComparisonMatrixResponse:
    query = db.query(ResearchPaper).filter(ResearchPaper.is_scanned.is_(False))
    if paper_ids:
        query = query.filter(ResearchPaper.id.in_(paper_ids))
    papers = query.order_by(ResearchPaper.id.asc()).all()

    if len(papers) < 2:
        raise ValueError("Please upload at least 2 text-selectable papers to run cross-paper comparison.")

    rows: List[Dict] = []
    for paper in papers:
        report = analyze_paper(paper.id, db)
        rows.append(
            {
                "paper_id": paper.id,
                "paper_title": report.paper_title,
                "research_problem": report.problem_addressed,
                "objectives": report.research_objective,
                "methodologies": report.research_methodology,
                "algorithms": report.technologies_used,
                "datasets": report.dataset_used,
                "results": " ".join(report.key_findings),
                "limitations": report.limitations,
                "future_directions": report.future_research_directions,
            }
        )

    agent = ComparisonAgent()
    result = agent.run(rows, db=db)

    db.add(
        ActivityLog(
            event_type="papers_compared",
            title=f"Compared {len(rows)} research papers",
            description="Generated comparison matrix and cross-paper synthesis",
        )
    )
    db.commit()

    return ComparisonMatrixResponse(
        paper_count=result["paper_count"],
        papers=[PaperComparisonRow(**row) for row in result["papers"]],
        similarities=result["similarities"],
        differences=result["differences"],
        contradictory_findings=result["contradictory_findings"],
        repeated_limitations=result["repeated_limitations"],
        further_investigation_areas=result["further_investigation_areas"],
        technology_overlap_chart=result["technology_overlap_chart"],
        is_demo_mode=result["is_demo_mode"],
    )
