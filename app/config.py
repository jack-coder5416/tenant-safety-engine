from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Tenant Safety Engine"
    environment: str = "development"
    database_url: str = "sqlite+aiosqlite:///./safety.db"
    admin_username: str = "admin"
    admin_password: str = "<SET_ADMIN_PASSWORD>"
    admin_token: str = ""
    api_key_prefix: str = "safety_"
    api_key_ttl_days: int = 365
    inference_timeout_seconds: float = 300.0
    request_limit_per_minute: int = 100
    request_limit_window_seconds: int = 60
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    log_level: str = "INFO"
    max_request_body_bytes: int = 1_000_000
    safety_inference_mode: str = "full"

    @property
    def cors_origin_list(self) -> list[str]:
        return self.cors_origins

    @classmethod
    def from_env(cls) -> "Settings":
        return cls()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_env()
