import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.session import Base, get_db
from app.main import app


@pytest.fixture()
def test_client(tmp_path):
    db_file = tmp_path / "test_research_radar.db"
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
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    engine.dispose()


def test_health_endpoint(test_client):
    response = test_client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["app_name"] == "Research Radar"
    assert payload["database_connected"] is True


def test_dashboard_summary_empty_state(test_client):
    response = test_client.get("/api/v1/dashboard/summary")
    assert response.status_code == 200
    payload = response.json()
    assert payload["metrics"]["total_papers"] == 0
    assert payload["has_papers"] is False
    assert len(payload["pipeline_overview"]) == 5
    assert len(payload["feasibility_distribution"]) == 4


def test_settings_status_and_provider_switch(test_client):
    status_res = test_client.get("/api/v1/settings/status")
    assert status_res.status_code == 200
    assert "llm_provider" in status_res.json()

    put_res = test_client.put(
        "/api/v1/settings/provider",
        json={"llm_provider": "ollama", "display_name": "Test Researcher"},
    )
    assert put_res.status_code == 200
    assert put_res.json()["llm_provider"] == "ollama"
