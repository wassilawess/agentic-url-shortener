from pydantic import BaseModel, Field
import os


class Settings(BaseModel):
    app_env: str = Field(default_factory=lambda: os.getenv("APP_ENV", "local"))
    database_url: str = Field(default_factory=lambda: os.getenv("DATABASE_URL", "sqlite:///./url_shortener.db"))
    base_url: str = Field(default_factory=lambda: os.getenv("BASE_URL", "http://localhost:8000"))
    short_code_length: int = Field(default_factory=lambda: int(os.getenv("SHORT_CODE_LENGTH", "7")))
    ai_provider: str = Field(default_factory=lambda: os.getenv("AI_PROVIDER", "mock"))
    ollama_model: str = Field(default_factory=lambda: os.getenv("OLLAMA_MODEL", "qwen2.5:7b"))
    ollama_host: str = Field(default_factory=lambda: os.getenv("OLLAMA_HOST", "http://localhost:11434"))
    max_retries: int = Field(default_factory=lambda: int(os.getenv("MAX_RETRIES", "2")))
    auto_approve_low_risk: bool = Field(default_factory=lambda: os.getenv("AUTO_APPROVE_LOW_RISK", "false").lower() == "true")


settings = Settings()
