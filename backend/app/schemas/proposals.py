from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class GenerateProposalRequest(BaseModel):
    gap_id: int
    solution_id: int


class ProjectProposalResponse(BaseModel):
    id: int
    gap_id: Optional[int] = None
    solution_id: Optional[int] = None
    project_title: str
    abstract: str
    problem_statement: str
    existing_system: str
    existing_limitations: str
    proposed_system: str
    objectives: List[str]
    proposed_methodology: str
    technology_stack: List[str]
    expected_outcomes: List[str]
    implementation_roadmap: List[str]
    future_scope: str
    references: List[str]
    is_demo_mode: bool
    created_at: datetime
