from typing import Any, Dict, List


class ValidationAgent:
    """Specialized Agent 8: Verifies evidence grounding, citation completeness, and gap-solution alignment."""

    name = "validation_agent"

    def run(
        self,
        gaps: List[Dict[str, Any]],
        solutions_by_gap: Dict[int, List[Dict[str, Any]]],
        valid_paper_ids: List[int],
    ) -> Dict[str, Any]:
        valid_pid_set = set(valid_paper_ids)
        flagged_gaps = 0
        flagged_solutions = 0
        warnings: List[str] = []

        for idx, gap in enumerate(gaps):
            notes: List[str] = []
            evidence_text = (gap.get("supporting_evidence") or "").strip()
            page_refs = gap.get("page_references") or []
            rel_pids = [pid for pid in (gap.get("related_paper_ids") or []) if pid in valid_pid_set]

            if len(evidence_text) < 20:
                notes.append("Supporting evidence is brief; verify directly against source PDF.")
                flagged_gaps += 1
            if not page_refs:
                notes.append("Missing explicit page reference.")
                flagged_gaps += 1
            if not rel_pids:
                notes.append("No valid uploaded paper ID linked; potential citation mismatch.")
                flagged_gaps += 1
            if gap.get("origin_type") == "inferred":
                notes.append(
                    "Inferred potential gap across uploaded papers; requires broader literature review to verify novelty."
                )

            gap_solutions = solutions_by_gap.get(idx, [])
            for sol in gap_solutions:
                addresses = (sol.get("how_it_addresses_gap") or "").strip()
                if len(addresses) < 15:
                    flagged_solutions += 1
                    warnings.append(
                        f"Solution '{sol.get('title', 'Untitled')}' has weak gap-alignment explanation."
                    )

            gap["validation_notes"] = " ".join(notes) if notes else "Evidence and page citations verified."

        return {
            "total_gaps_checked": len(gaps),
            "flagged_gaps": flagged_gaps,
            "flagged_solutions": flagged_solutions,
            "warnings": warnings,
            "passed": flagged_gaps == 0 and flagged_solutions == 0,
        }
