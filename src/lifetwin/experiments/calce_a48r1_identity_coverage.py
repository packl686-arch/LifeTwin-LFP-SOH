"""A48R1 outcome-free CALCE identity audit with an explicit lock-file rule."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[3]
ROOT = Path("D:/LFPData/CALCE_A123")
PROTOCOL = PROJECT_ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A48R1_CALCE_IDENTITY_COVERAGE_20260826.json"
RUN_ID = "A48R1_CALCE_IDENTITY_COVERAGE_AUDIT_20260826"


class A48R1AuditError(ValueError):
    pass


def _identity_from_name(name: str) -> str:
    match = re.match(r"^(A1-\d+)-", name)
    if not match:
        raise A48R1AuditError(f"unexpected identity token in filename: {name}")
    return match.group(1)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(output_dir: Path | None = None) -> dict[str, Any]:
    output_dir = output_dir or PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/calce_a48r1"
    if output_dir.exists() and any(output_dir.iterdir()):
        raise A48R1AuditError(f"refusing to overwrite non-empty output: {output_dir}")
    if not ROOT.is_dir():
        raise A48R1AuditError(f"missing CALCE root: {ROOT}")
    output_dir.mkdir(parents=True, exist_ok=True)
    cells: dict[str, dict[str, Any]] = defaultdict(lambda: {"file_count": 0, "byte_count": 0, "modes": Counter(), "conditions": Counter()})
    extension_counts: Counter[str] = Counter()
    rows: list[dict[str, Any]] = []
    ignored_lock_files: list[str] = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT).as_posix()
        if path.name.startswith("~$"):
            ignored_lock_files.append(relative)
            continue
        cell = _identity_from_name(path.name)
        parts = relative.split("/")
        mode = parts[0] if parts else "unknown"
        condition = parts[1] if len(parts) > 1 else "unknown"
        stat = path.stat()
        suffix = path.suffix.lower() or "<none>"
        extension_counts[suffix] += 1
        cells[cell]["file_count"] += 1
        cells[cell]["byte_count"] += stat.st_size
        cells[cell]["modes"][mode] += 1
        cells[cell]["conditions"][condition] += 1
        rows.append({"relative_path": relative, "cell_key": cell, "mode": mode, "condition": condition, "size_bytes": stat.st_size, "extension": suffix})
    physical_cells = [{"cell_key": cell, "file_count": data["file_count"], "byte_count": data["byte_count"], "modes": dict(sorted(data["modes"].items())), "conditions": dict(sorted(data["conditions"].items()))} for cell, data in sorted(cells.items())]
    result = {"schema_version": "lifetwin.a48r1.calce.identity_coverage.v0.1", "protocol_id": "LIFETWIN_Q1_V2_1_A48R1_CALCE_20260826", "run_id": RUN_ID, "root": str(ROOT), "payload_access": {"directory_names": True, "file_names": True, "file_sizes": True, "payload_bytes_opened": False, "numeric_values_opened": False, "individual_truth_opened": False}, "ignored_temporary_lock_files": ignored_lock_files, "unique_physical_cell_count": len(physical_cells), "physical_cells": physical_cells, "file_count": len(rows), "extension_counts": dict(sorted(extension_counts.items())), "relative_file_metadata": rows, "scientific_evidence_increment": 0, "support_increment": 0, "analysis_eligible_increment": 0, "model_ready_increment": 0, "holdout_increment": 0, "interpretation": "outcome-free identity/coverage screening only; repeated condition files are not independent cells; no endpoint or model conclusion"}
    aggregate = output_dir / "aggregate_identity_coverage.json"
    aggregate.write_text(json.dumps(result, indent=2), encoding="utf-8")
    report = output_dir / "identity_coverage_report.md"
    report.write_text("# A48R1 CALCE identity and coverage audit\n\nOutcome-free filesystem metadata only; workbook payload and endpoint values were not read.\n\n" + f"Unique physical cell keys: **{len(physical_cells)}**; usable files: **{len(rows)}**; ignored temporary lock files: **{len(ignored_lock_files)}**.\n\nScientific/source increment: **0**.\n", encoding="utf-8")
    manifest = output_dir / "PAYLOAD_MANIFEST.json"
    manifest.write_text(json.dumps({"schema_version": "lifetwin.a48r1.payload_manifest.v0.1", "run_id": RUN_ID, "payloads": {"aggregate_identity_coverage.json": _sha256(aggregate), "identity_coverage_report.md": _sha256(report), "protocol.json": _sha256(PROTOCOL)}, "payload_bytes_opened": False, "scientific_evidence_increment": 0}, indent=2), encoding="utf-8")
    complete = output_dir / "COMPLETE.json"
    complete.write_text(json.dumps({"schema_version": "lifetwin.a48r1.complete.v0.1", "run_id": RUN_ID, "terminal_status": "completed_outcome_free_metadata_audit", "aggregate_sha256": _sha256(aggregate), "payload_manifest_sha256": _sha256(manifest), "scientific_evidence_increment": 0, "support_increment": 0, "analysis_eligible_increment": 0, "model_ready_increment": 0, "holdout_increment": 0, "payload_bytes_opened": False}, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
