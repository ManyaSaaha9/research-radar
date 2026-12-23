from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    app_name: str = "Research Radar"
    app_version: str = "0.1.0"
    app_env: str = "development"
    debug: bool = True

    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    database_url: str = f"sqlite:///{(BASE_DIR / 'data' / 'research_radar.db').as_posix()}"

    llm_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    upload_dir: str = str(BASE_DIR / "uploads")
    chroma_persist_dir: str = str(BASE_DIR / "chroma_db")
    max_upload_size_mb: int = 25

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_llm_configured(self) -> bool:
        if self.llm_provider.lower() == "gemini":
            return bool(self.gemini_api_key.strip())
        if self.llm_provider.lower() == "ollama":
            return bool(self.ollama_base_url.strip())
        return False


settings = Settings()
