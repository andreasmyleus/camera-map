from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/aland"
    test_database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/aland_test"
    redis_url: str = "redis://localhost:6379/0"

    storage_base_dir: str = "media"
    media_base_url: str = "http://localhost:8000/media"
    anonymizer_weights: str | None = None
    frame_spacing_m: float = 3.0


settings = Settings()
