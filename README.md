# reclaim

Forensic-grade CLI tool for safe data recovery from SD cards, USB drives, and SSDs on Linux.

The project started as a manual recovery session: an Android SD card with a corrupted FAT32 filesystem. The manual process was documented, formalized, and automated into a reproducible pipeline.

> **Core principle**: after imaging, the tool never touches the device again. Everything works from the image. Read-only only.

---

## What it does

- Validates the environment before any action (preflight): root privileges, required tools, free disk space, system disk protection
- Creates a byte-for-byte device image via `ddrescue` — resilient to read errors
- Parses partition table via `fdisk` and mounts the image read-only
- Extracts files by two profiles:
  - `MEDIA_ONLY` — photos and video (jpg, png, heic, mp4, mov, etc.)
  - `MEDIA_DOCS` — media + documents (pdf, txt, json, etc.)
- Runs PhotoRec as a fallback if the filesystem is too damaged to mount
- Deduplicates results by SHA256
- Generates a Markdown report for every case

---

## Stack

- **Python 3.12+**
- [Pydantic](https://docs.pydantic.dev/) + [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) — models and `.env` config
- [uv](https://github.com/astral-sh/uv) — dependency management
- System tools: `ddrescue`, `fdisk`, `lsblk`, `mount`, `umount`, `file`, `photorec` (optional)

---

## Requirements

- Linux (Ubuntu 22.04+)
- Python 3.12+
- Must run as root (`sudo`)
- System tools:

```bash
sudo apt install gddrescue fdisk util-linux
# Optional for PhotoRec fallback:
sudo apt install testdisk
```

---

## Installation

```bash
git clone https://github.com/Evil2997/reclaim.git
cd reclaim
uv sync
```

---

## Configuration

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

```env
RECLAIM_DEVICE_PATH=/dev/mmcblk0
RECLAIM_CASE_TAG=my_sdcard
RECLAIM_PROFILE=MEDIA_ONLY          # or MEDIA_DOCS
RECLAIM_STRICT_MODE=true
RECLAIM_PHOTOREC_FALLBACK=true
RECLAIM_BASE_CASES_DIR=/home/user/reclaim_cases
RECLAIM_COPY_MAX_BYTES=0            # 0 = no limit
```

---

## Run

```bash
sudo uv run python main.py
```

Root is required for mounting and reading block devices.

---

## Output structure

Each run creates an isolated timestamped case:

```
~/reclaim_cases/
└── 2026-03-15_120530_my_sdcard/
    └── mmcblk0_Samsung_ABC123/
        ├── image/
        │   ├── disk.img
        │   └── ddrescue.log
        ├── mount/
        ├── extracted/
        │   ├── READY/
        │   └── TRY_REPAIR/
        ├── photorec/
        ├── report/
        │   └── REPORT.md
        └── tmp/
```

---

## Pipeline

```
PREFLIGHT → IMAGING → MOUNTING → EXTRACTION → PHOTOREC → DEDUPE → REPORT
```

Each stage is independent. Orchestration lives only in `reclaim.py`. If mounting fails, PhotoRec runs as a fallback and scans raw signatures directly in the image, bypassing the damaged filesystem.

---

## Extraction profiles

| Profile | What is extracted |
|---|---|
| `MEDIA_ONLY` | Photos and video: `image/*`, `video/*` |
| `MEDIA_DOCS` | Media + documents: pdf, json, txt, xml, etc. |

---

## Project structure

```
main.py
reclaim__app/
    constants.py          # MIME types, directory names, required commands
    models.py             # Pydantic models (Preflight, Pipeline, Stages)
    paths.py              # single source of truth for directory layout
    settings.py           # .env config
    preflight.py          # pre-run validation
    reclaim.py            # pipeline orchestrator
    services/
        imaging.py        # ddrescue, lsblk, unmount
        mounting.py       # fdisk, loop mount
        extraction.py     # file copy, SHA256 deduplication
        photorec_runner.py
        report.py         # REPORT.md generation
```

---

## Warnings

- The tool requires `sudo`. Make sure you specify the correct device — the script checks that the target is not the system disk, but final responsibility is on the user.
- Free disk space must be at least **2× the size of the target device**.
- PhotoRec runs in interactive mode and requires manual confirmation of settings.