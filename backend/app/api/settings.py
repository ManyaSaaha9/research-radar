from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.models import ActivityLog, UserSession
from app.database.session import get_db
from app.schemas.settings import SettingsStatusResponse, UpdateSettingsRequest
from app.utils.config import settings

router = APIRouter(prefix="/settings", tags=["Settings"])

DEFAULT_SESSION_TOKEN = "local-default-session"


def _get_or_create_session(db: Session) -> UserSession:
    session = db.query(UserSession).filter(UserSession.session_token == DEFAULT_SESSION_TOKEN).first()
    if not session:
        session = UserSession(
            session_token=DEFAULT_SESSION_TOKEN,
            display_name="Local Researcher",
            preferred_provider=settings.llm_provider.lower(),
        )
        db.add(session)
        db.commit()
        db.refresh(session)
    return session


@router.get("/status", response_model=SettingsStatusResponse, summary="Get active LLM provider and environment status")
def get_settings_status(db: Session = Depends(get_db)) -> SettingsStatusResponse:
    session = _get_or_create_session(db)
    active_provider = session.preferred_provider or settings.llm_provider.lower()
    gemini_configured = bool(settings.gemini_api_key.strip())
    demo_mode = active_provider == "gemini" and not gemini_configured

    return SettingsStatusResponse(
        app_name=settings.app_name,
        app_env=settings.app_env,
        llm_provider=active_provider,
        gemini_model=settings.gemini_model,
        gemini_api_key_configured=gemini_configured,
        ollama_base_url=settings.ollama_base_url,
        ollama_model=settings.ollama_model,
        max_upload_size_mb=settings.max_upload_size_mb,
        demo_mode_active=demo_mode,
    )


@router.put("/provider", response_model=SettingsStatusResponse, summary="Update preferred LLM provider for local session")
def update_provider_preference(
    payload: UpdateSettingsRequest,
    db: Session = Depends(get_db),
) -> SettingsStatusResponse:
    session = _get_or_create_session(db)
    session.preferred_provider = payload.llm_provider
    session.display_name = payload.display_name.strip() or "Local Researcher"
    db.add(
        ActivityLog(
            event_type="settings_updated",
            title=f"LLM provider switched to {payload.llm_provider.upper()}",
            description=f"Updated by {session.display_name}",
        )
    )
    db.commit()
    return get_settings_status(db)
