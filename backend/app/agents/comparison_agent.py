from collections import Counter
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.rag.llm_provider import generate_json_with_llm

COMPARISON_SYSTEM_PROMPT = """You are the Comparison Agent in Research Radar.
Compare multiple analyzed research papers and return a JSON object with keys:
- similarities (array of strings)
- differences (array of strings)
- contradictory_findings (array of strings)
- repeated_limitations (array of strings)
- further_investigation_areas (array of strings)
Base every point strictly on the provided paper analyses. Never fabricate findings."""


def _compute_overlap_chart(rows: List[Dict[str, Any]]) -> List[dict]:
    counter: Counter = Counter()
    for row in rows:
        for tech in row.get("algorithms", []):
            clean = str(tech).strip()
            if clean and clean.lower() != "not explicitly specified":
                counter[clean] += 1
    return [{"technology": tech, "paper_count": count} for tech, count in counter.most_common(10)]


def _demo_cross_paper_synthesis(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    tech_counts = Counter()
    dataset_list = []
    all_limitations: List[str] = []
    all_future: List[str] = []

    for row in rows:
        for t in row.get("algorithms", []):
            if t.lower() != "not explicitly specified":
                tech_counts[t] += 1
        ds = row.get("datasets", "")
        if ds and "not explicitly" not in ds.lower():
            dataset_list.append(f"{row['paper_title']}: {ds}")
        all_limitations.extend(row.get("limitations", []))
        all_future.extend(row.get("future_directions", []))

    shared_tech = [t for t, c in tech_counts.items() if c >= 2]
    similarities = []
    if shared_tech:
        similarities.append(f"Shared algorithms/technologies across papers: {', '.join(shared_tech)}.")
    similarities.append(
        f"All {len(rows)} compared papers formulate an empirical or technical pipeline addressing domain problems."
    )

    differences = [
        f"{r['paper_title']} focuses on: {r['objectives'][:140]}" for r in rows[:4]
    ]
    if dataset_list:
        differences.append("Dataset selection differs across studies: " + " | ".join(dataset_list[:3]))

    # Detect repeated limitations by keyword overlap
    lim_keywords = Counter()
    for lim in all_limitations:
        for kw in ["small", "dataset", "scalability", "generaliz", "ocr", "compute", "latency", "bias", "evaluation"]:
            if kw in lim.lower():
                lim_keywords[kw] += 1

    repeated_limitations = [
        f"Multiple papers report constraints related to '{kw}' ({cnt} mentions)."
        for kw, cnt in lim_keywords.items()
        if cnt >= 2
    ]
    if not repeated_limitations and all_limitations:
        repeated_limitations = all_limitations[:3]

    contradictory_findings = [
        "No direct empirical contradictions were flagged automatically; inspect individual Results rows for metric-level differences."
    ]
    if len(rows) >= 2 and any("not explicitly" in r["datasets"].lower() for r in rows):
        contradictory_findings = [
            "Evaluation comparability varies because some papers rely on named benchmarks while others omit benchmark dataset identifiers."
        ]

    further_areas = all_future[:4] if all_future else [
        "Benchmarking across unified open datasets to enable reproducible cross-paper comparison."
    ]

    return {
        "similarities": similarities,
        "differences": differences,
        "contradictory_findings": contradictory_findings,
        "repeated_limitations": repeated_limitations,
        "further_investigation_areas": further_areas,
        "is_demo_mode": True,
    }


class ComparisonAgent:
    """Specialized Agent 4: Compares multiple analyzed papers to surface similarities, differences, and repeated constraints."""

    name = "comparison_agent"

    def run(self, paper_rows: List[Dict[str, Any]], db: Optional[Session] = None) -> Dict[str, Any]:
        if len(paper_rows) < 2:
            raise ValueError("At least two analyzed papers are required for cross-paper comparison.")

        summary_payload = [
            {
                "paper_title": r["paper_title"],
                "problem": r["research_problem"],
                "objectives": r["objectives"],
                "methodology": r["methodologies"],
                "algorithms": r["algorithms"],
                "datasets": r["datasets"],
                "results": r["results"],
                "limitations": r["limitations"],
                "future_directions": r["future_directions"],
            }
            for r in paper_rows
        ]

        parsed, is_demo, _ = generate_json_with_llm(
            system_prompt=COMPARISON_SYSTEM_PROMPT,
            user_prompt=f"Papers to compare:\n{summary_payload}",
            db=db,
            temperature=0.2,
        )

        overlap_chart = _compute_overlap_chart(paper_rows)
        if not isinstance(parsed, dict):
            synthesis = _demo_cross_paper_synthesis(paper_rows)
        else:
            demo_fallback = _demo_cross_paper_synthesis(paper_rows)

            def _list_field(key: str) -> List[str]:
                val = parsed.get(key)
                if isinstance(val, list) and val:
                    return [str(x).strip() for x in val if str(x).strip()]
                return demo_fallback[key]

            synthesis = {
                "similarities": _list_field("similarities"),
                "differences": _list_field("differences"),
                "contradictory_findings": _list_field("contradictory_findings"),
                "repeated_limitations": _list_field("repeated_limitations"),
                "further_investigation_areas": _list_field("further_investigation_areas"),
                "is_demo_mode": is_demo,
            }

        return {
            "paper_count": len(paper_rows),
            "papers": paper_rows,
            "technology_overlap_chart": overlap_chart,
            **synthesis,
        }
