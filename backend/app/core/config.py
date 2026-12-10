from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    APP_NAME: str = "MITRA-LM (MetroScan AI)"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    DATABASE_URL: str = "sqlite+aiosqlite:///./mitra_lm.db"
    SYNC_DATABASE_URL: str = "sqlite:///./mitra_lm.db"

    UPLOAD_DIR: str = "uploads"
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB

    MODEL_VERSION: str = "paddleocr-v1"
    RULESET_VERSION: str = "ruleset-v1.0"

    # OCR Settings
    OCR_CONFIDENCE_THRESHOLD: float = 0.7
    BLUR_THRESHOLD: float = 0.5

    # Rules config path
    RULES_CONFIG_PATH: str = "rules.json"

    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
