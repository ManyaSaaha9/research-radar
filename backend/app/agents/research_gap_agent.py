from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.rag.llm_provider import generate_json_with_llm

GAP_SYSTEM_PROMPT = """You are the Research Gap Agent in Research Radar.
Analyze the paper analyses, cross-paper comparison, and retrieved evidence excerpts to identify 3 to 5 potential research gaps.
Look for repeated limitations, unaddressed problems, missing/small datasets, methodological weaknesses, limited experimental conditions, scalability constraints, unexplored combinations, and explicit future directions.

Return a JSON array of objects, each with exact keys:
- title (string)
- explanation (string)
- supporting_evidence (string quoting or referencing exact findings/limitations)
- related_paper_ids (array of integer paper IDs from the provided papers)
- page_references (array of strings like "Paper Title (p. 2)")
- why_it_matters (string)
- origin_type ("explicit" if directly stated as a limitation/future work by authors, or "inferred" if synthesized across papers)
- confidence_level ("high", "medium", or "low")

IMPORTANT: Never claim an inferred gap is globally novel across all literature; frame inferred gaps as potential research gaps requiring further literature validation."""


def _demo_gaps_from_papers(
    analyses: List[Dict[str, Any]],
    evidence: List[Dict[str, Any]],
    comparison: Optional[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Build evidence-grounded potential research gaps directly from extracted paper sections."""
    gaps: List[Dict[str, Any]] = []
    evidence_by_paper: Dict[int, List[Dict[str, Any]]] = {}
    for ev in evidence:
        evidence_by_paper.setdefault(int(ev["paper_id"]), []).append(ev)

    for analysis in analyses:
        pid = int(analysis["paper_id"])
        title = analysis["paper_title"]
        ev_list = evidence_by_paper.get(pid, [])
        page_refs = [f"{title} (p. {ev['page_number']})" for ev in ev_list[:2]] or [f"{title} (p. 1)"]

        limitations = analysis.get("limitations") or []
        future_dirs = analysis.get("future_research_directions") or []

        if limitations and "no standalone limitations" not in limitations[0].lower():
            gaps.append(
                {
                    "title": f"Addressing Reported Constraint in {title[:55]}",
                    "explanation": (
                        f"Authors in '{title}' highlight a practical constraint: {limitations[0]} "
                        "Resolving this limitation creates an actionable student-level engineering and evaluation opportunity."
                    ),
                    "supporting_evidence": limitations[0],
                    "related_paper_ids": [pid],
                    "page_references": page_refs,
                    "why_it_matters": "Overcoming reported limitations improves reliability, generalization, and real-world deployment readiness.",
                    "origin_type": "explicit",
                    "confidence_level": "high",
                    "is_demo_mode": True,
                }
            )

        if future_dirs and "no explicit future work" not in future_dirs[0].lower():
            gaps.append(
                {
                    "title": f"Extending Author-Proposed Future Direction ({title[:45]})",
                    "explanation": (
                        f"The paper explicitly identifies an open direction: {future_dirs[0]} "
                        "This provides a validated starting point for a follow-up prototype."
                    ),
                    "supporting_evidence": future_dirs[0],
                    "related_paper_ids": [pid],
                    "page_references": page_refs,
                    "why_it_matters": "Directly follows the open research trajectory identified by the study's authors.",
                    "origin_type": "explicit",
                    "confidence_level": "high",
                    "is_demo_mode": True,
                }
            )

    if len(analyses) >= 2:
        all_pids = [int(a["paper_id"]) for a in analyses]
        titles_joined = ", ".join(a["paper_title"][:35] for a in analyses[:3])
        rep_lims = (comparison or {}).get("repeated_limitations") or []
        ev_summary = rep_lims[0] if rep_lims else (
            f"Comparison across {len(analyses)} papers ({titles_joined}) shows fragmented datasets and evaluation conditions."
        )
        page_refs = [
            f"{ev['paper_title']} (p. {ev['page_number']})" for ev in evidence[:3]
        ] or [f"{a['paper_title']} (p. 1)" for a in analyses[:2]]

        gaps.append(
            {
                "title": "Unified Cross-Paper Benchmark & Hybrid Methodology Integration",
                "explanation": (
                    "Across the uploaded papers, methodologies are evaluated on separate datasets and under narrow experimental assumptions. "
                    "This is an inferred potential research gap that requires further literature validation beyond the uploaded corpus."
                ),
                "supporting_evidence": ev_summary,
                "related_paper_ids": all_pids,
                "page_references": page_refs,
                "why_it_matters": "Combining complementary approaches under a standardized benchmark clarifies real performance trade-offs.",
                "origin_type": "inferred",
                "confidence_level": "medium",
                "is_demo_mode": True,
            }
        )

    if not gaps and analyses:
        first = analyses[0]
        gaps.append(
            {
                "title": f"Empirical Generalization & Scalability Study for {first['paper_title'][:45]}",
                "explanation": (
                    "Limited experimental scope in the uploaded document suggests testing the methodology on broader open datasets. "
                    "Potential research gap requiring further literature validation."
                ),
                "supporting_evidence": first.get("research_methodology", "Extracted methodology scope."),
                "related_paper_ids": [int(first["paper_id"])],
                "page_references": [f"{first['paper_title']} (p. 1)"],
                "why_it_matters": "Validates robustness beyond the original experimental setup.",
                "origin_type": "inferred",
                "confidence_level": "low",
                "is_demo_mode": True,
            }
        )

    return gaps[:6]


class ResearchGapAgent:
    """Specialized Agent 5: Detects explicit and inferred potential research gaps with supporting evidence."""

    name = "research_gap_agent"

    def run(
        self,
        analyses: List[Dict[str, Any]],
        evidence: List[Dict[str, Any]],
        comparison: Optional[Dict[str, Any]] = None,
        db: Optional[Session] = None,
    ) -> List[Dict[str, Any]]:
        if not analyses:
            raise ValueError("At least one analyzed paper is required to detect research gaps.")

        prompt_payload = {
            "analyses": analyses,
            "comparison_highlights": comparison or {},
            "evidence_excerpts": evidence[:10],
        }
        parsed, is_demo, _ = generate_json_with_llm(
            system_prompt=GAP_SYSTEM_PROMPT,
            user_prompt=f"Identify potential research gaps from this workspace data:\n{prompt_payload}",
            db=db,
            temperature=0.25,
        )

        if not isinstance(parsed, list) or not parsed:
            return _demo_gaps_from_papers(analyses, evidence, comparison)

        valid_pids = {int(a["paper_id"]) for a in analyses}
        normalized: List[Dict[str, Any]] = []
        for item in parsed[:6]:
            if not isinstance(item, dict) or not item.get("title"):
                continue
            raw_pids = [int(p) for p in (item.get("related_paper_ids") or []) if str(p).isdigit() and int(p) in valid_pids]
            if not raw_pids:
                raw_pids = list(valid_pids)[:2]
            origin = str(item.get("origin_type", "inferred")).lower()
            if origin not in ("explicit", "inferred"):
                origin = "inferred"
            conf = str(item.get("confidence_level", "medium")).lower()
            if conf not in ("high", "medium", "low"):
                conf = "medium"

            explanation = str(item.get("explanation") or "").strip()
            if origin == "inferred" and "literature validation" not in explanation.lower():
                explanation += " (Potential research gap inferred across uploaded papers; requires further literature validation.)"

            normalized.append(
                {
                    "title": str(item["title"]).strip(),
                    "explanation": explanation,
                    "supporting_evidence": str(item.get("supporting_evidence") or "Derived from uploaded paper analyses.").strip(),
                    "related_paper_ids": raw_pids,
                    "page_references": [str(r) for r in (item.get("page_references") or [])] or ["Uploaded Corpus (p. 1)"],
                    "why_it_matters": str(item.get("why_it_matters") or "Addresses a practical bottleneck in the analyzed literature.").strip(),
                    "origin_type": origin,
                    "confidence_level": conf,
                    "is_demo_mode": is_demo,
                }
            )

        return normalized or _demo_gaps_from_papers(analyses, evidence, comparison)
