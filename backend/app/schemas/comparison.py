from typing import List, Optional
from pydantic import BaseModel


class PaperComparisonRow(BaseModel):
    paper_id: int
    paper_title: str
    research_problem: str
    objectives: str
    methodologies: str
    algorithms: List[str]
    datasets: str
    results: str
    limitations: List[str]
    future_directions: List[str]


class ComparisonMatrixResponse(BaseModel):
    paper_count: int
    papers: List[PaperComparisonRow]
    similarities: List[str]
    differences: List[str]
    contradictory_findings: List[str]
    repeated_limitations: List[str]
    further_investigation_areas: List[str]
    technology_overlap_chart: List[dict]
    is_demo_mode: bool


class ComparePapersRequest(BaseModel):
    paper_ids: Optional[List[int]] = None
