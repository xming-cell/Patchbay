"""Application settings.

Only process-wide configuration lives here; user data (profiles) is stored by
`repositories.config_store`. Settings are constructed on demand so tests can set
environment variables before building an app.
"""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", populate_by_name=True)

    app_name: str = "app"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    cc_switch_db: str | None = Field(default=None, alias="PATCHBAY_CC_SWITCH_DB")
    doctor_max_requests: int = Field(default=4, alias="PATCHBAY_DOCTOR_MAX_REQUESTS")
    doctor_max_seconds: float = Field(default=90.0, alias="PATCHBAY_DOCTOR_MAX_SECONDS")
    doctor_max_retries: int = Field(default=1, alias="PATCHBAY_DOCTOR_MAX_RETRIES")


def load_settings() -> Settings:
    return Settings()


settings = Settings()
