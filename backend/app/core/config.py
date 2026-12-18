from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    cors_origins: str = "http://localhost:3000"
    mongodb_uri: str = "mongodb://localhost:27017/?replicaSet=rs0"
    mongodb_db: str = "commerceai"

    jwt_secret: str = ""
    jwt_access_minutes: int = 15
    refresh_token_days: int = 7
    cookie_secure: bool = False

    upload_root: str = "./private_uploads"
    max_image_bytes: int = 5 * 1024 * 1024
    max_image_pixels: int = 25_000_000


@lru_cache
def get_settings() -> Settings:
    return Settings()
