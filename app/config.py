from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    API_KEY: str = "secure-telemetry-api-key"
    DATABASE_URL: str = "sqlite+aiosqlite:///./telemetry.db"
    JWT_SECRET: str = "change-me-in-production"
    ENVIRONMENT: str = "development"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
