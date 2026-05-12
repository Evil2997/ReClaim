import re
import shutil
import subprocess
from pathlib import Path
from typing import List

from reclaim__app.models import PartitionInfo


def run(cmd: list[str], check: bool = True, capture: bool = False) -> subprocess.CompletedProcess:
    # Явно приводим всё к str — убирает предупреждения PyCharm о PathLike на Windows < 3.12
    cmd_str = [str(arg) for arg in cmd]
    print("Running:", " ".join(cmd_str))
    return subprocess.run(cmd_str, check=check, capture_output=capture, text=True)


def require_cmd(name: str) -> None:
    if shutil.which(name) is None:
        raise RuntimeError(f"Required command not found: {name}")


def parse_partitions_fdisk(image_path: Path) -> List[PartitionInfo]:
    require_cmd("fdisk")

    cp = run(["fdisk", "-l", str(image_path)], capture=True)
    text = cp.stdout

    sector_size = 512
    m = re.search(r"Units = sectors of (\d+) bytes", text)
    if m:
        sector_size = int(m.group(1))

    partitions = []
    for line in text.splitlines():
        if not line.strip() or not line.startswith(str(image_path)):
            continue
        fields = re.split(r"\s+", line.strip())
        if len(fields) < 7:
            continue

        boot = fields[1] == "*"
        start_idx = 2 if boot else 1
        try:
            start_sector = int(fields[start_idx])
            fstype = fields[-1] if fields[-1] != "*" else fields[-2]
            offset = start_sector * sector_size

            partitions.append(
                PartitionInfo(
                    start_sector=start_sector,
                    sector_size=sector_size,
                    offset_bytes=offset,
                    fstype_hint=fstype,
                    bootable=boot,
                )
            )
        except (ValueError, IndexError):
            continue

    return partitions


def try_mount_ro(image_path: Path, mount_point: Path, offset: int) -> bool:
    require_cmd("mount")
    mount_point.mkdir(parents=True, exist_ok=True)

    cmd = [
        "mount",
        "-o", f"ro,loop,offset={offset}",
        str(image_path),
        str(mount_point),
    ]
    cp = run(cmd, check=False, capture=True)
    if cp.returncode == 0:
        return True
    print("mount failed:", (cp.stderr or cp.stdout).strip())
    return False


def umount_silently(mount_point: Path) -> None:
    run(["umount", str(mount_point)], check=False)
