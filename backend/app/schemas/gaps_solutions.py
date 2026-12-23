from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class DetectGapsRequest(BaseModel):
    paper_ids: Optional[List[int]] = None
    run_full_pipeline: bool = False


class ResearchGapResponse(BaseModel):
    id: int
    title: str
    explanation: str
    supporting_evidence: str
    related_paper_ids: List[int]
    related_paper_titles: List[str] = []
    page_references: List[str]
    why_it_matters: str
    origin_type: str
    confidence_level: str
    validation_notes: Optional[str] = None
    is_demo_mode: bool
    created_at: datetime


class GapDetectionRunResponse(BaseModel):
    gaps_detected: int
    gaps: List[ResearchGapResponse]
    workflow_trace: List[str]
    validation_summary: Optional[dict] = None


class FeasibilityAssessmentResponse(BaseModel):
    id: int
    solution_id: int
    technical_feasibility: float
    dataset_availability: float
    implementation_time: float
    cost_and_resources: float
    required_skills: float
    expected_impact: float
    criterion_explanations: Dict[str, str]
    weighted_contributions: Dict[str, float]
    strengths: List[str]
    weaknesses: List[str]
    final_score: float
    category: str
    is_recommended: bool
    recommendation_reason: Optional[str] = None


class SolutionResponse(BaseModel):
    id: int
    gap_id: int
    gap_title: str
    title: str
    description: str
    how_it_addresses_gap: str
    proposed_methodology: str
    suggested_algorithms: List[str]
    technologies_required: List[str]
    dataset_requirements: str
    expected_outcome: str
    potential_challenges: List[str]
    is_demo_mode: bool
    created_at: datetime
    feasibility: Optional[FeasibilityAssessmentResponse] = None


class GenerateSolutionsResponse(BaseModel):
    gap_id: int
    solutions_generated: int
    solutions: List[SolutionResponse]


class UpdateFeasibilityRatingsRequest(BaseModel):
    technical_feasibility: float = Field(..., ge=1.0, le=5.0)
    dataset_availability: float = Field(..., ge=1.0, le=5.0)
    implementation_time: float = Field(..., ge=1.0, le=5.0)
    cost_and_resources: float = Field(..., ge=1.0, le=5.0)
    required_skills: float = Field(..., ge=1.0, le=5.0)
    expected_impact: float = Field(..., ge=1.0, le=5.0)
    recommendation_reason: Optional[str] = None


class RankedSolutionsResponse(BaseModel):
    total_solutions: int
    recommended_solution: Optional[SolutionResponse] = None
    ranked_solutions: List[SolutionResponse]
    disclaimer: str
