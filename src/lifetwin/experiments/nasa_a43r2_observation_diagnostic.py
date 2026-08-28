from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil

import numpy as np
from scipy.io import loadmat

from lifetwin.data.nasa_ordinary_ageing_a43r2 import A43R2CellSummary, derive_observation_summary, summarize_observation_flow
from lifetwin.experiments.q1_protocol_v2_a43r2_candidate import RUN_BASENAME, RUN_ID, PROTOCOL_RELATIVE, load_a43r2_protocol


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
DATA_ROOT = Path("D:/LFPData/5. Battery Data Set")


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


def _as_cycles(value: object) -> list[object]:
    return list(np.atleast_1d(value).reshape(-1))


def _operations(root: object) -> list[dict[str, object]]:
    cycle = getattr(root, "cycle", None)
    if cycle is None:
        raise ValueError("root cycle field missing")
    operations: list[dict[str, object]] = []
    for item in _as_cycles(cycle):
        kind = _as_text(getattr(item, "type", ""))
        data = getattr(item, "data", None)
        capacity = getattr(data, "Capacity", None) if data is not None else None
        operations.append({"type": kind, "capacity": capacity, "official_cycle_number": getattr(item, "cycle_number", None)})
    return operations


def _paths() -> tuple[dict[str, Path], list[Path]]:
    all_paths = sorted(DATA_ROOT.rglob("B*.mat"), key=lambda p: p.as_posix().lower())
    grouped: dict[str, list[Path]] = {}
    for path in all_paths:
        cell_id = _cell_id(path)
        if cell_id is not None:
            grouped.setdefault(cell_id, []).append(path)
    canonical = {cell_id: paths[0] for cell_id, paths in sorted(grouped.items())}
    return canonical, all_paths


def run_a43r2(*, workspace_root: Path, output_root: Path = OUT) -> Path:
    if output_root.name == RUN_BASENAME:
        raise ValueError("A43R2 expects a parent output root")
    load_a43r2_protocol(workspace_root)
    canonical, all_paths = _paths()
    if len(canonical) != 34:
        raise RuntimeError(f"expected 34 unique cells, got {len(canonical)}")
    if output_root.is_relative_to(workspace_root):
        output_root = workspace_root / output_root
    final = output_root / RUN_BASENAME
    if final.exists():
        raise FileExistsError(f"A43R2 output already exists: {final}")
    inprogress = output_root / f"{RUN_BASENAME}.inprogress-{os.getpid()}"
    if inprogress.exists():
        raise FileExistsError(f"A43R2 in-progress output already exists: {inprogress}")
    inprogress.mkdir(parents=True, exist_ok=False)
    rows: list[A43R2CellSummary] = []
    file_records: list[dict[str, object]] = []
    try:
        for cell_id, path in canonical.items():
            loaded = loadmat(path, squeeze_me=True, struct_as_record=False, verify_compressed_data_integrity=True)
            root = loaded.get(cell_id)
            if root is None:
                raise ValueError(f"MAT root variable {cell_id} missing")
            operations = _operations(root)
            row = derive_observation_summary(cell_id, operations)
            rows.append(row)
            file_records.append({"cell_id": cell_id, "canonical_path": path.as_posix(), "file_size_bytes": path.stat().st_size, "raw_operation_count": row.raw_operation_count, "discharge_observation_count": row.discharge_observation_count})
        aggregate = summarize_observation_flow(rows)
        aggregate.update({
            "schema_version": "lifetwin.nasa.a43r2.observation_diagnostic.aggregate.v0.1",
            "run_id": RUN_ID,
            "protocol_path": PROTOCOL_RELATIVE,
            "protocol_sha256": _sha(workspace_root / PROTOCOL_RELATIVE),
            "source_family_id": "NASA_AMES_18650",
            "source_campaign_id": "NASA_AMES_ORDINARY_AGEING",
            "candidate_mat_path_count": len(all_paths),
            "duplicate_path_ids": sorted(cell_id for cell_id, paths in _group(all_paths).items() if len(paths) > 1),
            "chemistry_status": "unknown_li_ion_not_lfp_confirmed",
            "estimand": "stored_discharge_observation_sequence_diagnostic_not_physical_cycle_l80",
            "support_qualification_increment": 0,
            "analysis_eligible_comparable_family_increment": 0,
            "model_ready_family_increment": 0,
            "holdout_family_increment": 0,
            "random_walk_payload_opened": False,
            "individual_rows_exported": False,
            "training_authorized": False,
            "schedule_provenance": "not_established",
            "common_schedule_sensitivity_executed": False,
            "coordinate_mapping_scope": "aggregate only; official cycle number not inferred",
        })
        _atomic(inprogress / "aggregate_observation_diagnostic.json", _dump(aggregate))
        _atomic(inprogress / "coordinate_mapping_aggregate.json", _dump({"file_records": file_records, "aggregate": aggregate["coordinate_mapping"]}))
        report = f"""# A43R2 NASA ordinary-ageing observation diagnostic\n\n- Run: `{RUN_ID}`\n- 34 unique ordinary-ageing cells; 38 MAT paths with duplicate B0025–B0028 paths deduplicated.\n- This is an observation-sequence diagnostic, not physical-cycle L80 or cross-source support.\n- Single-crossing events: **{aggregate['single_crossing_count']}**; persistence-confirmed: **{aggregate['persistence_confirmed_event_count']}**; post-crossing recovery: **{aggregate['recovery_after_single_crossing_count']}**.\n- Support/comparable/model-ready/holdout increments are all **0** by protocol.\n- Official cycle numbers are not inferred when absent; random-walk payload and RDA mirrors remain closed.\n"""
        _atomic(inprogress / "observation_diagnostic_report.md", report.encode("utf-8"))
        payloads = sorted(p for p in inprogress.iterdir() if p.is_file())
        manifest = {"schema_version": "lifetwin.payload_manifest.v1.a43r2", "run_id": RUN_ID, "files": [{"relative_path": p.name, "size_bytes": p.stat().st_size, "sha256": _sha(p)} for p in payloads]}
        _atomic(inprogress / "PAYLOAD_MANIFEST.json", _dump(manifest))
        complete = {"schema_version": "lifetwin.run_complete.v1.a43r2", "run_id": RUN_ID, "protocol_sha256": aggregate["protocol_sha256"], "scientific_gate_status": "observation_diagnostic_complete_no_support_increment", "payload_manifest_sha256": _sha(inprogress / "PAYLOAD_MANIFEST.json"), "completion_marker_written_last": True}
        _atomic(inprogress / "COMPLETE.json", _dump(complete))
        os.replace(inprogress, final)
        return final
    except Exception:
        shutil.rmtree(inprogress, ignore_errors=True)
        raise


def _group(paths: list[Path]) -> dict[str, list[Path]]:
    grouped: dict[str, list[Path]] = {}
    for path in paths:
        cell_id = _cell_id(path)
        if cell_id is not None:
            grouped.setdefault(cell_id, []).append(path)
    return grouped
