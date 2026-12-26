from pathlib import Path
from typing import Literal

from pydantic import Field, HttpUrl, SecretStr, TypeAdapter, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CIQ_", env_file=ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    environment: Literal["local", "test", "production"] = "local"
    database_url: SecretStr | None = None
    replay_seconds: int = Field(0, ge=0, le=3600)
    raw_dir: Path = Path("data/raw")
    allowed_origins: tuple[str, ...] = ("http://127.0.0.1:5173", "http://localhost:5173")
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @field_validator("raw_dir")
    @classmethod
    def project_relative(cls, directory: Path) -> Path:
        resolved = (ROOT / directory).resolve()
        if directory.anchor or resolved == ROOT or not resolved.is_relative_to(ROOT):
            raise ValueError("The source folder must be inside the project")
        return resolved.relative_to(ROOT)

    @field_validator("allowed_origins")
    @classmethod
    def explicit_origins(cls, origins: tuple[str, ...]) -> tuple[str, ...]:
        for origin in origins:
            url = TypeAdapter(HttpUrl).validate_python(origin)
            if (
                "*" in origin
                or url.username
                or url.password
                or url.path != "/"
                or url.query
                or url.fragment
                or str(url).rstrip("/") != origin
            ):
                raise ValueError("Use an explicit HTTP(S) origin without a path or credentials")
        return origins
