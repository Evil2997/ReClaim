import shutil
import subprocess
from pathlib import Path


def run(cmd: list[str], check: bool = True, capture: bool = False) -> subprocess.CompletedProcess:
    # Приводим все элементы к str на случай, если где-то остался Path
    cmd_str = [str(arg) for arg in cmd]
    print("Running:", " ".join(cmd_str))
    return subprocess.run(cmd_str, check=check, capture_output=capture, text=True)


def require_cmd(name: str) -> None:
    if shutil.which(name) is None:
        raise RuntimeError(f"Required command not found: {name}")


def get_device_display_name(device: str) -> str:
    require_cmd("lsblk")
    cp = run(["lsblk", "-dn", "-o", "MODEL,SERIAL", device], capture=True, check=False)
    text = (cp.stdout or "").strip()
    if text:
        text = text.replace(" ", "_").replace("/", "_")
        return f"{Path(device).name}_{text}"
    return Path(device).name


def unmount_device_partitions(device: str) -> None:
    require_cmd("lsblk")
    require_cmd("umount")

    cp = run(["lsblk", "-P", "-o", "NAME,MOUNTPOINT", device], capture=True)
    for line in cp.stdout.splitlines():
        parts = dict(x.split("=", 1) for x in line.split() if "=" in x)
        name = parts.get("NAME")
        mp = parts.get("MOUNTPOINT")
        if name and mp and mp != "":
            run(["umount", f"/dev/{name}"], check=False)


def ddrescue_image(device: str, image_path: Path, log_path: Path) -> None:
    require_cmd("ddrescue")
    run(
        ["ddrescue", "-f", "-n", device, str(image_path), str(log_path)],
        check=True,
    )


def device_size_bytes(device: str) -> int:
    require_cmd("lsblk")
    cp = run(["lsblk", "-b", "-dn", "-o", "SIZE", device], capture=True)
    return int(cp.stdout.strip())


def free_bytes(path: Path) -> int:
    return shutil.disk_usage(str(path)).free
