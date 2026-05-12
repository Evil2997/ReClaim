# Architecture

## Origin

The project started as a manual data recovery session: an Android SD card with a corrupted FAT32 filesystem. The card was physically intact but logically damaged — files were invisible through normal mount, but recoverable via signature scanning.

The manual process was documented, then formalized into a reproducible pipeline.

---

## Core Safety Model

This is the non-negotiable foundation of the project.

1. After imaging, the tool **never touches the device again**
2. All further operations work **only with the image file**
3. All mount operations are **read-only**
4. No automatic filesystem repair
5. Safety always over speed
6. All artifacts stay strictly inside `<case>/<device_slug>/`
7. Nothing is written outside the case directory

---

## Pipeline

```
PREFLIGHT → IMAGING → MOUNTING → EXTRACTION → PHOTOREC → DEDUPE → REPORT
```

Orchestration lives exclusively in `reclaim.py`. Services only execute their own task — they never control the pipeline flow.

### Stages

**PREFLIGHT** — validates the environment before anything runs: root privileges, required system commands, free disk space, device sanity, system disk protection. No side effects, no state changes.

**IMAGING** — unmounts device partitions, then clones the device byte-by-byte via `ddrescue`. Produces `disk.img` + `ddrescue.log`. The log allows resuming interrupted clones.

**MOUNTING** — parses partition table via `fdisk`, calculates byte offsets, attempts read-only loop mount. Success here enables structured file extraction.

**EXTRACTION** — copies files from the mounted image by MIME type. Results split into two buckets: `READY` (confirmed media/docs) and `TRY_REPAIR` (uncertain).

**PHOTOREC** — fallback stage. Runs only if mounting failed or extraction yielded too little. Ignores the filesystem entirely, scans raw image for file signatures. Effective when FAT/NTFS is damaged beyond mount.

**DEDUPE** — SHA256 deduplication across the `READY` directory. Removes byte-identical files without touching originals.

**REPORT** — generates `REPORT.md` with preflight results, stage timeline, and output paths. Created even on preflight failure.

---

## Key Architectural Decisions

### Paths centralized in `paths.py`
Single source of truth for directory layout. No service builds its own paths. This makes the layout easy to change without hunting down string literals.

### Pydantic everywhere
All data structures are Pydantic models — preflight results, pipeline summary, partition info, settings. Strict validation, frozen models where mutation makes no sense, no dataclasses.

### Settings via pydantic-settings
Configuration comes from `.env` with `RECLAIM_` prefix. Validated on startup, fails loudly with a clear message if required fields are missing.

### Services layer
Each service does one thing. `imaging.py` handles ddrescue and device info. `mounting.py` handles fdisk and loop mounts. `extraction.py` handles file copying and dedup. None of them know about each other.

### Two extraction profiles
`MEDIA_ONLY` for typical recovery (photos, videos). `MEDIA_DOCS` adds documents. Profile is set in config, not hardcoded. Extensible without touching pipeline logic.

---

## Directory Layout

```
<base_cases_dir>/
└── 2026-03-15_120530_my_sdcard/       ← timestamped case
    └── mmcblk0_Samsung_ABC123/         ← device slug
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

Each run is isolated. Multiple devices can be processed under one case tag.

---

## Potential Extensions

The current MVP is intentionally minimal. Natural next steps:

- **Resume support** — detect existing `disk.img` and skip imaging if already done
- **JSON journal** — structured log of stage results for programmatic processing
- **Auto device detection** — diff `/dev/` before and after plugging in, confirm with user
- **CLI interface** — Typer-based commands instead of `.env` config
- **Docker image** — portable recovery station with all dependencies pre-installed