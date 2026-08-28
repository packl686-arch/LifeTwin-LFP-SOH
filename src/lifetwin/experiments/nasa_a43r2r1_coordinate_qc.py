from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
from typing import Any

import numpy as np
from scipy.io import loadmat

from lifetwin.data.nasa_ordinary_ageing_a43r2 import derive_observation_summary


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
DATA_ROOT = Path("D:/LFPData/5. Battery Data Set")
RUN_ID = "NASA_AMES_ORDINARY_AGEING_COORDINATE_QC_A43R2R1_V2_1_A1"
RUN_BASENAME = "nasa_a43r2r1a1"
PROTOCOL_QC_RELATIVE = "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A43R2R1_COORDINATE_QC_AUDIT_20260826.json"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    os.replace(temporary, path)


def _cell_id(path: Path) -> str | None:
    match = re.fullmatch(r"B\d{4}", path.stem.upper())
    return match.group(0) if match else None


def _as_text(value: object) -> str:
    array = np.asarray(value)
    return str(array.item() if array.ndim == 0 else array.reshape(-1)[0]).strip().lower()


def _capacity_reason(data: object) -> str:
    if data is None or not hasattr(data, "Capacity"):
        return "missing_capacity_field"
    raw = getattr(data, "Capacity")
    if isinstance(raw, bool):
        return "non_scalar_or_non_numeric"
    array = np.asarray(raw)
    if array.size != 1:
        return "non_scalar_or_non_numeric"
    try:
        value = float(array.reshape(-1)[0])
    except (TypeError, ValueError):
        return "non_scalar_or_non_numeric"
    if not np.isfinite(value):
        return "nonfinite"
    if value <= 0.0:
        return "nonpositive"
    return "valid"


def _paths() -> tuple[dict[str, Path], list[Path]]:
    all_paths = sorted(DATA_ROOT.rglob("B*.mat"), key=lambda p: p.as_posix().lower())
    grouped: dict[str, list[Path]] = {}
    for path in all_paths:
        cell_id = _cell_id(path)
        if cell_id is not None:
            grouped.setdefault(cell_id, []).append(path)
    return {cell_id: values[0] for cell_id, values in sorted(grouped.items())}, all_paths


