from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class DashboardMetrics(BaseModel):
    total_papers: int
    papers_analyzed: int
    research_gaps_discovered: int
    solutions_generated: int
    recommended_solutions: int


class ActivityItem(BaseModel):
    id: int
    event_type: str
    title: str
    description: Optional[str] = None
    created_at: datetime


class PipelineStagePoint(BaseModel):
    stage: str
    count: int


class FeasibilityDistributionPoint(BaseModel):
    category: str
    count: int


class RecommendedSolutionPreview(BaseModel):
    id: int
    title: str
    gap_title: str
    final_score: float
    category: str


class DashboardSummaryResponse(BaseModel):
    metrics: DashboardMetrics
    pipeline_overview: List[PipelineStagePoint]
    feasibility_distribution: List[FeasibilityDistributionPoint]
    recent_activity: List[ActivityItem]
    top_recommended: List[RecommendedSolutionPreview]
    has_papers: bool
