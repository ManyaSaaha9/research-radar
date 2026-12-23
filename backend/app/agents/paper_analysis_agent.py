import re
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.database.models import ResearchPaper
from app.rag.llm_provider import generate_json_with_llm

ANALYSIS_SYSTEM_PROMPT = """You are the Paper Analysis Agent in Research Radar.
Extract a structured research report strictly from the provided paper excerpts.
Return a single JSON object with keys:
- research_objective (string)
- problem_addressed (string)
- research_methodology (string)
- technologies_used (array of short strings)
- dataset_used (string)
- key_findings (array of strings)
- strengths (array of strings)
- limitations (array of strings)
- future_research_directions (array of strings)
Do not invent datasets, metrics, or claims absent from the paper."""

TECH_PATTERN = re.compile(
    r"\b(Python|PyTorch|TensorFlow|Keras|Scikit-learn|BERT|RoBERTa|GPT|LLM|Transformer|CNN|RNN|LSTM|GNN|SVM|Random Forest|XGBoost|RAG|ChromaDB|LangChain|LangGraph|PyMuPDF|FastAPI|React|Docker|CUDA|FedAvg|ResNet|ViT)\b",
    re.IGNORECASE,
)


def _split_sentences(text: str, limit: int = 3) -> List[str]:
    if not text:
        return []
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.replace("\n", " ")) if len(s.strip()) > 15]
    return parts[:limit]


def _extract_demo_analysis(paper: ResearchPaper) -> Dict[str, Any]:
    """Deterministic fallback extracting structured fields from actual paper sections."""
    sections = paper.sections or {}
    abstract = paper.abstract or ""
    intro = sections.get("introduction", "")
    methodology = sections.get("methodology", "")
    results = sections.get("results", "")
    limitations = sections.get("limitations", "")
    conclusion = sections.get("conclusion", "")
    future_work = sections.get("future_work", "")

    full_text = "\n".join(
        [abstract, intro, methodology, results, limitations, conclusion, future_work]
    )
    if not full_text.strip() and paper.raw_page_texts:
        full_text = "\n".join(str(p.get("text", "")) for p in paper.raw_page_texts[:3])

    tech_matches = sorted({m.group(0) for m in TECH_PATTERN.finditer(full_text)})
    if not tech_matches and paper.keywords:
        tech_matches = list(paper.keywords[:5])

    dataset_matches = re.findall(
        r"\b([A-Z][A-Za-z0-9\-]+(?:\s+[A-Z0-9][A-Za-z0-9\-]+)?\s+(?:dataset|corpus|benchmark)|MIMIC-III|CheXpert|ChestX-ray14|ImageNet|CIFAR-10|MNIST|SQuAD|PubMed)\b",
        full_text,
    )
    dataset_used = ", ".join(dict.fromkeys(dataset_matches[:4])) if dataset_matches else "Not explicitly named in extracted text."

    objective_sents = _split_sentences(abstract or intro or full_text, 2)
    problem_sents = _split_sentences(intro or abstract or full_text, 2)
    method_sents = _split_sentences(methodology or abstract or full_text, 3)

    findings = _split_sentences(results or conclusion, 3)
    if not findings:
        findings = ["Key quantitative findings were not isolated under a dedicated Results heading."]

    lim_list = _split_sentences(limitations, 3)
    if not lim_list:
        lim_list = [
            sent
            for sent in _split_sentences(full_text, 20)
            if re.search(r"\b(limit|challenge|small|constraint|drawback|bias|only)\b", sent, re.IGNORECASE)
        ][:3]
    if not lim_list:
        lim_list = ["No standalone Limitations section was detected in the extracted PDF text."]

    future_list = _split_sentences(future_work, 3)
    if not future_list:
        future_list = [
            sent
            for sent in _split_sentences(conclusion, 10)
            if re.search(r"\b(future|extend|improve|explore|next)\b", sent, re.IGNORECASE)
        ][:3]
    if not future_list:
        future_list = ["No explicit future work statements were detected in the extracted PDF text."]

    strengths = []
    if methodology:
        strengths.append("Provides a structured methodology section detailing its technical approach.")
    if results:
        strengths.append("Reports experimental evaluation or empirical findings.")
    if tech_matches:
        strengths.append(f"Applies identifiable techniques/tools ({', '.join(tech_matches[:4])}).")
    if not strengths:
        strengths.append("Text-selectable document successfully parsed for downstream RAG evidence lookup.")

    return {
        "research_objective": " ".join(objective_sents) or f"Analyzes topics presented in {paper.title or paper.filename}.",
        "problem_addressed": " ".join(problem_sents) or "Addresses the research problem introduced in the uploaded paper.",
        "research_methodology": " ".join(method_sents) or "Methodology details were not separated into a standalone heading.",
        "technologies_used": tech_matches or ["Not explicitly specified"],
        "dataset_used": dataset_used,
        "key_findings": findings,
        "strengths": strengths,
        "limitations": lim_list,
        "future_research_directions": future_list,
        "is_demo_mode": True,
    }


