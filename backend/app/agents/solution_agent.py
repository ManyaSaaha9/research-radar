from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.rag.llm_provider import generate_json_with_llm

SOLUTION_SYSTEM_PROMPT = """You are the Solution Generation Agent in Research Radar.
For the given research gap, generate AT LEAST 3 realistic, practical solutions suitable for student-level application development projects (e.g., B.Tech / capstone scope).

Return a JSON array of 3 objects, each with exact keys:
- title (string)
- description (string)
- how_it_addresses_gap (string)
- proposed_methodology (string)
- suggested_algorithms (array of strings)
- technologies_required (array of strings)
- dataset_requirements (string)
- expected_outcome (string)
- potential_challenges (array of strings)"""


def _demo_solutions_for_gap(gap: Dict[str, Any]) -> List[Dict[str, Any]]:
    gap_title = gap.get("title", "Identified Research Gap")
    evidence = gap.get("supporting_evidence", "")
    return [
        {
            "title": f"Lightweight Modular Pipeline for {gap_title[:42]}",
            "description": (
                f"Build a focused open-source software prototype targeting '{gap_title}' using lightweight pretrained models "
                "and reproducible preprocessing scripts."
            ),
            "how_it_addresses_gap": f"Directly targets the documented bottleneck ({evidence[:120]}) with an end-to-end runnable workflow.",
            "proposed_methodology": "1) Curate a clean open-access subset; 2) Implement baseline pipeline; 3) Add targeted optimization module; 4) Benchmark accuracy and latency.",
            "suggested_algorithms": ["TF-IDF + Dense Hybrid Retrieval", "DistilBERT / MiniLM Embeddings", "Cosine Re-ranking"],
            "technologies_required": ["Python", "FastAPI", "Sentence Transformers", "Scikit-learn", "React"],
            "dataset_requirements": "Open-access benchmark subset (500–2,000 samples) from HuggingFace, Kaggle, or uploaded PDFs.",
            "expected_outcome": "Working web prototype demonstrating measurable improvement over the baseline approach.",
            "potential_challenges": ["Data cleaning overhead", "Hyperparameter tuning on CPU/single GPU"],
            "is_demo_mode": True,
        },
        {
            "title": f"Cross-Domain Benchmark & Evaluation Harness for {gap_title[:35]}",
            "description": (
                "Develop an automated evaluation suite that compares existing baseline algorithms across multiple public datasets "
                "to quantify generalization and failure modes."
            ),
            "how_it_addresses_gap": "Resolves evaluation fragmentation and small-corpus constraints highlighted in the papers.",
            "proposed_methodology": "1) Standardize input schema across 2–3 public datasets; 2) Run baseline & proposed variants; 3) Export reproducible metrics dashboard.",
            "suggested_algorithms": ["K-Fold Cross Validation", "XGBoost / Random Forest Baseline", "Transformer Fine-Tuning"],
            "technologies_required": ["Python", "PyTorch", "Pandas", "Matplotlib / Recharts", "SQLite"],
            "dataset_requirements": "2–3 publicly available domain datasets with standardized train/validation splits.",
            "expected_outcome": "Reproducible benchmark report and interactive metric explorer.",
            "potential_challenges": ["Schema alignment across datasets", "Class imbalance handling"],
            "is_demo_mode": True,
        },
        {
            "title": f"Human-in-the-Loop Interactive Verification Tool for {gap_title[:32]}",
            "description": (
                "Create an interactive review interface combining automated model predictions with confidence indicators "
                "and user-editable feedback loops."
            ),
            "how_it_addresses_gap": "Mitigates reliability and interpretability weaknesses by surfacing evidence and allowing domain expert correction.",
            "proposed_methodology": "1) Build confidence scoring wrapper; 2) Surface source citations in UI; 3) Store user corrections to refine prompts/thresholds.",
            "suggested_algorithms": ["Confidence Calibration", "Prompt/Threshold Tuning", "Active Feedback Logging"],
            "technologies_required": ["Python", "FastAPI", "React", "Tailwind CSS", "ChromaDB"],
            "dataset_requirements": "Small curated validation set (100–300 labeled examples) plus user feedback logs.",
            "expected_outcome": "Higher trust and lower false-positive rate in practical student-scale deployments.",
            "potential_challenges": ["Designing intuitive review UX", "Preventing feedback drift"],
            "is_demo_mode": True,
        },
    ]


class SolutionGenerationAgent:
    """Specialized Agent 6: Generates >=3 practical student-level solutions for a research gap."""

    name = "solution_agent"

    def run(self, gap: Dict[str, Any], db: Optional[Session] = None) -> List[Dict[str, Any]]:
        parsed, is_demo, _ = generate_json_with_llm(
            system_prompt=SOLUTION_SYSTEM_PROMPT,
            user_prompt=(
                f"Research Gap Title: {gap.get('title')}\n"
                f"Explanation: {gap.get('explanation')}\n"
                f"Supporting Evidence: {gap.get('supporting_evidence')}\n"
                f"Why It Matters: {gap.get('why_it_matters')}"
            ),
            db=db,
            temperature=0.35,
        )

        if not isinstance(parsed, list) or len(parsed) < 3:
            return _demo_solutions_for_gap(gap)

        solutions: List[Dict[str, Any]] = []
        for item in parsed[:5]:
            if not isinstance(item, dict) or not item.get("title"):
                continue
            solutions.append(
                {
                    "title": str(item["title"]).strip(),
                    "description": str(item.get("description") or "").strip(),
                    "how_it_addresses_gap": str(item.get("how_it_addresses_gap") or "").strip(),
                    "proposed_methodology": str(item.get("proposed_methodology") or "").strip(),
                    "suggested_algorithms": [str(a) for a in (item.get("suggested_algorithms") or []) if str(a).strip()],
                    "technologies_required": [str(t) for t in (item.get("technologies_required") or []) if str(t).strip()],
                    "dataset_requirements": str(item.get("dataset_requirements") or "Open benchmark dataset").strip(),
                    "expected_outcome": str(item.get("expected_outcome") or "").strip(),
                    "potential_challenges": [str(c) for c in (item.get("potential_challenges") or []) if str(c).strip()],
                    "is_demo_mode": is_demo,
                }
            )

        if len(solutions) < 3:
            fallback = _demo_solutions_for_gap(gap)
            solutions.extend(fallback[: 3 - len(solutions)])
        return solutions
