from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.rag.llm_provider import generate_json_with_llm
from app.scoring.feasibility_engine import calculate_feasibility_score

FEASIBILITY_SYSTEM_PROMPT = """You are the Feasibility Agent in Research Radar.
Evaluate the proposed student-level project solution on these 6 criteria, giving an integer or half-step rating from 1 to 5 (5 = best/most feasible):
- technical_feasibility (25% weight)
- dataset_availability (20% weight)
- implementation_time (20% weight — 5 means easily achievable in 1 semester / 6-10 weeks)
- cost_and_resources (15% weight — 5 means free/open-source, runs on student laptop/free tier)
- required_skills (10% weight — 5 means standard undergraduate Python/JS skills)
- expected_impact (10% weight — 5 means strong academic/practical value)

Return a single JSON object with keys:
- ratings: {technical_feasibility, dataset_availability, implementation_time, cost_and_resources, required_skills, expected_impact}
- criterion_explanations: {same 6 keys with concise 1-sentence explanation}
- strengths: array of strings
- weaknesses: array of strings
- recommendation_reason: string
Note: Do NOT compute the weighted final score yourself; Python computes it deterministically."""


def _heuristic_ratings(solution: Dict[str, Any]) -> Dict[str, Any]:
    title_lower = (solution.get("title") or "").lower()
    ds_lower = (solution.get("dataset_requirements") or "").lower()
    techs = [t.lower() for t in (solution.get("technologies_required") or [])]

    tech_score = 4.2 if any(k in " ".join(techs) for k in ["python", "fastapi", "react", "scikit"]) else 3.6
    dataset_score = 4.5 if any(k in ds_lower for k in ["public", "open", "kaggle", "huggingface", "uploaded"]) else 3.4
    time_score = 4.3 if "lightweight" in title_lower or "tool" in title_lower else 3.7
    cost_score = 4.6 if not any(k in " ".join(techs) for k in ["a100", "cluster", "paid"]) else 3.0
    skills_score = 3.9 if "benchmark" in title_lower or "lightweight" in title_lower else 3.5
    impact_score = 4.2 if "benchmark" in title_lower or "pipeline" in title_lower else 3.9

    ratings = {
        "technical_feasibility": round(tech_score, 1),
        "dataset_availability": round(dataset_score, 1),
        "implementation_time": round(time_score, 1),
        "cost_and_resources": round(cost_score, 1),
        "required_skills": round(skills_score, 1),
        "expected_impact": round(impact_score, 1),
    }

    return {
        "ratings": ratings,
        "criterion_explanations": {
            "technical_feasibility": "Uses well-supported open-source frameworks and modular architecture.",
            "dataset_availability": "Relies on accessible public benchmarks or already-uploaded paper data.",
            "implementation_time": "Scoped for completion within a standard academic project timeline.",
            "cost_and_resources": "Zero paid API/cloud dependency required when using open-source tooling.",
            "required_skills": "Matches standard undergraduate Python, ML, and web engineering skills.",
            "expected_impact": "Directly addresses the identified gap with measurable evaluation outputs.",
        },
        "strengths": [
            "Practical student-level scope with clear deliverables.",
            "Uses free, open-source Python and web technologies.",
        ],
        "weaknesses": solution.get("potential_challenges") or ["Requires careful baseline validation."],
        "recommendation_reason": (
            "Balances high implementation practicality with accessible datasets and clear academic impact "
            "(heuristic/AI rating — editable by user)."
        ),
    }


class FeasibilityAgent:
    """Specialized Agent 7: Supplies criterion ratings & explanations; Python computes deterministic score."""

    name = "feasibility_agent"

    def run(self, solution: Dict[str, Any], db: Optional[Session] = None) -> Dict[str, Any]:
        parsed, _, _ = generate_json_with_llm(
            system_prompt=FEASIBILITY_SYSTEM_PROMPT,
            user_prompt=(
                f"Solution Title: {solution.get('title')}\n"
                f"Description: {solution.get('description')}\n"
                f"Methodology: {solution.get('proposed_methodology')}\n"
                f"Technologies: {solution.get('technologies_required')}\n"
                f"Dataset Requirements: {solution.get('dataset_requirements')}\n"
                f"Challenges: {solution.get('potential_challenges')}"
            ),
            db=db,
            temperature=0.15,
        )

        fallback = _heuristic_ratings(solution)
        if not isinstance(parsed, dict) or not isinstance(parsed.get("ratings"), dict):
            assessment_input = fallback
        else:
            raw_ratings = parsed["ratings"]
            cleaned_ratings = {}
            for key, default_val in fallback["ratings"].items():
                try:
                    val = float(raw_ratings.get(key, default_val))
                    cleaned_ratings[key] = min(5.0, max(1.0, round(val, 2)))
                except (TypeError, ValueError):
                    cleaned_ratings[key] = default_val

            raw_expl = parsed.get("criterion_explanations") if isinstance(parsed.get("criterion_explanations"), dict) else {}
            explanations = {
                key: str(raw_expl.get(key) or fallback["criterion_explanations"][key])
                for key in fallback["ratings"]
            }
            assessment_input = {
                "ratings": cleaned_ratings,
                "criterion_explanations": explanations,
                "strengths": [str(s) for s in (parsed.get("strengths") or fallback["strengths"])],
                "weaknesses": [str(w) for w in (parsed.get("weaknesses") or fallback["weaknesses"])],
                "recommendation_reason": str(parsed.get("recommendation_reason") or fallback["recommendation_reason"]),
            }

        # Deterministic Python calculation
        score_res = calculate_feasibility_score(assessment_input["ratings"])
        return {
            **assessment_input["ratings"],
            "criterion_explanations": assessment_input["criterion_explanations"],
            "strengths": assessment_input["strengths"],
            "weaknesses": assessment_input["weaknesses"],
            "recommendation_reason": assessment_input["recommendation_reason"],
            "final_score": score_res.final_score,
            "category": score_res.category,
        }
