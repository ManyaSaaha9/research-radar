from typing import List, Optional
from sqlalchemy.orm import Session

from app.agents.paper_analysis_agent import PaperAnalysisAgent
from app.database.models import ActivityLog, PaperAnalysis, ResearchPaper
from app.schemas.analysis import BatchAnalysisResponse, PaperAnalysisReport


def _to_report(analysis: PaperAnalysis, paper: ResearchPaper) -> PaperAnalysisReport:
    return PaperAnalysisReport(
        id=analysis.id,
        paper_id=paper.id,
        paper_title=paper.title or paper.filename,
        filename=paper.filename,
        research_objective=analysis.research_objective or "",
        problem_addressed=analysis.problem_addressed or "",
        research_methodology=analysis.research_methodology or "",
        technologies_used=analysis.technologies_used or [],
        dataset_used=analysis.dataset_used or "",
        key_findings=analysis.key_findings or [],
        strengths=analysis.strengths or [],
        limitations=analysis.limitations or [],
        future_research_directions=analysis.future_research_directions or [],
        is_demo_mode=analysis.is_demo_mode,
        created_at=analysis.created_at,
    )


def analyze_paper(paper_id: int, db: Session, force_refresh: bool = False) -> PaperAnalysisReport:
    paper = db.query(ResearchPaper).filter(ResearchPaper.id == paper_id).first()
    if not paper:
        raise ValueError(f"Research paper {paper_id} not found.")
    if paper.is_scanned:
        raise ValueError("Cannot analyze a scanned PDF without selectable text.")

    existing = db.query(PaperAnalysis).filter(PaperAnalysis.paper_id == paper_id).first()
    if existing and not force_refresh:
        return _to_report(existing, paper)

    agent = PaperAnalysisAgent()
    result = agent.run(paper, db=db)

    if existing:
        for key, value in result.items():
            setattr(existing, key, value)
        record = existing
    else:
        record = PaperAnalysis(paper_id=paper.id, **result)
        db.add(record)

    paper.processing_status = "analyzed"
    db.add(
        ActivityLog(
            event_type="paper_analyzed",
            title=f"Analyzed: {paper.title or paper.filename}",
            description="Generated structured analysis report"
            + (" (Demo Mode)" if result["is_demo_mode"] else ""),
        )
    )
    db.commit()
    db.refresh(record)
    return _to_report(record, paper)


def analyze_all_papers(db: Session, force_refresh: bool = False) -> BatchAnalysisResponse:
    papers = db.query(ResearchPaper).filter(ResearchPaper.is_scanned.is_(False)).all()
    reports = [analyze_paper(p.id, db, force_refresh=force_refresh) for p in papers]
    return BatchAnalysisResponse(analyzed_count=len(reports), reports=reports)


def list_analyses(db: Session) -> List[PaperAnalysisReport]:
    rows = (
        db.query(PaperAnalysis, ResearchPaper)
        .join(ResearchPaper, ResearchPaper.id == PaperAnalysis.paper_id)
        .order_by(PaperAnalysis.created_at.desc())
        .all()
    )
    return [_to_report(analysis, paper) for analysis, paper in rows]


def get_analysis_for_paper(paper_id: int, db: Session) -> Optional[PaperAnalysisReport]:
    row = (
        db.query(PaperAnalysis, ResearchPaper)
        .join(ResearchPaper, ResearchPaper.id == PaperAnalysis.paper_id)
        .filter(PaperAnalysis.paper_id == paper_id)
        .first()
    )
    if not row:
        return None
    analysis, paper = row
    return _to_report(analysis, paper)
