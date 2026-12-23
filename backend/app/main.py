from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import inspect, text

from app.api.router import api_router
from app.database.session import Base, engine
from app.utils.config import settings
from app.utils.logger import get_logger

logger = get_logger("research_radar.main")


def _ensure_sqlite_columns() -> None:
    """Safely add newly introduced columns on existing local SQLite databases."""
    inspector = inspect(engine)
    if "research_papers" in inspector.get_table_names():
        columns = {col["name"] for col in inspector.get_columns("research_papers")}
        if "section_pages" not in columns:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE research_papers ADD COLUMN section_pages JSON"))


@asynccontextmanager
async def lifespan(_: FastAPI):
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.chroma_persist_dir).mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns()
    logger.info("Research Radar backend initialized (env=%s)", settings.app_env)
    yield
    logger.info("Research Radar backend shutting down")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "An Agentic RAG-Based Research Paper Analysis, Research Gap Discovery "
        "and Feasibility Assessment System."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Check backend logs for details."},
    )


app.include_router(api_router)


@app.get("/", tags=["Root"])
def root():
    return {
        "name": settings.app_name,
        "tagline": "Spot the gaps. Discover what's next.",
        "docs_url": "/docs",
        "health_url": "/api/v1/health",
    }
