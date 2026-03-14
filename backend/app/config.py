import secrets
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).parent.parent / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DATABASE_URL: str = "sqlite:///./timemaster.db"
    VAPID_PRIVATE_KEY: str = ""
    VAPID_PUBLIC_KEY: str = ""
    ADMIN_EMAIL: str = "admin@example.com"
    DEBUG: bool = True

    def vapid_keys_present(self) -> bool:
        return bool(self.VAPID_PRIVATE_KEY and self.VAPID_PUBLIC_KEY)


settings = Settings()
