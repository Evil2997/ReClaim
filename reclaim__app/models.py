from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PartitionInfo(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    start_sector: int = Field(..., description="Start sector")
    sector_size: int = Field(..., description="Sector size in bytes")
    offset_bytes: int = Field(..., description="Byte offset")
    fstype_hint: str = Field(..., description="Filesystem hint")
    bootable: bool = Field(..., description="Boot flag")


class PreflightLevel(str, Enum):
    ERROR = "ERROR"
    WARN = "WARN"


class PreflightIssue(BaseModel):
    """
    Single validation issue raised during preflight checks.
    """

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    level: PreflightLevel = Field(description="Severity level of the issue.")
    code: str = Field(description="Stable machine-readable code.", min_length=2)
    message: str = Field(description="Human-readable explanation.", min_length=1)


class PreflightResult(BaseModel):
    """
    Aggregated result of all preflight validations before pipeline execution.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    ok: bool = Field(description="True if pipeline may safely proceed.")
    issues: list[PreflightIssue] = Field(default_factory=list, description="Detected issues.")
    device_display_name: Optional[str] = Field(
        default=None,
        description="Resolved human-readable device name (best-effort).",
    )


class StageName(str, Enum):
    PREFLIGHT = "preflight"
    IMAGING = "imaging"
    MOUNTING = "mounting"
    EXTRACTION = "extraction"
    PHOTOREC = "photorec"
    REPORT = "report"


class StageState(str, Enum):
    SKIPPED = "SKIPPED"
    OK = "OK"
    FAIL = "FAIL"


class StageSummary(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    stage: StageName
    state: StageState
    message: str = ""
    details: dict = Field(default_factory=dict)


class PipelineSummary(BaseModel):
    """
    One object enough to build REPORT.md in all scenarios.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    case_root: str
    device_slug: str
    image_path: Optional[str] = None
    mount_path: Optional[str] = None
    extracted_dir: Optional[str] = None
    photorec_dir: Optional[str] = None

    preflight: PreflightResult
    stages: list[StageSummary] = Field(default_factory=list)
