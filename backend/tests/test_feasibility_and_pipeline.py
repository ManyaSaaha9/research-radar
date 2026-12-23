from pathlib import Path
import fitz
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.session import Base, get_db
from app.main import app
from app.rag.dependencies import get_vector_store
from app.scoring.feasibility_engine import calculate_feasibility_score
from app.utils.config import settings


def _make_paper_pdf(path: Path, title: str, body: str) -> None:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 60), title, fontsize=16)
    page.insert_text((72, 95), body, fontsize=10.5)
    doc.save(str(path))
    doc.close()


@pytest.fixture()
def pipeline_client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_pipeline.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(settings, "upload_dir", str(upload_dir))

    engine = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_vector_store] = lambda: None
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    engine.dispose()


def test_deterministic_feasibility_formula_and_categories():
    # Example from specification:
    # Technical 4, Dataset 5, Time 4, Cost 5, Skills 3, Impact 4
    # (25*4 + 20*5 + 20*4 + 15*5 + 10*3 + 10*4) / 5 = (100+100+80+75+30+40)/5 = 425/5 = 85.0
    res_high = calculate_feasibility_score(
        {
            "technical_feasibility": 4,
            "dataset_availability": 5,
            "implementation_time": 4,
            "cost_and_resources": 5,
            "required_skills": 3,
            "expected_impact": 4,
        }
    )
    assert res_high.final_score == 85.0
    assert res_high.category == "Highly Feasible"

    res_mod = calculate_feasibility_score(
        {
            "technical_feasibility": 3,
            "dataset_availability": 4,
            "implementation_time": 3,
            "cost_and_resources": 4,
            "required_skills": 3,
            "expected_impact": 3,
        }
    )
    assert res_mod.final_score == 67.0
    assert res_mod.category == "Moderately Feasible"

    res_chal = calculate_feasibility_score(
        {
            "technical_feasibility": 2,
            "dataset_availability": 3,
            "implementation_time": 2,
            "cost_and_resources": 3,
            "required_skills": 2,
            "expected_impact": 2,
        }
    )
    assert res_chal.final_score == 47.0
    assert res_chal.category == "Challenging"

    res_low = calculate_feasibility_score(
        {
            "technical_feasibility": 1,
            "dataset_availability": 1,
            "implementation_time": 1,
            "cost_and_resources": 1,
            "required_skills": 1,
            "expected_impact": 1,
        }
    )
    assert res_low.final_score == 20.0
    assert res_low.category == "Low Feasibility"

    with pytest.raises(ValueError):
        calculate_feasibility_score(
            {
                "technical_feasibility": 6,
                "dataset_availability": 4,
                "implementation_time": 4,
                "cost_and_resources": 4,
                "required_skills": 4,
                "expected_impact": 4,
            }
        )


def test_full_agentic_pipeline_comparison_scoring_and_proposal_pdf(pipeline_client, tmp_path):
    p1 = tmp_path / "paper_a.pdf"
    p2 = tmp_path / "paper_b.pdf"
    _make_paper_pdf(
        p1,
        "Transformer Retrieval for Clinical Notes",
        (
            "Abstract\nWe apply BERT and ChromaDB retrieval to clinical summaries.\n"
            "1. Introduction\nClinical notes contain dense terminology.\n"
            "2. Methodology\nWe fine-tune BERT on the MIMIC-III dataset using PyTorch.\n"
            "3. Results\nAchieved 0.84 F1 score.\n"
            "4. Limitations\nSmall single-hospital evaluation and high inference latency.\n"
            "5. Future Work\nEvaluate lightweight distilled transformers on multi-center datasets."
        ),
    )
    _make_paper_pdf(
        p2,
        "Hybrid Graph RAG for Biomedical QA",
        (
            "Abstract\nWe combine knowledge graphs with RAG using FastAPI and LangChain.\n"
            "1. Introduction\nBiomedical question answering requires multi-hop evidence.\n"
            "2. Methodology\nWe use Sentence Transformers and PubMed benchmark evaluation.\n"
            "3. Results\nImproved recall by 11%.\n"
            "4. Limitations\nSmall benchmark coverage and manual graph curation cost.\n"
            "5. Future Work\nAutomate entity linking across open-access biomedical corpora."
        ),
    )

    upload_res = pipeline_client.post(
        "/api/v1/papers/upload",
        files=[
            ("files", ("paper_a.pdf", p1.read_bytes(), "application/pdf")),
            ("files", ("paper_b.pdf", p2.read_bytes(), "application/pdf")),
        ],
    )
    assert upload_res.status_code == 200
    assert upload_res.json()["uploaded_count"] == 2

    # Phase 4: Analyze all papers
    analysis_res = pipeline_client.post("/api/v1/analysis/all")
    assert analysis_res.status_code == 200
    assert analysis_res.json()["analyzed_count"] == 2

    # Phase 5: Cross-paper comparison
    comp_res = pipeline_client.post("/api/v1/comparison/compare", json={})
    assert comp_res.status_code == 200
    comp_data = comp_res.json()
    assert comp_data["paper_count"] == 2
    assert len(comp_data["similarities"]) >= 1
    assert len(comp_data["repeated_limitations"]) >= 1

    # Phases 6-9: Full LangGraph Agentic Pipeline (Gaps -> >=3 Solutions/gap -> Feasibility -> Validation)
    gaps_res = pipeline_client.post("/api/v1/gaps/detect", json={"run_full_pipeline": True})
    assert gaps_res.status_code == 200
    gaps_data = gaps_res.json()
    assert gaps_data["gaps_detected"] >= 1
    assert any("supervisor ->" in step for step in gaps_data["workflow_trace"])
    assert gaps_data["validation_summary"]["total_gaps_checked"] == gaps_data["gaps_detected"]

    ranked_res = pipeline_client.get("/api/v1/feasibility/ranked")
    assert ranked_res.status_code == 200
    ranked_data = ranked_res.json()
    assert ranked_data["total_solutions"] >= 3
    first_sol = ranked_data["ranked_solutions"][0]
    gap_id = first_sol["gap_id"]
    sol_id = first_sol["id"]

    # Deterministic editable rating recalculation
    edit_res = pipeline_client.put(
        f"/api/v1/feasibility/{sol_id}",
        json={
            "technical_feasibility": 5,
            "dataset_availability": 5,
            "implementation_time": 5,
            "cost_and_resources": 5,
            "required_skills": 5,
            "expected_impact": 5,
        },
    )
    assert edit_res.status_code == 200
    assert edit_res.json()["feasibility"]["final_score"] == 100.0
    assert edit_res.json()["feasibility"]["category"] == "Highly Feasible"

    # Phase 10: Project Proposal Generation + PDF Export
    prop_res = pipeline_client.post(
        "/api/v1/proposals/generate",
        json={"gap_id": gap_id, "solution_id": sol_id},
    )
    assert prop_res.status_code == 200
    prop_id = prop_res.json()["id"]
    assert len(prop_res.json()["references"]) >= 1

    # Also verify cross-paper inferred gap references both papers
    inferred_gap = next((g for g in gaps_data["gaps"] if g["origin_type"] == "inferred"), None)
    assert inferred_gap is not None
    assert len(inferred_gap["related_paper_ids"]) == 2

    pdf_res = pipeline_client.get(f"/api/v1/proposals/{prop_id}/pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")
