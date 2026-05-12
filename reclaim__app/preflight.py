import os
import stat
import subprocess
from pathlib import Path
from typing import List

import shutil

from reclaim__app.constants import REQUIRED_CMDS
from reclaim__app.models import PreflightIssue, PreflightLevel, PreflightResult
from reclaim__app.services.imaging import device_size_bytes, free_bytes


def _is_block_device(path: str) -> bool:
    try:
        st = os.stat(path)
        return stat.S_ISBLK(st.st_mode)
    except OSError:
        return False


def _get_root_disk_pkname() -> str | None:
    try:
        cp = subprocess.run(
            ["findmnt", "-n", "-o", "SOURCE", "/"],
            capture_output=True,
            text=True,
            check=True,
        )
        root_source = cp.stdout.strip()
        if not root_source.startswith("/dev/"):
            return None

        cp2 = subprocess.run(
            ["lsblk", "-no", "PKNAME", root_source],
            capture_output=True,
            text=True,
            check=True,
        )
        return cp2.stdout.strip() or None
    except Exception:
        return None


def run_preflight(
    *,
    device_path: str,
    case_tag: str,
    strict_mode: bool,
    work_base: Path,
) -> PreflightResult:
    issues: List[PreflightIssue] = []

    # root
    if os.geteuid() != 0:
        issues.append(
            PreflightIssue(level=PreflightLevel.ERROR, code="NOT_ROOT", message="Script must run as root")
        )

    # required commands
    for cmd in REQUIRED_CMDS:
        if shutil.which(cmd) is None:
            issues.append(
                PreflightIssue(level=PreflightLevel.ERROR, code="MISSING_CMD", message=f"{cmd} not found")
            )

    # block device
    if not device_path.startswith("/dev/"):
        issues.append(
            PreflightIssue(level=PreflightLevel.ERROR, code="BAD_DEVICE_PATH", message="Device path must start with /dev/")
        )
    elif not _is_block_device(device_path):
        issues.append(
            PreflightIssue(level=PreflightLevel.ERROR, code="NOT_BLOCK_DEVICE", message=f"{device_path} is not a block device")
        )

    # simple system disk protection
    root_pk = _get_root_disk_pkname()
    if root_pk:
        try:
            cp = subprocess.run(
                ["lsblk", "-no", "PKNAME", device_path],
                capture_output=True,
                text=True,
                check=False,
            )
            target_pk = cp.stdout.strip()
            if not target_pk:  # whole disk
                target_pk = Path(device_path).name

            if target_pk == root_pk:
                issues.append(
                    PreflightIssue(
                        level=PreflightLevel.ERROR,
                        code="SYSTEM_DISK",
                        message=f"Target device appears to be the system disk ({root_pk})",
                    )
                )
        except Exception:
            pass  # не смогли проверить — пропускаем

    # disk space
    try:
        dev_size = device_size_bytes(device_path)
        required = dev_size * 2
        available = free_bytes(work_base)
        if available < required:
            issues.append(
                PreflightIssue(
                    level=PreflightLevel.ERROR,
                    code="INSUFFICIENT_SPACE",
                    message=f"Need ~{required:,} bytes, available {available:,} in {work_base}",
                )
            )
    except Exception as e:
        issues.append(
            PreflightIssue(level=PreflightLevel.ERROR, code="SPACE_CHECK_FAILED", message=str(e))
        )

    # case tag
    stripped_tag = case_tag.strip()
    if not stripped_tag or len(stripped_tag) < 2:
        issues.append(
            PreflightIssue(level=PreflightLevel.ERROR, code="INVALID_CASE_TAG", message="case_tag is empty or too short")
        )

    # strict mode: elevate warnings → errors
    if strict_mode:
        issues = [
            PreflightIssue(level=PreflightLevel.ERROR, code=i.code, message=i.message)
            if i.level == PreflightLevel.WARN
            else i
            for i in issues
        ]

    ok = not any(i.level == PreflightLevel.ERROR for i in issues)
    return PreflightResult(ok=ok, issues=issues)