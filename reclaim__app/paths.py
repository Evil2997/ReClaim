import re
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from reclaim__app.constants import (
    DIR_EXTRACTED,
    DIR_IMAGE,
    DIR_MOUNT,
    DIR_PHOTOREC,
    DIR_READY,
    DIR_REPORT,
    DIR_TMP,
    DIR_TRY_REPAIR,
    RAW_IMAGE_NAME,
    REPORT_MD,
)


def slugify(value: str | None) -> str:
    if not value:
        return "unknown"
    v = value.strip()
    v = re.sub(r"\s+", "_", v)
    v = re.sub(r"[^a-zA-Z0-9._-]+", "_", v)
    v = v.strip("_.-")
    return (v[:72] or "unknown").lower()


class Layout(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    case_root: Path
    device_root: Path

    image_dir: Path
    mount_dir: Path
    extracted_dir: Path
    ready_dir: Path
    try_repair_dir: Path
    photorec_dir: Path
    report_dir: Path
    tmp_dir: Path

    image_path: Path
    report_path: Path


class ReclaimPaths:
    @staticmethod
    def build_case_root(base: Path, tag: str) -> Path:
        ts = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        safe_tag = slugify(tag)
        return base / f"{ts}_{safe_tag}"

    @staticmethod
    def build_layout(case_root: Path, device_slug: str) -> Layout:
        dev_root = case_root / slugify(device_slug)

        return Layout(
            case_root=case_root,
            device_root=dev_root,
            image_dir=dev_root / DIR_IMAGE,
            mount_dir=dev_root / DIR_MOUNT,
            extracted_dir=dev_root / DIR_EXTRACTED,
            ready_dir=dev_root / DIR_EXTRACTED / DIR_READY,
            try_repair_dir=dev_root / DIR_EXTRACTED / DIR_TRY_REPAIR,
            photorec_dir=dev_root / DIR_PHOTOREC,
            report_dir=dev_root / DIR_REPORT,
            tmp_dir=dev_root / DIR_TMP,
            image_path=dev_root / DIR_IMAGE / RAW_IMAGE_NAME,
            report_path=dev_root / DIR_REPORT / REPORT_MD,
        )

    @staticmethod
    def ensure_dirs(layout: Layout) -> None:
        dirs = [
            layout.case_root,
            layout.device_root,
            layout.image_dir,
            layout.mount_dir,
            layout.extracted_dir,
            layout.ready_dir,
            layout.try_repair_dir,
            layout.photorec_dir,
            layout.report_dir,
            layout.tmp_dir,
        ]
        for d in dirs:
            d.mkdir(parents=True, exist_ok=True)
