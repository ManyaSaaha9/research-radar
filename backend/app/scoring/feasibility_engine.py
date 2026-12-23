from dataclasses import dataclass
from typing import Dict


CRITERION_WEIGHTS: Dict[str, int] = {
    "technical_feasibility": 25,
    "dataset_availability": 20,
    "implementation_time": 20,
    "cost_and_resources": 15,
    "required_skills": 10,
    "expected_impact": 10,
}


@dataclass(frozen=True)
class FeasibilityScoreResult:
    final_score: float
    category: str
    weighted_contributions: Dict[str, float]


def classify_feasibility_category(score: float) -> str:
    """Map deterministic 0-100 feasibility score to the required category."""
    if score >= 80.0:
        return "Highly Feasible"
    if score >= 60.0:
        return "Moderately Feasible"
    if score >= 40.0:
        return "Challenging"
    return "Low Feasibility"


def validate_criterion_rating(name: str, value: float) -> float:
    numeric = float(value)
    if numeric < 1.0 or numeric > 5.0:
        raise ValueError(f"Criterion '{name}' rating must be between 1 and 5 (got {value}).")
    return round(numeric, 2)


def calculate_feasibility_score(ratings: Dict[str, float]) -> FeasibilityScoreResult:
    """
    Deterministically compute the Research Feasibility Score out of 100:

        Final Score = Sum(Weight * Rating) / 5

    Weights sum to 100 and each criterion rating is in [1, 5].
    """
    weighted_sum = 0.0
    contributions: Dict[str, float] = {}

    for criterion, weight in CRITERION_WEIGHTS.items():
        if criterion not in ratings:
            raise ValueError(f"Missing required feasibility criterion: '{criterion}'.")
        rating = validate_criterion_rating(criterion, ratings[criterion])
        contribution = round((weight * rating) / 5.0, 2)
        contributions[criterion] = contribution
        weighted_sum += weight * rating

    final_score = round(weighted_sum / 5.0, 2)
    category = classify_feasibility_category(final_score)

    return FeasibilityScoreResult(
        final_score=final_score,
        category=category,
        weighted_contributions=contributions,
    )
