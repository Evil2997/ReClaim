import hashlib
import shutil
import subprocess
from pathlib import Path
from typing import Tuple

from reclaim__app.constants import DOC_MIME_PREFIXES, MEDIA_MIME_PREFIXES


def run_file_mime(path: Path) -> str:
    cp = subprocess.run(
        ["file", "--mime-type", "-b", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return cp.stdout.strip()


def collect_files(
        sources: list[Path],
        ready_dir: Path,
        try_dir: Path,
        profile: str,
) -> Tuple[int, int]:
    ready_dir.mkdir(parents=True, exist_ok=True)
    try_dir.mkdir(parents=True, exist_ok=True)

    want_docs = profile.upper() == "MEDIA_DOCS"
    ready_count = 0
    tried_count = 0

    for src_root in sources:
        if not src_root.is_dir():
            continue
        for path in src_root.rglob("*"):
            if not path.is_file():
                continue
            try:
                mime = run_file_mime(path)
            except Exception:
                continue

            is_media = mime.startswith(MEDIA_MIME_PREFIXES)
            is_doc = want_docs and (
                    mime in DOC_MIME_PREFIXES
                    or mime.startswith("text/")
                    or mime.startswith("application/")
            )

            if is_media or is_doc:
                target = ready_dir / path.name
                if not target.exists():
                    shutil.copy2(path, target)
                    ready_count += 1
            else:
                if path.suffix.lower() in {".log", ".txt"} and "photorec" in path.name.lower():
                    continue
                target = try_dir / path.name
                if not target.exists():
                    shutil.copy2(path, target)
                    tried_count += 1

    return ready_count, tried_count


def deduplicate_ready(dirpath: Path) -> int:
    if not dirpath.is_dir():
        return 0

    hashes: dict[str, Path] = {}
    removed = 0

    for item in dirpath.iterdir():
        if not item.is_file():
            continue

        h = hashlib.sha256()
        with item.open("rb") as f:
            while chunk := f.read(1024 * 1024):
                h.update(chunk)

        digest = h.hexdigest()
        if digest in hashes:
            item.unlink(missing_ok=True)
            removed += 1
        else:
            hashes[digest] = item

    return removed
