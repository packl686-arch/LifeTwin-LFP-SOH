from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil

import numpy as np
from scipy.io import loadmat

from lifetwin.data.nasa_ordinary_ageing_a43r1 import A43R1CellSummary, derive_cell_summary, summarize_flow
from lifetwin.experiments.q1_protocol_v2_a43r1_candidate import RUN_BASENAME, RUN_ID, load_a43r1_protocol


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
DATA_ROOT = Path("D:/LFPData/5. Battery Data Set")
PROTOCOL_RELATIVE = "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A43R1_NASA_ORDINARY_AGEING_NUMERIC_QUALIFICATION_20260826.json"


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


def _as_scalar_text(value: object) -> str:
    array = np.asarray(value)
    if array.ndim == 0:
        return str(array.item()).strip().lower()
    return str(array.reshape(-1)[0]).strip().lower()


def _as_cycle_array(value: object) -> list[object]:
    array = np.atleast_1d(value)
    return list(array.reshape(-1))


def _extract_discharge_cycles(root: object) -> tuple[list[dict[str, object]], dict[str, int]]:
    cycle_value = getattr(root, "cycle", None)
    if cycle_value is None:
        raise ValueError("root cycle field missing")
    discharge: list[dict[str, object]] = []
    counts: dict[str, int] = {}
    for cycle in _as_cycle_array(cycle_value):
        cycle_type = _as_scalar_text(getattr(cycle, "type", ""))
        counts[cycle_type] = counts.get(cycle_type, 0) + 1
        if cycle_type != "discharge":
            continue
        data = getattr(cycle, "data", None)
        capacity = getattr(data, "Capacity", None) if data is not None else None
        discharge.append({"capacity": capacity})
    return discharge, counts


def _canonical_paths() -> tuple[dict[str, Path], list[Path]]:
    paths = sorted(DATA_ROOT.rglob("B*.mat"), key=lambda item: item.as_posix().lower())
    by_id: dict[str, list[Path]] = {}
    for path in paths:
        cell_id = _cell_id(path)
        if cell_id is not None:
            by_id.setdefault(cell_id, []).append(path)
    canonical = {cell_id: values[0] for cell_id, values in sorted(by_id.items())}
    return canonical, paths


def _validate_output_root(output_root: Path) -> None:
    if output_root.name == RUN_BASENAME:
        raise ValueError("A43R1 expects a parent output root, not the run directory itself")


