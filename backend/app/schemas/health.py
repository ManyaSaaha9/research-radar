from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    database_connected: bool
    llm_provider: str
    llm_configured: bool
    demo_mode_active: bool
