from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class PaperAnalysisReport(BaseModel):
    id: int
    paper_id: int
    paper_title: str
    filename: str
    research_objective: str
    problem_addressed: str
    research_methodology: str
    technologies_used: List[str]
    dataset_used: str
    key_findings: List[str]
    strengths: List[str]
    limitations: List[str]
    future_research_directions: List[str]
    is_demo_mode: bool
    created_at: datetime


class BatchAnalysisResponse(BaseModel):
    analyzed_count: int
    reports: List[PaperAnalysisReport]
