from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "ERP Products API"
    environment: str = "development"
    debug: bool = False

    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = Field(default=60, gt=0)

    jwt_secret: str = "change-me-generate-a-random-64-char-secret"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 30

    low_stock_threshold: int = Field(default=10, ge=0)

    db_drivername: str = "postgresql+asyncpg"
    db_username: str = "erp"
    db_password: str = "erp"
    db_database: str = "erp"
    db_port: int = 5432
    db_host: str = "localhost"

    @property
    def database_url(self) -> URL:
        return URL.create(
            drivername=self.db_drivername,
            username=self.db_username,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_database,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
