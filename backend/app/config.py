from __future__ import annotations

import os
from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Core
    secret_key: str = "change-this-to-a-random-64-char-hex-string"
    database_url: str = "sqlite:///./godsassylum.db"
    environment: str = "development"
    allowed_origins: str = "http://localhost:3000"
    admin_setup_key: str = "change-this-on-first-run"

    # Session
    session_cookie_name: str = "ga_session"
    session_max_age: int = 86400  # 24 hours in seconds

    # Uploads
    upload_dir: str = "./app/uploads"
    max_upload_size_mb: int = 10

    # Derived
    @property
    def allowed_origins_list(self) -> List[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def avatar_upload_dir(self) -> str:
        return os.path.join(self.upload_dir, "avatars")

    @property
    def chat_upload_dir(self) -> str:
        return os.path.join(self.upload_dir, "chat")

    @property
    def gallery_upload_dir(self) -> str:
        return os.path.join(self.upload_dir, "gallery")

    @property
    def max_avatar_size_bytes(self) -> int:
        return 5 * 1024 * 1024  # 5 MB hard cap for avatars

    @property
    def max_chat_image_size_bytes(self) -> int:
        return 5 * 1024 * 1024  # 5 MB hard cap for chat images

    @property
    def max_gallery_image_size_bytes(self) -> int:
        return 10 * 1024 * 1024  # 10 MB hard cap for gallery photos

    @property
    def max_request_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
