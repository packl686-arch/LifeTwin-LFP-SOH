"""Outcome-free CALCE_A123 identity/coverage audit for D:\\LFPData.

Only filesystem metadata and names are read.  This is a candidate screening
audit, not a capacity, endpoint, or model experiment.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[3]
ROOT = Path("D:/LFPData/CALCE_A123")
PROTOCOL = PROJECT_ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A48_CALCE_IDENTITY_COVERAGE_AUDIT_20260826.json"
RUN_ID = "A48_CALCE_IDENTITY_COVERAGE_AUDIT_A1"


class A48AuditError(ValueError):
    pass


def _identity_from_name(name: str) -> str:
    match = re.match(r"^(A1-\d+)-", name)
    if not match:
        raise A48AuditError(f"unexpected identity token in filename: {name}")
    return match.group(1)


def run(output_dir: Path | None = None) -> dict[str, Any]:
    output_dir = output_dir or PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/calce_a48a1"
    if output_dir.exists() and any(output_dir.iterdir()):
        raise A48AuditError(f"refusing to overwrite non-empty output: {output_dir}")
    if not ROOT.is_dir():
        raise A48AuditError(f"missing CALCE root: {ROOT}")
    output_dir.mkdir(parents=True, exist_ok=True)

    cells: dict[str, dict[str, Any]] = defaultdict(lambda: {"file_count": 0, "byte_count": 0, "modes": Counter(), "conditions": Counter()})
    extension_counts: Counter[str] = Counter()
    relative_rows: list[dict[str, Any]] = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        # Name/stat only: do not open, hash, or parse workbook payload.
        cell = _identity_from_name(path.name)
        relative = path.relative_to(ROOT).as_posix()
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
        relative_rows.append({"relative_path": relative, "cell_key": cell, "mode": mode, "condition": condition, "size_bytes": stat.st_size, "extension": suffix})

    cell_rows = []
    for cell, data in sorted(cells.items()):
        cell_rows.append({"cell_key": cell, "file_count": data["file_count"], "byte_count": data["byte_count"], "modes": dict(sorted(data["modes"].items())), "conditions": dict(sorted(data["conditions"].items()))})
    result = {
        "schema_version": "lifetwin.a48.calce.identity_coverage.v0.1",
        "protocol_id": "LIFETWIN_Q1_V2_1_A48_CALCE_20260826",
        "run_id": RUN_ID,
        "root": str(ROOT),
        "payload_access": {"directory_names": True, "file_names": True, "file_sizes": True, "payload_bytes_opened": False, "numeric_values_opened": False, "individual_truth_opened": False},
        "unique_physical_cell_count": len(cell_rows),
        "physical_cells": cell_rows,
        "file_count": len(relative_rows),
        "extension_counts": dict(sorted(extension_counts.items())),
        "relative_file_metadata": relative_rows,
        "scientific_evidence_increment": 0,
        "support_increment": 0,
        "analysis_eligible_increment": 0,
        "model_ready_increment": 0,
        "holdout_increment": 0,
        "interpretation": "outcome-free identity/coverage screening only; repeated condition files are not independent cells; no endpoint or model conclusion"
    }
    aggregate = output_dir / "aggregate_identity_coverage.json"
    aggregate.write_text(json.dumps(result, indent=2), encoding="utf-8")
    report = output_dir / "identity_coverage_report.md"
    report.write_text("# A48 CALCE identity and coverage audit\n\nOutcome-free filesystem metadata only. The audit does not read workbook cells or endpoint truth.\n\n" + f"Unique physical cell keys: **{len(cell_rows)}**; files: **{len(relative_rows)}**. Repeated condition files are not independent cells.\n\nScientific/source increment: **0**.\n", encoding="utf-8")
    manifest = output_dir / "PAYLOAD_MANIFEST.json"
    manifest.write_text(json.dumps({"schema_version": "lifetwin.a48.payload_manifest.v0.1", "run_id": RUN_ID, "payloads": {"aggregate_identity_coverage.json": "generated", "identity_coverage_report.md": "generated", "protocol.json": str(PROTOCOL)}, "payload_bytes_opened": False, "scientific_evidence_increment": 0}, indent=2), encoding="utf-8")
    (output_dir / "COMPLETE.json").write_text(json.dumps({"schema_version": "lifetwin.a48.complete.v0.1", "run_id": RUN_ID, "terminal_status": "completed_outcome_free_metadata_audit", "scientific_evidence_increment": 0, "support_increment": 0, "analysis_eligible_increment": 0, "model_ready_increment": 0, "holdout_increment": 0, "payload_bytes_opened": False}, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
