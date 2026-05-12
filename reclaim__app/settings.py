from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from reclaim__app.constants import PROFILE_MEDIA_DOCS, PROFILE_MEDIA_ONLY


class ReclaimSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RECLAIM_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="forbid",
    )

    device_path: str = Field(
        ...,
        description="/dev/sdX, /dev/mmcblk0 и т.д.",
    )
    case_tag: str = Field(
        ...,
        min_length=1,
        description="Краткое имя кейса",
    )

    profile: str = Field(
        default=PROFILE_MEDIA_ONLY,
        pattern=f"^({PROFILE_MEDIA_ONLY}|{PROFILE_MEDIA_DOCS})$",
    )
    strict_mode: bool = Field(default=True)
    photorec_fallback: bool = Field(default=True)

    # Пути
    base_cases_dir: Path = Field(default_factory=lambda: Path.home() / "reclaim_cases")

    # Ограничения копирования (0 = без лимита)
    copy_max_bytes: int = Field(default=0, ge=0)


settings = ReclaimSettings()
