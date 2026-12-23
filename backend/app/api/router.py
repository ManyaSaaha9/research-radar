from fastapi import APIRouter

from app.api.analysis import router as analysis_router
from app.api.chat import router as chat_router
from app.api.comparison import router as comparison_router
from app.api.dashboard import router as dashboard_router
from app.api.feasibility import router as feasibility_router
from app.api.gaps import router as gaps_router
from app.api.health import router as health_router
from app.api.papers import router as papers_router
from app.api.proposals import router as proposals_router
from app.api.settings import router as settings_router
from app.api.solutions import router as solutions_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router)
api_router.include_router(dashboard_router)
api_router.include_router(papers_router)
api_router.include_router(chat_router)
api_router.include_router(analysis_router)
api_router.include_router(comparison_router)
api_router.include_router(gaps_router)
api_router.include_router(solutions_router)
api_router.include_router(feasibility_router)
api_router.include_router(proposals_router)
api_router.include_router(settings_router)
