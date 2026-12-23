from typing import Any, Dict, List, Optional
from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.agents.comparison_agent import ComparisonAgent
from app.agents.feasibility_agent import FeasibilityAgent
from app.agents.paper_analysis_agent import PaperAnalysisAgent
from app.agents.research_gap_agent import ResearchGapAgent
from app.agents.retrieval_agent import RetrievalAgent
from app.agents.solution_agent import SolutionGenerationAgent
from app.agents.supervisor import ResearchRadarState, SupervisorAgent
from app.agents.validation_agent import ValidationAgent
from app.database.models import ResearchPaper
from app.rag.vector_store import ChromaVectorStore


def run_research_radar_workflow(
    db: Session,
    vector_store: Optional[ChromaVectorStore] = None,
    paper_ids: Optional[List[int]] = None,
    target_stage: str = "full",
) -> ResearchRadarState:
    """
    Execute the multi-agent Research Radar pipeline coordinated by the Supervisor Agent via LangGraph.
    """
    q = db.query(ResearchPaper).filter(ResearchPaper.is_scanned.is_(False))
    if paper_ids:
        q = q.filter(ResearchPaper.id.in_(paper_ids))
    papers = q.order_by(ResearchPaper.id.asc()).all()
    if not papers:
        raise ValueError("At least one text-selectable research paper is required to run the agent workflow.")

    resolved_ids = [p.id for p in papers]
    paper_map = {p.id: p for p in papers}

    supervisor = SupervisorAgent()
    retrieval_agent = RetrievalAgent()
    analysis_agent = PaperAnalysisAgent()
    comparison_agent = ComparisonAgent()
    gap_agent = ResearchGapAgent()
    solution_agent = SolutionGenerationAgent()
    feasibility_agent = FeasibilityAgent()
    validation_agent = ValidationAgent()

    def supervisor_node(state: ResearchRadarState) -> ResearchRadarState:
        return supervisor.route(state)

    def retrieval_node(state: ResearchRadarState) -> ResearchRadarState:
        evidence = retrieval_agent.run(
            db=db,
            vector_store=vector_store,
            paper_ids=state["paper_ids"],
        )
        return {
            **state,
            "evidence": evidence,
            "trace": list(state.get("trace") or []) + [f"retrieval_agent ({len(evidence)} chunks)"],
        }

    def analysis_node(state: ResearchRadarState) -> ResearchRadarState:
        analyses: List[Dict[str, Any]] = []
        for pid in state["paper_ids"]:
            paper = paper_map[pid]
            report = analysis_agent.run(paper, db=db)
            analyses.append(
                {
                    "paper_id": paper.id,
                    "paper_title": paper.title or paper.filename,
                    **report,
                }
            )
        return {
            **state,
            "analyses": analyses,
            "trace": list(state.get("trace") or []) + [f"paper_analysis_agent ({len(analyses)} papers)"],
        }

    def comparison_node(state: ResearchRadarState) -> ResearchRadarState:
        rows = [
            {
                "paper_id": a["paper_id"],
                "paper_title": a["paper_title"],
                "research_problem": a["problem_addressed"],
                "objectives": a["research_objective"],
                "methodologies": a["research_methodology"],
                "algorithms": a["technologies_used"],
                "datasets": a["dataset_used"],
                "results": " ".join(a["key_findings"]),
                "limitations": a["limitations"],
                "future_directions": a["future_research_directions"],
            }
            for a in state["analyses"]
        ]
        comparison = comparison_agent.run(rows, db=db)
        return {
            **state,
            "comparison": comparison,
            "trace": list(state.get("trace") or []) + ["comparison_agent (done)"],
        }

    def gap_node(state: ResearchRadarState) -> ResearchRadarState:
        gaps = gap_agent.run(
            analyses=state["analyses"],
            evidence=state["evidence"],
            comparison=state.get("comparison"),
            db=db,
        )
        return {
            **state,
            "gaps": gaps,
            "trace": list(state.get("trace") or []) + [f"research_gap_agent ({len(gaps)} gaps)"],
        }

    def solution_node(state: ResearchRadarState) -> ResearchRadarState:
        solutions_by_gap: Dict[int, List[Dict[str, Any]]] = {}
        total_sols = 0
        for idx, gap in enumerate(state["gaps"]):
            sols = solution_agent.run(gap, db=db)
            solutions_by_gap[idx] = sols
            total_sols += len(sols)
        return {
            **state,
            "solutions_by_gap": solutions_by_gap,
            "trace": list(state.get("trace") or []) + [f"solution_agent ({total_sols} solutions)"],
        }

    def feasibility_node(state: ResearchRadarState) -> ResearchRadarState:
        feasibility_map: Dict[str, Dict[str, Any]] = {}
        for gap_idx, sols in (state.get("solutions_by_gap") or {}).items():
            for sol_idx, sol in enumerate(sols):
                key = f"{gap_idx}:{sol_idx}"
                feasibility_map[key] = feasibility_agent.run(sol, db=db)
        return {
            **state,
            "feasibility_by_solution": feasibility_map,
            "trace": list(state.get("trace") or []) + [f"feasibility_agent ({len(feasibility_map)} scored)"],
        }

    def validation_node(state: ResearchRadarState) -> ResearchRadarState:
        report = validation_agent.run(
            gaps=state.get("gaps") or [],
            solutions_by_gap=state.get("solutions_by_gap") or {},
            valid_paper_ids=state["paper_ids"],
        )
        return {
            **state,
            "validation_report": report,
            "trace": list(state.get("trace") or []) + [f"validation_agent (passed={report['passed']})"],
        }

    graph = StateGraph(ResearchRadarState)
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("retrieval_agent", retrieval_node)
    graph.add_node("paper_analysis_agent", analysis_node)
    graph.add_node("comparison_agent", comparison_node)
    graph.add_node("research_gap_agent", gap_node)
    graph.add_node("solution_agent", solution_node)
    graph.add_node("feasibility_agent", feasibility_node)
    graph.add_node("validation_agent", validation_node)

    graph.set_entry_point("supervisor")
    graph.add_conditional_edges(
        "supervisor",
        lambda state: state["next_agent"],
        {
            "retrieval_agent": "retrieval_agent",
            "paper_analysis_agent": "paper_analysis_agent",
            "comparison_agent": "comparison_agent",
            "research_gap_agent": "research_gap_agent",
            "solution_agent": "solution_agent",
            "feasibility_agent": "feasibility_agent",
            "validation_agent": "validation_agent",
            "END": END,
        },
    )

    for worker in [
        "retrieval_agent",
        "paper_analysis_agent",
        "comparison_agent",
        "research_gap_agent",
        "solution_agent",
        "feasibility_agent",
        "validation_agent",
    ]:
        graph.add_edge(worker, "supervisor")

    compiled = graph.compile()
    initial_state: ResearchRadarState = {
        "paper_ids": resolved_ids,
        "target_stage": target_stage,
        "analyses": [],
        "evidence": [],
        "comparison": None,
        "gaps": [],
        "solutions_by_gap": {},
        "feasibility_by_solution": {},
        "validation_report": None,
        "next_agent": "retrieval_agent",
        "trace": [],
    }
    return compiled.invoke(initial_state)