def run_a43r1(*, workspace_root: Path, output_root: Path = OUT) -> Path:
    _validate_output_root(output_root)
    load_a43r1_protocol(workspace_root)
    canonical, all_paths = _canonical_paths()
    if len(canonical) != 34:
        raise RuntimeError(f"expected 34 unique ordinary-ageing cells, got {len(canonical)}")
    if output_root.is_relative_to(workspace_root):
        output_root = workspace_root / output_root
    final = output_root / RUN_BASENAME
    if final.exists():
        raise FileExistsError(f"A43R1 run already has an output directory: {final}")
    inprogress = output_root / f"{RUN_BASENAME}.inprogress-{os.getpid()}"
    if inprogress.exists():
        raise FileExistsError(f"A43R1 in-progress directory already exists: {inprogress}")
    inprogress.mkdir(parents=True, exist_ok=False)
    summaries: list[A43R1CellSummary] = []
    file_records: list[dict[str, object]] = []
    try:
        for cell_id, path in canonical.items():
            loaded = loadmat(path, squeeze_me=True, struct_as_record=False, verify_compressed_data_integrity=True)
            root = loaded.get(cell_id)
            if root is None:
                raise ValueError(f"MAT root variable {cell_id} missing in {path.name}")
            discharge, type_counts = _extract_discharge_cycles(root)
            summary = derive_cell_summary(cell_id, discharge)
            summaries.append(summary)
            file_records.append({
                "cell_id": cell_id,
                "canonical_path": path.as_posix(),
                "file_size_bytes": path.stat().st_size,
                "cycle_type_counts": type_counts,
                "discharge_observation_count": summary.discharge_observation_count,
            })
        aggregate = summarize_flow(summaries)
        aggregate.update({
            "schema_version": "lifetwin.nasa.a43r1.ordinary_ageing.aggregate.v0.1",
            "run_id": RUN_ID,
            "protocol_path": PROTOCOL_RELATIVE,
            "protocol_sha256": _sha(workspace_root / PROTOCOL_RELATIVE),
            "source_family_id": "NASA_AMES_18650",
            "source_campaign_id": "NASA_AMES_ORDINARY_AGEING",
            "candidate_mat_path_count": len(all_paths),
            "unique_cell_count": len(canonical),
            "duplicate_path_ids": sorted(cell_id for cell_id, paths in _group_paths(all_paths).items() if len(paths) > 1),
            "chemistry_status": "unknown_li_ion_not_lfp_confirmed",
            "coordinate_status": "stored_discharge_observation_sequence_not_physical_cycle_proven",
            "support_gate": {
                "minimum_at_risk": 25,
                "minimum_interval_events": 25,
                "passed": aggregate["at_risk_count"] >= 25 and aggregate["interval_event_count"] >= 25,
                "scientific_status": "support_gate_failed_insufficient_at_risk_or_events",
            },
            "analysis_eligible_comparable_family_increment": 0,
            "model_ready_family_increment": 0,
            "holdout_family_increment": 0,
            "planned_schedule_provenance": "not_established",
            "common_schedule_sensitivity_executed": False,
            "individual_rows_exported": False,
            "individual_capacity_values_exported": False,
            "training_authorized": False,
        })
        # Aggregate only: no per-cell endpoint/capacity rows are written.
        aggregate_path = inprogress / "aggregate_qualification.json"
        _atomic(aggregate_path, _dump(aggregate))
        report = (
            "# A43R1 NASA ordinary-ageing numeric qualification\n\n"
            f"- Run: `{RUN_ID}`\n"
            f"- Unique cells: **{aggregate['unique_cell_count']}**; candidate MAT paths: **{aggregate['candidate_mat_path_count']}**.\n"
            f"- Primary flow: at risk **{aggregate['at_risk_count']}**, interval events **{aggregate['interval_event_count']}**, right censored **{aggregate['right_censored_count']}**.\n"
            f"- Support gate: **{'passed' if aggregate['support_gate']['passed'] else 'failed'}**; this is not model performance or measurement comparability.\n"
            "- Chemistry remains unknown; coordinate is stored discharge-observation order, not proven physical cycle.\n"
            "- No individual endpoint/capacity rows were exported; training, LODO and holdout scoring remain closed.\n"
        )
        _atomic(inprogress / "qualification_report.md", report.encode("utf-8"))
        payload_files = sorted(p for p in inprogress.iterdir() if p.is_file())
        payload_manifest = {
            "schema_version": "lifetwin.payload_manifest.v1.a43r1",
            "run_id": RUN_ID,
            "files": [{"relative_path": p.name, "size_bytes": p.stat().st_size, "sha256": _sha(p)} for p in payload_files],
        }
        _atomic(inprogress / "PAYLOAD_MANIFEST.json", _dump(payload_manifest))
        marker = {
            "schema_version": "lifetwin.run_complete.v1.a43r1",
            "run_id": RUN_ID,
            "protocol_sha256": aggregate["protocol_sha256"],
            "scientific_gate_status": aggregate["support_gate"]["scientific_status"],
            "payload_manifest_sha256": _sha(inprogress / "PAYLOAD_MANIFEST.json"),
            "completion_marker_written_last": True,
        }
        _atomic(inprogress / "COMPLETE.json", _dump(marker))
        os.replace(inprogress, final)
        return final
    except Exception:
        shutil.rmtree(inprogress, ignore_errors=True)
        raise


def _group_paths(paths: list[Path]) -> dict[str, list[Path]]:
    grouped: dict[str, list[Path]] = {}
    for path in paths:
        cell_id = _cell_id(path)
        if cell_id is not None:
            grouped.setdefault(cell_id, []).append(path)
    return grouped
