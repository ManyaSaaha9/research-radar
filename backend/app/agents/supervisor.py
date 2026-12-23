from typing import Any, Dict, List, Optional, TypedDict


class ResearchRadarState(TypedDict, total=False):
    paper_ids: List[int]
    target_stage: str  # "gaps" | "solutions" | "full"
    analyses: List[Dict[str, Any]]
    evidence: List[Dict[str, Any]]
    comparison: Optional[Dict[str, Any]]
    gaps: List[Dict[str, Any]]
    solutions_by_gap: Dict[int, List[Dict[str, Any]]]
    feasibility_by_solution: Dict[str, Dict[str, Any]]
    validation_report: Optional[Dict[str, Any]]
    next_agent: str
    trace: List[str]


class SupervisorAgent:
    """Specialized Agent 1: Coordinates LangGraph workflow state and determines the next agent."""

    name = "supervisor_agent"

    def route(self, state: ResearchRadarState) -> ResearchRadarState:
        trace = list(state.get("trace") or [])
        target_stage = state.get("target_stage", "full")
        paper_ids = state.get("paper_ids") or []

        if not state.get("evidence"):
            next_step = "retrieval_agent"
        elif not state.get("analyses"):
            next_step = "paper_analysis_agent"
        elif len(paper_ids) >= 2 and state.get("comparison") is None:
            next_step = "comparison_agent"
        elif not state.get("gaps"):
            next_step = "research_gap_agent"
        elif target_stage in ("solutions", "full") and not state.get("solutions_by_gap"):
            next_step = "solution_agent"
        elif target_stage == "full" and not state.get("feasibility_by_solution"):
            next_step = "feasibility_agent"
        elif state.get("validation_report") is None:
            next_step = "validation_agent"
        else:
            next_step = "END"

        trace.append(f"supervisor -> {next_step}")
        return {
            **state,
            "next_agent": next_step,
            "trace": trace,
        }
