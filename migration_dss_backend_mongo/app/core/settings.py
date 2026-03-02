from __future__ import annotations
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_ENV: str = "dev"
    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "migration_dss"
    CORS_ORIGINS: str = "http://localhost:3000"

    ENGINE_MODE: str = "local"  # local|http
    ENGINE_HTTP_URL: str | None = None

    SALARY_MODEL_PATH: str | None = "./models/salary_model.pkl"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

settings = Settings()