class PaperAnalysisAgent:
    """Specialized Agent 2: Analyzes an extracted research paper into a structured report."""

    name = "paper_analysis_agent"

    def run(self, paper: ResearchPaper, db: Optional[Session] = None) -> Dict[str, Any]:
        sections = paper.sections or {}
        excerpt = (
            f"Title: {paper.title or paper.filename}\n"
            f"Authors: {', '.join(paper.authors or [])}\n"
            f"Keywords: {', '.join(paper.keywords or [])}\n"
            f"Abstract: {(paper.abstract or '')[:1500]}\n"
            f"Introduction: {sections.get('introduction', '')[:1500]}\n"
            f"Methodology: {sections.get('methodology', '')[:1800]}\n"
            f"Results: {sections.get('results', '')[:1500]}\n"
            f"Limitations: {sections.get('limitations', '')[:1200]}\n"
            f"Conclusion: {sections.get('conclusion', '')[:1200]}\n"
            f"Future Work: {sections.get('future_work', '')[:1000]}"
        )
        if not paper.abstract and not any(sections.values()) and paper.raw_page_texts:
            excerpt += "\nFirst Pages:\n" + "\n".join(
                f"[Page {p.get('page_number')}] {str(p.get('text', ''))[:1200]}"
                for p in paper.raw_page_texts[:3]
            )

        parsed, is_demo, _ = generate_json_with_llm(
            system_prompt=ANALYSIS_SYSTEM_PROMPT,
            user_prompt=excerpt,
            db=db,
            temperature=0.15,
        )

        if not isinstance(parsed, dict):
            return _extract_demo_analysis(paper)

        def _as_list(val: Any, fallback: List[str]) -> List[str]:
            if isinstance(val, list):
                items = [str(v).strip() for v in val if str(v).strip()]
                return items or fallback
            if isinstance(val, str) and val.strip():
                return [val.strip()]
            return fallback

        demo_defaults = _extract_demo_analysis(paper)
        return {
            "research_objective": str(parsed.get("research_objective") or demo_defaults["research_objective"]),
            "problem_addressed": str(parsed.get("problem_addressed") or demo_defaults["problem_addressed"]),
            "research_methodology": str(parsed.get("research_methodology") or demo_defaults["research_methodology"]),
            "technologies_used": _as_list(parsed.get("technologies_used"), demo_defaults["technologies_used"]),
            "dataset_used": str(parsed.get("dataset_used") or demo_defaults["dataset_used"]),
            "key_findings": _as_list(parsed.get("key_findings"), demo_defaults["key_findings"]),
            "strengths": _as_list(parsed.get("strengths"), demo_defaults["strengths"]),
            "limitations": _as_list(parsed.get("limitations"), demo_defaults["limitations"]),
            "future_research_directions": _as_list(
                parsed.get("future_research_directions"),
                demo_defaults["future_research_directions"],
            ),
            "is_demo_mode": is_demo,
        }