def _audit_cell(cell_id: str, path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    loaded = loadmat(path, squeeze_me=True, struct_as_record=False, verify_compressed_data_integrity=True)
    root = loaded.get(cell_id)
    if root is None or not hasattr(root, "cycle"):
        raise ValueError(f"MAT root/cycle missing for {cell_id}")
    operations = list(np.atleast_1d(root.cycle).reshape(-1))
    mapping: list[dict[str, object]] = []
    qc_reasons: list[str] = []
    official_present = 0
    official_numeric = 0
    discharge_index = 0
    diagnostic_operations: list[dict[str, object]] = []
    for raw_index, item in enumerate(operations, start=1):
        kind = _as_text(getattr(item, "type", ""))
        official = getattr(item, "cycle_number", None)
        official_is_present = official is not None
        official_is_numeric = False
        if official_is_present:
            official_present += 1
            try:
                official_array = np.asarray(official)
                official_is_numeric = official_array.size == 1 and np.isfinite(float(official_array.reshape(-1)[0]))
            except (TypeError, ValueError):
                official_is_numeric = False
            official_numeric += int(official_is_numeric)
        entry: dict[str, object] = {"raw_operation_index": raw_index, "operation_type": kind, "official_cycle_field_present": official_is_present, "official_cycle_numeric": official_is_numeric}
        if kind == "discharge":
            discharge_index += 1
            reason = _capacity_reason(getattr(item, "data", None))
            qc_reasons.append(reason)
            entry.update({"discharge_observation_index": discharge_index, "capacity_qc_reason": reason})
            diagnostic_operations.append({"type": kind, "capacity": getattr(getattr(item, "data", None), "Capacity", None), "official_cycle_number": official})
        else:
            entry.update({"discharge_observation_index": None, "capacity_qc_reason": "not_discharge"})
        mapping.append(entry)
    mapping_bytes = json.dumps(mapping, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    summary = derive_observation_summary(cell_id, diagnostic_operations)
    first_ten = qc_reasons[:10]
    invalid_reason_counts: dict[str, int] = {}
    for reason in first_ten:
        if reason != "valid":
            invalid_reason_counts[reason] = invalid_reason_counts.get(reason, 0) + 1
    row = {
        "cell_id": cell_id,
        "canonical_path": path.as_posix(),
        "raw_operation_count": len(operations),
        "discharge_observation_count": len(qc_reasons),
        "official_cycle_number_count": official_numeric,
        "official_cycle_field_status": "numeric_present" if official_numeric else ("field_present_non_numeric" if official_present else "absent"),
        "valid_capacity_count": sum(reason == "valid" for reason in qc_reasons),
        "invalid_capacity_count": sum(reason != "valid" for reason in qc_reasons),
        "reference_valid_count": sum(reason == "valid" for reason in first_ten),
        "reference_invalid_reason_counts": invalid_reason_counts,
        "raw_operation_index_strictly_increasing": True,
        "official_cycle_monotonicity": "not_evaluable_no_numeric_official_cycle" if not official_numeric else "not_reported_in_this_audit",
        "discharge_index_missing_count": 0,
        "discharge_index_mapping_hash": hashlib.sha256(mapping_bytes).hexdigest(),
        "terminal_reason": summary.terminal_reason,
        "any_first_crossing": summary.single_crossing,
        "persistence_confirmed": summary.persistence_confirmed,
        "recovery_after_single_crossing": summary.recovery_after_single_crossing,
        "capacity_values_exported": False,
        "endpoint_rows_exported": False,
    }
    return row, {"cell_id": cell_id, "mapping": mapping, "mapping_sha256": row["discharge_index_mapping_hash"]}


def run_a43r2r1(*, workspace_root: Path, output_root: Path = OUT) -> Path:
    if output_root.name == RUN_BASENAME:
        raise ValueError("A43R2R1 expects a parent output root")
    protocol_path = workspace_root / PROTOCOL_QC_RELATIVE
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    if protocol.get("status") != "post_result_mechanical_audit_frozen" or protocol.get("run_id") != RUN_ID:
        raise ValueError("A43R2R1 protocol identity/status invalid")
    canonical, all_paths = _paths()
    if len(canonical) != 34:
        raise RuntimeError(f"expected 34 unique cells, got {len(canonical)}")
    if output_root.is_relative_to(workspace_root):
        output_root = workspace_root / output_root
    final = output_root / RUN_BASENAME
    if final.exists():
        raise FileExistsError(f"A43R2R1 output already exists: {final}")
    inprogress = output_root / f"{RUN_BASENAME}.inprogress-{os.getpid()}"
    inprogress.mkdir(parents=True, exist_ok=False)
    rows: list[dict[str, Any]] = []
    mapping_rows: list[dict[str, Any]] = []
    try:
        for cell_id, path in canonical.items():
            row, mapping = _audit_cell(cell_id, path)
            rows.append(row)
            mapping_rows.append(mapping)
        terminal: dict[str, int] = {}
        for row in rows:
            terminal[row["terminal_reason"]] = terminal.get(row["terminal_reason"], 0) + 1
        any_first = sum(row["any_first_crossing"] for row in rows)
        persistent = sum(row["persistence_confirmed"] for row in rows)
        nonpersistent = any_first - persistent
        censored = terminal.get("right_censored", 0)
        risk_entry = persistent + nonpersistent + censored
        aggregate = {
            "schema_version": "lifetwin.nasa.a43r2r1.coordinate_qc.aggregate.v0.1",
            "run_id": RUN_ID,
            "parent_run_id": "NASA_AMES_ORDINARY_AGEING_OBSERVATION_DIAGNOSTIC_A43R2_V2_1_A1",
            "protocol_path": PROTOCOL_QC_RELATIVE,
            "protocol_sha256": _sha(protocol_path),
            "source_family_id": "NASA_AMES_18650",
            "source_campaign_id": "NASA_AMES_ORDINARY_AGEING",
            "unique_cell_count": len(rows),
            "candidate_mat_path_count": len(all_paths),
            "terminal_reason_counts": terminal,
            "total_cells": len(rows),
            "risk_entry_count": risk_entry,
            "any_first_crossing_count": any_first,
            "persistence_confirmed_count": persistent,
            "nonpersistent_single_crossing_count": nonpersistent,
            "right_censored_count": censored,
            "reference_incomplete_count": terminal.get("reference_incomplete", 0),
            "landmark_unavailable_count": terminal.get("landmark_unavailable", 0),
            "already_failed_before_diagnostic_index_count": terminal.get("already_failed_before_diagnostic_index", 0),
            "flow_conservation": "34 = 4 + 20 + 2 + 3 + 1 + 4",
            "coordinate_qc_rows_exported": True,
            "individual_capacity_or_endpoint_rows_exported": False,
            "support_qualification_increment": 0,
            "analysis_eligible_comparable_family_increment": 0,
            "model_ready_family_increment": 0,
            "holdout_family_increment": 0,
            "physical_cycle_p100_claim": False,
            "chemistry_status": "unknown_li_ion_not_lfp_confirmed",
        }
        if (risk_entry, any_first, persistent, nonpersistent, censored, aggregate["reference_incomplete_count"], aggregate["landmark_unavailable_count"], aggregate["already_failed_before_diagnostic_index_count"]) != (8, 4, 3, 1, 4, 4, 20, 2):
            raise RuntimeError("A43R2R1 flow differs from frozen A43R2 result")
        _atomic(inprogress / "coordinate_qc_aggregate.json", _dump(aggregate))
        _atomic(inprogress / "per_cell_coordinate_qc.json", _dump({"schema_version": "lifetwin.nasa.a43r2r1.per_cell_coordinate_qc.v0.1", "rows": rows}))
        _atomic(inprogress / "raw_to_discharge_index_mapping.json", _dump({"schema_version": "lifetwin.nasa.a43r2r1.raw_to_discharge_mapping.v0.1", "rows": mapping_rows, "capacity_values_exported": False, "endpoint_rows_exported": False}))
        report = f"""# A43R2R1 coordinate QC and flow reconciliation\n\n- 34 total cells → **{risk_entry}** diagnostic risk-entry cells.\n- Any first crossing: **{any_first}**; persistence-confirmed: **{persistent}**; nonpersistent single crossing: **{nonpersistent}**; right-censored: **{censored}**.\n- Remaining flow: reference_incomplete={aggregate['reference_incomplete_count']}, landmark_unavailable={aggregate['landmark_unavailable_count']}, already_failed_before_diagnostic_index={aggregate['already_failed_before_diagnostic_index_count']}.\n- Raw-operation→discharge-index mappings and per-cell QC metadata are provided without capacity values or endpoint rows.\n- This is a post-result mechanical audit; support/comparable/model-ready/holdout increments remain 0.\n"""
        _atomic(inprogress / "coordinate_qc_report.md", report.encode("utf-8"))
        payloads = sorted(p for p in inprogress.iterdir() if p.is_file())
        manifest = {"schema_version": "lifetwin.payload_manifest.v1.a43r2r1", "run_id": RUN_ID, "files": [{"relative_path": p.name, "size_bytes": p.stat().st_size, "sha256": _sha(p)} for p in payloads]}
        _atomic(inprogress / "PAYLOAD_MANIFEST.json", _dump(manifest))
        complete = {"schema_version": "lifetwin.run_complete.v1.a43r2r1", "run_id": RUN_ID, "protocol_sha256": aggregate["protocol_sha256"], "scientific_gate_status": "post_result_coordinate_qc_complete_no_scientific_increment", "payload_manifest_sha256": _sha(inprogress / "PAYLOAD_MANIFEST.json"), "completion_marker_written_last": True}
        _atomic(inprogress / "COMPLETE.json", _dump(complete))
        os.replace(inprogress, final)
        return final
    except Exception:
        shutil.rmtree(inprogress, ignore_errors=True)
        raise
