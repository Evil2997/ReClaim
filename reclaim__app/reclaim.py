from pathlib import Path

from reclaim__app import constants
from reclaim__app.models import (
    PipelineSummary,
    PreflightResult,
    StageName,
    StageState,
    StageSummary,
)
from reclaim__app.paths import ReclaimPaths
from reclaim__app.preflight import run_preflight
from reclaim__app.services.extraction import collect_ready_tryrepair, dedupe_ready_sha256
from reclaim__app.services.imaging import (
    ddrescue_image,
    ensure_space_or_raise,
    get_device_display_name,
    unmount_device_partitions,
)
from reclaim__app.services.mounting import parse_partitions_fdisk, mount_ro_loop, umount_dir
from reclaim__app.services.photorec_runner import run_photorec_interactive
from reclaim__app.services.report import write_report_md
from reclaim__app.settings import settings


def run_stage(name: StageName, fn, *args, **kwargs) -> StageSummary:
    try:
        fn(*args, **kwargs)
        return StageSummary(stage=name, state=StageState.OK)
    except Exception as e:
        return StageSummary(stage=name, state=StageState.FAIL, message=str(e))


def main() -> int:
    # ── 0. Подготовка ────────────────────────────────────────────────────────
    pre: PreflightResult = run_preflight(
        device_path=settings.device_path,
        case_tag=settings.case_tag,
        strict_mode=settings.strict_mode,
        work_base=settings.base_cases_dir,
    )

    if not pre.ok:
        for issue in pre.issues:
            print(f"[{issue.level}] {issue.code}: {issue.message}")
        return 2

    # ── 1. Создание структуры кейса ─────────────────────────────────────────
    case_root = ReclaimPaths.build_case_root(settings.base_cases_dir, settings.case_tag)
    device_slug = get_device_display_name(settings.device_path)
    layout = ReclaimPaths.build_layout(case_root, device_slug)
    ReclaimPaths.ensure_dirs(layout)

    print(f"→ Case created: {case_root}")
    print(f"→ Device root:  {layout.device_root}")

    # Собираем информацию для отчёта
    summary = PipelineSummary(
        case_root=str(case_root),
        device_slug=device_slug,
        preflight=pre,
        image_path=str(layout.image_path) if layout.image_path.exists() else None,
    )

    # ── 2. IMAGING ───────────────────────────────────────────────────────────
    stage = run_stage(
        StageName.IMAGING,
        lambda: imaging_stage(layout, summary),
    )
    summary.stages.append(stage)
    if stage.state == StageState.FAIL:
        write_report_md(layout.report_path, build_report_lines(summary))
        return 3

    # ── 3. PARTITION PARSE + MOUNT ATTEMPT ──────────────────────────────────
    partitions = []
    mounted = False

    stage = run_stage(
        StageName.MOUNTING,
        lambda: mounting_stage(layout, partitions),
    )
    summary.stages.append(stage)

    if stage.state == StageName.OK.value:
        mounted = True

    # ── 4. EXTRACTION (если удалось смонтировать) ───────────────────────────
    if mounted:
        stage = run_stage(
            StageName.EXTRACTION,
            lambda: extraction_stage(layout, partitions),
        )
        summary.stages.append(stage)

    # ── 5. PHOTOREC FALLBACK (если включён и предыдущие стадии не идеальны) ─
    photorec_ran = False
    if settings.photorec_fallback and (
        not mounted
        or summary.stages[-1].state != StageState.OK
        or len(list(layout.ready_dir.glob("*"))) < 3  # эвристика: мало файлов
    ):
        stage = run_stage(
            StageName.PHOTOREC,
            lambda: photorec_stage(layout),
        )
        summary.stages.append(stage)
        photorec_ran = stage.state == StageState.OK

    # ── 6. DEDUPE READY ─────────────────────────────────────────────────────
    if (layout.ready_dir.exists() and any(layout.ready_dir.iterdir())) or photorec_ran:
        stage = run_stage(
            StageName.DEDUPE,
            lambda: dedupe_ready_sha256(layout.ready_dir),
        )
        summary.stages.append(stage)

    # ── 7. REPORT ────────────────────────────────────────────────────────────
    summary.extracted_dir = str(layout.extracted_dir) if layout.extracted_dir.exists() else None
    summary.photorec_dir = str(layout.photorec_dir) if layout.photorec_dir.exists() else None

    write_report_md(layout.report_path, build_report_lines(summary))

    print("\nPipeline finished.")
    print(f"Report: {layout.report_path}")
    return 0


def imaging_stage(layout: ReclaimPaths.Layout, summary: PipelineSummary) -> None:
    unmount_device_partitions(settings.device_path)
    ddrescue_image(settings.device_path, layout.image_path, layout.image_dir / constants.DDRESCUE_LOG)
    summary.image_path = str(layout.image_path)


def mounting_stage(layout: ReclaimPaths.Layout, partitions_out: list) -> None:
    partitions_out[:] = parse_partitions_fdisk(layout.image_path)

    for part in partitions_out:
        if mount_ro_loop(layout.image_path, layout.mount_dir, part.offset_bytes):
            return  # успешно смонтировали первую рабочую партицию
    raise RuntimeError("Не удалось смонтировать ни одну партицию в read-only режиме")


def extraction_stage(layout: ReclaimPaths.Layout, partitions: list) -> None:
    sources = [layout.mount_dir]  # пока только одна партиция

    ready_count, tried_count = collect_ready_tryrepair(
        sources,
        layout.ready_dir,
        layout.try_repair_dir,
        settings.profile,
    )
    print(f"→ READY: {ready_count}  TRY_REPAIR: {tried_count}")


def photorec_stage(layout: ReclaimPaths.Layout) -> None:
    run_photorec_interactive(layout.image_path, layout.photorec_dir)


def build_report_lines(summary: PipelineSummary) -> list[str]:
    lines = [
        "# Reclaim Recovery Report",
        "",
        f"**Case root**: {summary.case_root}",
        f"**Device**: {summary.device_slug}",
        f"**Image**: {summary.image_path or '— не создано'}",
        "",
        "## Preflight",
        f"Status: {'OK' if summary.preflight.ok else 'FAILED'}",
        "",
    ]

    if summary.preflight.issues:
        lines.append("### Issues")
        for i in summary.preflight.issues:
            lines.append(f"- [{i.level}] {i.code}: {i.message}")

    lines.append("")
    lines.append("## Pipeline stages")

    for s in summary.stages:
        emoji = {"OK": "✅", "FAIL": "❌", "SKIPPED": "⏭"}.get(s.state, "❓")
        lines.append(f"- {emoji} **{s.stage}** — {s.state}")
        if s.message:
            lines.append(f"  > {s.message}")

    lines.append("")
    lines.append("## Extracted data")
    if summary.extracted_dir:
        lines.append(f"- READY:       {summary.extracted_dir}/READY")
        lines.append(f"- TRY_REPAIR:  {summary.extracted_dir}/TRY_REPAIR")
    if summary.photorec_dir:
        lines.append(f"- PhotoRec:    {summary.photorec_dir}")

    lines.append("")
    lines.append("Generated by reclaim • " + "March 2026")

    return lines
