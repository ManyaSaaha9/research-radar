from typing import Literal
from pydantic import BaseModel


class SettingsStatusResponse(BaseModel):
    app_name: str
    app_env: str
    llm_provider: str
    gemini_model: str
    gemini_api_key_configured: bool
    ollama_base_url: str
    ollama_model: str
    max_upload_size_mb: int
    demo_mode_active: bool


class UpdateSettingsRequest(BaseModel):
    llm_provider: Literal["gemini", "ollama"]
    display_name: str = "Local Researcher"
