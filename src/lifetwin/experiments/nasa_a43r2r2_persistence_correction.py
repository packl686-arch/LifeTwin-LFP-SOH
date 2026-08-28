from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

import numpy as np
from scipy.io import loadmat

from lifetwin.data.nasa_ordinary_ageing_a43r2 import _finite_positive


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PARENT_RUN = OUT / "nasa_a43r2r1a1"
RUN_ID = "NASA_AMES_ORDINARY_AGEING_PERSISTENCE_STATUS_CORRECTION_A43R2R2R1_V2_1_A1"
RUN_BASENAME = "nasa_a43r2r2r1a1"
PROTOCOL_RELATIVE = "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A43R2R2R1_PERSISTENCE_STATUS_CORRECTION_ERRATUM_20260826.json"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _atomic(path: Path, payload: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(payload)
    os.replace(tmp, path)


def _valid_discharge_values(path: Path, cell_id: str) -> list[float]:
    loaded = loadmat(path, squeeze_me=True, struct_as_record=False, verify_compressed_data_integrity=True)
    root = loaded.get(cell_id)
    if root is None or not hasattr(root, "cycle"):
        raise ValueError(f"MAT root/cycle missing for {cell_id}")
    values: list[float] = []
    for item in np.atleast_1d(root.cycle).reshape(-1):
        if str(getattr(item, "type", "")).strip().lower() != "discharge":
            continue
        value = _finite_positive(getattr(getattr(item, "data", None), "Capacity", None))
        if value is not None:
            values.append(value)
    return values


def _status(values: list[float]) -> str:
    if len(values) < 10 or len(values) <= 100:
        return "not_applicable"
    threshold = 0.8 * float(np.median(values[:10]))
    if values[99] <= threshold:
        return "not_applicable"
    post = values[100:]
    crossing = next((index for index, value in enumerate(post) if value <= threshold), None)
    if crossing is None:
        return "not_applicable"
    next_values = post[crossing + 1 : crossing + 2]
    if not next_values:
        return "no_next_valid_observation"
    return "confirmed_low" if next_values[0] <= threshold else "confirmed_recovery"


def run(*, workspace_root: Path, output_root: Path = OUT) -> Path:
    protocol_path = workspace_root / PROTOCOL_RELATIVE
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    if protocol.get("run_id") != RUN_ID or protocol.get("status") != "post_result_mechanical_erratum_frozen":
        raise ValueError("A43R2R2 protocol identity/status invalid")
    parent_rows_path = workspace_root / PARENT_RUN / "per_cell_coordinate_qc.json"
    parent_complete = workspace_root / PARENT_RUN / "COMPLETE.json"
    parent_rows = json.loads(parent_rows_path.read_text(encoding="utf-8"))["rows"]
    if len(parent_rows) != 34 or not parent_complete.is_file():
        raise RuntimeError("A43R2R1 parent output is incomplete")
    final = output_root / RUN_BASENAME
    if final.exists():
        raise FileExistsError(f"A43R2R2 output already exists: {final}")
    inprogress = output_root / f"{RUN_BASENAME}.inprogress-{os.getpid()}"
    inprogress.mkdir(parents=True, exist_ok=False)
    try:
        rows: list[dict[str, Any]] = []
        for parent in parent_rows:
            row = {"cell_id": parent["cell_id"], "any_first_crossing": parent["any_first_crossing"], "recovery_after_single_crossing": parent["recovery_after_single_crossing"], "capacity_values_exported": False, "endpoint_rows_exported": False}
            row["persistence_confirmation_status"] = "not_applicable"
            if parent["any_first_crossing"]:
                values = _valid_discharge_values(Path(parent["canonical_path"]), parent["cell_id"])
                row["persistence_confirmation_status"] = _status(values)
            rows.append(row)
        counts = {status: sum(row["persistence_confirmation_status"] == status for row in rows) for status in ("confirmed_low", "confirmed_recovery", "no_next_valid_observation", "not_applicable")}
        aggregate = {
            "schema_version": "lifetwin.nasa.a43r2r2r1.persistence_correction.aggregate.v0.1",
            "run_id": RUN_ID,
            "parent_run_id": "NASA_AMES_ORDINARY_AGEING_COORDINATE_QC_A43R2R1_V2_1_A1",
            "parent_rows_sha256": _sha(parent_rows_path),
            "total_cells": len(rows),
            "any_first_crossing_count": sum(row["any_first_crossing"] for row in rows),
            "persistence_confirmation_status_counts": counts,
            "flow_conservation": "34 = 4 first-crossing + 30 no-first-crossing; 4 = 3 confirmed_low + 0 confirmed_recovery + 1 no_next_valid_observation",
            "capacity_values_exported": False,
            "endpoint_rows_exported": False,
            "support_qualification_increment": 0,
            "analysis_eligible_comparable_family_increment": 0,
            "model_ready_family_increment": 0,
            "holdout_family_increment": 0,
            "physical_cycle_p100_claim": False,
            "endpoint_events_created": False,
        }
        aggregate["recovery_after_confirmed_crossing_count"] = sum(row["recovery_after_single_crossing"] for row in rows)
        if aggregate["any_first_crossing_count"] != 4 or counts != {"confirmed_low": 3, "confirmed_recovery": 0, "no_next_valid_observation": 1, "not_applicable": 30} or aggregate["recovery_after_confirmed_crossing_count"] != 1:
            raise RuntimeError("A43R2R2 persistence status cross-tab differs from the locked correction")
        _atomic(inprogress / "persistence_status_aggregate.json", _dump(aggregate))
        _atomic(inprogress / "per_cell_persistence_status.json", _dump({"schema_version": "lifetwin.nasa.a43r2r2r1.per_cell_persistence_status.v0.1", "rows": rows}))
        report = "# A43R2R2 persistence-status correction\n\n- 34 total cells; 4 any first-crossing.\n- 3 persistence-confirmed: all had a next valid observation at or below threshold; one of these (B0033) later recovered.\n- 1 persistence-unconfirmed because no next valid observation was available (B0054).\n- 30 cells had no first crossing.\n- This is a post-result mechanical correction; all scientific increments remain 0.\n"
        _atomic(inprogress / "persistence_status_report.md", report.encode("utf-8"))
        payloads = sorted(p for p in inprogress.iterdir() if p.is_file())
        manifest = {"schema_version": "lifetwin.payload_manifest.v1.a43r2r2r1", "run_id": RUN_ID, "files": [{"relative_path": p.name, "size_bytes": p.stat().st_size, "sha256": _sha(p)} for p in payloads]}
        _atomic(inprogress / "PAYLOAD_MANIFEST.json", _dump(manifest))
        complete = {"schema_version": "lifetwin.run_complete.v1.a43r2r2r1", "run_id": RUN_ID, "protocol_sha256": _sha(protocol_path), "parent_rows_sha256": _sha(parent_rows_path), "scientific_gate_status": "post_result_persistence_status_correction_no_scientific_increment", "payload_manifest_sha256": _sha(inprogress / "PAYLOAD_MANIFEST.json"), "completion_marker_written_last": True}
        _atomic(inprogress / "COMPLETE.json", _dump(complete))
        os.replace(inprogress, final)
        return final
    except Exception:
        import shutil
        shutil.rmtree(inprogress, ignore_errors=True)
        raise
